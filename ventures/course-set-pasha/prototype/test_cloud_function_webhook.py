#!/usr/bin/env python3
"""cloud_function_webhook.pyの自動テスト。

schema/validate_test_cases.pyのTEST_CASES(G1〜G4・OOS1・II1)を返すスタブLLMクライアントを
使い、status別の返信文組み立て・検証失敗時のフォールバックを確認する。

実行方法: python3 -m unittest test_cloud_function_webhook -v
"""

import base64
import copy
import hashlib
import hmac
import json
import os
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "schema"))
from validate_test_cases import TEST_CASES  # noqa: E402

from cloud_function_webhook import (  # noqa: E402
    API_FAILURE_FALLBACK_MESSAGE,
    APPLICATION_FORM_URL_PLACEHOLDER,
    GENERATION_PAUSED_MESSAGE,
    LENGTH_LIMIT_FALLBACK_MESSAGE,
    PAYMENT_FAILURE_GRACE_PERIOD_DAYS,
    PAYMENT_SUSPENDED_MESSAGE,
    PLAN_MONTHLY_LIMITS,
    PORTAL_LINK_PLACEHOLDER,
    PORTAL_LINK_UNAVAILABLE_FALLBACK,
    SUBSCRIPTION_CANCELED_MESSAGE,
    VALIDATION_FAILURE_FALLBACK_MESSAGE,
    FIRST_GENERATION_NOTICE_AREA_UNCONFIGURED_SUFFIX,
    FIRST_GENERATION_NOTICE_BODY,
    DEFAULT_LINE_WEBHOOK_EVENT_ID_TTL_SECONDS,
    InMemoryApplicationFormLinkProvider,
    InMemoryFirstGenerationNoticeStore,
    InMemoryGymAreaConfigStore,
    InMemoryLineWebhookEventIdStore,
    InMemoryPortalLinkProvider,
    InMemoryReplyClient,
    InMemoryTaskQueueClient,
    InMemoryUsageCounter,
    LlmApiError,
    ReplyApiError,
    append_first_generation_notice,
    build_usage_notice,
    dispatch_webhook_events,
    format_reply_text,
    format_welcome_message,
    get_runtime_dependencies,
    is_sync_faq_memo_event,
    main,
    make_memo_task_name,
    merge_text_and_photo_events,
    process_follow_event,
    process_memo_event,
    process_memo_event_async,
    process_unfollow_event,
    receive_webhook,
    validate_llm_output,
    verify_line_signature,
)
from user_id_linking import (  # noqa: E402
    InMemoryLinkingCodeStore,
    LinkingCodePurgeThrottle,
    render_linking_code_reissue_message,
)
from application_form_submission_flow import (  # noqa: E402
    InMemoryUserProfileStore,
)
from deletion_candidate import InMemoryProfileDeletionCandidateStore  # noqa: E402
from owner_faq_router import (  # noqa: E402
    is_owner_faq_menu_trigger,
    render_owner_faq_answer_message,
    render_owner_faq_menu_message,
)
from trial_end_scheduler import (  # noqa: E402
    InMemoryLinePushClient,
    LinePushDeliveryError,
)
from chatbot_intent_router import (  # noqa: E402
    OTHER_NEEDS_HUMAN_CUSTOMER_REPLY_TEXT,
    POST_GENERATION_FAQ_FOLLOWUP_HINT,
    render_chatbot_faq_response_message,
)


class FixtureLlmClient:
    """TEST_CASESから固定のインスタンスを返すスタブ(メモ本文・has_photoは無視する)。"""

    def __init__(self, case_id, mutate=None):
        self.case_id = case_id
        self.mutate = mutate

    def generate(self, memo_text, has_photo, retry_context=None):
        instance = dict(TEST_CASES[self.case_id])
        if self.mutate:
            instance = self.mutate(instance)
        return instance


class RetryThenFixLlmClient:
    """1回目はmutateで壊れた出力を返し、retry_context付きの2回目呼び出しでのみ
    正常な出力(case_id)を返すスタブ(リトライ成功パターンの検証用)。"""

    def __init__(self, case_id, mutate):
        self.case_id = case_id
        self.mutate = mutate
        self.calls = []

    def generate(self, memo_text, has_photo, retry_context=None):
        self.calls.append(retry_context)
        instance = dict(TEST_CASES[self.case_id])
        if retry_context is None:
            instance = self.mutate(instance)
        return instance


class AlwaysBrokenLlmClient:
    """retry_contextの有無にかかわらず常に壊れた出力を返すスタブ
    (リトライしても解消しないパターンの検証用)。"""

    def __init__(self, case_id, mutate):
        self.case_id = case_id
        self.mutate = mutate
        self.calls = []

    def generate(self, memo_text, has_photo, retry_context=None):
        self.calls.append(retry_context)
        return self.mutate(dict(TEST_CASES[self.case_id]))


class FlakyOnceLlmClient:
    """1回目のgenerate()呼び出しでLlmApiErrorを送出し、2回目(即時リトライ)は
    正常な出力を返すスタブ(api-call-failure-handling.md方針1のリトライ成功パターン)。"""

    def __init__(self, case_id):
        self.case_id = case_id
        self.calls = 0

    def generate(self, memo_text, has_photo, retry_context=None):
        self.calls += 1
        if self.calls == 1:
            raise LlmApiError("simulated timeout")
        return dict(TEST_CASES[self.case_id])


class AlwaysFailingLlmClient:
    """常にLlmApiErrorを送出するスタブ(即時リトライしても解消しないパターンの検証用)。"""

    def __init__(self):
        self.calls = 0

    def generate(self, memo_text, has_photo, retry_context=None):
        self.calls += 1
        raise LlmApiError("simulated persistent failure")


class FlakyOnceReplyClient:
    """1回目のreply()呼び出しでReplyApiErrorを送出し、2回目(即時リトライ)は成功する
    スタブ(api-call-failure-handling.md方針2のリトライ成功パターン)。"""

    def __init__(self):
        self.calls = 0
        self.sent = []

    def reply(self, reply_token, message_text):
        self.calls += 1
        if self.calls == 1:
            raise ReplyApiError("simulated timeout")
        self.sent.append((reply_token, message_text))


class AlwaysFailingReplyClient:
    """常にReplyApiErrorを送出するスタブ(Push API等の代替手段が無いため、2回とも
    失敗した場合にreply_sent=Falseで諦める挙動の検証用)。"""

    def __init__(self):
        self.calls = 0

    def reply(self, reply_token, message_text):
        self.calls += 1
        raise ReplyApiError("simulated persistent failure")


def _make_event(reply_token="rt-1", text="エリアA 黄テープ 8本新規、2026/8/9改訂", has_photo=False, user_id=None):
    event = {
        "replyToken": reply_token,
        "message": {"type": "text", "text": text},
        "hasPhoto": has_photo,
    }
    if user_id:
        event["source"] = {"userId": user_id}
    return event


class ProcessMemoEventTest(unittest.TestCase):
    def test_generated_case_sends_combined_reply(self):
        reply_client = InMemoryReplyClient()
        result = process_memo_event(_make_event(), FixtureLlmClient("G1_basic"), reply_client)

        self.assertTrue(result.handled)
        self.assertTrue(result.reply_sent)
        self.assertEqual(result.validation_errors, [])
        self.assertIn("【SNS投稿文の下書き】", result.reply_text)
        self.assertIn("【LINE/Web告知文の下書き】", result.reply_text)
        self.assertIn("【更新履歴(スプレッドシート転記用)】", result.reply_text)
        self.assertEqual(len(reply_client.sent), 1)
        self.assertEqual(reply_client.sent[0], ("rt-1", result.reply_text))

    def test_generated_multi_area_case_includes_all_rows_in_csv(self):
        reply_client = InMemoryReplyClient()
        result = process_memo_event(
            _make_event(text="エリアB・エリアC同時更新"), FixtureLlmClient("G4_multi_area_single_memo"), reply_client
        )
        self.assertTrue(result.reply_sent)
        for row in TEST_CASES["G4_multi_area_single_memo"]["history_rows"]:
            self.assertIn(row["area"], result.reply_text)

    def test_out_of_scope_case_returns_out_of_scope_message(self):
        reply_client = InMemoryReplyClient()
        result = process_memo_event(_make_event(text="会員になりたい"), FixtureLlmClient("OOS1_membership_question"), reply_client)

        self.assertEqual(result.reply_text, TEST_CASES["OOS1_membership_question"]["out_of_scope_message"])

    def test_insufficient_input_case_returns_missing_fields_request(self):
        reply_client = InMemoryReplyClient()
        result = process_memo_event(_make_event(text="更新しました"), FixtureLlmClient("II1_no_area_no_count"), reply_client)

        self.assertEqual(result.reply_text, TEST_CASES["II1_no_area_no_count"]["missing_fields_request"])

    def test_schema_violation_falls_back_to_resend_request(self):
        def break_status(instance):
            instance = dict(instance)
            instance["status"] = "unexpected_status"
            return instance

        reply_client = InMemoryReplyClient()
        result = process_memo_event(
            _make_event(), FixtureLlmClient("G1_basic", mutate=break_status), reply_client
        )

        self.assertTrue(result.handled)
        self.assertTrue(result.reply_sent)
        self.assertEqual(result.reply_text, VALIDATION_FAILURE_FALLBACK_MESSAGE)
        self.assertTrue(result.validation_errors)
        self.assertTrue(result.retried)

    def test_post_generation_check_violation_falls_back_to_resend_request(self):
        def add_out_of_scope_topic(instance):
            instance = dict(instance)
            instance["sns_post"] = dict(instance["sns_post"])
            instance["sns_post"]["body"] = instance["sns_post"]["body"] + " ご予約はこちらから。"
            return instance

        reply_client = InMemoryReplyClient()
        result = process_memo_event(
            _make_event(), FixtureLlmClient("G1_basic", mutate=add_out_of_scope_topic), reply_client
        )

        self.assertEqual(result.reply_text, VALIDATION_FAILURE_FALLBACK_MESSAGE)
        self.assertTrue(result.validation_errors)
        self.assertTrue(result.retried)

    def test_length_limit_violation_falls_back_to_length_limit_message(self):
        # character-limit-fallback-design.md準拠。汎用のVALIDATION_FAILURE_FALLBACK_MESSAGE
        # ではなく、LINE文字数上限超過専用のLENGTH_LIMIT_FALLBACK_MESSAGEが返されることを
        # 確認する(1回のメモでの更新エリア数を減らす、という本venture固有の回避策を含む)。
        def make_sns_body_too_long(instance):
            instance = dict(instance)
            instance["sns_post"] = dict(instance["sns_post"])
            instance["sns_post"]["body"] = "あ" * 6000
            return instance

        reply_client = InMemoryReplyClient()
        result = process_memo_event(
            _make_event(), FixtureLlmClient("G1_basic", mutate=make_sns_body_too_long), reply_client
        )

        self.assertEqual(result.reply_text, LENGTH_LIMIT_FALLBACK_MESSAGE)
        self.assertNotEqual(result.reply_text, VALIDATION_FAILURE_FALLBACK_MESSAGE)
        self.assertTrue(result.validation_errors)
        self.assertTrue(result.retried)

    def test_successful_first_attempt_is_not_marked_retried(self):
        reply_client = InMemoryReplyClient()
        result = process_memo_event(_make_event(), FixtureLlmClient("G1_basic"), reply_client)

        self.assertFalse(result.retried)

    def test_retry_succeeds_when_second_generation_is_valid(self):
        def break_status(instance):
            instance = dict(instance)
            instance["status"] = "unexpected_status"
            return instance

        reply_client = InMemoryReplyClient()
        llm_client = RetryThenFixLlmClient("G1_basic", mutate=break_status)
        result = process_memo_event(_make_event(), llm_client, reply_client)

        self.assertTrue(result.reply_sent)
        self.assertTrue(result.retried)
        self.assertEqual(result.validation_errors, [])
        self.assertIn("【SNS投稿文の下書き】", result.reply_text)
        # 1回目はretry_context無し、2回目は検証エラーの概要付きで呼ばれる
        self.assertEqual(len(llm_client.calls), 2)
        self.assertIsNone(llm_client.calls[0])
        self.assertIsNotNone(llm_client.calls[1])

    def test_retry_still_failing_falls_back_after_exactly_one_retry(self):
        def break_status(instance):
            instance = dict(instance)
            instance["status"] = "unexpected_status"
            return instance

        reply_client = InMemoryReplyClient()
        llm_client = AlwaysBrokenLlmClient("G1_basic", mutate=break_status)
        result = process_memo_event(_make_event(), llm_client, reply_client)

        self.assertEqual(result.reply_text, VALIDATION_FAILURE_FALLBACK_MESSAGE)
        self.assertTrue(result.retried)
        # リトライは1回のみ(無限リトライしない)
        self.assertEqual(len(llm_client.calls), 2)

    def test_llm_api_failure_recovers_after_one_retry(self):
        reply_client = InMemoryReplyClient()
        llm_client = FlakyOnceLlmClient("G1_basic")
        result = process_memo_event(_make_event(), llm_client, reply_client)

        self.assertTrue(result.reply_sent)
        self.assertFalse(result.api_failure)
        self.assertIn("【SNS投稿文の下書き】", result.reply_text)
        self.assertEqual(llm_client.calls, 2)

    def test_llm_api_failure_falls_back_after_exactly_one_retry(self):
        reply_client = InMemoryReplyClient()
        llm_client = AlwaysFailingLlmClient()
        result = process_memo_event(_make_event(), llm_client, reply_client)

        self.assertTrue(result.handled)
        self.assertTrue(result.reply_sent)
        self.assertTrue(result.api_failure)
        self.assertEqual(result.reply_text, API_FAILURE_FALLBACK_MESSAGE)
        # リトライは1回のみ(即時1回、待機なし)
        self.assertEqual(llm_client.calls, 2)
        self.assertEqual(reply_client.sent, [("rt-1", API_FAILURE_FALLBACK_MESSAGE)])

    def test_reply_api_failure_recovers_after_one_retry(self):
        reply_client = FlakyOnceReplyClient()
        result = process_memo_event(_make_event(), FixtureLlmClient("G1_basic"), reply_client)

        self.assertTrue(result.reply_sent)
        self.assertEqual(reply_client.calls, 2)
        self.assertEqual(len(reply_client.sent), 1)

    def test_reply_api_failure_gives_up_after_one_retry_without_crashing(self):
        reply_client = AlwaysFailingReplyClient()
        result = process_memo_event(_make_event(), FixtureLlmClient("G1_basic"), reply_client)

        self.assertTrue(result.handled)
        self.assertFalse(result.reply_sent)
        self.assertIsNone(result.reply_text)
        # Push API等の代替送達手段が無いため、即時1回のリトライで諦める
        self.assertEqual(reply_client.calls, 2)

    def test_image_only_event_is_not_handled(self):
        reply_client = InMemoryReplyClient()
        event = {"replyToken": "rt-image", "message": {"type": "image"}}
        result = process_memo_event(event, FixtureLlmClient("G1_basic"), reply_client)

        self.assertFalse(result.handled)
        self.assertFalse(result.reply_sent)
        self.assertEqual(reply_client.sent, [])


class _FailingLinePushClient:
    """InMemoryLinePushClientと異なり、常にLinePushDeliveryErrorを送出する検証用クライアント
    (test_trial_end_scheduler.pyの同名クラスと同じ位置づけ)。"""

    def send_message(self, user_id: str, text: str) -> None:
        raise LinePushDeliveryError("simulated outage")


class ProcessMemoEventAsyncTest(unittest.TestCase):
    """process_memo_event_async()(process-memo-event-async-split-design.md Function B相当、
    フェーズ370「残課題・次回候補(1)」の実装)の検証。process_memo_event()本体のロジックは
    変更していないため、ここでは「reply_clientの代わりにpush_clientが使われる」という
    差し替え部分のみを確認する(分岐ロジック自体の網羅はProcessMemoEventTest等で検証済み)。"""

    def test_sends_via_push_instead_of_reply(self):
        push_client = InMemoryLinePushClient()
        result = process_memo_event_async(
            _make_event(user_id="u-async-1"), FixtureLlmClient("G1_basic"), push_client,
        )

        self.assertTrue(result.handled)
        self.assertTrue(result.reply_sent)
        self.assertEqual(len(push_client.sent), 1)
        self.assertEqual(push_client.sent[0], ("u-async-1", result.reply_text))

    def test_event_without_reply_token_key_is_accepted(self):
        # Cloud Tasks経由ではreplyTokenが伝播されない設計(design.md「採用方式」)のため、
        # replyTokenキー自体が無いイベントでも動作する必要がある。
        event = {
            "source": {"userId": "u-async-2"},
            "message": {"type": "text", "text": "エリアA 黄テープ 8本新規、2026/8/9改訂"},
            "hasPhoto": False,
        }
        self.assertNotIn("replyToken", event)
        push_client = InMemoryLinePushClient()

        result = process_memo_event_async(event, FixtureLlmClient("G1_basic"), push_client)

        self.assertTrue(result.reply_sent)
        self.assertEqual(push_client.sent[0][0], "u-async-2")

    def test_push_failure_retries_once_then_gives_up(self):
        result = process_memo_event_async(
            _make_event(user_id="u-async-3"), FixtureLlmClient("G1_basic"), _FailingLinePushClient(),
        )

        self.assertFalse(result.reply_sent)
        self.assertIsNone(result.reply_text)

    def test_faq_route_still_handled_via_push(self):
        # 経路2(FAQ固定応答)もprocess_memo_event()本体の分岐は変更していないため、
        # Function B経由でも同じ分岐がそのまま動く(送信先がpushになる点のみ異なる)。
        push_client = InMemoryLinePushClient()
        event = _make_event(user_id="u-async-4", text="FAQ")

        result = process_memo_event_async(event, FixtureLlmClient("G1_basic"), push_client)

        self.assertEqual(result.owner_faq_action, "menu")
        self.assertEqual(len(push_client.sent), 1)


def _text_event(user_id, text, reply_token="rt-text"):
    return {
        "replyToken": reply_token,
        "source": {"userId": user_id},
        "message": {"type": "text", "text": text},
    }


def _image_event(user_id):
    return {"source": {"userId": user_id}, "message": {"type": "image"}}


class BuildUsageNoticeTest(unittest.TestCase):
    """limit-approaching-notification-design.md 3〜4節の境界値(残り2回到達・上限超過)の検証。"""

    def test_no_notice_when_far_from_limit(self):
        self.assertIsNone(build_usage_notice("ライト", 1))

    def test_notice_at_two_remaining(self):
        # ライトプランは月8回まで(pricing-plan.md)。残り2回 = 6回目消費時点。
        notice = build_usage_notice("ライト", 6)
        self.assertEqual(notice, "※今月の生成回数は残り2回です(上限到達後は1回あたり150円の追加料金がかかります)")

    def test_no_notice_at_one_remaining(self):
        # 残り2回の1回のみ通知する方針(3節)のため、残り1回時点では追加通知しない。
        self.assertIsNone(build_usage_notice("ライト", 7))

    def test_no_notice_exactly_at_limit(self):
        self.assertIsNone(build_usage_notice("ライト", 8))

    def test_notice_when_over_limit(self):
        notice = build_usage_notice("ライト", 9)
        self.assertEqual(notice, "※今月の無料生成回数の上限を超えたため、本回は追加料金150円が発生します")

    def test_standard_plan_uses_own_limit_and_unit_price(self):
        # スタンダードプランは月15回まで・従量120円/回(pricing-plan.md)。
        self.assertEqual(PLAN_MONTHLY_LIMITS["スタンダード"], 15)
        notice = build_usage_notice("スタンダード", 13)
        self.assertEqual(notice, "※今月の生成回数は残り2回です(上限到達後は1回あたり120円の追加料金がかかります)")

    def test_setter_multi_plan_uses_own_limit_and_unit_price(self):
        # セッター複数プランは月30回まで・従量100円/回(pricing-plan.md)。
        self.assertEqual(PLAN_MONTHLY_LIMITS["セッター複数"], 30)
        notice = build_usage_notice("セッター複数", 28)
        self.assertEqual(notice, "※今月の生成回数は残り2回です(上限到達後は1回あたり100円の追加料金がかかります)")


class ProcessMemoEventUsageCounterTest(unittest.TestCase):
    """process_memo_event()への月間カウント統合(status=='generated'のみカウント、
    残り2回到達・上限超過時のみ返信文に通知を追記)の検証。"""

    def test_generated_reply_appends_notice_at_two_remaining(self):
        usage_counter = InMemoryUsageCounter()
        for _ in range(5):
            usage_counter.increment("u-1", "2026-08")

        reply_client = InMemoryReplyClient()
        result = process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            usage_counter=usage_counter, plan="ライト", month="2026-08",
        )

        self.assertTrue(result.reply_sent)
        self.assertIn("残り2回です", result.reply_text)
        self.assertEqual(usage_counter.get_count("u-1", "2026-08"), 6)

    def test_generated_reply_has_no_notice_when_far_from_limit(self):
        usage_counter = InMemoryUsageCounter()
        reply_client = InMemoryReplyClient()
        result = process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            usage_counter=usage_counter, plan="ライト", month="2026-08",
        )

        self.assertNotIn("※", result.reply_text)
        self.assertEqual(usage_counter.get_count("u-1", "2026-08"), 1)

    def test_generated_reply_appends_overage_notice_beyond_limit(self):
        usage_counter = InMemoryUsageCounter()
        for _ in range(8):
            usage_counter.increment("u-1", "2026-08")

        reply_client = InMemoryReplyClient()
        result = process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            usage_counter=usage_counter, plan="ライト", month="2026-08",
        )

        self.assertIn("追加料金150円が発生します", result.reply_text)

    def test_out_of_scope_reply_does_not_increment_count(self):
        # カウント対象はstatus=="generated"のみ(2節)。
        usage_counter = InMemoryUsageCounter()
        reply_client = InMemoryReplyClient()
        process_memo_event(
            _make_event(text="会員になりたい", user_id="u-1"), FixtureLlmClient("OOS1_membership_question"),
            reply_client, usage_counter=usage_counter, plan="ライト", month="2026-08",
        )

        self.assertEqual(usage_counter.get_count("u-1", "2026-08"), 0)

    def test_no_counting_when_usage_counter_not_provided(self):
        # usage_counter未指定(実接続前)の呼び出しは従来通りカウント処理をスキップする。
        reply_client = InMemoryReplyClient()
        result = process_memo_event(_make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client)

        self.assertNotIn("※", result.reply_text)

    def test_no_counting_when_user_id_missing_from_event(self):
        # sourceにuserIdが無いイベント(想定外だが安全側にカウントをスキップ)。
        usage_counter = InMemoryUsageCounter()
        reply_client = InMemoryReplyClient()
        result = process_memo_event(
            _make_event(), FixtureLlmClient("G1_basic"), reply_client,
            usage_counter=usage_counter, plan="ライト", month="2026-08",
        )

        self.assertNotIn("※", result.reply_text)


class ProcessMemoEventProfileStorePlanResolutionTest(unittest.TestCase):
    """checkout-session-plan-selection-design.md(フェーズ152)。profile_storeに記録された
    ユーザーごとのplanが、引数`plan`(呼び出し元がバッチ全体に一律で渡す従来値)より
    優先されることの検証。"""

    def test_profile_store_plan_overrides_argument_plan(self):
        usage_counter = InMemoryUsageCounter()
        for _ in range(28):
            usage_counter.increment("u-1", "2026-08")
        profile_store = InMemoryUserProfileStore()
        profile_store.set_plan("u-1", "セッター複数")  # 月30回・従量100円/回
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            usage_counter=usage_counter, plan="ライト", month="2026-08",
            profile_store=profile_store,
        )

        # 引数plan="ライト"(月8回)のままなら残り2回に到達しているはずだが、実際に記録された
        # セッター複数プラン(月30回)を優先すればまだ通知は出ない。
        self.assertNotIn("※", result.reply_text)

    def test_profile_store_without_recorded_plan_falls_back_to_argument(self):
        usage_counter = InMemoryUsageCounter()
        for _ in range(5):
            usage_counter.increment("u-1", "2026-08")
        profile_store = InMemoryUserProfileStore()  # 未記録(トライアル中を想定)
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            usage_counter=usage_counter, plan="ライト", month="2026-08",
            profile_store=profile_store,
        )

        self.assertIn("残り2回です", result.reply_text)

    def test_no_profile_store_falls_back_to_argument_plan(self):
        # profile_store省略時(後方互換)は従来通り引数planのみで判定する。
        usage_counter = InMemoryUsageCounter()
        for _ in range(5):
            usage_counter.increment("u-1", "2026-08")
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            usage_counter=usage_counter, plan="ライト", month="2026-08",
        )

        self.assertIn("残り2回です", result.reply_text)


class ProcessMemoEventPurgeThrottleTest(unittest.TestCase):
    """linking-code-purge-trigger-design.mdで採用した、process_memo_event便乗での
    purge_expired_links()呼び出し配線の検証。"""

    def test_purges_expired_links_when_both_store_and_throttle_are_provided(self):
        linking_store = InMemoryLinkingCodeStore()
        now = datetime(2026, 8, 20, 12, 0, 0)
        linking_store.save("OLD001", "U-old", now - timedelta(hours=25))
        throttle = LinkingCodePurgeThrottle()
        reply_client = InMemoryReplyClient()

        process_memo_event(
            _make_event(), FixtureLlmClient("G1_basic"), reply_client,
            linking_store=linking_store, purge_throttle=throttle, now=now,
        )

        self.assertIsNone(linking_store.get("OLD001"))

    def test_second_call_within_min_interval_does_not_purge_again(self):
        linking_store = InMemoryLinkingCodeStore()
        now = datetime(2026, 8, 20, 12, 0, 0)
        throttle = LinkingCodePurgeThrottle()
        reply_client = InMemoryReplyClient()
        process_memo_event(
            _make_event(), FixtureLlmClient("G1_basic"), reply_client,
            linking_store=linking_store, purge_throttle=throttle, now=now,
        )

        linking_store.save("OLD001", "U-old", now - timedelta(hours=25))
        process_memo_event(
            _make_event(), FixtureLlmClient("G1_basic"), reply_client,
            linking_store=linking_store, purge_throttle=throttle,
            now=now + timedelta(minutes=30),
        )

        self.assertIsNotNone(linking_store.get("OLD001"))  # 1時間未満なので間引かれる

    def test_no_purge_call_when_linking_store_not_provided(self):
        # purge_throttleのみ渡されlinking_storeが無い場合は既存の他オプション引数と同様、
        # 何も呼ばれず通常通り返信のみ行われる(未接続時の安全側デフォルト)。
        throttle = LinkingCodePurgeThrottle()
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(), FixtureLlmClient("G1_basic"), reply_client, purge_throttle=throttle,
        )

        self.assertTrue(result.reply_sent)
        self.assertIsNone(throttle._last_purge_at)

    def test_no_purge_call_when_purge_throttle_not_provided(self):
        linking_store = InMemoryLinkingCodeStore()
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(), FixtureLlmClient("G1_basic"), reply_client, linking_store=linking_store,
        )

        self.assertTrue(result.reply_sent)


class AppendFirstGenerationNoticeTest(unittest.TestCase):
    def test_appends_body_only_when_area_configured(self):
        result = append_first_generation_notice("本文", gym_area_configured=True)

        self.assertEqual(result, f"本文\n\n{FIRST_GENERATION_NOTICE_BODY}")

    def test_appends_area_unconfigured_suffix_when_not_configured(self):
        result = append_first_generation_notice("本文", gym_area_configured=False)

        self.assertIn(FIRST_GENERATION_NOTICE_BODY, result)
        self.assertIn(FIRST_GENERATION_NOTICE_AREA_UNCONFIGURED_SUFFIX, result)


class InMemoryGymAreaConfigStoreTest(unittest.TestCase):
    """gym_area_configuredの実データ参照経路スタブ
    (first-generation-notice-implementation-design.md 5節)の検証。"""

    def test_unregistered_user_is_not_configured(self):
        store = InMemoryGymAreaConfigStore()

        self.assertFalse(store.is_configured("u-1"))

    def test_user_passed_at_construction_is_configured(self):
        store = InMemoryGymAreaConfigStore(configured_user_ids={"u-1"})

        self.assertTrue(store.is_configured("u-1"))
        self.assertFalse(store.is_configured("u-2"))

    def test_set_configured_toggles_state(self):
        store = InMemoryGymAreaConfigStore()

        store.set_configured("u-1")
        self.assertTrue(store.is_configured("u-1"))

        store.set_configured("u-1", configured=False)
        self.assertFalse(store.is_configured("u-1"))


class ProcessMemoEventFirstGenerationNoticeTest(unittest.TestCase):
    """process_memo_event()への初回生成確認案内の統合
    (first-generation-notice-implementation-design.md 2節)の検証。"""

    def test_first_generation_appends_notice(self):
        usage_counter = InMemoryUsageCounter()
        notice_store = InMemoryFirstGenerationNoticeStore()
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            usage_counter=usage_counter, first_generation_notice_store=notice_store,
        )

        self.assertIn(FIRST_GENERATION_NOTICE_BODY, result.reply_text)
        self.assertTrue(notice_store.has_sent("u-1"))

    def test_second_generation_does_not_repeat_notice(self):
        usage_counter = InMemoryUsageCounter()
        notice_store = InMemoryFirstGenerationNoticeStore()
        reply_client = InMemoryReplyClient()

        process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            usage_counter=usage_counter, first_generation_notice_store=notice_store,
        )
        second_result = process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            usage_counter=usage_counter, first_generation_notice_store=notice_store,
        )

        self.assertNotIn(FIRST_GENERATION_NOTICE_BODY, second_result.reply_text)

    def test_out_of_scope_reply_does_not_trigger_notice(self):
        # 確認案内は生成成功時(status=="generated")のみが対象(6節)。
        usage_counter = InMemoryUsageCounter()
        notice_store = InMemoryFirstGenerationNoticeStore()
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(text="会員になりたい", user_id="u-1"), FixtureLlmClient("OOS1_membership_question"),
            reply_client, usage_counter=usage_counter, first_generation_notice_store=notice_store,
        )

        self.assertNotIn(FIRST_GENERATION_NOTICE_BODY, result.reply_text)
        self.assertFalse(notice_store.has_sent("u-1"))

    def test_area_unconfigured_appends_extra_sentence(self):
        # gym_area_config_storeにu-1が未登録(=申込フォームでジム名・地域名が未入力)のケース。
        usage_counter = InMemoryUsageCounter()
        notice_store = InMemoryFirstGenerationNoticeStore()
        gym_area_store = InMemoryGymAreaConfigStore()
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            usage_counter=usage_counter, first_generation_notice_store=notice_store,
            gym_area_config_store=gym_area_store,
        )

        self.assertIn(FIRST_GENERATION_NOTICE_AREA_UNCONFIGURED_SUFFIX, result.reply_text)

    def test_area_configured_does_not_append_extra_sentence(self):
        usage_counter = InMemoryUsageCounter()
        notice_store = InMemoryFirstGenerationNoticeStore()
        gym_area_store = InMemoryGymAreaConfigStore(configured_user_ids={"u-1"})
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            usage_counter=usage_counter, first_generation_notice_store=notice_store,
            gym_area_config_store=gym_area_store,
        )

        self.assertIn(FIRST_GENERATION_NOTICE_BODY, result.reply_text)
        self.assertNotIn(FIRST_GENERATION_NOTICE_AREA_UNCONFIGURED_SUFFIX, result.reply_text)

    def test_gym_area_config_store_not_provided_defaults_to_configured(self):
        # gym_area_config_store未指定(実接続前)は「設定済み」を既定値とし、未接続を理由に
        # 誤って未設定の注意喚起を出さない(安全側のデフォルト)。
        usage_counter = InMemoryUsageCounter()
        notice_store = InMemoryFirstGenerationNoticeStore()
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            usage_counter=usage_counter, first_generation_notice_store=notice_store,
        )

        self.assertIn(FIRST_GENERATION_NOTICE_BODY, result.reply_text)
        self.assertNotIn(FIRST_GENERATION_NOTICE_AREA_UNCONFIGURED_SUFFIX, result.reply_text)

    def test_no_notice_when_store_not_provided(self):
        # first_generation_notice_store未指定(実接続前)の呼び出しは従来通りスキップする。
        usage_counter = InMemoryUsageCounter()
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            usage_counter=usage_counter,
        )

        self.assertNotIn(FIRST_GENERATION_NOTICE_BODY, result.reply_text)

    def test_combines_with_usage_counter_notice_in_single_reply(self):
        # first_generation_notice_storeとplan(月間カウント)の両方を渡した場合、
        # 確認案内(1回目)と上限接近通知が同じ返信に共存しうる。
        usage_counter = InMemoryUsageCounter()
        for _ in range(5):
            usage_counter.increment("u-1", "2026-08")
        notice_store = InMemoryFirstGenerationNoticeStore()
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            usage_counter=usage_counter, first_generation_notice_store=notice_store,
            plan="ライト", month="2026-08",
        )

        # increment前のcount(5)が0でないため、確認案内は付記されない(初回生成の定義通り)。
        self.assertNotIn(FIRST_GENERATION_NOTICE_BODY, result.reply_text)
        self.assertIn("残り2回です", result.reply_text)


class InMemoryUsageCounterAtomicNoticeTest(unittest.TestCase):
    """InMemoryUsageCounter.increment_and_mark_notice()単体の検証
    (first-generation-notice-implementation-design.md 3節「書き込みの原子性」)。"""

    def test_increment_and_mark_notice_true_updates_both(self):
        counter = InMemoryUsageCounter()

        count = counter.increment_and_mark_notice("u-1", "2026-08", mark_notice_sent=True)

        self.assertEqual(count, 1)
        self.assertTrue(counter.has_sent("u-1"))

    def test_increment_and_mark_notice_false_only_updates_count(self):
        counter = InMemoryUsageCounter()

        count = counter.increment_and_mark_notice("u-1", "2026-08", mark_notice_sent=False)

        self.assertEqual(count, 1)
        self.assertFalse(counter.has_sent("u-1"))

    def test_second_call_continues_incrementing_without_reset(self):
        counter = InMemoryUsageCounter()
        counter.increment_and_mark_notice("u-1", "2026-08", mark_notice_sent=True)

        count = counter.increment_and_mark_notice("u-1", "2026-08", mark_notice_sent=True)

        self.assertEqual(count, 2)
        self.assertTrue(counter.has_sent("u-1"))


class InMemoryUsageCounterTrialStartAtTest(unittest.TestCase):
    """InMemoryUsageCounter.set_trial_start_at_if_unset()・get_trial_start_at()、および
    increment_and_mark_notice()へのtrial_start_at相乗り(trial-start-anchor-decision.md 3節)。"""

    def test_get_trial_start_at_defaults_to_none(self):
        counter = InMemoryUsageCounter()

        self.assertIsNone(counter.get_trial_start_at("u-1"))

    def test_set_trial_start_at_if_unset_records_value(self):
        counter = InMemoryUsageCounter()
        moment = datetime(2026, 8, 23, 12, 0, tzinfo=timezone(timedelta(hours=9)))

        counter.set_trial_start_at_if_unset("u-1", moment)

        self.assertEqual(counter.get_trial_start_at("u-1"), moment)

    def test_set_trial_start_at_if_unset_does_not_overwrite_existing_value(self):
        counter = InMemoryUsageCounter()
        first_moment = datetime(2026, 8, 23, 12, 0, tzinfo=timezone(timedelta(hours=9)))
        later_moment = datetime(2026, 8, 24, 9, 0, tzinfo=timezone(timedelta(hours=9)))
        counter.set_trial_start_at_if_unset("u-1", first_moment)

        counter.set_trial_start_at_if_unset("u-1", later_moment)

        self.assertEqual(counter.get_trial_start_at("u-1"), first_moment)

    def test_increment_and_mark_notice_sets_trial_start_at_when_provided(self):
        counter = InMemoryUsageCounter()
        moment = datetime(2026, 8, 23, 12, 0, tzinfo=timezone(timedelta(hours=9)))

        counter.increment_and_mark_notice("u-1", "2026-08", mark_notice_sent=True, trial_start_at=moment)

        self.assertEqual(counter.get_trial_start_at("u-1"), moment)

    def test_increment_and_mark_notice_without_trial_start_at_leaves_it_unset(self):
        counter = InMemoryUsageCounter()

        counter.increment_and_mark_notice("u-1", "2026-08", mark_notice_sent=True)

        self.assertIsNone(counter.get_trial_start_at("u-1"))

    def test_increment_and_mark_notice_does_not_overwrite_trial_start_at_on_later_calls(self):
        counter = InMemoryUsageCounter()
        first_moment = datetime(2026, 8, 23, 12, 0, tzinfo=timezone(timedelta(hours=9)))
        later_moment = datetime(2026, 9, 1, 9, 0, tzinfo=timezone(timedelta(hours=9)))
        counter.increment_and_mark_notice("u-1", "2026-08", mark_notice_sent=True, trial_start_at=first_moment)

        counter.increment_and_mark_notice("u-1", "2026-09", mark_notice_sent=False, trial_start_at=later_moment)

        self.assertEqual(counter.get_trial_start_at("u-1"), first_moment)


class InMemoryUsageCounterAllUserIdsTest(unittest.TestCase):
    """InMemoryUsageCounter.all_user_ids()(README.mdフェーズ289)。
    trial_end_scheduler.run_due_trial_end_notifications()等、Cloud Scheduler本体が
    「全ユーザーを対象に絞り込み条件を適用する」ために必要とする一覧取得を検証する。"""

    def test_empty_counter_returns_empty_list(self):
        counter = InMemoryUsageCounter()

        self.assertEqual(list(counter.all_user_ids()), [])

    def test_increment_registers_user_id(self):
        counter = InMemoryUsageCounter()

        counter.increment("u-1", "2026-10")

        self.assertEqual(list(counter.all_user_ids()), ["u-1"])

    def test_set_trial_start_at_if_unset_registers_user_id(self):
        counter = InMemoryUsageCounter()
        moment = datetime(2026, 8, 23, 12, 0, tzinfo=timezone(timedelta(hours=9)))

        counter.set_trial_start_at_if_unset("u-1", moment)

        self.assertEqual(list(counter.all_user_ids()), ["u-1"])

    def test_does_not_register_duplicate_entries_for_the_same_user(self):
        counter = InMemoryUsageCounter()

        counter.increment("u-1", "2026-09")
        counter.increment("u-1", "2026-10")

        self.assertEqual(list(counter.all_user_ids()), ["u-1"])

    def test_registers_multiple_distinct_users(self):
        counter = InMemoryUsageCounter()

        counter.increment("u-1", "2026-10")
        counter.increment("u-2", "2026-10")

        self.assertEqual(set(counter.all_user_ids()), {"u-1", "u-2"})


class InMemoryUsageCounterTrialEndNotifiedAtTest(unittest.TestCase):
    """InMemoryUsageCounter.set_trial_end_notified_at()・get_trial_end_notified_at()
    (trial-end-scheduler-design.md 4節、trial_end_scheduler.pyのsend_trial_end_notifications()が
    送信成功時に書き込む冪等性フィールド)。"""

    def test_get_trial_end_notified_at_defaults_to_none(self):
        counter = InMemoryUsageCounter()

        self.assertIsNone(counter.get_trial_end_notified_at("u-1"))

    def test_set_trial_end_notified_at_records_value(self):
        counter = InMemoryUsageCounter()
        moment = datetime(2026, 8, 23, 4, 0, tzinfo=timezone(timedelta(hours=9)))

        counter.set_trial_end_notified_at("u-1", moment)

        self.assertEqual(counter.get_trial_end_notified_at("u-1"), moment)

    def test_set_trial_end_notified_at_overwrites_existing_value(self):
        # trial_start_atと異なり「未設定なら」ではなく単純な上書きで良い(呼び出し側の
        # select_due_trial_end_notifications()が既に通知済みのユーザーを除外するため)。
        counter = InMemoryUsageCounter()
        first_moment = datetime(2026, 8, 23, 4, 0, tzinfo=timezone(timedelta(hours=9)))
        later_moment = datetime(2026, 9, 6, 4, 0, tzinfo=timezone(timedelta(hours=9)))
        counter.set_trial_end_notified_at("u-1", first_moment)

        counter.set_trial_end_notified_at("u-1", later_moment)

        self.assertEqual(counter.get_trial_end_notified_at("u-1"), later_moment)


class InMemoryUsageCounterTrialGenerationCountTest(unittest.TestCase):
    """InMemoryUsageCounter.increment_trial_generation_count()・get_trial_generation_count()
    (README.mdフェーズ105、trial_end_scheduler.pyの「投稿文生成: ○回」表示用の専用カウンタ)。"""

    def test_get_trial_generation_count_defaults_to_zero(self):
        counter = InMemoryUsageCounter()

        self.assertEqual(counter.get_trial_generation_count("u-1"), 0)

    def test_increment_trial_generation_count_accumulates(self):
        counter = InMemoryUsageCounter()

        counter.increment_trial_generation_count("u-1")
        second = counter.increment_trial_generation_count("u-1")

        self.assertEqual(second, 2)
        self.assertEqual(counter.get_trial_generation_count("u-1"), 2)

    def test_counts_are_independent_per_user(self):
        counter = InMemoryUsageCounter()

        counter.increment_trial_generation_count("u-1")
        counter.increment_trial_generation_count("u-1")
        counter.increment_trial_generation_count("u-2")

        self.assertEqual(counter.get_trial_generation_count("u-1"), 2)
        self.assertEqual(counter.get_trial_generation_count("u-2"), 1)


class ProcessMemoEventTrialGenerationCountTest(unittest.TestCase):
    """process_memo_event()からのincrement_trial_generation_count()配線の検証
    (README.mdフェーズ105)。"""

    def test_generated_reply_increments_trial_generation_count(self):
        usage_counter = InMemoryUsageCounter()
        reply_client = InMemoryReplyClient()

        process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            usage_counter=usage_counter, plan="ライト", month="2026-08",
        )

        self.assertEqual(usage_counter.get_trial_generation_count("u-1"), 1)

    def test_count_accumulates_across_multiple_generations(self):
        usage_counter = InMemoryUsageCounter()
        reply_client = InMemoryReplyClient()

        for _ in range(3):
            process_memo_event(
                _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
                usage_counter=usage_counter, plan="ライト", month="2026-08",
            )

        self.assertEqual(usage_counter.get_trial_generation_count("u-1"), 3)

    def test_no_increment_when_plan_not_provided(self):
        # カウント処理全体(6節)がplan未指定時はスキップされるのと同じく、
        # trial_generation_countの積み上げもplanが渡された場合にのみ行われる。
        usage_counter = InMemoryUsageCounter()
        reply_client = InMemoryReplyClient()

        process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            usage_counter=usage_counter,
        )

        self.assertEqual(usage_counter.get_trial_generation_count("u-1"), 0)

    def test_no_increment_after_upgraded(self):
        # 既に有料転換済み(upgraded_at設定済み)のユーザーは、トライアル終了通知の対象外
        # (trial-end-scheduler-design.md 3節)であるため、専用カウンタも積み増さない。
        usage_counter = InMemoryUsageCounter()
        usage_counter.set_upgraded_at_if_unset("u-1", datetime(2026, 8, 20, 4, 0, 0))
        reply_client = InMemoryReplyClient()

        process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            usage_counter=usage_counter, plan="ライト", month="2026-08",
        )

        self.assertEqual(usage_counter.get_trial_generation_count("u-1"), 0)

    def test_out_of_scope_reply_does_not_increment(self):
        # 生成成功(status=="generated")時のみが対象(6節と同じ条件)。
        usage_counter = InMemoryUsageCounter()
        reply_client = InMemoryReplyClient()

        process_memo_event(
            _make_event(text="会員になりたい", user_id="u-1"), FixtureLlmClient("OOS1_membership_question"),
            reply_client, usage_counter=usage_counter, plan="ライト", month="2026-08",
        )

        self.assertEqual(usage_counter.get_trial_generation_count("u-1"), 0)


class ProcessMemoEventTrialEndNotificationTest(unittest.TestCase):
    """process_memo_event()からの条件A(生成回数到達)側トライアル終了通知送信の検証
    (trial-end-condition-a-implementation-design.md、README.mdフェーズ113)。"""

    def test_fifth_generation_appends_trial_end_notification(self):
        usage_counter = InMemoryUsageCounter()
        reply_client = InMemoryReplyClient()

        for _ in range(4):
            process_memo_event(
                _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
                usage_counter=usage_counter, plan="ライト", month="2026-08",
            )
        result = process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            usage_counter=usage_counter, plan="ライト", month="2026-08",
        )

        self.assertIn("無料トライアル、お疲れさまでした", result.reply_text)

    def test_fifth_generation_sets_trial_end_notified_at(self):
        usage_counter = InMemoryUsageCounter()
        reply_client = InMemoryReplyClient()
        moment = datetime(2026, 8, 24, 5, 0, 0)

        for _ in range(5):
            process_memo_event(
                _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
                usage_counter=usage_counter, plan="ライト", month="2026-08", now=moment,
            )

        self.assertEqual(usage_counter.get_trial_end_notified_at("u-1"), moment)

    def test_fourth_generation_does_not_append_notification_yet(self):
        usage_counter = InMemoryUsageCounter()
        reply_client = InMemoryReplyClient()

        result = None
        for _ in range(4):
            result = process_memo_event(
                _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
                usage_counter=usage_counter, plan="ライト", month="2026-08",
            )

        self.assertNotIn("無料トライアル、お疲れさまでした", result.reply_text)
        self.assertIsNone(usage_counter.get_trial_end_notified_at("u-1"))

    def test_does_not_send_twice_when_already_notified(self):
        # (B)期間到達側等で既にtrial_end_notified_atが設定済みの場合、
        # (A)側が5回到達しても二重送信しない(「いずれか早い方で1回のみ」)。
        usage_counter = InMemoryUsageCounter()
        usage_counter.set_trial_end_notified_at("u-1", datetime(2026, 8, 20, 5, 0, 0))
        reply_client = InMemoryReplyClient()

        result = None
        for _ in range(5):
            result = process_memo_event(
                _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
                usage_counter=usage_counter, plan="ライト", month="2026-08",
            )

        self.assertNotIn("無料トライアル、お疲れさまでした", result.reply_text)
        self.assertEqual(usage_counter.get_trial_end_notified_at("u-1"), datetime(2026, 8, 20, 5, 0, 0))

    def test_no_notification_when_already_upgraded(self):
        # 既に有料転換済みの場合はincrement_trial_generation_count自体が呼ばれないため、
        # 5回到達しても通知は送られない(既存のget_upgraded_at()ガード経由)。
        usage_counter = InMemoryUsageCounter()
        usage_counter.set_upgraded_at_if_unset("u-1", datetime(2026, 8, 20, 4, 0, 0))
        reply_client = InMemoryReplyClient()

        result = None
        for _ in range(5):
            result = process_memo_event(
                _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
                usage_counter=usage_counter, plan="ライト", month="2026-08",
            )

        self.assertNotIn("無料トライアル、お疲れさまでした", result.reply_text)
        self.assertIsNone(usage_counter.get_trial_end_notified_at("u-1"))


class _MustNotBeCalledLlmClient:
    """generate()が呼ばれたら即座に失敗させる、一時停止時にLLM呼び出しが
    スキップされることを検証するためのスタブ。"""

    def generate(self, memo_text, has_photo, retry_context=None):
        raise AssertionError("generation_paused中はLLM呼び出しが行われないはず")


class ProcessMemoEventOwnerFaqCommandTest(unittest.TestCase):
    """process_memo_event()からの「FAQ」「Q1」〜「Q6」コマンド応答の検証
    (owner-faq-routing-design.md)。"""

    def test_faq_trigger_returns_menu_without_calling_llm(self):
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(text="FAQ"), _MustNotBeCalledLlmClient(), reply_client,
        )

        self.assertTrue(result.handled)
        self.assertTrue(result.reply_sent)
        self.assertEqual(result.owner_faq_action, "menu")
        self.assertEqual(result.reply_text, render_owner_faq_menu_message())

    def test_faq_trigger_is_case_insensitive_and_ignores_surrounding_whitespace(self):
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(text=" faq "), _MustNotBeCalledLlmClient(), reply_client,
        )

        self.assertEqual(result.owner_faq_action, "menu")

    def test_item_code_returns_answer_without_calling_llm(self):
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(text="Q3"), _MustNotBeCalledLlmClient(), reply_client,
        )

        self.assertTrue(result.handled)
        self.assertEqual(result.owner_faq_action, "Q3")
        self.assertEqual(result.reply_text, render_owner_faq_answer_message("Q3"))

    def test_faq_command_does_not_increment_monthly_count(self):
        usage_counter = InMemoryUsageCounter()
        reply_client = InMemoryReplyClient()

        process_memo_event(
            _make_event(text="FAQ", user_id="u-1"), _MustNotBeCalledLlmClient(), reply_client,
            usage_counter=usage_counter, plan="ライト", month="2026-08",
        )

        self.assertEqual(usage_counter.get_count("u-1", "2026-08"), 0)

    def test_unrelated_text_falls_through_to_normal_generation_flow(self):
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(text="エリアA 黄テープ 8本新規"), FixtureLlmClient("G1_basic"), reply_client,
        )

        self.assertIsNone(result.owner_faq_action)

    def test_faq_command_takes_precedence_over_generation_paused(self):
        usage_counter = InMemoryUsageCounter()
        usage_counter.set_trial_end_notified_at("u-1", datetime(2026, 8, 20, 5, 0, 0))
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(text="FAQ", user_id="u-1"), _MustNotBeCalledLlmClient(), reply_client,
            usage_counter=usage_counter, plan="ライト", month="2026-08",
        )

        self.assertEqual(result.owner_faq_action, "menu")
        self.assertFalse(result.generation_paused)


class ProcessMemoEventLinkingCodeReissueCommandTest(unittest.TestCase):
    """process_memo_event()からの「コード再発行」コマンド応答の検証
    (linking-code-reissue-command-design.md 4節の配線)。"""

    def _rng(self, seed=1):
        import random

        return random.Random(seed)

    def test_reissue_trigger_returns_new_code_without_calling_llm(self):
        linking_store = InMemoryLinkingCodeStore()
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(text="コード再発行", user_id="u-1"), _MustNotBeCalledLlmClient(), reply_client,
            linking_store=linking_store, rng=self._rng(),
        )

        self.assertTrue(result.handled)
        self.assertTrue(result.reply_sent)
        self.assertIsNotNone(result.reissued_linking_code)
        self.assertEqual(result.reply_text, render_linking_code_reissue_message(result.reissued_linking_code))

    def test_reissue_trigger_is_normalized_and_ignores_surrounding_whitespace(self):
        linking_store = InMemoryLinkingCodeStore()
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(text=" コード再発行 ", user_id="u-1"), _MustNotBeCalledLlmClient(), reply_client,
            linking_store=linking_store, rng=self._rng(),
        )

        self.assertIsNotNone(result.reissued_linking_code)

    def test_reissue_deletes_old_pending_code_for_same_user(self):
        linking_store = InMemoryLinkingCodeStore()
        linking_store.save("OLDCODE1", "u-1", datetime(2026, 8, 1, 0, 0, 0))
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(text="コード再発行", user_id="u-1"), _MustNotBeCalledLlmClient(), reply_client,
            linking_store=linking_store, rng=self._rng(),
        )

        self.assertIsNone(linking_store.get("OLDCODE1"))
        self.assertIsNotNone(linking_store.get(result.reissued_linking_code))

    def test_without_linking_store_falls_through_to_normal_generation_flow(self):
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(text="コード再発行", user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
        )

        self.assertIsNone(result.reissued_linking_code)

    def test_without_user_id_falls_through_to_normal_generation_flow(self):
        linking_store = InMemoryLinkingCodeStore()
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(text="コード再発行"), FixtureLlmClient("G1_basic"), reply_client,
            linking_store=linking_store,
        )

        self.assertIsNone(result.reissued_linking_code)

    def test_unrelated_text_falls_through_to_normal_generation_flow(self):
        linking_store = InMemoryLinkingCodeStore()
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(text="エリアA 黄テープ 8本新規", user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            linking_store=linking_store,
        )

        self.assertIsNone(result.reissued_linking_code)

    def test_reissue_command_does_not_increment_monthly_count(self):
        linking_store = InMemoryLinkingCodeStore()
        usage_counter = InMemoryUsageCounter()
        reply_client = InMemoryReplyClient()

        process_memo_event(
            _make_event(text="コード再発行", user_id="u-1"), _MustNotBeCalledLlmClient(), reply_client,
            linking_store=linking_store, usage_counter=usage_counter, plan="ライト", month="2026-08",
            rng=self._rng(),
        )

        self.assertEqual(usage_counter.get_count("u-1", "2026-08"), 0)

    def test_reissue_command_takes_precedence_over_generation_paused(self):
        linking_store = InMemoryLinkingCodeStore()
        usage_counter = InMemoryUsageCounter()
        usage_counter.set_trial_end_notified_at("u-1", datetime(2026, 8, 20, 5, 0, 0))
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(text="コード再発行", user_id="u-1"), _MustNotBeCalledLlmClient(), reply_client,
            linking_store=linking_store, usage_counter=usage_counter, plan="ライト", month="2026-08",
            rng=self._rng(),
        )

        self.assertIsNotNone(result.reissued_linking_code)
        self.assertFalse(result.generation_paused)


class ProcessMemoEventGenerationPausedTest(unittest.TestCase):
    """process_memo_event()からの「生成一時停止」応答の検証
    (trial-end-notification-design.md 4節、README.mdフェーズ114)。"""

    def test_paused_when_trial_end_notified_and_not_upgraded(self):
        usage_counter = InMemoryUsageCounter()
        usage_counter.set_trial_end_notified_at("u-1", datetime(2026, 8, 20, 5, 0, 0))
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(user_id="u-1"), _MustNotBeCalledLlmClient(), reply_client,
            usage_counter=usage_counter, plan="ライト", month="2026-08",
        )

        self.assertTrue(result.generation_paused)
        self.assertEqual(result.reply_text, GENERATION_PAUSED_MESSAGE)
        self.assertTrue(result.reply_sent)

    def test_paused_does_not_increment_monthly_count(self):
        usage_counter = InMemoryUsageCounter()
        usage_counter.set_trial_end_notified_at("u-1", datetime(2026, 8, 20, 5, 0, 0))
        reply_client = InMemoryReplyClient()

        process_memo_event(
            _make_event(user_id="u-1"), _MustNotBeCalledLlmClient(), reply_client,
            usage_counter=usage_counter, plan="ライト", month="2026-08",
        )

        self.assertEqual(usage_counter.get_count("u-1", "2026-08"), 0)
        self.assertEqual(usage_counter.get_trial_generation_count("u-1"), 0)

    def test_not_paused_when_already_upgraded(self):
        usage_counter = InMemoryUsageCounter()
        usage_counter.set_trial_end_notified_at("u-1", datetime(2026, 8, 20, 5, 0, 0))
        usage_counter.set_upgraded_at_if_unset("u-1", datetime(2026, 8, 20, 6, 0, 0))
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            usage_counter=usage_counter, plan="ライト", month="2026-08",
        )

        self.assertFalse(result.generation_paused)
        self.assertNotEqual(result.reply_text, GENERATION_PAUSED_MESSAGE)

    def test_not_paused_when_trial_end_not_yet_notified(self):
        usage_counter = InMemoryUsageCounter()
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            usage_counter=usage_counter, plan="ライト", month="2026-08",
        )

        self.assertFalse(result.generation_paused)

    def test_not_paused_when_usage_counter_is_none(self):
        # usage_counter未接続時(未接続テスト等)は既存の挙動を維持し一時停止しない。
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
        )

        self.assertFalse(result.generation_paused)


class TrialEndSchedulerToGenerationPausedWiringTest(unittest.TestCase):
    """trial_end_scheduler.send_trial_end_notifications()が書き込む
    trial_end_notified_atと、cloud_function_webhook._is_generation_paused()が読む
    trial_end_notified_atが、実際に同一のInMemoryUsageCounter経由で一気通貫でつながる
    ことを確認する(trial-end-scheduler-design.md 5節)。

    aircon-pashaのTrialEndSchedulerToGenerationPausedWiringTest(README.mdフェーズ138)と
    同じ観点。これまでtrial_end_scheduler.pyのテストはローカルスタブのusage_counter、
    本ファイルのProcessMemoEventGenerationPausedTestはtrial_end_notified_atを直接
    InMemoryUsageCounterに設定したものを使っており、両モジュールが本物の
    TrialEndNotifiedAtWriter実装を介して連携することを確認するテストがどちらにも
    存在しなかった。trial-end-scheduler-design.md 5節はこの観点の生成一時停止判定を
    「本ドキュメントでも引き続き範囲外」と記載していたが、実際にはフェーズ114で
    _is_generation_paused()として既に実装済みであり、単に結線を確認するテストが
    欠けていただけだった(記載自体の更新はtrial-end-scheduler-design.md側で行う)。"""

    def test_scheduler_notification_causes_next_memo_to_be_paused(self):
        from trial_end_scheduler import InMemoryLinePushClient, TrialUserState, send_trial_end_notifications

        now = datetime(2026, 8, 30, 4, 0, 0, tzinfo=timezone.utc)
        usage_counter = InMemoryUsageCounter()

        # design 3節の抽出条件により送信対象となり、trial_end_notified_atが書き込まれる。
        send_result = send_trial_end_notifications(
            [TrialUserState(user_id="u-1", trial_start_at=now - timedelta(days=14))],
            now, usage_counter, InMemoryLinePushClient(),
        )
        self.assertEqual(send_result.sent, ["u-1"])
        self.assertIsNotNone(usage_counter.get_trial_end_notified_at("u-1"))

        # 同じusage_counterを使ってprocess_memo_event()を呼ぶと、書き込まれた
        # trial_end_notified_atにより一時停止応答となり、LLM呼び出しは行われない。
        reply_client = InMemoryReplyClient()
        result = process_memo_event(
            _make_event(user_id="u-1"), _MustNotBeCalledLlmClient(), reply_client,
            usage_counter=usage_counter, plan="ライト", month="2026-08",
        )

        self.assertTrue(result.generation_paused)
        self.assertEqual(result.reply_text, GENERATION_PAUSED_MESSAGE)

    def test_not_yet_due_user_scheduler_notification_leaves_memo_unpaused(self):
        from trial_end_scheduler import InMemoryLinePushClient, TrialUserState, send_trial_end_notifications

        now = datetime(2026, 8, 30, 4, 0, 0, tzinfo=timezone.utc)
        usage_counter = InMemoryUsageCounter()

        send_result = send_trial_end_notifications(
            [TrialUserState(user_id="u-1", trial_start_at=now - timedelta(days=13))],  # まだ14日未満
            now, usage_counter, InMemoryLinePushClient(),
        )
        self.assertEqual(send_result.sent, [])
        self.assertIsNone(usage_counter.get_trial_end_notified_at("u-1"))

        reply_client = InMemoryReplyClient()
        result = process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            usage_counter=usage_counter, plan="ライト", month="2026-08",
        )

        self.assertFalse(result.generation_paused)


class ProcessMemoEventPaymentSuspendedTest(unittest.TestCase):
    """process_memo_event()からの「決済失敗による制限モード」応答の検証
    (payment-failure-dunning-design.md 3節・6節、README.mdフェーズ118)。"""

    def test_suspended_when_grace_period_elapsed(self):
        usage_counter = InMemoryUsageCounter()
        detected_at = datetime(2026, 8, 1, 0, 0, 0)
        usage_counter.set_payment_failure_detected_at("u-1", detected_at)
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(user_id="u-1"), _MustNotBeCalledLlmClient(), reply_client,
            usage_counter=usage_counter, plan="ライト", month="2026-08",
            now=detected_at + timedelta(days=PAYMENT_FAILURE_GRACE_PERIOD_DAYS),
        )

        self.assertTrue(result.payment_suspended)
        self.assertTrue(result.reply_sent)

    def test_suspended_message_uses_portal_url_when_provider_available(self):
        # フェーズ123: portal_link_providerが渡されればPORTAL_LINK_PLACEHOLDERが実URLへ
        # 置き換わる(5節「CTAリンクの実装課題」への対応、render_subscription_procedure_
        # notice()と同じ契約)。
        usage_counter = InMemoryUsageCounter()
        detected_at = datetime(2026, 8, 1, 0, 0, 0)
        usage_counter.set_payment_failure_detected_at("u-1", detected_at)
        reply_client = InMemoryReplyClient()
        portal_url = "https://billing.stripe.com/p/session/test123"

        result = process_memo_event(
            _make_event(user_id="u-1"), _MustNotBeCalledLlmClient(), reply_client,
            usage_counter=usage_counter, plan="ライト", month="2026-08",
            portal_link_provider=InMemoryPortalLinkProvider(url=portal_url),
            now=detected_at + timedelta(days=PAYMENT_FAILURE_GRACE_PERIOD_DAYS),
        )

        self.assertIn(portal_url, result.reply_text)
        self.assertNotIn(PORTAL_LINK_PLACEHOLDER, result.reply_text)

    def test_suspended_message_falls_back_when_portal_link_provider_missing(self):
        # portal_link_provider未接続時は、壊れたプレースホルダをそのまま見せず
        # PORTAL_LINK_UNAVAILABLE_FALLBACKへ全文差し替える(providerを渡さない呼び出し元、
        # すなわち従来の呼び出し方を維持したままの動作)。
        usage_counter = InMemoryUsageCounter()
        detected_at = datetime(2026, 8, 1, 0, 0, 0)
        usage_counter.set_payment_failure_detected_at("u-1", detected_at)
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(user_id="u-1"), _MustNotBeCalledLlmClient(), reply_client,
            usage_counter=usage_counter, plan="ライト", month="2026-08",
            now=detected_at + timedelta(days=PAYMENT_FAILURE_GRACE_PERIOD_DAYS),
        )

        self.assertEqual(result.reply_text, PORTAL_LINK_UNAVAILABLE_FALLBACK)

    def test_suspended_message_falls_back_when_portal_url_fetch_fails(self):
        usage_counter = InMemoryUsageCounter()
        detected_at = datetime(2026, 8, 1, 0, 0, 0)
        usage_counter.set_payment_failure_detected_at("u-1", detected_at)
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(user_id="u-1"), _MustNotBeCalledLlmClient(), reply_client,
            usage_counter=usage_counter, plan="ライト", month="2026-08",
            portal_link_provider=InMemoryPortalLinkProvider(url=None),
            now=detected_at + timedelta(days=PAYMENT_FAILURE_GRACE_PERIOD_DAYS),
        )

        self.assertEqual(result.reply_text, PORTAL_LINK_UNAVAILABLE_FALLBACK)

    def test_suspended_does_not_increment_monthly_count(self):
        usage_counter = InMemoryUsageCounter()
        detected_at = datetime(2026, 8, 1, 0, 0, 0)
        usage_counter.set_payment_failure_detected_at("u-1", detected_at)
        reply_client = InMemoryReplyClient()

        process_memo_event(
            _make_event(user_id="u-1"), _MustNotBeCalledLlmClient(), reply_client,
            usage_counter=usage_counter, plan="ライト", month="2026-08",
            now=detected_at + timedelta(days=PAYMENT_FAILURE_GRACE_PERIOD_DAYS),
        )

        self.assertEqual(usage_counter.get_count("u-1", "2026-08"), 0)
        self.assertEqual(usage_counter.get_trial_generation_count("u-1"), 0)

    def test_not_suspended_within_grace_period(self):
        usage_counter = InMemoryUsageCounter()
        detected_at = datetime(2026, 8, 1, 0, 0, 0)
        usage_counter.set_payment_failure_detected_at("u-1", detected_at)
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            usage_counter=usage_counter, plan="ライト", month="2026-08",
            now=detected_at + timedelta(days=PAYMENT_FAILURE_GRACE_PERIOD_DAYS - 1),
        )

        self.assertFalse(result.payment_suspended)
        self.assertNotEqual(result.reply_text, PAYMENT_SUSPENDED_MESSAGE)

    def test_not_suspended_when_no_failure_detected(self):
        usage_counter = InMemoryUsageCounter()
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            usage_counter=usage_counter, plan="ライト", month="2026-08",
            now=datetime(2026, 8, 20),
        )

        self.assertFalse(result.payment_suspended)

    def test_not_suspended_when_now_not_provided(self):
        # nowが渡されない呼び出し元(未対応のまま)は安全側にFalseのまま(既存挙動維持)。
        usage_counter = InMemoryUsageCounter()
        usage_counter.set_payment_failure_detected_at(
            "u-1", datetime(2020, 1, 1, 0, 0, 0)
        )
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            usage_counter=usage_counter, plan="ライト", month="2026-08",
        )

        self.assertFalse(result.payment_suspended)

    def test_not_suspended_when_usage_counter_is_none(self):
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            now=datetime(2026, 8, 20),
        )

        self.assertFalse(result.payment_suspended)

    def test_recovers_after_clear(self):
        usage_counter = InMemoryUsageCounter()
        detected_at = datetime(2026, 8, 1, 0, 0, 0)
        usage_counter.set_payment_failure_detected_at("u-1", detected_at)
        usage_counter.clear_payment_failure_detected_at("u-1")
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            usage_counter=usage_counter, plan="ライト", month="2026-08",
            now=detected_at + timedelta(days=PAYMENT_FAILURE_GRACE_PERIOD_DAYS),
        )

        self.assertFalse(result.payment_suspended)
        self.assertIsNone(usage_counter.get_payment_failure_detected_at("u-1"))


class ProcessMemoEventSubscriptionCanceledTest(unittest.TestCase):
    """process_memo_event()からの「解約確定による生成停止」応答の検証
    (subscription-canceled-immediate-block-design.md、kura-pashaフェーズ188の横展開)。"""

    def test_canceled_when_subscription_canceled_at_set(self):
        usage_counter = InMemoryUsageCounter()
        usage_counter.set_subscription_canceled_at("u-1", datetime(2026, 9, 1, 0, 0, 0))
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(user_id="u-1"), _MustNotBeCalledLlmClient(), reply_client,
            usage_counter=usage_counter, plan="ライト", month="2026-09",
            now=datetime(2026, 9, 2),
        )

        self.assertTrue(result.subscription_canceled)
        self.assertTrue(result.reply_sent)
        self.assertEqual(result.reply_text, SUBSCRIPTION_CANCELED_MESSAGE)

    def test_canceled_does_not_increment_monthly_count(self):
        usage_counter = InMemoryUsageCounter()
        usage_counter.set_subscription_canceled_at("u-1", datetime(2026, 9, 1, 0, 0, 0))
        reply_client = InMemoryReplyClient()

        process_memo_event(
            _make_event(user_id="u-1"), _MustNotBeCalledLlmClient(), reply_client,
            usage_counter=usage_counter, plan="ライト", month="2026-09",
            now=datetime(2026, 9, 2),
        )

        self.assertEqual(usage_counter.get_count("u-1", "2026-09"), 0)
        self.assertEqual(usage_counter.get_trial_generation_count("u-1"), 0)

    def test_not_canceled_when_flag_unset(self):
        usage_counter = InMemoryUsageCounter()
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            usage_counter=usage_counter, plan="ライト", month="2026-09",
            now=datetime(2026, 9, 2),
        )

        self.assertFalse(result.subscription_canceled)

    def test_not_canceled_when_usage_counter_is_none(self):
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            now=datetime(2026, 9, 2),
        )

        self.assertFalse(result.subscription_canceled)

    def test_recovers_after_clear(self):
        # customer.subscription.created(再契約)受信時の想定挙動。
        usage_counter = InMemoryUsageCounter()
        usage_counter.set_subscription_canceled_at("u-1", datetime(2026, 9, 1, 0, 0, 0))
        usage_counter.clear_subscription_canceled_at("u-1")
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            usage_counter=usage_counter, plan="ライト", month="2026-09",
            now=datetime(2026, 9, 2),
        )

        self.assertFalse(result.subscription_canceled)
        self.assertIsNone(usage_counter.get_subscription_canceled_at("u-1"))

    def test_canceled_takes_precedence_over_payment_suspended(self):
        # 解約確定は決済失敗の猶予期間判定より広い(kura-pashaフェーズ188と同じ考え方で、
        # 既存の判定に紛れさせず解約を最優先で判定する)ため、両方の条件が揃っていても
        # 解約確定応答が優先される。
        usage_counter = InMemoryUsageCounter()
        detected_at = datetime(2026, 8, 1, 0, 0, 0)
        usage_counter.set_payment_failure_detected_at("u-1", detected_at)
        usage_counter.set_subscription_canceled_at("u-1", datetime(2026, 9, 1, 0, 0, 0))
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(user_id="u-1"), _MustNotBeCalledLlmClient(), reply_client,
            usage_counter=usage_counter, plan="ライト", month="2026-09",
            now=detected_at + timedelta(days=PAYMENT_FAILURE_GRACE_PERIOD_DAYS),
        )

        self.assertTrue(result.subscription_canceled)
        self.assertFalse(result.payment_suspended)
        self.assertEqual(result.reply_text, SUBSCRIPTION_CANCELED_MESSAGE)


class InMemoryUsageCounterTrialAreaCountTest(unittest.TestCase):
    """InMemoryUsageCounter.increment_trial_area_count()・get_trial_area_count()
    (README.mdフェーズ109、content-generation-time-estimate.md「複数エリア同時更新時の
    按分式」用の専用カウンタ)。"""

    def test_get_trial_area_count_defaults_to_zero(self):
        counter = InMemoryUsageCounter()

        self.assertEqual(counter.get_trial_area_count("u-1"), 0)

    def test_increment_trial_area_count_accumulates_by_area_count(self):
        counter = InMemoryUsageCounter()

        counter.increment_trial_area_count("u-1", 1)
        second = counter.increment_trial_area_count("u-1", 3)

        self.assertEqual(second, 4)
        self.assertEqual(counter.get_trial_area_count("u-1"), 4)

    def test_counts_are_independent_per_user(self):
        counter = InMemoryUsageCounter()

        counter.increment_trial_area_count("u-1", 2)
        counter.increment_trial_area_count("u-2", 5)

        self.assertEqual(counter.get_trial_area_count("u-1"), 2)
        self.assertEqual(counter.get_trial_area_count("u-2"), 5)


class ProcessMemoEventTrialAreaCountTest(unittest.TestCase):
    """process_memo_event()からのincrement_trial_area_count()配線の検証(README.mdフェーズ109)。
    increment_trial_generation_countと同じトリガー条件(status==generated・plan指定・
    未有料転換)で、history_rowsの要素数(=更新対象エリア数)を積み上げる。"""

    def test_single_area_generation_adds_one(self):
        # G1_basicはhistory_rowsが1件(単一エリア更新)。
        usage_counter = InMemoryUsageCounter()
        reply_client = InMemoryReplyClient()

        process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            usage_counter=usage_counter, plan="ライト", month="2026-08",
        )

        self.assertEqual(usage_counter.get_trial_area_count("u-1"), 1)

    def test_multi_area_generation_adds_history_rows_length(self):
        # G4_multi_area_single_memoはhistory_rowsが3件(3エリア同時更新)。
        usage_counter = InMemoryUsageCounter()
        reply_client = InMemoryReplyClient()

        process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G4_multi_area_single_memo"), reply_client,
            usage_counter=usage_counter, plan="ライト", month="2026-08",
        )

        self.assertEqual(usage_counter.get_trial_area_count("u-1"), 3)

    def test_count_accumulates_across_multiple_generations(self):
        usage_counter = InMemoryUsageCounter()
        reply_client = InMemoryReplyClient()

        process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            usage_counter=usage_counter, plan="ライト", month="2026-08",
        )
        process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G4_multi_area_single_memo"), reply_client,
            usage_counter=usage_counter, plan="ライト", month="2026-08",
        )

        self.assertEqual(usage_counter.get_trial_area_count("u-1"), 4)

    def test_no_increment_after_upgraded(self):
        usage_counter = InMemoryUsageCounter()
        usage_counter.set_upgraded_at_if_unset("u-1", datetime(2026, 8, 20, 4, 0, 0))
        reply_client = InMemoryReplyClient()

        process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            usage_counter=usage_counter, plan="ライト", month="2026-08",
        )

        self.assertEqual(usage_counter.get_trial_area_count("u-1"), 0)

    def test_out_of_scope_reply_does_not_increment(self):
        usage_counter = InMemoryUsageCounter()
        reply_client = InMemoryReplyClient()

        process_memo_event(
            _make_event(text="会員になりたい", user_id="u-1"), FixtureLlmClient("OOS1_membership_question"),
            reply_client, usage_counter=usage_counter, plan="ライト", month="2026-08",
        )

        self.assertEqual(usage_counter.get_trial_area_count("u-1"), 0)


class _AtomicOnlyUsageCounter(InMemoryUsageCounter):
    """increment()・mark_sent()が単体(increment_and_mark_notice()を介さず)で呼ばれた回数を
    記録するスパイ。process_memo_event()が本当にincrement_and_mark_notice()経由の単一書き込み
    経路を使っていること(2ステップの書き込みに分解されていないこと)を検証するために使う
    (increment_and_mark_notice()自体の内部実装がincrement()を再利用することは許容する)。"""

    def __init__(self) -> None:
        super().__init__()
        self.direct_increment_calls = 0
        self.direct_mark_sent_calls = 0
        self.atomic_calls = 0
        self._in_atomic_call = False

    def increment(self, user_id, month):
        if not self._in_atomic_call:
            self.direct_increment_calls += 1
        return super().increment(user_id, month)

    def mark_sent(self, user_id):
        if not self._in_atomic_call:
            self.direct_mark_sent_calls += 1
        return super().mark_sent(user_id)

    def increment_and_mark_notice(self, user_id, month, mark_notice_sent, trial_start_at=None):
        self.atomic_calls += 1
        self._in_atomic_call = True
        try:
            return super().increment_and_mark_notice(user_id, month, mark_notice_sent, trial_start_at)
        finally:
            self._in_atomic_call = False


class ProcessMemoEventAtomicNoticeWriteTest(unittest.TestCase):
    """usage_counterとfirst_generation_notice_storeに同一インスタンスを渡した場合、
    process_memo_event()がcount増分とnotice_sent更新を単一の書き込み呼び出し
    (increment_and_mark_notice)にまとめること(first-generation-notice-implementation-design.md
    3節)の検証。"""

    def test_first_generation_write_uses_atomic_path_when_same_store(self):
        store = _AtomicOnlyUsageCounter()
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            usage_counter=store, first_generation_notice_store=store,
            plan="ライト", month="2026-08",
        )

        self.assertIn(FIRST_GENERATION_NOTICE_BODY, result.reply_text)
        self.assertTrue(store.has_sent("u-1"))
        self.assertEqual(store.get_count("u-1", "2026-08"), 1)
        self.assertEqual(store.atomic_calls, 1)
        self.assertEqual(store.direct_increment_calls, 0)
        self.assertEqual(store.direct_mark_sent_calls, 0)

    def test_non_first_generation_still_uses_atomic_increment_when_same_store(self):
        # 初回生成ではない(既にnotice送信済み)場合はmark_notice_sent=Falseで
        # increment_and_mark_notice()を呼ぶ(増分自体は単一メソッド経由のまま)。
        store = _AtomicOnlyUsageCounter()
        store.increment_and_mark_notice("u-1", "2026-08", mark_notice_sent=True)
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            usage_counter=store, first_generation_notice_store=store,
            plan="ライト", month="2026-08",
        )

        self.assertNotIn(FIRST_GENERATION_NOTICE_BODY, result.reply_text)
        self.assertEqual(store.get_count("u-1", "2026-08"), 2)
        self.assertEqual(store.direct_increment_calls, 0)
        self.assertEqual(store.direct_mark_sent_calls, 0)

    def test_different_store_instances_fall_back_to_two_step_write(self):
        # 従来通り、usage_counterとfirst_generation_notice_storeが別インスタンスの場合は
        # 2ステップの書き込みのまま(既存のProcessMemoEventFirstGenerationNoticeTestと同種の
        # 確認。ここでは原子的経路を使っていないことの反証として残す)。
        usage_counter = InMemoryUsageCounter()
        notice_store = InMemoryFirstGenerationNoticeStore()
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            usage_counter=usage_counter, first_generation_notice_store=notice_store,
            plan="ライト", month="2026-08",
        )

        self.assertIn(FIRST_GENERATION_NOTICE_BODY, result.reply_text)
        self.assertTrue(notice_store.has_sent("u-1"))
        self.assertEqual(usage_counter.get_count("u-1", "2026-08"), 1)


class ProcessMemoEventTrialStartAtTest(unittest.TestCase):
    """process_memo_event()がtrial_start_atを初回生成成功時にのみ、指定された`now`で
    記録すること(trial-start-anchor-decision.md 3節「初回生成成功時に1回だけ設定」)の検証。
    2ステップの書き込み経路(usage_counterとfirst_generation_notice_storeが別インスタンス)、
    原子的書き込み経路(同一インスタンス)の両方をカバーする。"""

    def test_first_generation_sets_trial_start_at_via_two_step_path(self):
        usage_counter = InMemoryUsageCounter()
        notice_store = InMemoryFirstGenerationNoticeStore()
        reply_client = InMemoryReplyClient()
        moment = datetime(2026, 8, 23, 12, 0, tzinfo=timezone(timedelta(hours=9)))

        process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            usage_counter=usage_counter, first_generation_notice_store=notice_store,
            plan="ライト", month="2026-08", now=moment,
        )

        self.assertEqual(usage_counter.get_trial_start_at("u-1"), moment)

    def test_first_generation_sets_trial_start_at_via_atomic_path(self):
        store = InMemoryUsageCounter()
        reply_client = InMemoryReplyClient()
        moment = datetime(2026, 8, 23, 12, 0, tzinfo=timezone(timedelta(hours=9)))

        process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            usage_counter=store, first_generation_notice_store=store,
            plan="ライト", month="2026-08", now=moment,
        )

        self.assertEqual(store.get_trial_start_at("u-1"), moment)

    def test_second_generation_does_not_overwrite_trial_start_at(self):
        usage_counter = InMemoryUsageCounter()
        notice_store = InMemoryFirstGenerationNoticeStore()
        reply_client = InMemoryReplyClient()
        first_moment = datetime(2026, 8, 23, 12, 0, tzinfo=timezone(timedelta(hours=9)))
        later_moment = datetime(2026, 8, 24, 9, 0, tzinfo=timezone(timedelta(hours=9)))
        process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            usage_counter=usage_counter, first_generation_notice_store=notice_store,
            plan="ライト", month="2026-08", now=first_moment,
        )

        process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            usage_counter=usage_counter, first_generation_notice_store=notice_store,
            plan="ライト", month="2026-08", now=later_moment,
        )

        self.assertEqual(usage_counter.get_trial_start_at("u-1"), first_moment)

    def test_no_usage_counter_means_no_trial_start_at_error(self):
        # usage_counter未接続時(None)は、trial_start_atの記録もカウント処理自体と同様に
        # 単純にスキップされる(例外にならないことのみ確認)。
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
        )

        self.assertTrue(result.reply_sent)


class SubscriptionProcedureNoticeTest(unittest.TestCase):
    """status=cancellation_intent/downgrade_intent/cancellation_unclearの
    subscription_procedure_notice.body組み立て(PORTAL_LINK_PLACEHOLDERの置換・
    未接続時のフォールバック)の検証。CI1〜CI3はschema/validate_test_cases.pyのフィクスチャ。"""

    def test_cancellation_intent_replaces_placeholder_with_portal_url(self):
        reply_client = InMemoryReplyClient()
        result = process_memo_event(
            _make_event(text="解約したいです", user_id="u-1"),
            FixtureLlmClient("CI1_cancellation_intent_clear"), reply_client,
            portal_link_provider=InMemoryPortalLinkProvider("https://billing.stripe.com/p/session/abc"),
        )

        self.assertTrue(result.reply_sent)
        self.assertNotIn(PORTAL_LINK_PLACEHOLDER, result.reply_text)
        self.assertIn("https://billing.stripe.com/p/session/abc", result.reply_text)

    def test_downgrade_intent_replaces_placeholder_with_portal_url(self):
        reply_client = InMemoryReplyClient()
        result = process_memo_event(
            _make_event(text="プランを下げたい", user_id="u-1"),
            FixtureLlmClient("CI2_downgrade_intent"), reply_client,
            portal_link_provider=InMemoryPortalLinkProvider("https://billing.stripe.com/p/session/xyz"),
        )

        self.assertNotIn(PORTAL_LINK_PLACEHOLDER, result.reply_text)
        self.assertIn("https://billing.stripe.com/p/session/xyz", result.reply_text)

    def test_cancellation_unclear_has_no_portal_link_even_when_provider_available(self):
        # includes_portal_link=Falseのケース(厳守事項7a(iv))はプレースホルダ自体を
        # 含まないため、providerの有無にかかわらず本文をそのまま返す。
        reply_client = InMemoryReplyClient()
        result = process_memo_event(
            _make_event(text="もう辞めようかな", user_id="u-1"),
            FixtureLlmClient("CI3_cancellation_unclear"), reply_client,
            portal_link_provider=InMemoryPortalLinkProvider(),
        )

        self.assertEqual(
            result.reply_text,
            TEST_CASES["CI3_cancellation_unclear"]["subscription_procedure_notice"]["body"],
        )

    def test_cancellation_intent_falls_back_when_provider_not_connected(self):
        reply_client = InMemoryReplyClient()
        result = process_memo_event(
            _make_event(text="解約したいです", user_id="u-1"),
            FixtureLlmClient("CI1_cancellation_intent_clear"), reply_client,
            portal_link_provider=None,
        )

        self.assertEqual(result.reply_text, PORTAL_LINK_UNAVAILABLE_FALLBACK)
        self.assertNotIn(PORTAL_LINK_PLACEHOLDER, result.reply_text)

    def test_cancellation_intent_falls_back_when_provider_returns_none(self):
        reply_client = InMemoryReplyClient()
        result = process_memo_event(
            _make_event(text="解約したいです", user_id="u-1"),
            FixtureLlmClient("CI1_cancellation_intent_clear"), reply_client,
            portal_link_provider=InMemoryPortalLinkProvider(None),
        )

        self.assertEqual(result.reply_text, PORTAL_LINK_UNAVAILABLE_FALLBACK)

    def test_cancellation_intent_falls_back_when_user_id_missing(self):
        # userIdが取得できないイベント(想定外)は、providerが接続済みでも安全側で
        # フォールバックする(URLをどの顧客宛に発行してよいか特定できないため)。
        reply_client = InMemoryReplyClient()
        result = process_memo_event(
            _make_event(text="解約したいです"),
            FixtureLlmClient("CI1_cancellation_intent_clear"), reply_client,
            portal_link_provider=InMemoryPortalLinkProvider("https://billing.stripe.com/p/session/abc"),
        )

        self.assertEqual(result.reply_text, PORTAL_LINK_UNAVAILABLE_FALLBACK)

    def test_cancellation_status_does_not_increment_usage_counter(self):
        usage_counter = InMemoryUsageCounter()
        reply_client = InMemoryReplyClient()
        process_memo_event(
            _make_event(text="解約したいです", user_id="u-1"),
            FixtureLlmClient("CI1_cancellation_intent_clear"), reply_client,
            usage_counter=usage_counter, plan="ライト", month="2026-08",
            portal_link_provider=InMemoryPortalLinkProvider(),
        )

        self.assertEqual(usage_counter.get_count("u-1", "2026-08"), 0)


class CheckoutNoticeReplyTest(unittest.TestCase):
    """status=checkout_intent/pricing_inquiry/checkout_intent_unclearの返信文組み立て検証。

    フェーズ206(2026-09-12)でschema/output.schema.json・schema/validate_test_cases.pyに
    checkout_notice(CO1〜CO3フィクスチャ)を追加したが、format_reply_text()側の分岐が
    追加されないまま残っていたため、実際にこれらのstatusが返るとValueError(unexpected
    status)になっていた(SubscriptionProcedureNoticeTestのcancellation系と対になる
    テストが一つも無かった)。本クラスはその欠落を埋める。CO1〜CO3はschema/
    validate_test_cases.pyのフィクスチャ。"""

    def test_checkout_intent_returns_checkout_notice_body(self):
        reply_client = InMemoryReplyClient()
        result = process_memo_event(
            _make_event(text="有料プランを始めたい", user_id="u-1"),
            FixtureLlmClient("CO1_checkout_intent"), reply_client,
        )

        self.assertTrue(result.reply_sent)
        self.assertEqual(
            result.reply_text,
            TEST_CASES["CO1_checkout_intent"]["checkout_notice"]["body"],
        )

    def test_pricing_inquiry_returns_checkout_notice_body(self):
        reply_client = InMemoryReplyClient()
        result = process_memo_event(
            _make_event(text="料金はいくらですか", user_id="u-1"),
            FixtureLlmClient("CO2_pricing_inquiry"), reply_client,
        )

        self.assertEqual(
            result.reply_text,
            TEST_CASES["CO2_pricing_inquiry"]["checkout_notice"]["body"],
        )

    def test_checkout_intent_unclear_returns_checkout_notice_body(self):
        reply_client = InMemoryReplyClient()
        result = process_memo_event(
            _make_event(text="始めようかな", user_id="u-1"),
            FixtureLlmClient("CO3_checkout_intent_unclear"), reply_client,
        )

        self.assertEqual(
            result.reply_text,
            TEST_CASES["CO3_checkout_intent_unclear"]["checkout_notice"]["body"],
        )

    def test_checkout_intent_does_not_increment_usage_counter(self):
        # cancellation系(test_cancellation_status_does_not_increment_usage_counter)と
        # 同じ理由: status!="generated"のためカウント対象外。
        usage_counter = InMemoryUsageCounter()
        reply_client = InMemoryReplyClient()
        process_memo_event(
            _make_event(text="有料プランを始めたい", user_id="u-1"),
            FixtureLlmClient("CO1_checkout_intent"), reply_client,
            usage_counter=usage_counter, plan="ライト", month="2026-08",
        )

        self.assertEqual(usage_counter.get_count("u-1", "2026-08"), 0)


class _FixedIntentClassifier:
    """常に固定の分類値を返すスタブ(chatbot-intent-router-webhook-wiring-design.md準拠)。"""

    def __init__(self, intent):
        self.intent = intent
        self.calls = []

    def classify(self, memo_text):
        self.calls.append(memo_text)
        return self.intent


class _FlakyOnceIntentClassifier:
    """1回目のclassify()呼び出しでLlmApiErrorを送出し、2回目(即時リトライ)は
    固定の分類値を返すスタブ(FlakyOnceLlmClientと同じパターン)。"""

    def __init__(self, intent):
        self.intent = intent
        self.calls = 0

    def classify(self, memo_text):
        self.calls += 1
        if self.calls == 1:
            raise LlmApiError("simulated timeout")
        return self.intent


class _AlwaysFailingIntentClassifier:
    """常にLlmApiErrorを送出するスタブ(即時リトライしても解消しないパターンの検証用、
    AlwaysFailingLlmClientと同じパターン)。"""

    def __init__(self):
        self.calls = 0

    def classify(self, memo_text):
        self.calls += 1
        raise LlmApiError("simulated persistent failure")


class ChatbotIntentRouterWiringTest(unittest.TestCase):
    """process_memo_event()へのintent_classifier/escalation_push_client結線の検証
    (chatbot-intent-router-webhook-wiring-design.md、フェーズ243→244)。"""

    def test_without_intent_classifier_existing_behavior_is_unchanged(self):
        # (a) intent_classifier未指定時は既存630件超の挙動が一切変わらないこと。
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(text="エリアA 黄テープ 8本新規"), FixtureLlmClient("G1_basic"), reply_client,
        )

        self.assertIsNone(result.chatbot_intent)
        self.assertEqual(result.reply_text, format_reply_text(TEST_CASES["G1_basic"]))

    def test_faq_pricing_returns_faq_answer_without_calling_llm(self):
        # (b) FAQ 3分類それぞれでllm_callが一度も呼ばれないこと。
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(text="料金プランを教えて"), _MustNotBeCalledLlmClient(), reply_client,
            intent_classifier=_FixedIntentClassifier("faq_pricing"),
        )

        self.assertTrue(result.handled)
        self.assertTrue(result.reply_sent)
        self.assertEqual(result.chatbot_intent, "faq_pricing")
        self.assertEqual(result.reply_text, render_chatbot_faq_response_message("faq_pricing"))

    def test_faq_howto_returns_faq_menu_without_calling_llm(self):
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(text="使い方がわからない"), _MustNotBeCalledLlmClient(), reply_client,
            intent_classifier=_FixedIntentClassifier("faq_howto"),
        )

        self.assertEqual(result.chatbot_intent, "faq_howto")
        self.assertEqual(result.reply_text, render_chatbot_faq_response_message("faq_howto"))

    def test_faq_cancel_change_returns_faq_answer_without_calling_llm(self):
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(text="解約したい"), _MustNotBeCalledLlmClient(), reply_client,
            intent_classifier=_FixedIntentClassifier("faq_cancel_change"),
        )

        self.assertEqual(result.chatbot_intent, "faq_cancel_change")
        self.assertEqual(result.reply_text, render_chatbot_faq_response_message("faq_cancel_change"))

    def test_faq_intent_does_not_increment_monthly_count(self):
        usage_counter = InMemoryUsageCounter()
        reply_client = InMemoryReplyClient()

        process_memo_event(
            _make_event(text="料金プランを教えて", user_id="u-1"), _MustNotBeCalledLlmClient(), reply_client,
            usage_counter=usage_counter, plan="ライト", month="2026-08",
            intent_classifier=_FixedIntentClassifier("faq_pricing"),
        )

        self.assertEqual(usage_counter.get_count("u-1", "2026-08"), 0)

    def test_other_needs_human_notifies_owner_and_returns_customer_reply(self):
        # (c) other_needs_humanでescalation_push_clientにメッセージが送られ、
        # 顧客への返信が定型文になること。
        reply_client = InMemoryReplyClient()
        push_client = InMemoryLinePushClient()

        result = process_memo_event(
            _make_event(text="なんかいつもと違う気がする", user_id="u-1"), _MustNotBeCalledLlmClient(),
            reply_client, intent_classifier=_FixedIntentClassifier("other_needs_human"),
            escalation_push_client=push_client,
        )

        self.assertEqual(result.chatbot_intent, "other_needs_human")
        self.assertEqual(result.reply_text, OTHER_NEEDS_HUMAN_CUSTOMER_REPLY_TEXT)
        self.assertEqual(len(push_client.sent), 1)

    def test_other_needs_human_without_push_client_skips_notification_safely(self):
        # design 5節: escalation_push_client未接続時は運営者通知を送らずに
        # OTHER_NEEDS_HUMAN_CUSTOMER_REPLY_TEXTのみ顧客へ返す(route_chatbot_intent()は
        # push_client必須でValueErrorになるため呼ばない)。
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(text="なんかいつもと違う気がする", user_id="u-1"), _MustNotBeCalledLlmClient(),
            reply_client, intent_classifier=_FixedIntentClassifier("other_needs_human"),
        )

        self.assertTrue(result.reply_sent)
        self.assertEqual(result.reply_text, OTHER_NEEDS_HUMAN_CUSTOMER_REPLY_TEXT)

    def test_post_generation_request_falls_through_and_appends_faq_followup_hint(self):
        # (d) post_generation_requestでは既存の生成フローへフォールスルーし、
        # append_faq_followup_hint()が末尾に適用されること。
        reply_client = InMemoryReplyClient()
        classifier = _FixedIntentClassifier("post_generation_request")

        result = process_memo_event(
            _make_event(text="エリアA 黄テープ 8本新規"), FixtureLlmClient("G1_basic"), reply_client,
            intent_classifier=classifier,
        )

        self.assertEqual(result.chatbot_intent, "post_generation_request")
        self.assertEqual(classifier.calls, ["エリアA 黄テープ 8本新規"])
        self.assertTrue(result.reply_text.endswith(POST_GENERATION_FAQ_FOLLOWUP_HINT))
        self.assertEqual(
            result.reply_text,
            format_reply_text(TEST_CASES["G1_basic"]) + POST_GENERATION_FAQ_FOLLOWUP_HINT,
        )

    def test_post_generation_request_does_not_append_hint_for_non_generated_status(self):
        # 4節: FAQ折り返し文言はstatus=="generated"の場合のみ。out_of_scope等には付与しない。
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(text="こんにちは"), FixtureLlmClient("OOS1_membership_question"), reply_client,
            intent_classifier=_FixedIntentClassifier("post_generation_request"),
        )

        self.assertFalse(result.reply_text.endswith(POST_GENERATION_FAQ_FOLLOWUP_HINT))

    def test_intent_classification_retries_once_then_succeeds(self):
        # design 5節フェーズ246: classify()自体がLlmApiErrorを送出しても、
        # _generate_with_api_retry()と同じ即時1回のリトライで成功すれば通常通り
        # ルーティングされること。
        reply_client = InMemoryReplyClient()
        classifier = _FlakyOnceIntentClassifier("faq_pricing")

        result = process_memo_event(
            _make_event(text="料金プランを教えて"), _MustNotBeCalledLlmClient(), reply_client,
            intent_classifier=classifier,
        )

        self.assertEqual(classifier.calls, 2)
        self.assertEqual(result.chatbot_intent, "faq_pricing")
        self.assertEqual(result.reply_text, render_chatbot_faq_response_message("faq_pricing"))

    def test_intent_classification_falls_through_to_generation_after_retry_fails(self):
        # design 5節フェーズ246: classify()が即時リトライ後も2回ともLlmApiErrorの場合、
        # chatbot_intentはNoneのままintent_classifier未指定時と同じ既存の生成フローへ
        # フォールスルーする(API_FAILURE_FALLBACK_MESSAGEで無応答にはしない)。
        reply_client = InMemoryReplyClient()
        classifier = _AlwaysFailingIntentClassifier()

        result = process_memo_event(
            _make_event(text="エリアA 黄テープ 8本新規"), FixtureLlmClient("G1_basic"), reply_client,
            intent_classifier=classifier,
        )

        self.assertEqual(classifier.calls, 2)
        self.assertIsNone(result.chatbot_intent)
        self.assertEqual(result.reply_text, format_reply_text(TEST_CASES["G1_basic"]))
        self.assertFalse(result.reply_text.endswith(POST_GENERATION_FAQ_FOLLOWUP_HINT))

    def test_intent_classification_failure_emits_warning_log(self):
        # intent-classification-failure-observability-design.md: 2回ともLlmApiErrorと
        # なった場合、顧客への応答自体はフォールスルーで継続しつつ、運用上の検知用に
        # WARNINGログを1件だけ出力すること。メモ本文自体はログに含めない。
        reply_client = InMemoryReplyClient()
        classifier = _AlwaysFailingIntentClassifier()

        with self.assertLogs("cloud_function_webhook", level="WARNING") as captured:
            process_memo_event(
                _make_event(text="エリアA 黄テープ 8本新規"), FixtureLlmClient("G1_basic"),
                reply_client, intent_classifier=classifier,
            )

        self.assertEqual(len(captured.records), 1)
        record = captured.records[0]
        self.assertEqual(record.event, "chatbot_intent_classification_failed")
        self.assertEqual(record.memo_length, len("エリアA 黄テープ 8本新規"))
        self.assertNotIn("エリアA", record.getMessage())


class MergeTextAndPhotoEventsTest(unittest.TestCase):
    def test_text_and_one_photo_from_same_user_are_merged(self):
        events = [_image_event("u1"), _text_event("u1", "エリアA 更新")]
        merged = merge_text_and_photo_events(events)

        self.assertEqual(len(merged), 1)
        self.assertTrue(merged[0]["hasPhoto"])
        self.assertEqual(merged[0]["message"]["text"], "エリアA 更新")

    def test_text_only_is_marked_no_photo(self):
        events = [_text_event("u1", "エリアA 更新")]
        merged = merge_text_and_photo_events(events)

        self.assertEqual(len(merged), 1)
        self.assertFalse(merged[0]["hasPhoto"])

    def test_photo_only_passes_through_unmerged(self):
        events = [_image_event("u1")]
        merged = merge_text_and_photo_events(events)

        self.assertEqual(len(merged), 1)
        self.assertNotIn("hasPhoto", merged[0])
        self.assertEqual(merged[0]["message"]["type"], "image")

    def test_different_users_are_not_confused(self):
        events = [_image_event("u1"), _text_event("u2", "u2のメモ")]
        merged = merge_text_and_photo_events(events)

        self.assertEqual(len(merged), 2)
        text_results = [e for e in merged if e["message"]["type"] == "text"]
        self.assertEqual(len(text_results), 1)
        self.assertFalse(text_results[0]["hasPhoto"])
        image_results = [e for e in merged if e["message"]["type"] == "image"]
        self.assertEqual(len(image_results), 1)
        self.assertNotIn("hasPhoto", image_results[0])

    def test_two_text_events_from_same_user_are_not_merged(self):
        events = [_text_event("u1", "メモ1", "rt-1"), _text_event("u1", "メモ2", "rt-2")]
        merged = merge_text_and_photo_events(events)

        self.assertEqual(len(merged), 2)
        self.assertEqual({e["message"]["text"] for e in merged}, {"メモ1", "メモ2"})

    def test_event_without_user_id_is_passed_through(self):
        events = [{"message": {"type": "text", "text": "userId無し"}, "replyToken": "rt"}]
        merged = merge_text_and_photo_events(events)

        self.assertEqual(len(merged), 1)
        self.assertNotIn("hasPhoto", merged[0])


class ValidateLlmOutputTest(unittest.TestCase):
    def test_all_fixture_cases_pass_validation(self):
        for case_id, instance in TEST_CASES.items():
            with self.subTest(case=case_id):
                self.assertEqual(validate_llm_output(instance), [])

    def test_format_reply_text_raises_for_unknown_status(self):
        with self.assertRaises(ValueError):
            format_reply_text({"status": "unexpected_status"})


class VerifyLineSignatureTest(unittest.TestCase):
    def test_valid_signature_accepted(self):
        secret = "demo-secret"
        body = b'{"events": []}'
        signature = base64.b64encode(hmac.new(secret.encode("utf-8"), body, hashlib.sha256).digest()).decode("utf-8")
        self.assertTrue(verify_line_signature(body, signature, secret))

    def test_missing_signature_rejected(self):
        self.assertFalse(verify_line_signature(b"body", None, "secret"))

    def test_invalid_signature_rejected(self):
        self.assertFalse(verify_line_signature(b"body", "invalid", "secret"))


class ProcessFollowEventTest(unittest.TestCase):
    """process_follow_event()・format_welcome_message()のテスト(follow-event-welcome-message-design.md参照)。"""

    def _rng(self, seed=1):
        import random

        return random.Random(seed)

    def test_generated_code_is_embedded_in_reply_and_result(self):
        store = InMemoryLinkingCodeStore()
        reply_client = InMemoryReplyClient()
        event = {
            "type": "follow",
            "replyToken": "rt-follow-1",
            "source": {"userId": "U1234"},
        }

        result = process_follow_event(event, store, reply_client, rng=self._rng())

        self.assertTrue(result.handled)
        self.assertTrue(result.reply_sent)
        self.assertIsNotNone(result.linking_code)
        self.assertEqual(len(reply_client.sent), 1)
        sent_reply_token, sent_text = reply_client.sent[0]
        self.assertEqual(sent_reply_token, "rt-follow-1")
        self.assertIn(result.linking_code, sent_text)
        self.assertIn("コースセットパシャッと", sent_text)

    def test_without_form_link_provider_placeholder_is_used(self):
        text = format_welcome_message("ABC123", form_link_provider=None)
        self.assertIn(APPLICATION_FORM_URL_PLACEHOLDER, text)

    def test_with_form_link_provider_real_url_is_used(self):
        provider = InMemoryApplicationFormLinkProvider(url="https://forms.gle/real-form")
        text = format_welcome_message("ABC123", form_link_provider=provider)
        self.assertIn("https://forms.gle/real-form", text)
        self.assertNotIn(APPLICATION_FORM_URL_PLACEHOLDER, text)

    def test_welcome_message_mentions_faq_trigger_keyword(self):
        # follow-event-welcome-message-design.md 残課題(FAQという単語自体を契約者が
        # 思いつかない問題)への対応: ウェルカムメッセージ本文が実際にowner_faq_router側の
        # トリガーキーワードと一致することを確認する。
        text = format_welcome_message("ABC123", form_link_provider=None)
        self.assertTrue(is_owner_faq_menu_trigger("FAQ"))
        self.assertIn("「FAQ」と送信", text)

    def test_non_follow_event_is_ignored(self):
        store = InMemoryLinkingCodeStore()
        reply_client = InMemoryReplyClient()
        event = {
            "type": "message",
            "replyToken": "rt",
            "source": {"userId": "U1234"},
        }

        result = process_follow_event(event, store, reply_client, rng=self._rng())

        self.assertFalse(result.handled)
        self.assertFalse(result.reply_sent)
        self.assertEqual(reply_client.sent, [])

    def test_missing_user_id_does_not_reply(self):
        store = InMemoryLinkingCodeStore()
        reply_client = InMemoryReplyClient()
        event = {"type": "follow", "replyToken": "rt", "source": {}}

        result = process_follow_event(event, store, reply_client, rng=self._rng())

        self.assertTrue(result.handled)
        self.assertFalse(result.reply_sent)
        self.assertIsNone(result.linking_code)
        self.assertEqual(reply_client.sent, [])

    def test_reply_failure_still_keeps_issued_code(self):
        class FailingReplyClient:
            def reply(self, reply_token, message_text):
                raise ReplyApiError("boom")

        store = InMemoryLinkingCodeStore()
        event = {
            "type": "follow",
            "replyToken": "rt",
            "source": {"userId": "U9999"},
        }

        result = process_follow_event(event, store, FailingReplyClient(), rng=self._rng())

        self.assertTrue(result.handled)
        self.assertFalse(result.reply_sent)
        self.assertIsNotNone(result.linking_code)
        self.assertIsNotNone(store.get(result.linking_code))

    def test_purge_throttle_runs_before_issuing_code(self):
        store = InMemoryLinkingCodeStore()
        store.save("OLDCOD", "Uold", datetime(2026, 1, 1))
        reply_client = InMemoryReplyClient()
        throttle = LinkingCodePurgeThrottle()
        event = {
            "type": "follow",
            "replyToken": "rt",
            "source": {"userId": "U1234"},
        }

        process_follow_event(
            event,
            store,
            reply_client,
            rng=self._rng(),
            purge_throttle=throttle,
            now=datetime(2026, 1, 3),
        )

        self.assertIsNone(store.get("OLDCOD"))

    def test_sets_is_following_true_when_profile_store_given(self):
        store = InMemoryLinkingCodeStore()
        reply_client = InMemoryReplyClient()
        profile_store = InMemoryUserProfileStore()
        profile_store.set_is_following("U1234", False)
        event = {
            "type": "follow",
            "replyToken": "rt",
            "source": {"userId": "U1234"},
        }

        process_follow_event(
            event,
            store,
            reply_client,
            rng=self._rng(),
            profile_store=profile_store,
            now=datetime(2026, 1, 3),
        )

        self.assertTrue(profile_store.get_is_following("U1234"))

    def test_clears_blocked_but_billing_owner_notified_at_when_profile_store_given(self):
        # blocked-but-billing-owner-notification-design.md 4節: フォロー再開時に
        # 通知済みフラグもクリアしないと、再度ブロック→再契約継続に戻った際に通知が
        # 二度と飛ばなくなる。
        store = InMemoryLinkingCodeStore()
        reply_client = InMemoryReplyClient()
        profile_store = InMemoryUserProfileStore()
        profile_store.set_is_following("U1234", False)
        profile_store.set_blocked_but_billing_owner_notified_at(
            "U1234", datetime(2026, 1, 1)
        )
        event = {
            "type": "follow",
            "replyToken": "rt",
            "source": {"userId": "U1234"},
        }

        process_follow_event(
            event,
            store,
            reply_client,
            rng=self._rng(),
            profile_store=profile_store,
            now=datetime(2026, 1, 3),
        )

        self.assertIsNone(
            profile_store.get_blocked_but_billing_owner_notified_at("U1234")
        )

    def test_refollow_clears_deletion_confirmation_unreachable_at(self):
        # deletion-candidate-query-consolidation-decision.md「MARK_UNREACHABLE候補の
        # 扱い」節(aircon-pashaフェーズ321の横展開): 本venture固有の2store構成のため
        # profile_storeとは別にdeletion_storeを渡す必要がある。
        store = InMemoryLinkingCodeStore()
        reply_client = InMemoryReplyClient()
        profile_store = InMemoryUserProfileStore()
        profile_store.set_is_following("U1234", False)
        deletion_store = InMemoryProfileDeletionCandidateStore()
        deletion_store.set_deletion_confirmation_unreachable_at(
            "U1234", datetime(2026, 1, 1)
        )
        deletion_store.set_deletion_confirmation_unreachable_reason(
            "U1234", "not_following"
        )
        event = {
            "type": "follow",
            "replyToken": "rt",
            "source": {"userId": "U1234"},
        }

        process_follow_event(
            event,
            store,
            reply_client,
            rng=self._rng(),
            profile_store=profile_store,
            deletion_store=deletion_store,
            now=datetime(2026, 1, 3),
        )

        self.assertIsNone(
            deletion_store.get_deletion_confirmation_unreachable_at("U1234")
        )
        self.assertIsNone(
            deletion_store.get_deletion_confirmation_unreachable_reason("U1234")
        )

    def test_deletion_confirmation_unreachable_at_untouched_when_deletion_store_not_given(
        self,
    ):
        store = InMemoryLinkingCodeStore()
        reply_client = InMemoryReplyClient()
        event = {
            "type": "follow",
            "replyToken": "rt",
            "source": {"userId": "U1234"},
        }

        # deletion_storeを渡さなくても例外にならず、従来通り素通りすることを確認する。
        process_follow_event(
            event, store, reply_client, rng=self._rng(), now=datetime(2026, 1, 3)
        )

    def test_is_following_untouched_when_profile_store_not_given(self):
        store = InMemoryLinkingCodeStore()
        reply_client = InMemoryReplyClient()
        event = {
            "type": "follow",
            "replyToken": "rt",
            "source": {"userId": "U1234"},
        }

        result = process_follow_event(
            event, store, reply_client, rng=self._rng(), now=datetime(2026, 1, 3)
        )

        self.assertTrue(result.handled)


class ProcessUnfollowEventTest(unittest.TestCase):
    """process_unfollow_event()のテスト(unfollow-event-handling-design.md参照)。"""

    def test_deletes_pending_links_for_the_unfollowed_user(self):
        store = InMemoryLinkingCodeStore()
        issued_at = datetime(2026, 8, 21, 9, 0, tzinfo=timezone.utc)
        store.save("CODE01", "U-bye", issued_at)
        store.save("CODE02", "U-bye", issued_at)
        store.save("CODE03", "U-stay", issued_at)
        event = {"type": "unfollow", "source": {"userId": "U-bye"}}

        result = process_unfollow_event(event, store)

        self.assertTrue(result.handled)
        self.assertEqual(result.deleted_link_count, 2)
        self.assertIsNone(store.get("CODE01"))
        self.assertIsNone(store.get("CODE02"))
        self.assertIsNotNone(store.get("CODE03"))

    def test_no_pending_links_returns_zero(self):
        store = InMemoryLinkingCodeStore()
        event = {"type": "unfollow", "source": {"userId": "U-clean"}}

        result = process_unfollow_event(event, store)

        self.assertTrue(result.handled)
        self.assertEqual(result.deleted_link_count, 0)

    def test_non_unfollow_event_is_ignored(self):
        store = InMemoryLinkingCodeStore()
        event = {"type": "follow", "source": {"userId": "U1"}}

        result = process_unfollow_event(event, store)

        self.assertFalse(result.handled)

    def test_missing_user_id_is_handled_without_deleting(self):
        store = InMemoryLinkingCodeStore()
        event = {"type": "unfollow", "source": {}}

        result = process_unfollow_event(event, store)

        self.assertTrue(result.handled)
        self.assertEqual(result.deleted_link_count, 0)

    def test_missing_linking_store_is_handled_without_error(self):
        event = {"type": "unfollow", "source": {"userId": "U-bye"}}

        result = process_unfollow_event(event, None)

        self.assertTrue(result.handled)
        self.assertEqual(result.deleted_link_count, 0)

    def test_sets_is_following_false_when_profile_store_given(self):
        linking_store = InMemoryLinkingCodeStore()
        profile_store = InMemoryUserProfileStore()
        event = {"type": "unfollow", "source": {"userId": "U-bye"}}

        result = process_unfollow_event(event, linking_store, profile_store=profile_store)

        self.assertTrue(result.handled)
        self.assertFalse(profile_store.get_is_following("U-bye"))

    def test_sets_is_following_false_even_without_linking_store(self):
        profile_store = InMemoryUserProfileStore()
        event = {"type": "unfollow", "source": {"userId": "U-bye"}}

        result = process_unfollow_event(event, None, profile_store=profile_store)

        self.assertTrue(result.handled)
        self.assertEqual(result.deleted_link_count, 0)
        self.assertFalse(profile_store.get_is_following("U-bye"))

    def test_is_following_untouched_when_profile_store_not_given(self):
        linking_store = InMemoryLinkingCodeStore()
        event = {"type": "unfollow", "source": {"userId": "U-bye"}}

        result = process_unfollow_event(event, linking_store)

        self.assertTrue(result.handled)


class DispatchWebhookEventsTest(unittest.TestCase):
    """dispatch_webhook_events()のテスト(webhook-event-dispatch-design.md参照)。"""

    def _rng(self, seed=1):
        import random

        return random.Random(seed)

    def test_follow_and_message_events_are_routed_separately(self):
        linking_store = InMemoryLinkingCodeStore()
        reply_client = InMemoryReplyClient()
        events = [
            {
                "type": "follow",
                "replyToken": "rt-follow",
                "source": {"userId": "U-follow"},
            },
            {
                "type": "message",
                "replyToken": "rt-message",
                "message": {"type": "text", "text": "エリアA 黄テープ 8本新規"},
                "source": {"userId": "U-message"},
            },
        ]

        result = dispatch_webhook_events(
            events,
            linking_store=linking_store,
            reply_client=reply_client,
            llm_call=FixtureLlmClient("G1_basic"),
            rng=self._rng(),
        )

        self.assertEqual(len(result.follow_results), 1)
        self.assertTrue(result.follow_results[0].handled)
        self.assertEqual(len(result.memo_results), 1)
        self.assertTrue(result.memo_results[0].handled)
        self.assertEqual(result.ignored_types, [])
        self.assertEqual(len(reply_client.sent), 2)

    def test_message_events_are_bundled_by_user_before_processing(self):
        reply_client = InMemoryReplyClient()
        events = [
            {
                "type": "message",
                "replyToken": "rt-text",
                "message": {"type": "text", "text": "エリアA 黄テープ 8本新規"},
                "source": {"userId": "U-bundle"},
            },
            {
                "type": "message",
                "replyToken": "rt-photo",
                "message": {"type": "image"},
                "source": {"userId": "U-bundle"},
            },
        ]

        result = dispatch_webhook_events(
            events,
            reply_client=reply_client,
            llm_call=FixtureLlmClient("G1_basic"),
        )

        # text+imageの2イベントがmerge_text_and_photo_events()で1件に束ねられるため、
        # process_memo_event()の呼び出しも1回だけになる(followイベントが混入して
        # 束ね処理を乱すこともない)。
        self.assertEqual(len(result.memo_results), 1)
        self.assertTrue(result.memo_results[0].handled)

    def test_unsupported_event_type_is_recorded_and_ignored(self):
        reply_client = InMemoryReplyClient()
        events = [{"type": "postback", "source": {"userId": "U-bye"}}]

        result = dispatch_webhook_events(events, reply_client=reply_client)

        self.assertEqual(result.follow_results, [])
        self.assertEqual(result.memo_results, [])
        self.assertEqual(result.unfollow_results, [])
        self.assertEqual(result.ignored_types, ["postback"])
        self.assertEqual(reply_client.sent, [])

    def test_unfollow_events_are_routed_and_delete_pending_links(self):
        linking_store = InMemoryLinkingCodeStore()
        linking_store.save("ABCDEF", "U-bye", datetime(2026, 8, 21, 9, 0, tzinfo=timezone.utc))
        events = [{"type": "unfollow", "source": {"userId": "U-bye"}}]

        result = dispatch_webhook_events(events, linking_store=linking_store)

        self.assertEqual(result.ignored_types, [])
        self.assertEqual(len(result.unfollow_results), 1)
        self.assertTrue(result.unfollow_results[0].handled)
        self.assertEqual(result.unfollow_results[0].deleted_link_count, 1)
        self.assertIsNone(linking_store.get("ABCDEF"))

    def test_profile_store_is_following_updated_via_dispatch(self):
        linking_store = InMemoryLinkingCodeStore()
        reply_client = InMemoryReplyClient()
        profile_store = InMemoryUserProfileStore()
        follow_event = {
            "type": "follow",
            "replyToken": "rt-follow",
            "source": {"userId": "U-toggle"},
        }
        unfollow_event = {"type": "unfollow", "source": {"userId": "U-toggle"}}

        dispatch_webhook_events(
            [follow_event],
            linking_store=linking_store,
            reply_client=reply_client,
            profile_store=profile_store,
            rng=self._rng(),
        )
        self.assertTrue(profile_store.get_is_following("U-toggle"))

        dispatch_webhook_events(
            [unfollow_event],
            linking_store=linking_store,
            profile_store=profile_store,
        )
        self.assertFalse(profile_store.get_is_following("U-toggle"))

    def test_follow_events_are_skipped_when_linking_store_not_connected(self):
        reply_client = InMemoryReplyClient()
        events = [
            {"type": "follow", "replyToken": "rt", "source": {"userId": "U1"}},
        ]

        result = dispatch_webhook_events(events, reply_client=reply_client, linking_store=None)

        self.assertEqual(result.follow_results, [])
        self.assertEqual(reply_client.sent, [])

    def test_message_events_are_skipped_when_llm_call_not_connected(self):
        reply_client = InMemoryReplyClient()
        events = [
            {
                "type": "message",
                "replyToken": "rt",
                "message": {"type": "text", "text": "テスト"},
                "source": {"userId": "U1"},
            },
        ]

        result = dispatch_webhook_events(events, reply_client=reply_client, llm_call=None)

        self.assertEqual(result.memo_results, [])
        self.assertEqual(reply_client.sent, [])

    def test_intent_classifier_and_escalation_push_client_are_passed_through(self):
        # chatbot-intent-router-webhook-wiring-design.md「実装状況」節が残していた
        # dispatch_webhook_events()側の配線(フェーズ続き)。process_memo_event()自体の
        # 分岐ロジックはChatbotIntentRouterWiringTestで検証済みのため、ここではdispatch層が
        # 両引数をそのまま渡すことのみを確認する。
        reply_client = InMemoryReplyClient()
        push_client = InMemoryLinePushClient()
        events = [
            {
                "type": "message",
                "replyToken": "rt",
                "message": {"type": "text", "text": "なんかいつもと違う気がする"},
                "source": {"userId": "U1"},
            },
        ]

        result = dispatch_webhook_events(
            events,
            reply_client=reply_client,
            llm_call=_MustNotBeCalledLlmClient(),
            intent_classifier=_FixedIntentClassifier("other_needs_human"),
            escalation_push_client=push_client,
        )

        self.assertEqual(len(result.memo_results), 1)
        self.assertEqual(result.memo_results[0].chatbot_intent, "other_needs_human")
        self.assertEqual(result.memo_results[0].reply_text, OTHER_NEEDS_HUMAN_CUSTOMER_REPLY_TEXT)
        self.assertEqual(len(push_client.sent), 1)

    def test_without_intent_classifier_dispatch_behavior_is_unchanged(self):
        # intent_classifier/escalation_push_client未指定時は既存の呼び出し経路
        # (デフォルトNone)と挙動が変わらないこと。
        reply_client = InMemoryReplyClient()
        events = [
            {
                "type": "message",
                "replyToken": "rt",
                "message": {"type": "text", "text": "エリアA 黄テープ 8本新規"},
                "source": {"userId": "U1"},
            },
        ]

        result = dispatch_webhook_events(events, reply_client=reply_client, llm_call=FixtureLlmClient("G1_basic"))

        self.assertEqual(len(result.memo_results), 1)
        self.assertIsNone(result.memo_results[0].chatbot_intent)


class InMemoryLineWebhookEventIdStoreTest(unittest.TestCase):
    """InMemoryLineWebhookEventIdStoreのTTL挙動(line-webhook-event-id-idempotency-
    design.md 2節、kura-pashaフェーズ287と同型)のテスト。"""

    def test_default_ttl_is_seven_days(self):
        self.assertEqual(DEFAULT_LINE_WEBHOOK_EVENT_ID_TTL_SECONDS, 7 * 24 * 60 * 60)

    def test_unmarked_id_is_not_processed(self):
        store = InMemoryLineWebhookEventIdStore()
        self.assertFalse(store.has_processed("evt-1"))

    def test_marked_id_is_processed_within_ttl(self):
        store = InMemoryLineWebhookEventIdStore()
        marked_at = datetime(2026, 11, 10, 0, 0, tzinfo=timezone.utc)
        store.mark_processed("evt-1", now=marked_at)

        self.assertTrue(
            store.has_processed("evt-1", now=marked_at + timedelta(days=6, hours=23))
        )

    def test_marked_id_expires_after_ttl(self):
        store = InMemoryLineWebhookEventIdStore()
        marked_at = datetime(2026, 11, 10, 0, 0, tzinfo=timezone.utc)
        store.mark_processed("evt-1", now=marked_at)

        self.assertFalse(
            store.has_processed("evt-1", now=marked_at + timedelta(days=7, hours=1))
        )
        # TTL失効後は再度mark_processed可能(遅延GCでエントリが削除されている)。
        store.mark_processed("evt-1", now=marked_at + timedelta(days=7, hours=1))
        self.assertTrue(
            store.has_processed("evt-1", now=marked_at + timedelta(days=7, hours=1))
        )


class DispatchWebhookEventsWebhookEventIdIdempotencyTest(unittest.TestCase):
    """dispatch_webhook_events()の`webhook_event_id_store`対応(line-webhook-event-id-
    idempotency-design.md 3節、kura-pashaフェーズ286の横展開)のテスト。"""

    def test_duplicate_message_event_is_skipped(self):
        reply_client = InMemoryReplyClient()
        llm_call = FixtureLlmClient("G1_basic")
        store = InMemoryLineWebhookEventIdStore()
        event = {
            "type": "message",
            "webhookEventId": "wh-evt-1",
            "replyToken": "rt",
            "message": {"type": "text", "text": "エリアA 黄テープ 8本新規"},
            "source": {"userId": "U1"},
        }

        first = dispatch_webhook_events(
            [event], reply_client=reply_client, llm_call=llm_call, webhook_event_id_store=store,
        )
        second = dispatch_webhook_events(
            [event], reply_client=reply_client, llm_call=llm_call, webhook_event_id_store=store,
        )

        self.assertEqual(len(first.memo_results), 1)
        self.assertEqual(first.duplicate_webhook_event_ids, [])
        self.assertEqual(len(second.memo_results), 0)
        self.assertEqual(second.duplicate_webhook_event_ids, ["wh-evt-1"])
        self.assertEqual(len(reply_client.sent), 1)

    def test_duplicate_follow_event_is_skipped(self):
        linking_store = InMemoryLinkingCodeStore()
        reply_client = InMemoryReplyClient()
        store = InMemoryLineWebhookEventIdStore()
        event = {
            "type": "follow",
            "webhookEventId": "wh-evt-follow",
            "replyToken": "rt-follow",
            "source": {"userId": "U-follow"},
        }

        dispatch_webhook_events(
            [event],
            linking_store=linking_store,
            reply_client=reply_client,
            webhook_event_id_store=store,
            rng=self._rng(),
        )
        second = dispatch_webhook_events(
            [event],
            linking_store=linking_store,
            reply_client=reply_client,
            webhook_event_id_store=store,
            rng=self._rng(),
        )

        self.assertEqual(second.follow_results, [])
        self.assertEqual(second.duplicate_webhook_event_ids, ["wh-evt-follow"])

    def _rng(self, seed=1):
        import random

        return random.Random(seed)

    def test_duplicate_unfollow_event_is_skipped(self):
        linking_store = InMemoryLinkingCodeStore()
        store = InMemoryLineWebhookEventIdStore()
        event = {"type": "unfollow", "webhookEventId": "wh-evt-unfollow", "source": {"userId": "U-bye"}}

        dispatch_webhook_events([event], linking_store=linking_store, webhook_event_id_store=store)
        second = dispatch_webhook_events([event], linking_store=linking_store, webhook_event_id_store=store)

        self.assertEqual(second.unfollow_results, [])
        self.assertEqual(second.duplicate_webhook_event_ids, ["wh-evt-unfollow"])

    def test_without_store_duplicate_events_are_processed_again(self):
        # webhook_event_id_store未指定時は従来通り毎回処理される(後方互換)。
        reply_client = InMemoryReplyClient()
        llm_call = FixtureLlmClient("G1_basic")
        event = {
            "type": "message",
            "webhookEventId": "wh-evt-2",
            "replyToken": "rt",
            "message": {"type": "text", "text": "エリアA 黄テープ 8本新規"},
            "source": {"userId": "U1"},
        }

        first = dispatch_webhook_events([event], reply_client=reply_client, llm_call=llm_call)
        second = dispatch_webhook_events([event], reply_client=reply_client, llm_call=llm_call)

        self.assertEqual(len(first.memo_results), 1)
        self.assertEqual(len(second.memo_results), 1)

    def test_missing_webhook_event_id_skips_idempotency_check(self):
        # webhookEventId欠落時はべき等性チェックをスキップし通常通り処理される(安全側)。
        reply_client = InMemoryReplyClient()
        llm_call = FixtureLlmClient("G1_basic")
        store = InMemoryLineWebhookEventIdStore()
        event = {
            "type": "message",
            "replyToken": "rt",
            "message": {"type": "text", "text": "エリアA 黄テープ 8本新規"},
            "source": {"userId": "U1"},
        }

        first = dispatch_webhook_events(
            [event], reply_client=reply_client, llm_call=llm_call, webhook_event_id_store=store,
        )
        second = dispatch_webhook_events(
            [event], reply_client=reply_client, llm_call=llm_call, webhook_event_id_store=store,
        )

        self.assertEqual(len(first.memo_results), 1)
        self.assertEqual(len(second.memo_results), 1)
        self.assertEqual(second.duplicate_webhook_event_ids, [])

    def test_receive_webhook_passes_webhook_event_id_store_through(self):
        reply_client = InMemoryReplyClient()
        llm_call = FixtureLlmClient("G1_basic")
        store = InMemoryLineWebhookEventIdStore()
        secret = "demo-secret"
        body = json.dumps(
            {
                "events": [
                    {
                        "type": "message",
                        "webhookEventId": "wh-evt-3",
                        "replyToken": "rt",
                        "message": {"type": "text", "text": "エリアA 黄テープ 8本新規"},
                        "source": {"userId": "U1"},
                    }
                ]
            }
        ).encode("utf-8")
        signature = base64.b64encode(
            hmac.new(secret.encode("utf-8"), body, hashlib.sha256).digest()
        ).decode("utf-8")

        first = receive_webhook(
            body, signature, secret, reply_client=reply_client, llm_call=llm_call,
            webhook_event_id_store=store,
        )
        second = receive_webhook(
            body, signature, secret, reply_client=reply_client, llm_call=llm_call,
            webhook_event_id_store=store,
        )

        self.assertEqual(first.status_code, 200)
        self.assertEqual(len(first.dispatch_result.memo_results), 1)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(len(second.dispatch_result.memo_results), 0)
        self.assertEqual(second.dispatch_result.duplicate_webhook_event_ids, ["wh-evt-3"])


class ReceiveWebhookTest(unittest.TestCase):
    """receive_webhook()のテスト(receive-webhook-http-entry-point-design.md参照)。"""

    SECRET = "demo-secret"

    def _signed(self, body: bytes) -> str:
        return base64.b64encode(hmac.new(self.SECRET.encode("utf-8"), body, hashlib.sha256).digest()).decode(
            "utf-8"
        )

    def test_invalid_signature_returns_401_without_dispatch(self):
        body = json.dumps({"events": [{"type": "unfollow"}]}).encode("utf-8")
        reply_client = InMemoryReplyClient()

        result = receive_webhook(body, "invalid-signature", self.SECRET, reply_client=reply_client)

        self.assertEqual(result.status_code, 401)
        self.assertIsNone(result.dispatch_result)
        self.assertEqual(reply_client.sent, [])

    def test_invalid_json_body_returns_400(self):
        body = b"not-json{"

        result = receive_webhook(body, self._signed(body), self.SECRET)

        self.assertEqual(result.status_code, 400)
        self.assertEqual(result.error, "invalid_json")

    def test_missing_events_key_returns_400(self):
        body = json.dumps({"foo": "bar"}).encode("utf-8")

        result = receive_webhook(body, self._signed(body), self.SECRET)

        self.assertEqual(result.status_code, 400)
        self.assertEqual(result.error, "missing_events")

    def test_valid_request_dispatches_and_returns_200(self):
        body = json.dumps(
            {
                "events": [
                    {
                        "type": "message",
                        "replyToken": "rt-message",
                        "message": {"type": "text", "text": "エリアA 黄テープ 8本新規"},
                        "source": {"userId": "U-message"},
                    }
                ]
            }
        ).encode("utf-8")
        reply_client = InMemoryReplyClient()

        result = receive_webhook(
            body,
            self._signed(body),
            self.SECRET,
            reply_client=reply_client,
            llm_call=FixtureLlmClient("G1_basic"),
        )

        self.assertEqual(result.status_code, 200)
        self.assertIsNotNone(result.dispatch_result)
        self.assertEqual(len(result.dispatch_result.memo_results), 1)
        self.assertTrue(result.dispatch_result.memo_results[0].handled)
        self.assertEqual(len(reply_client.sent), 1)

    def test_intent_classifier_and_escalation_push_client_are_passed_through(self):
        body = json.dumps(
            {
                "events": [
                    {
                        "type": "message",
                        "replyToken": "rt-message",
                        "message": {"type": "text", "text": "なんかいつもと違う気がする"},
                        "source": {"userId": "U-message"},
                    }
                ]
            }
        ).encode("utf-8")
        reply_client = InMemoryReplyClient()
        push_client = InMemoryLinePushClient()

        result = receive_webhook(
            body,
            self._signed(body),
            self.SECRET,
            reply_client=reply_client,
            llm_call=_MustNotBeCalledLlmClient(),
            intent_classifier=_FixedIntentClassifier("other_needs_human"),
            escalation_push_client=push_client,
        )

        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.dispatch_result.memo_results[0].chatbot_intent, "other_needs_human")
        self.assertEqual(len(push_client.sent), 1)

    def test_enqueue_fallback_sends_owner_notification_when_push_client_given(self):
        # enqueue-fallback-owner-notification-design.md(フェーズ374)。
        class FlakyTaskQueueClient:
            def create_task(self, task_name, payload):
                raise ConnectionError("simulated Cloud Tasks transient failure")

        body = json.dumps(
            {
                "events": [
                    {
                        "type": "message",
                        "webhookEventId": "wh-evt-fallback-1",
                        "replyToken": "rt-message",
                        "message": {"type": "text", "text": "エリアA 黄テープ 8本新規"},
                        "source": {"userId": "U-message"},
                    }
                ]
            }
        ).encode("utf-8")
        reply_client = InMemoryReplyClient()
        owner_push_client = InMemoryLinePushClient()

        result = receive_webhook(
            body,
            self._signed(body),
            self.SECRET,
            reply_client=reply_client,
            llm_call=FixtureLlmClient("G1_basic"),
            task_queue_client=FlakyTaskQueueClient(),
            enqueue_fallback_owner_push_client=owner_push_client,
        )

        self.assertEqual(result.status_code, 200)
        self.assertEqual(
            result.dispatch_result.enqueue_fallback_webhook_event_ids, ["wh-evt-fallback-1"]
        )
        self.assertEqual(len(owner_push_client.sent), 1)
        self.assertIn("wh-evt-fallback-1", owner_push_client.sent[0][1])

    def test_enqueue_fallback_without_push_client_does_not_raise(self):
        # 未指定時は何もしない既存の後方互換パターン(design 5節)。
        class FlakyTaskQueueClient:
            def create_task(self, task_name, payload):
                raise ConnectionError("simulated Cloud Tasks transient failure")

        body = json.dumps(
            {
                "events": [
                    {
                        "type": "message",
                        "webhookEventId": "wh-evt-fallback-2",
                        "replyToken": "rt-message",
                        "message": {"type": "text", "text": "エリアA 黄テープ 8本新規"},
                        "source": {"userId": "U-message"},
                    }
                ]
            }
        ).encode("utf-8")
        reply_client = InMemoryReplyClient()

        result = receive_webhook(
            body,
            self._signed(body),
            self.SECRET,
            reply_client=reply_client,
            llm_call=FixtureLlmClient("G1_basic"),
            task_queue_client=FlakyTaskQueueClient(),
        )

        self.assertEqual(result.status_code, 200)
        self.assertEqual(
            result.dispatch_result.enqueue_fallback_webhook_event_ids, ["wh-evt-fallback-2"]
        )

    def test_profile_store_and_deletion_store_are_passed_through(self):
        # フェーズ434: profile_store・deletion_storeはdispatch_webhook_events()には
        # 以前から存在した引数だったが、receive_webhook()が宣言・転送しておらず、
        # get_runtime_dependencies()が将来実クライアントを返すようになっても本関数経由では
        # 一切渡せない欠落配線だった(blocked-but-billing-detection-design.md・
        # deletion-candidate-query-consolidation-decision.md)。followイベントで
        # profile_store.set_is_following(True)・deletion_store側のunreachable_atクリアが
        # 実際に呼ばれることを確認する。
        body = json.dumps(
            {"events": [{"type": "follow", "replyToken": "rt-follow", "source": {"userId": "U-follow"}}]}
        ).encode("utf-8")
        profile_store = InMemoryUserProfileStore()
        deletion_store = InMemoryProfileDeletionCandidateStore()
        deletion_store.set_deletion_confirmation_unreachable_at("U-follow", datetime(2026, 1, 1, tzinfo=timezone.utc))
        reply_client = InMemoryReplyClient()
        linking_store = InMemoryLinkingCodeStore()

        result = receive_webhook(
            body,
            self._signed(body),
            self.SECRET,
            linking_store=linking_store,
            reply_client=reply_client,
            profile_store=profile_store,
            deletion_store=deletion_store,
        )

        self.assertEqual(result.status_code, 200)
        self.assertTrue(profile_store.get_is_following("U-follow"))
        self.assertIsNone(deletion_store.get_deletion_confirmation_unreachable_at("U-follow"))


class _StubFlaskRequest:
    """functions_frameworkが渡すFlask Requestインターフェースの必要最小限のスタブ。
    本物のflask.Request/functions_frameworkはインストールせず、`get_data()`・
    `headers.get(...)`という同じインターフェースだけを再現する。"""

    def __init__(self, body: bytes, headers: dict):
        self._body = body
        self.headers = headers

    def get_data(self) -> bytes:
        return self._body


class MainEntryPointTest(unittest.TestCase):
    """main()(functions_frameworkエントリポイント)のテスト。
    receive-webhook-http-entry-point-design.md「残課題」だった、実リクエストオブジェクトからの
    body・署名ヘッダ取り出し配線を検証する(receive_webhook()自体の分岐は
    ReceiveWebhookTestで既にカバー済みのため、ここではmain()固有の配線部分に絞る)。"""

    SECRET = "demo-secret"

    def _signed(self, body: bytes) -> str:
        return base64.b64encode(hmac.new(self.SECRET.encode("utf-8"), body, hashlib.sha256).digest()).decode(
            "utf-8"
        )

    def setUp(self):
        self._original_secret = os.environ.get("LINE_CHANNEL_SECRET")
        os.environ["LINE_CHANNEL_SECRET"] = self.SECRET

    def tearDown(self):
        if self._original_secret is None:
            os.environ.pop("LINE_CHANNEL_SECRET", None)
        else:
            os.environ["LINE_CHANNEL_SECRET"] = self._original_secret

    def test_valid_request_extracts_body_and_signature_and_returns_200(self):
        body = json.dumps({"events": [{"type": "unfollow"}]}).encode("utf-8")
        request = _StubFlaskRequest(body, {"X-Line-Signature": self._signed(body)})

        response_body, status_code = main(request)

        self.assertEqual(status_code, 200)
        self.assertEqual(response_body, "OK")

    def test_invalid_signature_returns_401_with_error_body(self):
        body = json.dumps({"events": []}).encode("utf-8")
        request = _StubFlaskRequest(body, {"X-Line-Signature": "invalid-signature"})

        response_body, status_code = main(request)

        self.assertEqual(status_code, 401)
        self.assertEqual(response_body, "invalid_signature")

    def test_missing_signature_header_returns_401(self):
        body = json.dumps({"events": []}).encode("utf-8")
        request = _StubFlaskRequest(body, {})

        response_body, status_code = main(request)

        self.assertEqual(status_code, 401)

    def test_missing_channel_secret_env_returns_401(self):
        os.environ.pop("LINE_CHANNEL_SECRET", None)
        body = json.dumps({"events": []}).encode("utf-8")
        request = _StubFlaskRequest(body, {"X-Line-Signature": self._signed(body)})

        response_body, status_code = main(request)

        self.assertEqual(status_code, 401)

    def test_get_runtime_dependencies_output_is_accepted_by_receive_webhook(self):
        # 現時点(オーナー承認待ち)では空辞書(=全依存関係が未接続)を返す。
        # receive_webhook()にそのまま**kwargsとして渡せる(dispatch_webhook_events()側の
        # None未接続時フォールバックにより例外を起こさない)ことを確認する。
        deps = get_runtime_dependencies()
        self.assertEqual(deps, {})
        body = json.dumps({"events": [{"type": "unfollow"}]}).encode("utf-8")

        result = receive_webhook(body, self._signed(body), self.SECRET, **deps)

        self.assertEqual(result.status_code, 200)


class ValidateLlmOutputNonGeneratedChecksTest(unittest.TestCase):
    """aircon-pashaフェーズ360で発見された同種の不具合の回帰テスト。

    validate_llm_output()はrun_all_checks(instance)の呼び出しがstatus=="generated"の
    場合のみに限定されていたため、post_generation_checks.pyのcheck_subscription_notice_
    consistency()・check_checkout_notice_consistency()(対象フィールドsubscription_
    procedure_notice・checkout_noticeはいずれもstatus!="generated"のときのみ非null、
    mutually exclusive)の実行条件(status=="generated"かつ当該フィールドが非null)が
    両立せず、一度も実行されないdead codeになっていた。本クラスは、この2チェックが
    実際に機能することを固定する。
    """

    def test_cancellation_unclear_portal_mention_is_detected(self):
        instance = copy.deepcopy(TEST_CASES["CI3_cancellation_unclear"])
        instance["subscription_procedure_notice"]["body"] += (
            "カスタマーポータルより手続きを完了してください。"
        )

        errors = validate_llm_output(instance)

        self.assertTrue(
            any("カスタマーポータル" in e for e in errors),
            f"errors={errors!r}",
        )

    def test_checkout_intent_unclear_completion_wording_is_detected(self):
        instance = copy.deepcopy(TEST_CASES["CO3_checkout_intent_unclear"])
        instance["checkout_notice"]["body"] += (
            "ライトプランは月額980円で手続きが完了します。"
        )

        errors = validate_llm_output(instance)

        self.assertTrue(
            any("具体的なプラン名" in e for e in errors),
            f"errors={errors!r}",
        )

    def test_unmodified_fixtures_still_pass(self):
        for case_id in (
            "CI3_cancellation_unclear",
            "CO1_checkout_intent",
            "CO2_pricing_inquiry",
            "CO3_checkout_intent_unclear",
        ):
            with self.subTest(case_id=case_id):
                instance = copy.deepcopy(TEST_CASES[case_id])
                self.assertEqual(validate_llm_output(instance), [])


class IsSyncFaqMemoEventTest(unittest.TestCase):
    """is_sync_faq_memo_event()(process-memo-event-async-split-design.md「採用方式」節、
    フェーズ372)のテスト。"""

    def test_faq_menu_trigger_without_photo_is_sync(self):
        event = {
            "message": {"type": "text", "text": "FAQ"},
            "source": {"userId": "U1"},
        }
        self.assertTrue(is_sync_faq_memo_event(event))

    def test_faq_item_code_without_photo_is_sync(self):
        event = {
            "message": {"type": "text", "text": "Q3"},
            "source": {"userId": "U1"},
        }
        self.assertTrue(is_sync_faq_memo_event(event))

    def test_faq_item_code_with_photo_bundled_is_not_sync(self):
        # 画像が束ねられたイベントはFAQ対象外(design「既存コードへの影響」節の確定事項)。
        event = {
            "message": {"type": "text", "text": "Q3"},
            "hasPhoto": True,
            "source": {"userId": "U1"},
        }
        self.assertFalse(is_sync_faq_memo_event(event))

    def test_non_faq_text_is_not_sync(self):
        event = {
            "message": {"type": "text", "text": "エリアA 黄テープ 8本新規"},
            "source": {"userId": "U1"},
        }
        self.assertFalse(is_sync_faq_memo_event(event))

    def test_non_text_message_is_not_sync(self):
        event = {"message": {"type": "image"}, "source": {"userId": "U1"}}
        self.assertFalse(is_sync_faq_memo_event(event))


class MakeMemoTaskNameTest(unittest.TestCase):
    """make_memo_task_name()のテスト(line-reservation-aiのmake_task_name()と同じ検証方針)。"""

    def test_prefixes_with_venture_slug(self):
        self.assertEqual(
            make_memo_task_name("wh-evt-1"), "course-set-pasha-event-wh-evt-1"
        )

    def test_empty_webhook_event_id_raises(self):
        with self.assertRaises(ValueError):
            make_memo_task_name("")

    def test_disallowed_characters_raise(self):
        with self.assertRaises(ValueError):
            make_memo_task_name("wh/evt 1")


class DispatchWebhookEventsTaskQueueClientTest(unittest.TestCase):
    """dispatch_webhook_events()の`task_queue_client`対応(process-memo-event-async-
    split-design.md「残課題・次回候補(2)」、フェーズ372)のテスト。"""

    def test_faq_text_event_is_still_replied_synchronously(self):
        reply_client = InMemoryReplyClient()
        llm_call = FixtureLlmClient("G1_basic")
        queue = InMemoryTaskQueueClient()
        event = {
            "type": "message",
            "webhookEventId": "wh-evt-faq",
            "replyToken": "rt",
            "message": {"type": "text", "text": "FAQ"},
            "source": {"userId": "U1"},
        }

        result = dispatch_webhook_events(
            [event], reply_client=reply_client, llm_call=llm_call, task_queue_client=queue,
        )

        self.assertEqual(len(result.memo_results), 1)
        self.assertEqual(result.enqueued_webhook_event_ids, [])
        self.assertEqual(len(reply_client.sent), 1)
        self.assertEqual(queue.created, {})

    def test_non_faq_text_event_is_enqueued_not_replied(self):
        reply_client = InMemoryReplyClient()
        llm_call = FixtureLlmClient("G1_basic")
        queue = InMemoryTaskQueueClient()
        event = {
            "type": "message",
            "webhookEventId": "wh-evt-non-faq",
            "replyToken": "rt",
            "message": {"type": "text", "text": "エリアA 黄テープ 8本新規"},
            "source": {"userId": "U1"},
        }

        result = dispatch_webhook_events(
            [event], reply_client=reply_client, llm_call=llm_call, task_queue_client=queue,
        )

        self.assertEqual(result.memo_results, [])
        self.assertEqual(result.enqueued_webhook_event_ids, ["wh-evt-non-faq"])
        self.assertEqual(len(reply_client.sent), 0)
        self.assertIn("course-set-pasha-event-wh-evt-non-faq", queue.created)

    def test_duplicate_task_name_is_skipped_without_error(self):
        reply_client = InMemoryReplyClient()
        llm_call = FixtureLlmClient("G1_basic")
        queue = InMemoryTaskQueueClient()
        event = {
            "type": "message",
            "webhookEventId": "wh-evt-dup",
            "replyToken": "rt",
            "message": {"type": "text", "text": "エリアA 黄テープ 8本新規"},
            "source": {"userId": "U1"},
        }

        first = dispatch_webhook_events(
            [event], reply_client=reply_client, llm_call=llm_call, task_queue_client=queue,
        )
        second = dispatch_webhook_events(
            [event], reply_client=reply_client, llm_call=llm_call, task_queue_client=queue,
        )

        self.assertEqual(first.enqueued_webhook_event_ids, ["wh-evt-dup"])
        self.assertEqual(second.enqueued_webhook_event_ids, [])

    def test_missing_webhook_event_id_falls_back_to_sync(self):
        # タスク名を導出できないイベントは、二重配信保護なしで無応答のまま放置するより
        # 安全側として従来通り同期処理する(design docの対象外の異常系)。
        reply_client = InMemoryReplyClient()
        llm_call = FixtureLlmClient("G1_basic")
        queue = InMemoryTaskQueueClient()
        event = {
            "type": "message",
            "replyToken": "rt",
            "message": {"type": "text", "text": "エリアA 黄テープ 8本新規"},
            "source": {"userId": "U1"},
        }

        result = dispatch_webhook_events(
            [event], reply_client=reply_client, llm_call=llm_call, task_queue_client=queue,
        )

        self.assertEqual(len(result.memo_results), 1)
        self.assertEqual(result.enqueued_webhook_event_ids, [])
        self.assertEqual(len(reply_client.sent), 1)
        self.assertEqual(queue.created, {})

    def test_without_task_queue_client_all_events_processed_synchronously(self):
        # task_queue_client未指定時は従来通り全件同期処理される(後方互換)。
        reply_client = InMemoryReplyClient()
        llm_call = FixtureLlmClient("G1_basic")
        event = {
            "type": "message",
            "webhookEventId": "wh-evt-legacy",
            "replyToken": "rt",
            "message": {"type": "text", "text": "エリアA 黄テープ 8本新規"},
            "source": {"userId": "U1"},
        }

        result = dispatch_webhook_events([event], reply_client=reply_client, llm_call=llm_call)

        self.assertEqual(len(result.memo_results), 1)
        self.assertEqual(result.enqueued_webhook_event_ids, [])

    def test_enqueue_transient_error_falls_back_to_sync_without_raising(self):
        # enqueue-failure-partial-processing-safety-design.md(フェーズ373)。
        # create_task()がTaskAlreadyExistsError以外の例外(クォータ超過・ネットワーク
        # 障害等)を送出した場合、例外を伝播させず同期処理にフォールバックする。
        class FlakyTaskQueueClient:
            def create_task(self, task_name, payload):
                raise ConnectionError("simulated Cloud Tasks transient failure")

        reply_client = InMemoryReplyClient()
        llm_call = FixtureLlmClient("G1_basic")
        queue = FlakyTaskQueueClient()
        event = {
            "type": "message",
            "webhookEventId": "wh-evt-flaky",
            "replyToken": "rt",
            "message": {"type": "text", "text": "エリアA 黄テープ 8本新規"},
            "source": {"userId": "U1"},
        }

        result = dispatch_webhook_events(
            [event], reply_client=reply_client, llm_call=llm_call, task_queue_client=queue,
        )

        self.assertEqual(len(result.memo_results), 1)
        self.assertEqual(result.enqueued_webhook_event_ids, [])
        self.assertEqual(result.enqueue_fallback_webhook_event_ids, ["wh-evt-flaky"])
        self.assertEqual(len(reply_client.sent), 1)

    def test_enqueue_transient_error_does_not_block_other_events_in_batch(self):
        # 同一バッチ内に正常にenqueueできるイベントとenqueue失敗イベントが混在しても、
        # 失敗イベントのフォールバックが後続イベントの処理を妨げないことを確認する。
        class FlakyOnceTaskQueueClient:
            def __init__(self):
                self.created = {}
                self._calls = 0

            def create_task(self, task_name, payload):
                self._calls += 1
                if self._calls == 1:
                    raise ConnectionError("simulated Cloud Tasks transient failure")
                self.created[task_name] = payload

        reply_client = InMemoryReplyClient()
        llm_call = FixtureLlmClient("G1_basic")
        queue = FlakyOnceTaskQueueClient()
        events = [
            {
                "type": "message",
                "webhookEventId": "wh-evt-flaky-1",
                "replyToken": "rt1",
                "message": {"type": "text", "text": "エリアA 黄テープ 8本新規"},
                "source": {"userId": "U1"},
            },
            {
                "type": "message",
                "webhookEventId": "wh-evt-ok-2",
                "replyToken": "rt2",
                "message": {"type": "text", "text": "エリアB 赤テープ 5本新規"},
                "source": {"userId": "U2"},
            },
        ]

        result = dispatch_webhook_events(
            events, reply_client=reply_client, llm_call=llm_call, task_queue_client=queue,
        )

        self.assertEqual(result.enqueue_fallback_webhook_event_ids, ["wh-evt-flaky-1"])
        self.assertEqual(result.enqueued_webhook_event_ids, ["wh-evt-ok-2"])
        self.assertEqual(len(result.memo_results), 1)

    def test_enqueue_transient_error_emits_warning_log(self):
        # cloud-monitoring-alert-policy-design.md 6節(フェーズ376)。enqueue失敗で
        # 同期フォールバックした際、運用検知用にWARNINGログを1件出力すること
        # (顧客への応答自体は正常に行われるため、意図分類失敗と同じWARNING扱い)。
        class FlakyTaskQueueClient:
            def create_task(self, task_name, payload):
                raise ConnectionError("simulated Cloud Tasks transient failure")

        reply_client = InMemoryReplyClient()
        llm_call = FixtureLlmClient("G1_basic")
        queue = FlakyTaskQueueClient()
        event = {
            "type": "message",
            "webhookEventId": "wh-evt-flaky-log",
            "replyToken": "rt",
            "message": {"type": "text", "text": "エリアA 黄テープ 8本新規"},
            "source": {"userId": "U1"},
        }

        with self.assertLogs("cloud_function_webhook", level="WARNING") as captured:
            result = dispatch_webhook_events(
                [event], reply_client=reply_client, llm_call=llm_call, task_queue_client=queue,
            )

        self.assertEqual(result.enqueue_fallback_webhook_event_ids, ["wh-evt-flaky-log"])
        self.assertEqual(len(captured.records), 1)
        record = captured.records[0]
        self.assertEqual(record.event, "enqueue_fallback_occurred")
        self.assertEqual(record.webhook_event_id, "wh-evt-flaky-log")


if __name__ == "__main__":
    unittest.main()
