#!/usr/bin/env python3
"""cloud_function_webhook.pyの自動テスト。

schema/validate_test_cases.pyのTEST_CASES(G1〜G3・OOS1・II1)を返すスタブLLMクライアントを
使い、status別の返信文組み立て・検証失敗時のフォールバックを確認する。
course-set-pasha/prototype/test_cloud_function_webhook.pyの構成を踏襲しつつ、本venture固有の
差異(写真束ねロジックが存在しないためそのテストは対象外。署名検証・HTTPエントリポイントは
フェーズ115(webhook-http-entry-point-design.md)でcourse-set-pashaと同じ設計を追加した)を
反映した。

実行方法: python3 -m unittest test_cloud_function_webhook -v
"""

import base64
import copy
import hashlib
import hmac
import json
import os
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "schema"))
from validate_test_cases import TEST_CASES  # noqa: E402

from cloud_function_webhook import (  # noqa: E402
    API_FAILURE_FALLBACK_MESSAGE,
    APPLICATION_FORM_URL_PLACEHOLDER,
    GENERATION_PAUSED_MESSAGE,
    LENGTH_LIMIT_FALLBACK_MESSAGE,
    LINKING_REQUIRED_MESSAGE,
    LINKING_SUCCESS_MESSAGE,
    PAYMENT_SUSPENDED_MESSAGE,
    PLAN_MONTHLY_LIMITS,
    PORTAL_LINK_UNAVAILABLE_FALLBACK,
    SELF_CHECK_NOTICE_TEXT,
    SUBSCRIPTION_CANCELED_MESSAGE,
    TRIAL_GENERATION_LIMIT,
    UPDATE_PAYMENT_METHOD_BUTTON_LABEL,
    UPDATE_PAYMENT_METHOD_POSTBACK_DATA,
    VALIDATION_FAILURE_FALLBACK_MESSAGE,
    DEFAULT_LINE_WEBHOOK_EVENT_ID_TTL_SECONDS,
    FIRESTORE_ENABLED_ENV_VAR,
    GCP_PROJECT_NAME_ENV_VAR,
    InMemoryApplicationFormLinkProvider,
    InMemoryCheckoutSessionClient,
    InMemoryLineWebhookEventIdStore,
    InMemoryPortalLinkProvider,
    InMemoryReplyClient,
    InMemoryTaskQueueClient,
    InMemoryUsageCounter,
    LlmApiError,
    QuickReplyButton,
    ReplyApiError,
    TaskAlreadyExistsError,
    build_usage_notice,
    dispatch_webhook_events,
    format_checkout_reply_message,
    format_payment_portal_reply_message,
    format_reply_text,
    format_trial_end_condition_a_notice,
    format_welcome_message,
    get_line_webhook_event_id_store_runtime_dependency,
    get_runtime_dependencies,
    get_user_profile_store_runtime_dependency,
    is_sync_faq_memo_event,
    main,
    OTHER_NEEDS_HUMAN_CUSTOMER_REPLY_TEXT,
    render_faq_guidance_message,
    process_follow_event,
    process_memo_event,
    process_memo_event_async,
    process_message_event,
    process_postback_event,
    process_unfollow_event,
    receive_webhook,
    render_subscription_procedure_notice,
    validate_llm_output,
    verify_line_signature,
)
from checkout_session import (  # noqa: E402
    PLAN_TO_STRIPE_PRICE_ID_PLACEHOLDER,
    START_CHECKOUT_POSTBACK_DATA,
    build_start_checkout_postback_data,
)
from owner_faq_router import (  # noqa: E402
    is_owner_faq_menu_trigger,
    render_owner_faq_answer_message,
    render_owner_faq_menu_message,
)
from post_generation_checks import (  # noqa: E402
    LINE_TEXT_MESSAGE_CHAR_LIMIT,
    LINE_TEXT_MESSAGE_SOFT_LENGTH_THRESHOLD,
)
from stripe_webhook import handle_checkout_session_completed  # noqa: E402
from trial_end_scheduler import TRIAL_END_BUTTON_LABEL  # noqa: E402
from user_id_linking import (  # noqa: E402
    InMemoryLinkingCodeStore,
    InMemoryUserProfileStore,
    PendingLink,
    UserProfile,
)


class FixtureLlmClient:
    """TEST_CASESから固定のインスタンスを返すスタブ(メモ本文は無視する)。"""

    def __init__(self, case_id, mutate=None):
        self.case_id = case_id
        self.mutate = mutate

    def generate(self, memo_text, retry_context=None):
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

    def generate(self, memo_text, retry_context=None):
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

    def generate(self, memo_text, retry_context=None):
        self.calls.append(retry_context)
        return self.mutate(dict(TEST_CASES[self.case_id]))


class FlakyOnceLlmClient:
    """1回目のgenerate()呼び出しでLlmApiErrorを送出し、2回目(即時リトライ)は
    正常な出力を返すスタブ(api-call-failure-handling.md方針1のリトライ成功パターン)。"""

    def __init__(self, case_id):
        self.case_id = case_id
        self.calls = 0

    def generate(self, memo_text, retry_context=None):
        self.calls += 1
        if self.calls == 1:
            raise LlmApiError("simulated timeout")
        return dict(TEST_CASES[self.case_id])


class AlwaysFailingLlmClient:
    """常にLlmApiErrorを送出するスタブ(即時リトライしても解消しないパターンの検証用)。"""

    def __init__(self):
        self.calls = 0

    def generate(self, memo_text, retry_context=None):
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


def _make_event(reply_token="rt-1", text="壁掛け型2.2kW、フィルター・熱交換器・送風ファンまで分解洗浄", user_id=None):
    event = {
        "replyToken": reply_token,
        "message": {"type": "text", "text": text},
    }
    if user_id:
        event["source"] = {"userId": user_id}
    return event


def _expected_plan_selection_quick_reply():
    """cloud_function_webhook._build_plan_selection_quick_reply()(フェーズ181)の
    期待値。条件A・生成一時停止のCTAが、pricing-plan.mdの3プラン分の`QuickReplyButton`
    リストとして返信に添付されることを検証するために使う。"""
    return [
        QuickReplyButton(
            label=f"{plan}プランで始める", postback_data=build_start_checkout_postback_data(plan),
        )
        for plan in PLAN_TO_STRIPE_PRICE_ID_PLACEHOLDER
    ]


class ProcessMemoEventTest(unittest.TestCase):
    def test_generated_case_sends_combined_reply(self):
        reply_client = InMemoryReplyClient()
        result = process_memo_event(_make_event(), FixtureLlmClient("G1_basic"), reply_client)

        self.assertTrue(result.handled)
        self.assertTrue(result.reply_sent)
        self.assertEqual(result.validation_errors, [])
        self.assertIn("【作業完了報告メッセージの下書き】", result.reply_text)
        self.assertIn("【お手入れ案内の下書き】", result.reply_text)
        self.assertIn("【作業履歴記録(スプレッドシート転記用)】", result.reply_text)
        self.assertEqual(len(reply_client.sent), 1)
        self.assertEqual(reply_client.sent[0], ("rt-1", result.reply_text))

    def test_generated_case_history_row_includes_model_and_dirt_condition(self):
        reply_client = InMemoryReplyClient()
        result = process_memo_event(_make_event(), FixtureLlmClient("G1_basic"), reply_client)

        row = TEST_CASES["G1_basic"]["history_rows"][0]
        self.assertIn(row["model_type_and_capacity"], result.reply_text)
        self.assertIn(row["dirt_condition"], result.reply_text)

    def test_generated_case_with_multiple_units_lists_each_with_index_label(self):
        reply_client = InMemoryReplyClient()
        result = process_memo_event(
            _make_event(text="リビングと寝室の2台を分解洗浄"), FixtureLlmClient("G4_multiple_units_same_visit"), reply_client
        )

        self.assertTrue(result.reply_sent)
        self.assertIn("[1台目]", result.reply_text)
        self.assertIn("[2台目]", result.reply_text)
        for row in TEST_CASES["G4_multiple_units_same_visit"]["history_rows"]:
            self.assertIn(row["model_type_and_capacity"], result.reply_text)

    def test_generated_case_with_null_fields_shows_placeholder(self):
        reply_client = InMemoryReplyClient()
        result = process_memo_event(
            _make_event(text="分解洗浄しました、汚れひどい"), FixtureLlmClient("G3_model_and_date_unextractable"), reply_client
        )
        self.assertTrue(result.reply_sent)
        self.assertIn("(未記載)", result.reply_text)

    def test_out_of_scope_case_returns_out_of_scope_message(self):
        reply_client = InMemoryReplyClient()
        result = process_memo_event(_make_event(text="予約を受け付けてほしい"), FixtureLlmClient("OOS1_reservation_question"), reply_client)

        self.assertEqual(result.reply_text, TEST_CASES["OOS1_reservation_question"]["out_of_scope_message"])

    def test_insufficient_input_case_returns_missing_fields_request(self):
        reply_client = InMemoryReplyClient()
        result = process_memo_event(_make_event(text="作業終わりました"), FixtureLlmClient("II1_no_work_content"), reply_client)

        self.assertEqual(result.reply_text, TEST_CASES["II1_no_work_content"]["missing_fields_request"])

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
        def add_refrigerant_mention(instance):
            instance = dict(instance)
            instance["completion_report"] = dict(instance["completion_report"])
            instance["completion_report"]["mentions_refrigerant_or_electrical"] = True
            return instance

        reply_client = InMemoryReplyClient()
        result = process_memo_event(
            _make_event(), FixtureLlmClient("G1_basic", mutate=add_refrigerant_mention), reply_client
        )

        self.assertEqual(result.reply_text, VALIDATION_FAILURE_FALLBACK_MESSAGE)
        self.assertTrue(result.validation_errors)
        self.assertTrue(result.retried)

    def test_over_length_body_falls_back_to_length_limit_message(self):
        # character-limit-fallback-design.md準拠: 依頼者へ転送される文面が5,000文字
        # (UTF-16コード単位)を超えた場合は、汎用のVALIDATION_FAILURE_FALLBACK_MESSAGEでは
        # なく、専用のLENGTH_LIMIT_FALLBACK_MESSAGE(業者向け・入力メモの短縮を促す文言)
        # を返す。切り詰めて送信しない(依頼者への誤送信事故を避ける)ことも合わせて確認する。
        def make_body_too_long(instance):
            instance = dict(instance)
            instance["completion_report"] = dict(instance["completion_report"])
            instance["completion_report"]["body"] = "あ" * (LINE_TEXT_MESSAGE_CHAR_LIMIT + 1)
            return instance

        reply_client = InMemoryReplyClient()
        llm_client = AlwaysBrokenLlmClient("G1_basic", mutate=make_body_too_long)
        result = process_memo_event(_make_event(), llm_client, reply_client)

        self.assertTrue(result.reply_sent)
        self.assertEqual(result.reply_text, LENGTH_LIMIT_FALLBACK_MESSAGE)
        self.assertTrue(result.validation_errors)
        # リトライは1回のみ、それでも上限超過が続く場合に専用フォールバックへ落ちる
        self.assertEqual(len(llm_client.calls), 2)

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
        self.assertIn("【作業完了報告メッセージの下書き】", result.reply_text)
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
        self.assertIn("【作業完了報告メッセージの下書き】", result.reply_text)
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


class BuildUsageNoticeTest(unittest.TestCase):
    """limit-approaching-notification-design.md 2・4節の境界値(残り5回到達・上限超過)の検証。"""

    def test_no_notice_when_far_from_limit(self):
        self.assertIsNone(build_usage_notice("スモール", 1))

    def test_notice_at_five_remaining(self):
        # スモールプランは月40回まで(pricing-plan.md)。残り5回 = 35回目消費時点。
        notice = build_usage_notice("スモール", 35)
        self.assertEqual(notice, "※今月の生成回数は残り5回です(上限到達後は1回あたり60円の追加料金がかかります)")

    def test_no_notice_at_four_remaining(self):
        # 残り5回の1回のみ通知する方針(4節)のため、残り4回時点では追加通知しない。
        self.assertIsNone(build_usage_notice("スモール", 36))

    def test_no_notice_exactly_at_limit(self):
        self.assertIsNone(build_usage_notice("スモール", 40))

    def test_notice_when_over_limit(self):
        notice = build_usage_notice("スモール", 41)
        self.assertEqual(notice, "※今月の無料生成回数の上限を超えたため、本回は追加料金60円が発生します")

    def test_standard_plan_uses_own_limit_and_unit_price(self):
        # スタンダードプランは月90回まで・従量50円/回(pricing-plan.md)。
        self.assertEqual(PLAN_MONTHLY_LIMITS["スタンダード"], 90)
        notice = build_usage_notice("スタンダード", 85)
        self.assertEqual(notice, "※今月の生成回数は残り5回です(上限到達後は1回あたり50円の追加料金がかかります)")

    def test_busy_season_plan_uses_own_limit_and_unit_price(self):
        # 繁忙期対応プランは月150回まで・従量40円/回(pricing-plan.md)。
        self.assertEqual(PLAN_MONTHLY_LIMITS["繁忙期対応"], 150)
        notice = build_usage_notice("繁忙期対応", 145)
        self.assertEqual(notice, "※今月の生成回数は残り5回です(上限到達後は1回あたり40円の追加料金がかかります)")


class ProcessMemoEventUsageCounterTest(unittest.TestCase):
    """process_memo_event()への月間カウント統合(status=='generated'のみカウント、
    残り5回到達・上限超過時のみ返信文に通知を追記)の検証。"""

    def test_generated_reply_appends_notice_at_five_remaining(self):
        usage_counter = InMemoryUsageCounter()
        for _ in range(34):
            usage_counter.increment("u-1", "2026-08")

        reply_client = InMemoryReplyClient()
        result = process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            usage_counter=usage_counter, plan="スモール", month="2026-08",
        )

        self.assertTrue(result.reply_sent)
        self.assertIn("残り5回です", result.reply_text)
        self.assertEqual(usage_counter.get_count("u-1", "2026-08"), 35)

    def test_generated_reply_has_no_notice_when_far_from_limit(self):
        usage_counter = InMemoryUsageCounter()
        reply_client = InMemoryReplyClient()
        result = process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            usage_counter=usage_counter, plan="スモール", month="2026-08",
        )

        self.assertNotIn("※", result.reply_text)
        self.assertEqual(usage_counter.get_count("u-1", "2026-08"), 1)

    def test_generated_reply_appends_overage_notice_beyond_limit(self):
        usage_counter = InMemoryUsageCounter()
        for _ in range(40):
            usage_counter.increment("u-1", "2026-08")

        reply_client = InMemoryReplyClient()
        result = process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            usage_counter=usage_counter, plan="スモール", month="2026-08",
        )

        self.assertIn("追加料金60円が発生します", result.reply_text)

    def test_out_of_scope_reply_does_not_increment_count(self):
        # カウント対象はstatus=="generated"のみ(設計3節)。
        usage_counter = InMemoryUsageCounter()
        reply_client = InMemoryReplyClient()
        process_memo_event(
            _make_event(text="予約を受け付けてほしい", user_id="u-1"), FixtureLlmClient("OOS1_reservation_question"),
            reply_client, usage_counter=usage_counter, plan="スモール", month="2026-08",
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
            usage_counter=usage_counter, plan="スモール", month="2026-08",
        )

        self.assertNotIn("※", result.reply_text)


class ProcessMemoEventPlanFromProfileTest(unittest.TestCase):
    """フェーズ162: process_memo_event()が`profile.current_plan_id`(subscription_plan_
    sync.pyがフェーズ161で書き込むフィールド)を月間生成回数の上限判定・上限接近通知に
    実際に使う配線(_resolve_plan_for_limit_check())の検証。"""

    def _profile_store(self, *, current_plan_id=None, upgraded_at=None):
        from datetime import datetime, timezone

        profile_store = InMemoryUserProfileStore()
        profile_store.save(
            "u-1",
            UserProfile(
                business_name="テストクリーニング", business_type="独立系",
                email="owner@example.com", linked_at=datetime(2026, 8, 20, tzinfo=timezone.utc),
                # trial_start_atを設定済みにして初回生成時セルフチェック案内(別機能)が
                # 混入しないようにする(本テストの関心事はプラン解決のみ)。
                trial_start_at=datetime(2026, 8, 21, tzinfo=timezone.utc),
                current_plan_id=current_plan_id, upgraded_at=upgraded_at,
            ),
        )
        return profile_store

    def test_synced_current_plan_id_overrides_explicit_plan_argument(self):
        from datetime import datetime, timezone

        profile_store = self._profile_store(
            current_plan_id="スタンダード", upgraded_at=datetime(2026, 8, 22, tzinfo=timezone.utc),
        )
        usage_counter = InMemoryUsageCounter()
        for _ in range(84):
            usage_counter.increment("u-1", "2026-08")

        result = process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), InMemoryReplyClient(),
            usage_counter=usage_counter, plan="スモール", month="2026-08",
            profile_store=profile_store,
        )

        # current_plan_id(スタンダード、90回・50円)が明示的なplan引数(スモール)より
        # 優先される。85回目(残り5回)通知の単価がスタンダードのものであることで確認する。
        self.assertIn("残り5回です", result.reply_text)
        self.assertIn("50円", result.reply_text)

    def test_unsynced_but_upgraded_user_falls_back_to_default_plan(self):
        from datetime import datetime, timezone

        profile_store = self._profile_store(
            current_plan_id=None, upgraded_at=datetime(2026, 8, 22, tzinfo=timezone.utc),
        )
        usage_counter = InMemoryUsageCounter()
        for _ in range(34):
            usage_counter.increment("u-1", "2026-08")

        result = process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), InMemoryReplyClient(),
            usage_counter=usage_counter, month="2026-08",
            profile_store=profile_store,
        )

        # current_plan_id未同期でもupgraded_at設定済みなら、上限判定自体を省略せず
        # DEFAULT_PLAN_FOR_UNSYNCED_UPGRADED_USER(スモール、40回・60円)を使う。
        self.assertIn("残り5回です", result.reply_text)
        self.assertIn("60円", result.reply_text)
        self.assertEqual(usage_counter.get_count("u-1", "2026-08"), 35)

    def test_trial_user_without_synced_plan_is_not_subject_to_monthly_limit(self):
        profile_store = self._profile_store(current_plan_id=None, upgraded_at=None)
        usage_counter = InMemoryUsageCounter()
        for _ in range(34):
            usage_counter.increment("u-1", "2026-08")

        result = process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), InMemoryReplyClient(),
            usage_counter=usage_counter, month="2026-08",
            profile_store=profile_store,
        )

        # トライアル中(upgraded_at未設定)かつcurrent_plan_id未同期・明示plan引数も
        # 未指定の場合は、月間プラン上限を補わない(TRIAL_GENERATION_LIMIT側に委ねる既存
        # 方針を維持)。usage_counter自体もインクリメントされない(既存の
        # test_no_counting_when_usage_counter_not_provided相当の安全側挙動)。
        self.assertNotIn("※", result.reply_text)
        self.assertEqual(usage_counter.get_count("u-1", "2026-08"), 34)


class ProcessMemoEventFirstGenerationSelfCheckTest(unittest.TestCase):
    """process_memo_event()への初回生成時セルフチェック案内(first-generation-self-check-
    design.md)・trial_start_at書き込み(trial-start-anchor-decision.md)統合の検証。"""

    def _linked_profile_store(self, trial_start_at=None):
        from datetime import datetime, timezone

        profile_store = InMemoryUserProfileStore()
        profile_store.save(
            "u-1",
            UserProfile(
                business_name="テストクリーニング", business_type="独立系",
                email="owner@example.com", linked_at=datetime(2026, 8, 20, tzinfo=timezone.utc),
                trial_start_at=trial_start_at,
            ),
        )
        return profile_store

    def test_first_generation_appends_notice_and_sets_trial_start_at(self):
        from datetime import datetime, timezone

        profile_store = self._linked_profile_store()
        now = datetime(2026, 8, 28, 3, 0, tzinfo=timezone.utc)
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            profile_store=profile_store, now=now,
        )

        self.assertIn(SELF_CHECK_NOTICE_TEXT, result.reply_text)
        self.assertEqual(profile_store.get("u-1").trial_start_at, now)

    def test_second_generation_does_not_repeat_notice_or_overwrite_trial_start_at(self):
        from datetime import datetime, timezone

        original_trial_start_at = datetime(2026, 8, 20, 1, 0, tzinfo=timezone.utc)
        profile_store = self._linked_profile_store(trial_start_at=original_trial_start_at)
        later_now = datetime(2026, 8, 28, 3, 0, tzinfo=timezone.utc)
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            profile_store=profile_store, now=later_now,
        )

        self.assertNotIn(SELF_CHECK_NOTICE_TEXT, result.reply_text)
        self.assertEqual(profile_store.get("u-1").trial_start_at, original_trial_start_at)

    def test_out_of_scope_reply_does_not_trigger_notice_or_write(self):
        # status=="generated"以外はセルフチェック案内・trial_start_at書き込みの対象外
        # (design 5節、usage_counterのカウント対象条件と同じ方針)。
        profile_store = self._linked_profile_store()
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(text="予約を受け付けてほしい", user_id="u-1"),
            FixtureLlmClient("OOS1_reservation_question"), reply_client,
            profile_store=profile_store,
        )

        self.assertNotIn(SELF_CHECK_NOTICE_TEXT, result.reply_text)
        self.assertIsNone(profile_store.get("u-1").trial_start_at)

    def test_no_notice_or_write_when_profile_store_not_provided(self):
        # profile_store未指定(実接続前)の呼び出しは従来通りスキップする。
        reply_client = InMemoryReplyClient()
        result = process_memo_event(_make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client)

        self.assertNotIn(SELF_CHECK_NOTICE_TEXT, result.reply_text)

    def test_no_write_when_user_profile_not_found(self):
        # profile_storeは渡されたがuser_idに対応するuser_profileが存在しない(想定外だが
        # 安全側にスキップする)場合。
        profile_store = InMemoryUserProfileStore()
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(user_id="u-unknown"), FixtureLlmClient("G1_basic"), reply_client,
            profile_store=profile_store,
        )

        self.assertNotIn(SELF_CHECK_NOTICE_TEXT, result.reply_text)

    def test_self_check_notice_mentions_faq_keyword(self):
        # owner-faq-routing-design.md 5節の残課題(FAQコマンドの周知)対応、フェーズ226。
        # 全業者が生涯に一度は必ず受け取るこの初回生成時セルフチェック案内に、FAQコマンドの
        # 案内文を追記したことを固定文言の中身として検証する(SELF_CHECK_NOTICE_TEXT自体の
        # 文言が「FAQ」というトリガーキーワードを含んでいること、owner_faq_router.pyの
        # _MENU_TRIGGER_KEYWORDと同じ表記であることの回帰防止)。
        self.assertIn("FAQ", SELF_CHECK_NOTICE_TEXT)
        self.assertTrue(is_owner_faq_menu_trigger("FAQ"))


class ProcessMemoEventTrialEndConditionATest(unittest.TestCase):
    """process_memo_event()への条件A(生成回数10回到達)トライアル終了通知
    (trial-end-condition-a-cta-design.md)統合の検証。"""

    def _profile_store(self, **profile_kwargs):
        from datetime import datetime, timezone

        profile_store = InMemoryUserProfileStore()
        profile_store.save(
            "u-1",
            UserProfile(
                business_name="テストクリーニング", business_type="独立系",
                email="owner@example.com", linked_at=datetime(2026, 8, 1, tzinfo=timezone.utc),
                trial_start_at=datetime(2026, 8, 1, tzinfo=timezone.utc),
                **profile_kwargs,
            ),
        )
        return profile_store

    def test_tenth_generation_appends_notice_and_attaches_quick_reply(self):
        from datetime import datetime, timezone

        profile_store = self._profile_store(trial_generation_count=TRIAL_GENERATION_LIMIT - 1)
        now = datetime(2026, 8, 28, 3, 0, tzinfo=timezone.utc)
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            profile_store=profile_store, now=now,
        )

        self.assertIn(
            format_trial_end_condition_a_notice(TRIAL_GENERATION_LIMIT, unit_count=1),
            result.reply_text,
        )
        self.assertEqual(
            reply_client.quick_replies_sent[-1], _expected_plan_selection_quick_reply(),
        )
        self.assertEqual(profile_store.get("u-1").trial_end_notified_at, now)

    def test_ninth_generation_does_not_trigger_notice(self):
        profile_store = self._profile_store(trial_generation_count=TRIAL_GENERATION_LIMIT - 2)
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            profile_store=profile_store,
        )

        self.assertNotIn("無料トライアル", result.reply_text)
        self.assertEqual(reply_client.quick_replies_sent[-1], None)
        self.assertIsNone(profile_store.get("u-1").trial_end_notified_at)
        self.assertEqual(profile_store.get("u-1").trial_generation_count, TRIAL_GENERATION_LIMIT - 1)
        # content-generation-time-estimate.md(フェーズ192): 通知条件に達していなくても
        # trial_unit_countはtrial_generation_countと同様に毎回積み上がる(G1_basicは1台)。
        self.assertEqual(profile_store.get("u-1").trial_unit_count, 1)

    def test_tenth_generation_with_multiple_units_accumulates_trial_unit_count(self):
        """content-generation-time-estimate.md(フェーズ192): 複数台分解洗浄(history_rows
        複数件)のG4フィクスチャでも、trial_unit_countがhistory_rows要素数分だけ加算され、
        通知文の「浮いた作業時間の目安」に反映されることを確認する。"""
        from datetime import datetime, timezone

        profile_store = self._profile_store(
            trial_generation_count=TRIAL_GENERATION_LIMIT - 1, trial_unit_count=5,
        )
        now = datetime(2026, 8, 28, 3, 0, tzinfo=timezone.utc)
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G4_multiple_units_same_visit"),
            reply_client, profile_store=profile_store, now=now,
        )

        # G4は2台分のhistory_rowsを持つため、5+2=7が最終的なtrial_unit_countになる。
        self.assertEqual(profile_store.get("u-1").trial_unit_count, 7)
        self.assertIn(
            format_trial_end_condition_a_notice(TRIAL_GENERATION_LIMIT, unit_count=7),
            result.reply_text,
        )

    def test_no_double_send_when_already_notified_by_condition_b(self):
        # 2026-08-28 05:00 UTC追記(フェーズ138): trial_end_notified_at設定済み・
        # upgraded_at未設定の組み合わせは、_is_generation_paused()の一時停止対象条件と
        # 完全に一致するため、本ケースはLLM呼び出し自体に到達せず「生成一時停止」応答に
        # なる(条件Aの二重送信防止ロジックへ到達する前に短絡する、詳細は
        # ProcessMemoEventGenerationPausedTest参照)。「二重送信しない」という結論自体は
        # 変わらないため、アサーションを一時停止応答の内容に合わせて更新した。
        from datetime import datetime, timezone

        already_notified_at = datetime(2026, 8, 20, tzinfo=timezone.utc)
        profile_store = self._profile_store(
            trial_generation_count=TRIAL_GENERATION_LIMIT - 1,
            trial_end_notified_at=already_notified_at,
        )
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            profile_store=profile_store,
        )

        self.assertTrue(result.generation_paused)
        self.assertNotIn("お疲れさまでした", result.reply_text)
        self.assertEqual(
            reply_client.quick_replies_sent[-1], _expected_plan_selection_quick_reply(),
        )
        self.assertEqual(profile_store.get("u-1").trial_end_notified_at, already_notified_at)

    def test_no_counting_or_notice_after_upgrade(self):
        from datetime import datetime, timezone

        profile_store = self._profile_store(
            trial_generation_count=TRIAL_GENERATION_LIMIT - 1,
            upgraded_at=datetime(2026, 8, 25, tzinfo=timezone.utc),
        )
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            profile_store=profile_store,
        )

        self.assertNotIn("無料トライアル", result.reply_text)
        self.assertEqual(reply_client.quick_replies_sent[-1], None)
        self.assertEqual(
            profile_store.get("u-1").trial_generation_count, TRIAL_GENERATION_LIMIT - 1
        )


class _MustNotBeCalledLlmClient:
    """generate()が呼ばれたら即座に失敗させる、一時停止時にLLM呼び出しが
    スキップされることを検証するためのスタブ(course-set-pashaフェーズ114と同じ位置づけ)。"""

    def generate(self, memo_text, retry_context=None):
        raise AssertionError("generation_paused中はLLM呼び出しが行われないはず")


class ProcessMemoEventGenerationPausedTest(unittest.TestCase):
    """process_memo_event()からの「生成一時停止」応答の検証
    (trial-end-notification-design.md 4節、README.mdフェーズ138・course-set-pashaフェーズ114相当)。"""

    def _profile_store(self, **profile_kwargs):
        from datetime import datetime, timezone

        profile_store = InMemoryUserProfileStore()
        profile_store.save(
            "u-1",
            UserProfile(
                business_name="テストクリーニング", business_type="独立系",
                email="owner@example.com", linked_at=datetime(2026, 8, 1, tzinfo=timezone.utc),
                trial_start_at=datetime(2026, 8, 1, tzinfo=timezone.utc),
                **profile_kwargs,
            ),
        )
        return profile_store

    def test_paused_when_trial_end_notified_and_not_upgraded(self):
        from datetime import datetime, timezone

        profile_store = self._profile_store(
            trial_end_notified_at=datetime(2026, 8, 20, tzinfo=timezone.utc)
        )
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(user_id="u-1"), _MustNotBeCalledLlmClient(), reply_client,
            profile_store=profile_store,
        )

        self.assertTrue(result.generation_paused)
        self.assertEqual(result.reply_text, GENERATION_PAUSED_MESSAGE)
        self.assertTrue(result.reply_sent)
        self.assertEqual(
            reply_client.quick_replies_sent[-1], _expected_plan_selection_quick_reply(),
        )

    def test_paused_does_not_increment_trial_generation_count(self):
        from datetime import datetime, timezone

        profile_store = self._profile_store(
            trial_end_notified_at=datetime(2026, 8, 20, tzinfo=timezone.utc)
        )
        reply_client = InMemoryReplyClient()

        process_memo_event(
            _make_event(user_id="u-1"), _MustNotBeCalledLlmClient(), reply_client,
            profile_store=profile_store,
        )

        self.assertEqual(profile_store.get("u-1").trial_generation_count, 0)

    def test_not_paused_when_already_upgraded(self):
        from datetime import datetime, timezone

        profile_store = self._profile_store(
            trial_end_notified_at=datetime(2026, 8, 20, tzinfo=timezone.utc),
            upgraded_at=datetime(2026, 8, 21, tzinfo=timezone.utc),
        )
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            profile_store=profile_store,
        )

        self.assertFalse(result.generation_paused)
        self.assertNotEqual(result.reply_text, GENERATION_PAUSED_MESSAGE)

    def test_not_paused_when_trial_end_not_yet_notified(self):
        profile_store = self._profile_store()
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            profile_store=profile_store,
        )

        self.assertFalse(result.generation_paused)

    def test_not_paused_when_profile_store_is_none(self):
        # profile_store未接続時(未接続テスト等)は既存の挙動を維持し一時停止しない。
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
        )

        self.assertFalse(result.generation_paused)

    def test_not_paused_when_user_id_missing(self):
        profile_store = self._profile_store(
            trial_end_notified_at=None,
        )
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(user_id=None), FixtureLlmClient("G1_basic"), reply_client,
            profile_store=profile_store,
        )

        self.assertFalse(result.generation_paused)


class TrialEndSchedulerToGenerationPausedWiringTest(unittest.TestCase):
    """trial_end_scheduler.send_trial_end_notifications()が書き込む
    trial_end_notified_atと、cloud_function_webhook._is_generation_paused()が読む
    trial_end_notified_atが、実際に同一のInMemoryUserProfileStore経由で一気通貫で
    つながることを確認する(trial-end-scheduler-design.md 5節・README.mdフェーズ138)。

    これまでtest_trial_end_scheduler.pyのSendTrialEndNotificationsTestはローカル定義の
    _InMemoryProfileStoreStub、本ファイルのProcessMemoEventGenerationPausedTestは
    trial_end_notified_atを直接UserProfileに設定したInMemoryUserProfileStoreを使って
    おり、両モジュールが本物のUserProfileStoreProtocol実装を介して連携することを確認する
    テストがどちらにも存在しなかった(フェーズ149で発見されたstripe_webhook.py同種の
    配線漏れと同じ観点の抜け)。"""

    def test_scheduler_notification_causes_next_memo_to_be_paused(self):
        from datetime import datetime, timedelta, timezone

        from trial_end_scheduler import InMemoryLinePushClient, TrialUserState, send_trial_end_notifications

        now = datetime(2026, 8, 29, 4, 0, 0, tzinfo=timezone.utc)
        profile_store = InMemoryUserProfileStore()
        profile_store.save(
            "u-1",
            UserProfile(
                business_name="テストクリーニング", business_type="独立系",
                email="owner@example.com", linked_at=datetime(2026, 8, 1, tzinfo=timezone.utc),
                trial_start_at=now - timedelta(days=14),
            ),
        )

        # design 3節の抽出条件により送信対象となり、trial_end_notified_atが書き込まれる。
        send_result = send_trial_end_notifications(
            [TrialUserState(user_id="u-1", trial_start_at=now - timedelta(days=14))],
            now, profile_store, InMemoryLinePushClient(),
        )
        self.assertEqual(send_result.sent, ["u-1"])
        self.assertIsNotNone(profile_store.get("u-1").trial_end_notified_at)

        # 同じprofile_storeを使ってprocess_memo_event()を呼ぶと、書き込まれた
        # trial_end_notified_atにより一時停止応答となり、LLM呼び出しは行われない。
        reply_client = InMemoryReplyClient()
        result = process_memo_event(
            _make_event(user_id="u-1"), _MustNotBeCalledLlmClient(), reply_client,
            profile_store=profile_store,
        )

        self.assertTrue(result.generation_paused)
        self.assertEqual(result.reply_text, GENERATION_PAUSED_MESSAGE)

    def test_not_yet_due_user_scheduler_notification_leaves_memo_unpaused(self):
        from datetime import datetime, timedelta, timezone

        from trial_end_scheduler import InMemoryLinePushClient, TrialUserState, send_trial_end_notifications

        now = datetime(2026, 8, 29, 4, 0, 0, tzinfo=timezone.utc)
        profile_store = InMemoryUserProfileStore()
        profile_store.save(
            "u-1",
            UserProfile(
                business_name="テストクリーニング", business_type="独立系",
                email="owner@example.com", linked_at=datetime(2026, 8, 1, tzinfo=timezone.utc),
                trial_start_at=now - timedelta(days=13),  # まだ14日未満
            ),
        )

        send_result = send_trial_end_notifications(
            [TrialUserState(user_id="u-1", trial_start_at=now - timedelta(days=13))],
            now, profile_store, InMemoryLinePushClient(),
        )
        self.assertEqual(send_result.sent, [])
        self.assertIsNone(profile_store.get("u-1").trial_end_notified_at)

        reply_client = InMemoryReplyClient()
        result = process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            profile_store=profile_store,
        )

        self.assertFalse(result.generation_paused)


class ProcessMemoEventPaymentSuspendedTest(unittest.TestCase):
    """process_memo_event()からの「制限モード」応答の検証
    (payment-failure-dunning-design.md 3節・4節、README.mdフェーズ141・
    course-set-pashaフェーズ140の_is_payment_suspended相当)。"""

    def _profile_store(self, **profile_kwargs):
        from datetime import datetime, timezone

        profile_store = InMemoryUserProfileStore()
        profile_store.save(
            "u-1",
            UserProfile(
                business_name="テストクリーニング", business_type="独立系",
                email="owner@example.com", linked_at=datetime(2026, 8, 1, tzinfo=timezone.utc),
                trial_start_at=datetime(2026, 8, 1, tzinfo=timezone.utc),
                upgraded_at=datetime(2026, 8, 5, tzinfo=timezone.utc),
                **profile_kwargs,
            ),
        )
        return profile_store

    def test_suspended_when_payment_suspended_at_set(self):
        from datetime import datetime, timezone

        profile_store = self._profile_store(
            payment_suspended_at=datetime(2026, 8, 27, tzinfo=timezone.utc)
        )
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(user_id="u-1"), _MustNotBeCalledLlmClient(), reply_client,
            profile_store=profile_store,
        )

        self.assertTrue(result.payment_suspended)
        self.assertFalse(result.generation_paused)
        self.assertEqual(result.reply_text, PAYMENT_SUSPENDED_MESSAGE)
        self.assertTrue(result.reply_sent)
        self.assertEqual(
            reply_client.quick_replies_sent[-1],
            [
                QuickReplyButton(
                    label=UPDATE_PAYMENT_METHOD_BUTTON_LABEL,
                    postback_data=UPDATE_PAYMENT_METHOD_POSTBACK_DATA,
                ),
            ],
        )

    def test_not_suspended_when_payment_suspended_at_unset(self):
        profile_store = self._profile_store()
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            profile_store=profile_store,
        )

        self.assertFalse(result.payment_suspended)
        self.assertNotEqual(result.reply_text, PAYMENT_SUSPENDED_MESSAGE)

    def test_not_suspended_when_profile_store_is_none(self):
        # profile_store未接続時は既存の挙動を維持し制限モードにしない。
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
        )

        self.assertFalse(result.payment_suspended)

    def test_generation_paused_takes_precedence_over_payment_suspended(self):
        # trial_end_notified_at未アップグレード(generation_paused)とpayment_suspended_atは
        # 前提条件が排他的(upgraded_atの有無)だが、念のため両方設定された場合の優先順位を
        # 固定しておく(_is_generation_pausedの判定を先に行う実装のため、generation_paused側が
        # 優先される)。
        from datetime import datetime, timezone

        profile_store = InMemoryUserProfileStore()
        profile_store.save(
            "u-1",
            UserProfile(
                business_name="テストクリーニング", business_type="独立系",
                email="owner@example.com", linked_at=datetime(2026, 8, 1, tzinfo=timezone.utc),
                trial_start_at=datetime(2026, 8, 1, tzinfo=timezone.utc),
                trial_end_notified_at=datetime(2026, 8, 20, tzinfo=timezone.utc),
                payment_suspended_at=datetime(2026, 8, 27, tzinfo=timezone.utc),
            ),
        )
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(user_id="u-1"), _MustNotBeCalledLlmClient(), reply_client,
            profile_store=profile_store,
        )

        self.assertTrue(result.generation_paused)
        self.assertFalse(result.payment_suspended)
        self.assertEqual(result.reply_text, GENERATION_PAUSED_MESSAGE)


class ProcessMemoEventSubscriptionCanceledTest(unittest.TestCase):
    """process_memo_event()からの「解約確定」応答の検証
    (subscription-canceled-immediate-block-design.md、kura-pashaフェーズ188・
    course-set-pashaフェーズ258の横展開)。"""

    def test_canceled_when_subscription_canceled_at_set(self):
        from datetime import datetime, timezone

        profile_store = InMemoryUserProfileStore()
        profile_store.save(
            "u-1",
            UserProfile(
                business_name="テストクリーニング", business_type="独立系",
                email="owner@example.com", linked_at=datetime(2026, 8, 1, tzinfo=timezone.utc),
                trial_start_at=datetime(2026, 8, 1, tzinfo=timezone.utc),
                upgraded_at=datetime(2026, 8, 5, tzinfo=timezone.utc),
                subscription_canceled_at=datetime(2026, 9, 1, tzinfo=timezone.utc),
            ),
        )
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(user_id="u-1"), _MustNotBeCalledLlmClient(), reply_client,
            profile_store=profile_store,
        )

        self.assertTrue(result.subscription_canceled)
        self.assertFalse(result.generation_paused)
        self.assertFalse(result.payment_suspended)
        self.assertEqual(result.reply_text, SUBSCRIPTION_CANCELED_MESSAGE)
        self.assertTrue(result.reply_sent)

    def test_not_canceled_when_subscription_canceled_at_unset(self):
        from datetime import datetime, timezone

        profile_store = InMemoryUserProfileStore()
        profile_store.save(
            "u-1",
            UserProfile(
                business_name="テストクリーニング", business_type="独立系",
                email="owner@example.com", linked_at=datetime(2026, 8, 1, tzinfo=timezone.utc),
                trial_start_at=datetime(2026, 8, 1, tzinfo=timezone.utc),
                upgraded_at=datetime(2026, 8, 5, tzinfo=timezone.utc),
            ),
        )
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            profile_store=profile_store,
        )

        self.assertFalse(result.subscription_canceled)
        self.assertNotEqual(result.reply_text, SUBSCRIPTION_CANCELED_MESSAGE)

    def test_not_canceled_when_profile_store_is_none(self):
        # profile_store未接続時は既存の挙動を維持し解約確定扱いにしない。
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
        )

        self.assertFalse(result.subscription_canceled)

    def test_subscription_canceled_takes_precedence_over_generation_paused(self):
        # 本ventureはupgraded_atが有料転換後不変(以降クリアされない)のため、解約確定後も
        # trial_end_notified_at設定済み・upgraded_at設定済みという組み合わせ自体は
        # 起こり得ないが、専用分岐が最優先で判定される設計を固定しておく。
        from datetime import datetime, timezone

        profile_store = InMemoryUserProfileStore()
        profile_store.save(
            "u-1",
            UserProfile(
                business_name="テストクリーニング", business_type="独立系",
                email="owner@example.com", linked_at=datetime(2026, 8, 1, tzinfo=timezone.utc),
                trial_start_at=datetime(2026, 8, 1, tzinfo=timezone.utc),
                trial_end_notified_at=datetime(2026, 8, 20, tzinfo=timezone.utc),
                subscription_canceled_at=datetime(2026, 9, 1, tzinfo=timezone.utc),
            ),
        )
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(user_id="u-1"), _MustNotBeCalledLlmClient(), reply_client,
            profile_store=profile_store,
        )

        self.assertTrue(result.subscription_canceled)
        self.assertFalse(result.generation_paused)
        self.assertEqual(result.reply_text, SUBSCRIPTION_CANCELED_MESSAGE)

    def test_subscription_canceled_takes_precedence_over_payment_suspended(self):
        # 決済失敗の猶予期間超過(制限モード)中に解約が確定した場合でも、解約確定を
        # 最優先する(design記載の「トライアル進捗・決済失敗猶予期間の状態によらず」)。
        from datetime import datetime, timezone

        profile_store = InMemoryUserProfileStore()
        profile_store.save(
            "u-1",
            UserProfile(
                business_name="テストクリーニング", business_type="独立系",
                email="owner@example.com", linked_at=datetime(2026, 8, 1, tzinfo=timezone.utc),
                trial_start_at=datetime(2026, 8, 1, tzinfo=timezone.utc),
                upgraded_at=datetime(2026, 8, 5, tzinfo=timezone.utc),
                payment_suspended_at=datetime(2026, 8, 27, tzinfo=timezone.utc),
                subscription_canceled_at=datetime(2026, 9, 1, tzinfo=timezone.utc),
            ),
        )
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(user_id="u-1"), _MustNotBeCalledLlmClient(), reply_client,
            profile_store=profile_store,
        )

        self.assertTrue(result.subscription_canceled)
        self.assertFalse(result.payment_suspended)
        self.assertEqual(result.reply_text, SUBSCRIPTION_CANCELED_MESSAGE)


class RenderSubscriptionProcedureNoticeTest(unittest.TestCase):
    """schema/output.schema.jsonのsubscription_procedure_notice(status=cancellation_intent/
    downgrade_intent/cancellation_unclear)の返信組み立て(厳守事項6a対応)を検証する。"""

    def test_unclear_case_returns_body_as_is_without_provider(self):
        notice = TEST_CASES["CI3_cancellation_unclear"]["subscription_procedure_notice"]
        text = render_subscription_procedure_notice(notice, None, "u-1")
        self.assertEqual(text, notice["body"])

    def test_cancellation_intent_replaces_placeholder_with_portal_url(self):
        notice = TEST_CASES["CI1_cancellation_intent_clear"]["subscription_procedure_notice"]
        provider = InMemoryPortalLinkProvider(url="https://billing.stripe.com/p/session/abc123")
        text = render_subscription_procedure_notice(notice, provider, "u-1")
        self.assertIn("https://billing.stripe.com/p/session/abc123", text)
        self.assertNotIn("{Stripeカスタマーポータル URL}", text)

    def test_downgrade_intent_replaces_placeholder_with_portal_url(self):
        notice = TEST_CASES["CI2_downgrade_intent"]["subscription_procedure_notice"]
        provider = InMemoryPortalLinkProvider(url="https://billing.stripe.com/p/session/xyz789")
        text = render_subscription_procedure_notice(notice, provider, "u-1")
        self.assertIn("https://billing.stripe.com/p/session/xyz789", text)

    def test_falls_back_when_provider_not_given(self):
        notice = TEST_CASES["CI1_cancellation_intent_clear"]["subscription_procedure_notice"]
        text = render_subscription_procedure_notice(notice, None, "u-1")
        self.assertEqual(text, PORTAL_LINK_UNAVAILABLE_FALLBACK)

    def test_falls_back_when_user_id_missing(self):
        notice = TEST_CASES["CI1_cancellation_intent_clear"]["subscription_procedure_notice"]
        provider = InMemoryPortalLinkProvider()
        text = render_subscription_procedure_notice(notice, provider, None)
        self.assertEqual(text, PORTAL_LINK_UNAVAILABLE_FALLBACK)

    def test_falls_back_when_provider_returns_none(self):
        notice = TEST_CASES["CI1_cancellation_intent_clear"]["subscription_procedure_notice"]
        provider = InMemoryPortalLinkProvider(url=None)
        text = render_subscription_procedure_notice(notice, provider, "u-1")
        self.assertEqual(text, PORTAL_LINK_UNAVAILABLE_FALLBACK)


class ProcessMemoEventCancellationFlowTest(unittest.TestCase):
    """process_memo_event()にsubscription_procedure_notice対応のstatusが渡された場合の
    統合的な挙動(ポータルリンク解決・カウント対象外)を検証する。"""

    def test_cancellation_intent_reply_includes_resolved_portal_url(self):
        reply_client = InMemoryReplyClient()
        provider = InMemoryPortalLinkProvider(url="https://billing.stripe.com/p/session/abc123")
        result = process_memo_event(
            _make_event(text="解約したいです", user_id="u-1"),
            FixtureLlmClient("CI1_cancellation_intent_clear"),
            reply_client,
            portal_link_provider=provider,
        )

        self.assertTrue(result.reply_sent)
        self.assertIn("https://billing.stripe.com/p/session/abc123", result.reply_text)

    def test_cancellation_unclear_reply_has_no_portal_link(self):
        reply_client = InMemoryReplyClient()
        result = process_memo_event(
            _make_event(text="そろそろ辞めようかな", user_id="u-1"),
            FixtureLlmClient("CI3_cancellation_unclear"),
            reply_client,
        )

        self.assertNotIn("{Stripeカスタマーポータル URL}", result.reply_text)
        self.assertNotIn("https://", result.reply_text)

    def test_cancellation_intent_does_not_increment_usage_counter(self):
        # カウント対象はstatus=="generated"のみ(limit-approaching-notification-design.md 3節)。
        usage_counter = InMemoryUsageCounter()
        reply_client = InMemoryReplyClient()
        process_memo_event(
            _make_event(text="解約したいです", user_id="u-1"),
            FixtureLlmClient("CI1_cancellation_intent_clear"),
            reply_client,
            usage_counter=usage_counter, plan="スモール", month="2026-08",
        )

        self.assertEqual(usage_counter.get_count("u-1", "2026-08"), 0)


class ProcessMemoEventCheckoutFlowTest(unittest.TestCase):
    """フェーズ249: schema/output.schema.jsonのcheckout_notice(status=checkout_intent/
    pricing_inquiry/checkout_intent_unclear、厳守事項6b・2026-09-12追加)がformat_reply_text()に
    配線されておらず、実際に発生するとValueErrorになっていたバグの回帰テスト
    (course-set-pashaフェーズ241で発見・修正された同種バグをaircon-pashaでも確認・修正)。
    checkout_notice.includes_checkout_urlは常にfalseのため、subscription_procedure_noticeの
    ようなポータルリンク解決は不要でbodyをそのまま返す設計(portal_link_providerは不要)。"""

    def test_checkout_intent_reply_matches_notice_body(self):
        reply_client = InMemoryReplyClient()
        result = process_memo_event(
            _make_event(text="有料プランを始めたい", user_id="u-1"),
            FixtureLlmClient("CO1_checkout_intent"),
            reply_client,
        )

        self.assertTrue(result.reply_sent)
        self.assertEqual(
            result.reply_text,
            TEST_CASES["CO1_checkout_intent"]["checkout_notice"]["body"],
        )

    def test_pricing_inquiry_reply_matches_notice_body(self):
        reply_client = InMemoryReplyClient()
        result = process_memo_event(
            _make_event(text="料金を教えてください", user_id="u-1"),
            FixtureLlmClient("CO2_pricing_inquiry"),
            reply_client,
        )

        self.assertTrue(result.reply_sent)
        self.assertEqual(
            result.reply_text,
            TEST_CASES["CO2_pricing_inquiry"]["checkout_notice"]["body"],
        )

    def test_checkout_intent_unclear_reply_matches_notice_body(self):
        reply_client = InMemoryReplyClient()
        result = process_memo_event(
            _make_event(text="そろそろ始めようかな", user_id="u-1"),
            FixtureLlmClient("CO3_checkout_intent_unclear"),
            reply_client,
        )

        self.assertTrue(result.reply_sent)
        self.assertEqual(
            result.reply_text,
            TEST_CASES["CO3_checkout_intent_unclear"]["checkout_notice"]["body"],
        )

    def test_checkout_intent_does_not_increment_usage_counter(self):
        # cancellation系(test_cancellation_intent_does_not_increment_usage_counter)と
        # 同じ理由: status!="generated"のためカウント対象外。
        usage_counter = InMemoryUsageCounter()
        reply_client = InMemoryReplyClient()
        process_memo_event(
            _make_event(text="有料プランを始めたい", user_id="u-1"),
            FixtureLlmClient("CO1_checkout_intent"),
            reply_client,
            usage_counter=usage_counter, plan="スモール", month="2026-08",
        )

        self.assertEqual(usage_counter.get_count("u-1", "2026-08"), 0)


class ProcessFollowEventTest(unittest.TestCase):
    """follow-unfollow-event-handling-design.md 1節、残課題の想定テストケース(1)(2)。"""

    def test_follow_event_sends_fixed_welcome_message_without_linking_code(self):
        reply_client = InMemoryReplyClient()
        event = {
            "type": "follow",
            "replyToken": "reply-token-1",
            "source": {"userId": "u-1"},
        }
        result = process_follow_event(event, reply_client)

        self.assertTrue(result.handled)
        self.assertTrue(result.reply_sent)
        self.assertFalse(hasattr(result, "linking_code"))
        sent_text = reply_client.sent[0][1]
        self.assertIn("友だち追加ありがとうございます", sent_text)
        self.assertIn("連携コード(6文字)をお持ちの方", sent_text)
        self.assertIn(APPLICATION_FORM_URL_PLACEHOLDER, sent_text)

    def test_follow_event_uses_form_link_provider_url_when_connected(self):
        reply_client = InMemoryReplyClient()
        provider = InMemoryApplicationFormLinkProvider(url="https://forms.gle/real-form")
        event = {"type": "follow", "replyToken": "reply-token-2", "source": {"userId": "u-1"}}

        process_follow_event(event, reply_client, form_link_provider=provider)

        sent_text = reply_client.sent[0][1]
        self.assertIn("https://forms.gle/real-form", sent_text)
        self.assertNotIn(APPLICATION_FORM_URL_PLACEHOLDER, sent_text)

    def test_follow_event_falls_back_to_placeholder_when_provider_returns_none(self):
        reply_client = InMemoryReplyClient()
        provider = InMemoryApplicationFormLinkProvider(url=None)
        event = {"type": "follow", "replyToken": "reply-token-3", "source": {"userId": "u-1"}}

        process_follow_event(event, reply_client, form_link_provider=provider)

        self.assertIn(APPLICATION_FORM_URL_PLACEHOLDER, reply_client.sent[0][1])

    def test_non_follow_event_is_not_handled(self):
        reply_client = InMemoryReplyClient()
        result = process_follow_event({"type": "message"}, reply_client)

        self.assertFalse(result.handled)
        self.assertFalse(result.reply_sent)
        self.assertEqual(reply_client.sent, [])

    def test_follow_event_without_user_id_sends_no_reply(self):
        reply_client = InMemoryReplyClient()
        event = {"type": "follow", "replyToken": "reply-token-4", "source": {}}

        result = process_follow_event(event, reply_client)

        self.assertTrue(result.handled)
        self.assertFalse(result.reply_sent)
        self.assertEqual(reply_client.sent, [])

    def test_format_welcome_message_without_provider_uses_placeholder(self):
        message = format_welcome_message(None)
        self.assertIn(APPLICATION_FORM_URL_PLACEHOLDER, message)

    def test_welcome_message_mentions_faq_trigger_keyword(self):
        # owner-faq-routing-design.md 5節の残課題(友だち追加直後〜初回生成前の周知)対応、
        # 2026-09-18定例更新。course-set-pasha・kura-pasha・line-reservation-aiの
        # ウェルカムメッセージへの周知文言追記と同じく、本文が実際にowner_faq_router.pyの
        # トリガーキーワードと一致することを検証する(回帰防止)。
        message = format_welcome_message(None)
        self.assertTrue(is_owner_faq_menu_trigger("FAQ"))
        self.assertIn("「FAQ」と送信", message)

    def test_refollow_of_a_linked_user_resets_is_following_to_true(self):
        # blocked-but-billing-detection-design.md(フェーズ167)。
        from datetime import datetime, timezone

        profile_store = InMemoryUserProfileStore()
        profile_store.save(
            "u-1",
            UserProfile(
                business_name="テストクリーニング", business_type="独立系",
                email="owner@example.com", linked_at=datetime(2026, 8, 20, tzinfo=timezone.utc),
                current_plan_id="スタンダード", is_following=False,
            ),
        )
        reply_client = InMemoryReplyClient()
        event = {"type": "follow", "replyToken": "reply-token-5", "source": {"userId": "u-1"}}

        process_follow_event(event, reply_client, profile_store=profile_store)

        self.assertTrue(profile_store.get_is_following("u-1"))

    def test_refollow_clears_blocked_but_billing_owner_notified_at(self):
        # blocked-but-billing-owner-notification-design.md 6節「クリア配線」(フェーズ175)。
        from datetime import datetime, timezone

        profile_store = InMemoryUserProfileStore()
        profile_store.save(
            "u-1",
            UserProfile(
                business_name="テストクリーニング", business_type="独立系",
                email="owner@example.com", linked_at=datetime(2026, 8, 20, tzinfo=timezone.utc),
                current_plan_id="スタンダード", is_following=False,
                blocked_but_billing_owner_notified_at=datetime(2026, 9, 1, tzinfo=timezone.utc),
            ),
        )
        reply_client = InMemoryReplyClient()
        event = {"type": "follow", "replyToken": "reply-token-7", "source": {"userId": "u-1"}}

        process_follow_event(event, reply_client, profile_store=profile_store)

        self.assertTrue(profile_store.get_is_following("u-1"))
        self.assertIsNone(profile_store.get_blocked_but_billing_owner_notified_at("u-1"))

    def test_refollow_clears_deletion_confirmation_unreachable_at(self):
        # deletion-candidate-query-consolidation-decision.md「残る課題」(フェーズ320)への
        # 対応、「クリア配線」(フェーズ321)。
        from datetime import datetime, timezone

        profile_store = InMemoryUserProfileStore()
        profile_store.save(
            "u-1",
            UserProfile(
                business_name="テストクリーニング", business_type="独立系",
                email="owner@example.com", linked_at=datetime(2026, 8, 20, tzinfo=timezone.utc),
                current_plan_id="スタンダード", is_following=False,
                deletion_confirmation_unreachable_at=datetime(2026, 9, 1, tzinfo=timezone.utc),
                deletion_confirmation_unreachable_reason="not_following",
            ),
        )
        reply_client = InMemoryReplyClient()
        event = {"type": "follow", "replyToken": "reply-token-8", "source": {"userId": "u-1"}}

        process_follow_event(event, reply_client, profile_store=profile_store)

        self.assertTrue(profile_store.get_is_following("u-1"))
        self.assertIsNone(profile_store.get_deletion_confirmation_unreachable_at("u-1"))
        self.assertIsNone(profile_store.get_deletion_confirmation_unreachable_reason("u-1"))

    def test_follow_of_an_unlinked_user_does_not_touch_profile_store(self):
        # design: 未連携user_id(profile未作成)はそもそもis_followingの対象外。
        profile_store = InMemoryUserProfileStore()
        reply_client = InMemoryReplyClient()
        event = {"type": "follow", "replyToken": "reply-token-6", "source": {"userId": "u-new"}}

        result = process_follow_event(event, reply_client, profile_store=profile_store)

        self.assertTrue(result.handled)
        self.assertFalse(profile_store.exists("u-new"))


class ProcessUnfollowEventTest(unittest.TestCase):
    """follow-unfollow-event-handling-design.md 2節、残課題の想定テストケース(3)。
    pending_links・user_profileのいずれにも書き込み・削除が発生しないことは、本venture版が
    そもそもそれらのストアへアクセスする引数を持たない実装(design 2節)であることによって
    構造的に保証される。"""

    def test_unfollow_event_is_handled_with_no_side_effects(self):
        result = process_unfollow_event({"type": "unfollow", "source": {"userId": "u-1"}})
        self.assertTrue(result.handled)

    def test_unfollow_event_handled_even_without_user_id(self):
        result = process_unfollow_event({"type": "unfollow", "source": {}})
        self.assertTrue(result.handled)

    def test_non_unfollow_event_is_not_handled(self):
        result = process_unfollow_event({"type": "message"})
        self.assertFalse(result.handled)

    def test_unfollow_of_a_linked_user_sets_is_following_false(self):
        # blocked-but-billing-detection-design.md(フェーズ167)。
        from datetime import datetime, timezone

        profile_store = InMemoryUserProfileStore()
        profile_store.save(
            "u-1",
            UserProfile(
                business_name="テストクリーニング", business_type="独立系",
                email="owner@example.com", linked_at=datetime(2026, 8, 20, tzinfo=timezone.utc),
                current_plan_id="スタンダード",
            ),
        )
        result = process_unfollow_event(
            {"type": "unfollow", "source": {"userId": "u-1"}}, profile_store=profile_store,
        )

        self.assertTrue(result.handled)
        self.assertFalse(profile_store.get_is_following("u-1"))
        # design 2節: 契約情報は一切変更しない
        self.assertEqual(profile_store.get_current_plan_id("u-1"), "スタンダード")

    def test_unfollow_of_an_unlinked_user_does_not_touch_profile_store(self):
        profile_store = InMemoryUserProfileStore()
        result = process_unfollow_event(
            {"type": "unfollow", "source": {"userId": "u-unknown"}}, profile_store=profile_store,
        )
        self.assertTrue(result.handled)
        self.assertFalse(profile_store.exists("u-unknown"))

    def test_unfollow_event_handled_even_without_profile_store(self):
        result = process_unfollow_event({"type": "unfollow", "source": {"userId": "u-1"}})
        self.assertTrue(result.handled)


class ProcessPostbackEventTest(unittest.TestCase):
    """checkout-initiation-flow-design.md 2〜3節、フェーズ131「残課題」1点目の実装テスト。"""

    def _linked_profile_store(self, stripe_customer_id=None):
        from datetime import datetime, timezone

        profile_store = InMemoryUserProfileStore()
        profile_store.save(
            "u-1",
            UserProfile(
                business_name="テストクリーニング", business_type="独立系",
                email="owner@example.com", linked_at=datetime(2026, 8, 20, tzinfo=timezone.utc),
                stripe_customer_id=stripe_customer_id,
            ),
        )
        return profile_store

    def test_linked_user_receives_checkout_url_and_client_receives_built_params(self):
        reply_client = InMemoryReplyClient()
        checkout_session_client = InMemoryCheckoutSessionClient(url="https://checkout.stripe.com/x")
        event = {
            "type": "postback",
            "replyToken": "rt-1",
            "source": {"userId": "u-1"},
            "postback": {"data": START_CHECKOUT_POSTBACK_DATA},
        }

        result = process_postback_event(
            event, checkout_session_client, reply_client, self._linked_profile_store(),
        )

        self.assertTrue(result.handled)
        self.assertTrue(result.reply_sent)
        self.assertEqual(result.checkout_url, "https://checkout.stripe.com/x")
        self.assertEqual(reply_client.sent, [("rt-1", format_checkout_reply_message("https://checkout.stripe.com/x"))])
        self.assertEqual(len(checkout_session_client.calls), 1)
        self.assertEqual(checkout_session_client.calls[0]["mode"], "subscription")
        self.assertEqual(checkout_session_client.calls[0]["client_reference_id"], "u-1")
        self.assertNotIn("customer", checkout_session_client.calls[0])

    def test_existing_stripe_customer_id_is_forwarded_to_params(self):
        checkout_session_client = InMemoryCheckoutSessionClient()
        event = {
            "type": "postback",
            "replyToken": "rt-2",
            "source": {"userId": "u-1"},
            "postback": {"data": START_CHECKOUT_POSTBACK_DATA},
        }

        process_postback_event(
            event, checkout_session_client, InMemoryReplyClient(),
            self._linked_profile_store(stripe_customer_id="cus_existing"),
        )

        self.assertEqual(checkout_session_client.calls[0]["customer"], "cus_existing")

    def test_plan_specific_postback_selects_matching_price(self):
        """checkout-session-plan-selection-design.md 3節・フェーズ180対応。"""
        checkout_session_client = InMemoryCheckoutSessionClient()
        event = {
            "type": "postback",
            "replyToken": "rt-plan",
            "source": {"userId": "u-1"},
            "postback": {"data": build_start_checkout_postback_data("スモール")},
        }

        result = process_postback_event(
            event, checkout_session_client, InMemoryReplyClient(), self._linked_profile_store(),
        )

        self.assertTrue(result.handled)
        self.assertEqual(
            checkout_session_client.calls[0]["line_items"],
            [{"price": PLAN_TO_STRIPE_PRICE_ID_PLACEHOLDER["スモール"], "quantity": 1}],
        )

    def test_unknown_plan_postback_is_not_handled(self):
        """未知のプラン名を含むstart_checkout系postbackは、他アクション同様に素通りする
        (parse_start_checkout_postback_data()参照、不正なCheckout Session作成を防ぐ)。"""
        checkout_session_client = InMemoryCheckoutSessionClient()
        event = {
            "type": "postback",
            "replyToken": "rt-unknown-plan",
            "source": {"userId": "u-1"},
            "postback": {"data": "action=start_checkout&plan=プレミアム"},
        }

        result = process_postback_event(
            event, checkout_session_client, InMemoryReplyClient(), self._linked_profile_store(),
        )

        self.assertFalse(result.handled)
        self.assertEqual(checkout_session_client.calls, [])

    def test_unlinked_user_gets_linking_required_message_without_calling_checkout_client(self):
        reply_client = InMemoryReplyClient()
        checkout_session_client = InMemoryCheckoutSessionClient()
        event = {
            "type": "postback",
            "replyToken": "rt-3",
            "source": {"userId": "u-unknown"},
            "postback": {"data": START_CHECKOUT_POSTBACK_DATA},
        }

        result = process_postback_event(
            event, checkout_session_client, reply_client, InMemoryUserProfileStore(),
        )

        self.assertTrue(result.handled)
        self.assertIsNone(result.checkout_url)
        self.assertEqual(reply_client.sent, [("rt-3", LINKING_REQUIRED_MESSAGE)])
        self.assertEqual(checkout_session_client.calls, [])

    def test_missing_user_id_gets_linking_required_message(self):
        reply_client = InMemoryReplyClient()
        checkout_session_client = InMemoryCheckoutSessionClient()
        event = {
            "type": "postback", "replyToken": "rt-4", "source": {},
            "postback": {"data": START_CHECKOUT_POSTBACK_DATA},
        }

        result = process_postback_event(
            event, checkout_session_client, reply_client, InMemoryUserProfileStore(),
        )

        self.assertTrue(result.handled)
        self.assertEqual(reply_client.sent, [("rt-4", LINKING_REQUIRED_MESSAGE)])
        self.assertEqual(checkout_session_client.calls, [])

    def test_non_start_checkout_postback_is_not_handled(self):
        checkout_session_client = InMemoryCheckoutSessionClient()
        event = {
            "type": "postback", "replyToken": "rt-5", "source": {"userId": "u-1"},
            "postback": {"data": "action=something_else"},
        }

        result = process_postback_event(
            event, checkout_session_client, InMemoryReplyClient(), self._linked_profile_store(),
        )

        self.assertFalse(result.handled)
        self.assertEqual(checkout_session_client.calls, [])

    def test_missing_postback_data_is_not_handled(self):
        result = process_postback_event(
            {"type": "postback", "source": {"userId": "u-1"}},
            InMemoryCheckoutSessionClient(), InMemoryReplyClient(), self._linked_profile_store(),
        )
        self.assertFalse(result.handled)

    def test_update_payment_method_postback_returns_portal_url(self):
        """payment-failure-dunning-design.md 5節。既存のPortalLinkProvider
        (render_subscription_procedure_notice()と共有)をCTAボタン側でも再利用する。"""
        reply_client = InMemoryReplyClient()
        portal_link_provider = InMemoryPortalLinkProvider(url="https://billing.stripe.com/p/session/abc")
        event = {
            "type": "postback", "replyToken": "rt-8", "source": {"userId": "u-1"},
            "postback": {"data": UPDATE_PAYMENT_METHOD_POSTBACK_DATA},
        }

        result = process_postback_event(
            event, InMemoryCheckoutSessionClient(), reply_client, self._linked_profile_store(),
            portal_link_provider=portal_link_provider,
        )

        self.assertTrue(result.handled)
        self.assertTrue(result.reply_sent)
        self.assertEqual(result.checkout_url, "https://billing.stripe.com/p/session/abc")
        self.assertEqual(
            reply_client.sent,
            [("rt-8", format_payment_portal_reply_message("https://billing.stripe.com/p/session/abc"))],
        )

    def test_update_payment_method_postback_without_provider_uses_fallback_message(self):
        reply_client = InMemoryReplyClient()
        event = {
            "type": "postback", "replyToken": "rt-9", "source": {"userId": "u-1"},
            "postback": {"data": UPDATE_PAYMENT_METHOD_POSTBACK_DATA},
        }

        result = process_postback_event(
            event, InMemoryCheckoutSessionClient(), reply_client, self._linked_profile_store(),
        )

        self.assertTrue(result.handled)
        self.assertIsNone(result.checkout_url)
        self.assertEqual(reply_client.sent, [("rt-9", PORTAL_LINK_UNAVAILABLE_FALLBACK)])

    def test_update_payment_method_postback_provider_returning_none_uses_fallback_message(self):
        reply_client = InMemoryReplyClient()
        portal_link_provider = InMemoryPortalLinkProvider(url=None)
        event = {
            "type": "postback", "replyToken": "rt-10", "source": {"userId": "u-1"},
            "postback": {"data": UPDATE_PAYMENT_METHOD_POSTBACK_DATA},
        }

        result = process_postback_event(
            event, InMemoryCheckoutSessionClient(), reply_client, self._linked_profile_store(),
            portal_link_provider=portal_link_provider,
        )

        self.assertEqual(reply_client.sent, [("rt-10", PORTAL_LINK_UNAVAILABLE_FALLBACK)])

    def test_update_payment_method_postback_unlinked_user_gets_linking_required_message(self):
        reply_client = InMemoryReplyClient()
        portal_link_provider = InMemoryPortalLinkProvider()
        event = {
            "type": "postback", "replyToken": "rt-11", "source": {"userId": "u-unknown"},
            "postback": {"data": UPDATE_PAYMENT_METHOD_POSTBACK_DATA},
        }

        result = process_postback_event(
            event, InMemoryCheckoutSessionClient(), reply_client, InMemoryUserProfileStore(),
            portal_link_provider=portal_link_provider,
        )

        self.assertTrue(result.handled)
        self.assertEqual(reply_client.sent, [("rt-11", LINKING_REQUIRED_MESSAGE)])


class CheckoutSessionCompletedToPostbackCheckoutWiringTest(unittest.TestCase):
    """checkout-initiation-flow-design.md「残課題」の棚卸し(フェーズ158)で発見した
    「単体テストはあるが結線テストが無い」観点の抜けに対応する。

    `stripe_webhook.handle_checkout_session_completed()`が書き込む
    `stripe_customer_id`と、`cloud_function_webhook.process_postback_event()`
    (`build_checkout_session_params()`経由)が読む`stripe_customer_id`が、実際に
    同一の`InMemoryUserProfileStore`を介してつながることを確認する。既存の
    `test_existing_stripe_customer_id_is_forwarded_to_params`は`stripe_customer_id`を
    プロフィール作成時に直接指定するのみで、書き込み側モジュール
    (`stripe_webhook.py`)を経由していなかった。想定シナリオは、解約後に既存の
    Stripe顧客IDを保持したまま再度「▼ 有料プランへ進む」をタップし再契約する場合
    (二重のStripe顧客レコード作成を防ぐため、既存customer_idの再利用が必要)。"""

    def test_stripe_customer_id_written_by_checkout_completed_is_forwarded_on_next_postback(self):
        from datetime import datetime, timezone

        profile_store = InMemoryUserProfileStore()
        profile_store.save(
            "u-1",
            UserProfile(
                business_name="テストクリーニング", business_type="独立系",
                email="owner@example.com", linked_at=datetime(2026, 8, 20, tzinfo=timezone.utc),
            ),
        )
        self.assertIsNone(profile_store.get("u-1").stripe_customer_id)

        completed_event = {
            "data": {
                "object": {
                    "client_reference_id": "u-1", "customer": "cus_from_webhook",
                }
            }
        }
        link_result = handle_checkout_session_completed(completed_event, profile_store)
        self.assertTrue(link_result.linked)

        checkout_session_client = InMemoryCheckoutSessionClient()
        postback_event = {
            "type": "postback", "replyToken": "rt-wiring", "source": {"userId": "u-1"},
            "postback": {"data": START_CHECKOUT_POSTBACK_DATA},
        }
        process_postback_event(
            postback_event, checkout_session_client, InMemoryReplyClient(), profile_store,
        )

        self.assertEqual(checkout_session_client.calls[0]["customer"], "cus_from_webhook")

    def test_before_checkout_completed_no_customer_id_is_forwarded(self):
        """書き込み前(初回契約時)はcustomerキー自体が付与されないことを対照として確認する。"""
        from datetime import datetime, timezone

        profile_store = InMemoryUserProfileStore()
        profile_store.save(
            "u-1",
            UserProfile(
                business_name="テストクリーニング", business_type="独立系",
                email="owner@example.com", linked_at=datetime(2026, 8, 20, tzinfo=timezone.utc),
            ),
        )

        checkout_session_client = InMemoryCheckoutSessionClient()
        postback_event = {
            "type": "postback", "replyToken": "rt-wiring-2", "source": {"userId": "u-1"},
            "postback": {"data": START_CHECKOUT_POSTBACK_DATA},
        }
        process_postback_event(
            postback_event, checkout_session_client, InMemoryReplyClient(), profile_store,
        )

        self.assertNotIn("customer", checkout_session_client.calls[0])


class ProcessMessageEventLinkingTest(unittest.TestCase):
    """user-account-linking-design.md 3節の実装(process_message_event)。"""

    def _issue_pending_link(self, store, code="AB12CD", now=None):
        from datetime import datetime, timezone

        issued_at = now or datetime(2026, 8, 23, 0, 0, tzinfo=timezone.utc)
        store.save(
            code,
            PendingLink(
                form_submission_id="form-1",
                business_name="テストクリーニング",
                business_type="独立系",
                email="owner@example.com",
                issued_at=issued_at,
            ),
        )
        return issued_at

    def test_linked_user_is_routed_to_memo_flow(self):
        from datetime import datetime, timezone

        profile_store = InMemoryUserProfileStore()
        profile_store.save(
            "u-1",
            UserProfile(
                business_name="テストクリーニング", business_type="独立系",
                email="owner@example.com", linked_at=datetime(2026, 8, 20, tzinfo=timezone.utc),
            ),
        )
        linking_store = InMemoryLinkingCodeStore()
        reply_client = InMemoryReplyClient()
        event = {
            "replyToken": "reply-token-1",
            "source": {"userId": "u-1"},
            "message": {"type": "text", "text": "壁掛け型2.2kW分解洗浄実施"},
        }

        result = process_message_event(
            event, FixtureLlmClient("G1_basic"), reply_client,
            profile_store, linking_store, datetime(2026, 8, 23, tzinfo=timezone.utc),
        )

        self.assertTrue(result.handled)
        self.assertFalse(result.linked_now)
        self.assertIn("作業完了報告メッセージの下書き", result.reply_text)

    def test_unlinked_user_with_matching_code_links_successfully(self):
        from datetime import datetime, timezone

        profile_store = InMemoryUserProfileStore()
        linking_store = InMemoryLinkingCodeStore()
        self._issue_pending_link(linking_store, code="AB12CD")
        reply_client = InMemoryReplyClient()
        event = {
            "replyToken": "reply-token-2",
            "source": {"userId": "u-2"},
            "message": {"type": "text", "text": "ab12cd"},
        }

        result = process_message_event(
            event, FixtureLlmClient("G1_basic"), reply_client,
            profile_store, linking_store, datetime(2026, 8, 23, 1, 0, tzinfo=timezone.utc),
        )

        self.assertTrue(result.handled)
        self.assertTrue(result.linked_now)
        self.assertEqual(result.reply_text, LINKING_SUCCESS_MESSAGE)
        self.assertTrue(profile_store.exists("u-2"))
        self.assertIsNone(linking_store.get("AB12CD"))

    def test_unlinked_user_with_expired_code_gets_linking_required_message(self):
        from datetime import datetime, timezone

        profile_store = InMemoryUserProfileStore()
        linking_store = InMemoryLinkingCodeStore()
        self._issue_pending_link(
            linking_store, code="AB12CD",
            now=datetime(2026, 8, 20, tzinfo=timezone.utc),
        )
        reply_client = InMemoryReplyClient()
        event = {
            "replyToken": "reply-token-3",
            "source": {"userId": "u-3"},
            "message": {"type": "text", "text": "AB12CD"},
        }

        result = process_message_event(
            event, FixtureLlmClient("G1_basic"), reply_client,
            profile_store, linking_store, datetime(2026, 8, 23, tzinfo=timezone.utc),
        )

        self.assertTrue(result.handled)
        self.assertFalse(result.linked_now)
        self.assertEqual(result.reply_text, LINKING_REQUIRED_MESSAGE)
        self.assertFalse(profile_store.exists("u-3"))

    def test_unlinked_user_sending_ordinary_memo_is_not_routed_to_memo_flow(self):
        from datetime import datetime, timezone

        profile_store = InMemoryUserProfileStore()
        linking_store = InMemoryLinkingCodeStore()
        reply_client = InMemoryReplyClient()
        event = {
            "replyToken": "reply-token-4",
            "source": {"userId": "u-4"},
            "message": {"type": "text", "text": "壁掛け型2.2kW分解洗浄実施"},
        }

        result = process_message_event(
            event, FixtureLlmClient("G1_basic"), reply_client,
            profile_store, linking_store, datetime(2026, 8, 23, tzinfo=timezone.utc),
        )

        self.assertTrue(result.handled)
        self.assertEqual(result.reply_text, LINKING_REQUIRED_MESSAGE)
        self.assertFalse(profile_store.exists("u-4"))

    def test_image_only_event_is_not_handled(self):
        from datetime import datetime, timezone

        profile_store = InMemoryUserProfileStore()
        linking_store = InMemoryLinkingCodeStore()
        reply_client = InMemoryReplyClient()
        event = {"replyToken": "reply-token-5", "source": {"userId": "u-5"}, "message": {"type": "image"}}

        result = process_message_event(
            event, FixtureLlmClient("G1_basic"), reply_client,
            profile_store, linking_store, datetime(2026, 8, 23, tzinfo=timezone.utc),
        )

        self.assertFalse(result.handled)

    def test_missing_user_id_gets_linking_required_message(self):
        from datetime import datetime, timezone

        profile_store = InMemoryUserProfileStore()
        linking_store = InMemoryLinkingCodeStore()
        reply_client = InMemoryReplyClient()
        event = {
            "replyToken": "reply-token-6", "source": {},
            "message": {"type": "text", "text": "AB12CD"},
        }

        result = process_message_event(
            event, FixtureLlmClient("G1_basic"), reply_client,
            profile_store, linking_store, datetime(2026, 8, 23, tzinfo=timezone.utc),
        )

        self.assertTrue(result.handled)
        self.assertEqual(result.reply_text, LINKING_REQUIRED_MESSAGE)


class DispatchWebhookEventsTest(unittest.TestCase):
    """dispatch_webhook_events()のテスト(フェーズ111・112・113で実装した3つのイベント処理
    関数を実際のevents配列から呼び分ける入口)。"""

    def _linked_profile_store(self):
        from datetime import datetime, timezone

        profile_store = InMemoryUserProfileStore()
        profile_store.save(
            "u-1",
            UserProfile(
                business_name="テストクリーニング", business_type="独立系",
                email="owner@example.com", linked_at=datetime(2026, 8, 20, tzinfo=timezone.utc),
            ),
        )
        return profile_store

    def test_follow_event_is_routed_to_process_follow_event(self):
        reply_client = InMemoryReplyClient()
        events = [{"type": "follow", "replyToken": "rt-1", "source": {"userId": "u-1"}}]

        result = dispatch_webhook_events(events, reply_client=reply_client)

        self.assertEqual(len(result.follow_results), 1)
        self.assertTrue(result.follow_results[0].handled)
        self.assertEqual(len(reply_client.sent), 1)

    def test_follow_event_not_processed_without_reply_client(self):
        events = [{"type": "follow", "replyToken": "rt-1", "source": {"userId": "u-1"}}]

        result = dispatch_webhook_events(events)

        self.assertEqual(result.follow_results, [])

    def test_unfollow_event_is_routed_to_process_unfollow_event(self):
        events = [{"type": "unfollow", "source": {"userId": "u-1"}}]

        result = dispatch_webhook_events(events)

        self.assertEqual(len(result.unfollow_results), 1)
        self.assertTrue(result.unfollow_results[0].handled)

    def test_unfollow_event_wires_profile_store_through_to_is_following(self):
        # blocked-but-billing-detection-design.md(フェーズ167)。
        # dispatch_webhook_events()経由でもis_followingの更新が実際に届くことの確認
        # (フェーズ158〜160・フェーズ167自身のProcessUnfollowEventTestと同種の結線テスト)。
        from datetime import datetime, timezone

        profile_store = InMemoryUserProfileStore()
        profile_store.save(
            "u-1",
            UserProfile(
                business_name="テストクリーニング", business_type="独立系",
                email="owner@example.com", linked_at=datetime(2026, 8, 20, tzinfo=timezone.utc),
                current_plan_id="スタンダード",
            ),
        )
        events = [{"type": "unfollow", "source": {"userId": "u-1"}}]

        result = dispatch_webhook_events(events, profile_store=profile_store)

        self.assertTrue(result.unfollow_results[0].handled)
        self.assertFalse(profile_store.get_is_following("u-1"))

    def test_message_event_for_linked_user_is_routed_to_memo_flow(self):
        from datetime import datetime, timezone

        reply_client = InMemoryReplyClient()
        events = [{
            "replyToken": "rt-2",
            "type": "message",
            "source": {"userId": "u-1"},
            "message": {"type": "text", "text": "壁掛け型2.2kW分解洗浄実施"},
        }]

        result = dispatch_webhook_events(
            events,
            reply_client=reply_client,
            llm_call=FixtureLlmClient("G1_basic"),
            profile_store=self._linked_profile_store(),
            linking_store=InMemoryLinkingCodeStore(),
            now=datetime(2026, 8, 23, tzinfo=timezone.utc),
        )

        self.assertEqual(len(result.message_results), 1)
        self.assertIn("作業完了報告メッセージの下書き", result.message_results[0].reply_text)

    def test_message_event_not_processed_without_linking_store(self):
        from datetime import datetime, timezone

        events = [{
            "replyToken": "rt-3",
            "type": "message",
            "source": {"userId": "u-1"},
            "message": {"type": "text", "text": "壁掛け型2.2kW分解洗浄実施"},
        }]

        result = dispatch_webhook_events(
            events,
            reply_client=InMemoryReplyClient(),
            llm_call=FixtureLlmClient("G1_basic"),
            profile_store=self._linked_profile_store(),
            now=datetime(2026, 8, 23, tzinfo=timezone.utc),
        )

        self.assertEqual(result.message_results, [])

    def test_message_event_not_processed_without_now(self):
        events = [{
            "replyToken": "rt-4",
            "type": "message",
            "source": {"userId": "u-1"},
            "message": {"type": "text", "text": "壁掛け型2.2kW分解洗浄実施"},
        }]

        result = dispatch_webhook_events(
            events,
            reply_client=InMemoryReplyClient(),
            llm_call=FixtureLlmClient("G1_basic"),
            profile_store=self._linked_profile_store(),
            linking_store=InMemoryLinkingCodeStore(),
        )

        self.assertEqual(result.message_results, [])

    def test_unknown_event_type_is_recorded_in_ignored_types(self):
        events = [{"type": "join"}, {"type": "beacon"}]

        result = dispatch_webhook_events(events)

        self.assertEqual(result.ignored_types, ["join", "beacon"])

    def test_mixed_events_are_routed_independently(self):
        reply_client = InMemoryReplyClient()
        events = [
            {"type": "follow", "replyToken": "rt-5", "source": {"userId": "u-2"}},
            {"type": "unfollow", "source": {"userId": "u-3"}},
            {"type": "join"},
        ]

        result = dispatch_webhook_events(events, reply_client=reply_client)

        self.assertEqual(len(result.follow_results), 1)
        self.assertEqual(len(result.unfollow_results), 1)
        self.assertEqual(result.ignored_types, ["join"])
        self.assertEqual(result.message_results, [])
        self.assertEqual(result.postback_results, [])

    def test_postback_event_is_routed_to_process_postback_event(self):
        reply_client = InMemoryReplyClient()
        checkout_session_client = InMemoryCheckoutSessionClient()
        events = [{
            "type": "postback",
            "replyToken": "rt-6",
            "source": {"userId": "u-1"},
            "postback": {"data": START_CHECKOUT_POSTBACK_DATA},
        }]

        result = dispatch_webhook_events(
            events,
            reply_client=reply_client,
            profile_store=self._linked_profile_store(),
            checkout_session_client=checkout_session_client,
        )

        self.assertEqual(len(result.postback_results), 1)
        self.assertTrue(result.postback_results[0].handled)
        self.assertEqual(len(checkout_session_client.calls), 1)

    def test_postback_event_forwards_portal_link_provider_for_payment_method_update(self):
        reply_client = InMemoryReplyClient()
        checkout_session_client = InMemoryCheckoutSessionClient()
        portal_link_provider = InMemoryPortalLinkProvider(url="https://billing.stripe.com/p/session/xyz")
        events = [{
            "type": "postback",
            "replyToken": "rt-12",
            "source": {"userId": "u-1"},
            "postback": {"data": UPDATE_PAYMENT_METHOD_POSTBACK_DATA},
        }]

        result = dispatch_webhook_events(
            events,
            reply_client=reply_client,
            profile_store=self._linked_profile_store(),
            checkout_session_client=checkout_session_client,
            portal_link_provider=portal_link_provider,
        )

        self.assertEqual(len(result.postback_results), 1)
        self.assertTrue(result.postback_results[0].handled)
        self.assertEqual(
            result.postback_results[0].checkout_url, "https://billing.stripe.com/p/session/xyz",
        )

    def test_postback_event_not_processed_without_checkout_session_client(self):
        events = [{
            "type": "postback",
            "replyToken": "rt-7",
            "source": {"userId": "u-1"},
            "postback": {"data": START_CHECKOUT_POSTBACK_DATA},
        }]

        result = dispatch_webhook_events(
            events, reply_client=InMemoryReplyClient(), profile_store=self._linked_profile_store(),
        )

        self.assertEqual(result.postback_results, [])
        self.assertEqual(result.ignored_types, [])


class DispatchWebhookEventsPlanFromProfileWiringTest(unittest.TestCase):
    """フェーズ162: dispatch_webhook_events()(Webhookのevents配列を受け取る入口)経由で
    messageイベントを処理した場合にも、profile.current_plan_idが月間生成回数の上限判定に
    実際に反映されることを確認する結線テスト(単体テストはProcessMemoEventPlanFromProfileTest
    に既にあるが、フェーズ158・159・160と同種の「単体テストはあるが結線テストが無い」観点の
    抜けを未然に防ぐため、dispatch層を経由した経路も確認する)。"""

    def test_message_event_dispatch_reflects_synced_plan_limit(self):
        from datetime import datetime, timezone

        profile_store = InMemoryUserProfileStore()
        profile_store.save(
            "u-1",
            UserProfile(
                business_name="テストクリーニング", business_type="独立系",
                email="owner@example.com", linked_at=datetime(2026, 8, 20, tzinfo=timezone.utc),
                trial_start_at=datetime(2026, 8, 21, tzinfo=timezone.utc),
                current_plan_id="繁忙期対応", upgraded_at=datetime(2026, 8, 22, tzinfo=timezone.utc),
            ),
        )
        usage_counter = InMemoryUsageCounter()
        for _ in range(144):
            usage_counter.increment("u-1", "2026-08")

        events = [{
            "replyToken": "rt-plan-wiring",
            "type": "message",
            "source": {"userId": "u-1"},
            "message": {"type": "text", "text": "壁掛け型2.2kW分解洗浄実施"},
        }]

        result = dispatch_webhook_events(
            events,
            reply_client=InMemoryReplyClient(),
            llm_call=FixtureLlmClient("G1_basic"),
            profile_store=profile_store,
            linking_store=InMemoryLinkingCodeStore(),
            usage_counter=usage_counter,
            plan="スモール",  # current_plan_id(繁忙期対応)が優先され無視されるはずの値
            month="2026-08",
            now=datetime(2026, 8, 23, tzinfo=timezone.utc),
        )

        reply_text = result.message_results[0].reply_text
        # 繁忙期対応(150回・40円)の「残り5回」文言が出ること、かつスモールの60円ではない
        # ことの両方で、current_plan_idがdispatch層経由でも実際に使われたことを確認する。
        self.assertIn("残り5回です", reply_text)
        self.assertIn("40円", reply_text)
        self.assertNotIn("60円", reply_text)


class ValidateLlmOutputTest(unittest.TestCase):
    def test_all_fixture_cases_pass_validation(self):
        for case_id, instance in TEST_CASES.items():
            with self.subTest(case=case_id):
                self.assertEqual(validate_llm_output(instance), [])

    def test_format_reply_text_raises_for_unknown_status(self):
        with self.assertRaises(ValueError):
            format_reply_text({"status": "unexpected_status"})

    def test_out_of_scope_message_over_line_limit_is_detected(self):
        """フェーズ360の回帰テスト。フェーズ359でcheck_message_length_within_line_limit()を
        out_of_scope_message等の4フィールドにも拡張したが、validate_llm_output()側が
        run_all_checksの呼び出しをstatus=="generated"限定のままにしていたため、
        status=out_of_scope等では拡張したチェックが一度も実行されないdead codeになっていた
        (character-limit-fallback-design.md参照)。本テストはこの回帰を防ぐ。"""
        instance = dict(TEST_CASES["OOS1_reservation_question"])
        instance["out_of_scope_message"] = "あ" * (LINE_TEXT_MESSAGE_CHAR_LIMIT + 1)

        errors = validate_llm_output(instance)

        self.assertTrue(
            any("out_of_scope_message" in e and "LINE_LENGTH_LIMIT_EXCEEDED" in e for e in errors),
            errors,
        )

    def test_soft_length_threshold_exceeded_logs_warning_without_blocking(self):
        """character-limit-fallback-design.md「残課題」(ソフト閾値)対応・フェーズ439。
        ハード上限未満・ソフト閾値超過の場合、警告ログは出るがvalidate_llm_output()の
        戻り値(errors)には混ざらない(送信は通常通り行われる)ことを確認する。"""
        instance = copy.deepcopy(TEST_CASES["G1_basic"])
        original_body = instance["completion_report"]["body"]
        padding = "あ" * (LINE_TEXT_MESSAGE_SOFT_LENGTH_THRESHOLD + 1 - len(original_body))
        instance["completion_report"]["body"] = original_body + padding
        self.assertGreater(
            len(instance["completion_report"]["body"]), LINE_TEXT_MESSAGE_SOFT_LENGTH_THRESHOLD
        )
        self.assertLess(len(instance["completion_report"]["body"]), LINE_TEXT_MESSAGE_CHAR_LIMIT)

        with self.assertLogs("cloud_function_webhook", level="WARNING") as captured:
            errors = validate_llm_output(instance)

        self.assertEqual(errors, [])
        self.assertTrue(
            any("soft length threshold" in m for m in captured.output),
            captured.output,
        )

    def test_body_within_soft_threshold_logs_no_warning(self):
        instance = copy.deepcopy(TEST_CASES["G1_basic"])
        with self.assertRaises(AssertionError):
            # assertLogsは対象ロガーで何も記録されなければAssertionErrorを送出する
            # (python3 -I -m unittestで確認済みの標準挙動)。
            with self.assertLogs("cloud_function_webhook", level="WARNING"):
                validate_llm_output(instance)


class VerifyLineSignatureTest(unittest.TestCase):
    """verify_line_signature()のテスト(webhook-http-entry-point-design.md 1節、フェーズ115)。"""

    CHANNEL_SECRET = "test-channel-secret"

    def _signature_for(self, body: bytes) -> str:
        import base64
        import hashlib
        import hmac

        digest = hmac.new(self.CHANNEL_SECRET.encode("utf-8"), body, hashlib.sha256).digest()
        return base64.b64encode(digest).decode("utf-8")

    def test_correct_signature_is_accepted(self):
        body = b'{"events": []}'
        self.assertTrue(verify_line_signature(body, self._signature_for(body), self.CHANNEL_SECRET))

    def test_incorrect_signature_is_rejected(self):
        body = b'{"events": []}'
        self.assertFalse(verify_line_signature(body, "invalid-signature==", self.CHANNEL_SECRET))

    def test_missing_signature_header_is_rejected(self):
        body = b'{"events": []}'
        self.assertFalse(verify_line_signature(body, None, self.CHANNEL_SECRET))


class ReceiveWebhookTest(unittest.TestCase):
    """receive_webhook()のテスト(webhook-http-entry-point-design.md 2節、フェーズ115)。"""

    CHANNEL_SECRET = "test-channel-secret"

    def _signature_for(self, body: bytes) -> str:
        import base64
        import hashlib
        import hmac

        digest = hmac.new(self.CHANNEL_SECRET.encode("utf-8"), body, hashlib.sha256).digest()
        return base64.b64encode(digest).decode("utf-8")

    def test_invalid_signature_returns_401_without_dispatching(self):
        reply_client = InMemoryReplyClient()
        body = b'{"events": [{"type": "follow", "replyToken": "rt-1", "source": {"userId": "u-1"}}]}'

        result = receive_webhook(body, "wrong-signature==", self.CHANNEL_SECRET, reply_client=reply_client)

        self.assertEqual(result.status_code, 401)
        self.assertEqual(result.error, "invalid_signature")
        self.assertIsNone(result.dispatch_result)
        self.assertEqual(reply_client.sent, [])

    def test_invalid_json_body_returns_400(self):
        body = b"{not valid json"

        result = receive_webhook(body, self._signature_for(body), self.CHANNEL_SECRET)

        self.assertEqual(result.status_code, 400)
        self.assertEqual(result.error, "invalid_json")

    def test_missing_events_key_returns_400(self):
        body = b'{"foo": "bar"}'

        result = receive_webhook(body, self._signature_for(body), self.CHANNEL_SECRET)

        self.assertEqual(result.status_code, 400)
        self.assertEqual(result.error, "missing_events")

    def test_valid_follow_event_request_returns_200_with_dispatch_result(self):
        reply_client = InMemoryReplyClient()
        body = b'{"events": [{"type": "follow", "replyToken": "rt-1", "source": {"userId": "u-1"}}]}'

        result = receive_webhook(
            body, self._signature_for(body), self.CHANNEL_SECRET, reply_client=reply_client,
        )

        self.assertEqual(result.status_code, 200)
        self.assertIsNone(result.error)
        self.assertEqual(len(result.dispatch_result.follow_results), 1)
        self.assertEqual(len(reply_client.sent), 1)


class _StubFlaskRequest:
    """functions_frameworkが渡すFlask Requestインターフェースの必要最小限のスタブ。
    本物のflask.Request/functions_frameworkはインストールせず、`get_data()`・
    `headers.get(...)`という同じインターフェースだけを再現する
    (course-set-pashaのtest_cloud_function_webhook.pyと同じ構成)。"""

    def __init__(self, body: bytes, headers: dict):
        self._body = body
        self.headers = headers

    def get_data(self) -> bytes:
        return self._body


class MainEntryPointTest(unittest.TestCase):
    """main()(functions_frameworkエントリポイント)のテスト(フェーズ116)。

    webhook-http-entry-point-design.md「残課題」だった、実リクエストオブジェクトからの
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
        # 現時点(オーナー承認待ち)ではLINE/LLM/連携コード等は未接続のまま(webhook_event_
        # id_store・profile_storeの2つのみ、フェーズ452・453からそれぞれInMemoryLine
        # WebhookEventIdStore・InMemoryUserProfileStoreを既定で含む)だが、receive_
        # webhook()にそのまま**kwargsとして渡せる(dispatch_webhook_events()側のNone
        # 未接続時フォールバックにより例外を起こさない)ことを確認する。
        os.environ.pop(FIRESTORE_ENABLED_ENV_VAR, None)
        deps = get_runtime_dependencies()
        self.assertEqual(set(deps.keys()), {"webhook_event_id_store", "profile_store"})
        self.assertIsInstance(deps["webhook_event_id_store"], InMemoryLineWebhookEventIdStore)
        self.assertIsInstance(deps["profile_store"], InMemoryUserProfileStore)
        body = json.dumps({"events": [{"type": "unfollow"}]}).encode("utf-8")

        result = receive_webhook(body, self._signed(body), self.SECRET, **deps)

        self.assertEqual(result.status_code, 200)


class GetLineWebhookEventIdStoreRuntimeDependencyTest(unittest.TestCase):
    """get_line_webhook_event_id_store_runtime_dependency()(フェーズ452)の挙動を検証する。
    budget_cap_auto_disable.pyのGetBudgetCapAutoDisableRuntimeDependenciesTestと同じ構成。"""

    def tearDown(self):
        os.environ.pop(FIRESTORE_ENABLED_ENV_VAR, None)
        os.environ.pop(GCP_PROJECT_NAME_ENV_VAR, None)

    def test_falls_back_to_in_memory_when_flag_unset(self):
        os.environ.pop(FIRESTORE_ENABLED_ENV_VAR, None)
        with mock.patch.dict(os.environ, {GCP_PROJECT_NAME_ENV_VAR: "projects/p"}, clear=False):
            store = get_line_webhook_event_id_store_runtime_dependency()
        self.assertIsInstance(store, InMemoryLineWebhookEventIdStore)

    def test_falls_back_to_in_memory_when_project_name_unset_even_if_flag_enabled(self):
        # AIRCON_PASHA_GCP_PROJECT_NAME未設定時はFirestoreへ切り替えない(安全側:
        # budget_cap_auto_disable.pyの同種フォールバックと同じ判断)。
        with mock.patch.dict(os.environ, {FIRESTORE_ENABLED_ENV_VAR: "1"}, clear=False):
            os.environ.pop(GCP_PROJECT_NAME_ENV_VAR, None)
            store = get_line_webhook_event_id_store_runtime_dependency()
        self.assertIsInstance(store, InMemoryLineWebhookEventIdStore)

    def test_returns_firestore_store_when_flag_enabled_and_project_name_set(self):
        from firestore_line_webhook_event_id_adapter import (
            FirestoreLineWebhookEventIdStore,
        )

        fake_client = mock.Mock()
        fake_firestore_module = types.ModuleType("google.cloud.firestore")
        fake_firestore_module.Client = lambda project: fake_client
        fake_cloud_pkg = types.ModuleType("google.cloud")
        fake_cloud_pkg.firestore = fake_firestore_module
        with mock.patch.dict(
            sys.modules,
            {"google.cloud": fake_cloud_pkg, "google.cloud.firestore": fake_firestore_module},
        ), mock.patch.dict(
            os.environ,
            {FIRESTORE_ENABLED_ENV_VAR: "1", GCP_PROJECT_NAME_ENV_VAR: "projects/p"},
            clear=False,
        ):
            store = get_line_webhook_event_id_store_runtime_dependency()
        self.assertIsInstance(store, FirestoreLineWebhookEventIdStore)
        self.assertIs(store._collection, fake_client.collection.return_value)
        fake_client.collection.assert_called_once_with("line_webhook_event_ids")


class GetUserProfileStoreRuntimeDependencyTest(unittest.TestCase):
    """get_user_profile_store_runtime_dependency()(フェーズ453)の挙動を検証する。
    GetLineWebhookEventIdStoreRuntimeDependencyTestと同じ構成(環境変数を共有するため
    テストパターンも同一)。"""

    def tearDown(self):
        os.environ.pop(FIRESTORE_ENABLED_ENV_VAR, None)
        os.environ.pop(GCP_PROJECT_NAME_ENV_VAR, None)

    def test_falls_back_to_in_memory_when_flag_unset(self):
        os.environ.pop(FIRESTORE_ENABLED_ENV_VAR, None)
        with mock.patch.dict(os.environ, {GCP_PROJECT_NAME_ENV_VAR: "projects/p"}, clear=False):
            store = get_user_profile_store_runtime_dependency()
        self.assertIsInstance(store, InMemoryUserProfileStore)

    def test_falls_back_to_in_memory_when_project_name_unset_even_if_flag_enabled(self):
        with mock.patch.dict(os.environ, {FIRESTORE_ENABLED_ENV_VAR: "1"}, clear=False):
            os.environ.pop(GCP_PROJECT_NAME_ENV_VAR, None)
            store = get_user_profile_store_runtime_dependency()
        self.assertIsInstance(store, InMemoryUserProfileStore)

    def test_returns_firestore_store_when_flag_enabled_and_project_name_set(self):
        from firestore_user_profile_adapter import FirestoreUserProfileStore

        fake_client = mock.Mock()
        fake_firestore_module = types.ModuleType("google.cloud.firestore")
        fake_firestore_module.Client = lambda project: fake_client
        fake_cloud_pkg = types.ModuleType("google.cloud")
        fake_cloud_pkg.firestore = fake_firestore_module
        with mock.patch.dict(
            sys.modules,
            {"google.cloud": fake_cloud_pkg, "google.cloud.firestore": fake_firestore_module},
        ), mock.patch.dict(
            os.environ,
            {FIRESTORE_ENABLED_ENV_VAR: "1", GCP_PROJECT_NAME_ENV_VAR: "projects/p"},
            clear=False,
        ):
            store = get_user_profile_store_runtime_dependency()
        self.assertIsInstance(store, FirestoreUserProfileStore)
        self.assertIs(store._profiles, fake_client.collection.return_value)
        fake_client.collection.assert_any_call("user_profile")


class PaymentSuspensionSchedulerToPaymentSuspendedWiringTest(unittest.TestCase):
    """payment_suspension_scheduler.send_payment_suspensions()が書き込む
    payment_suspended_atと、cloud_function_webhook._is_payment_suspended()が読む
    payment_suspended_atが、実際に同一のInMemoryUserProfileStore経由で一気通貫で
    つながることを確認する(payment-failure-dunning-design.md 6節・README.mdフェーズ145)。

    フェーズ145でpayment_suspension_scheduler.pyが実装されて以降、_is_payment_suspended()
    直前のコメントは「スケジューラ自体は次回以降の課題として未実装」のまま更新されておらず、
    かつtest_payment_suspension_scheduler.pyのSendPaymentSuspensionsTestはローカル定義の
    スタブストアを使っていたため、両モジュールが本物のUserProfileStoreProtocol実装を介して
    連携することを確認するテストがどちらにも存在しなかった(フェーズ149のstripe_webhook.py・
    フェーズ153のtrial_end_scheduler.pyと同種の配線漏れ観点の抜け)。"""

    def test_scheduler_suspension_causes_next_memo_to_be_payment_suspended(self):
        from datetime import datetime, timedelta, timezone

        from payment_suspension_scheduler import (
            InMemoryLinePushClient,
            PaymentSuspensionUserState,
            send_payment_suspensions,
        )

        now = datetime(2026, 8, 30, 4, 0, 0, tzinfo=timezone.utc)
        profile_store = InMemoryUserProfileStore()
        profile_store.save(
            "u-1",
            UserProfile(
                business_name="テストエアコン工事店", business_type="独立系",
                email="owner@example.com", linked_at=datetime(2026, 8, 1, tzinfo=timezone.utc),
                payment_failure_detected_at=now - timedelta(days=7),
            ),
        )

        # design 6節の抽出条件(猶予期間7日経過)により送信対象となり、payment_suspended_atが
        # 書き込まれる。
        send_result = send_payment_suspensions(
            [PaymentSuspensionUserState(user_id="u-1", payment_failure_detected_at=now - timedelta(days=7))],
            now, profile_store, InMemoryLinePushClient(),
        )
        self.assertEqual(send_result.suspended, ["u-1"])
        self.assertIsNotNone(profile_store.get("u-1").payment_suspended_at)

        # 同じprofile_storeを使ってprocess_memo_event()を呼ぶと、書き込まれたpayment_suspended_at
        # により制限モード応答となり、LLM呼び出しは行われない。
        reply_client = InMemoryReplyClient()
        result = process_memo_event(
            _make_event(user_id="u-1"), _MustNotBeCalledLlmClient(), reply_client,
            profile_store=profile_store,
        )

        self.assertTrue(result.payment_suspended)
        self.assertEqual(result.reply_text, PAYMENT_SUSPENDED_MESSAGE)

    def test_not_yet_due_user_scheduler_run_leaves_memo_unsuspended(self):
        from datetime import datetime, timedelta, timezone

        from payment_suspension_scheduler import (
            InMemoryLinePushClient,
            PaymentSuspensionUserState,
            send_payment_suspensions,
        )

        now = datetime(2026, 8, 30, 4, 0, 0, tzinfo=timezone.utc)
        profile_store = InMemoryUserProfileStore()
        profile_store.save(
            "u-1",
            UserProfile(
                business_name="テストエアコン工事店", business_type="独立系",
                email="owner@example.com", linked_at=datetime(2026, 8, 1, tzinfo=timezone.utc),
                payment_failure_detected_at=now - timedelta(days=6),  # まだ7日未満
            ),
        )

        send_result = send_payment_suspensions(
            [PaymentSuspensionUserState(user_id="u-1", payment_failure_detected_at=now - timedelta(days=6))],
            now, profile_store, InMemoryLinePushClient(),
        )
        self.assertEqual(send_result.suspended, [])
        self.assertIsNone(profile_store.get("u-1").payment_suspended_at)

        reply_client = InMemoryReplyClient()
        result = process_memo_event(
            _make_event(user_id="u-1"), FixtureLlmClient("G1_basic"), reply_client,
            profile_store=profile_store,
        )

        self.assertFalse(result.payment_suspended)


class ProcessMemoEventOwnerFaqCommandTest(unittest.TestCase):
    """process_memo_event()からの「FAQ」「Q1」〜「Q7」コマンド応答の検証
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
            _make_event(text="Q6"), _MustNotBeCalledLlmClient(), reply_client,
        )

        self.assertTrue(result.handled)
        self.assertEqual(result.owner_faq_action, "Q6")
        self.assertEqual(result.reply_text, render_owner_faq_answer_message("Q6"))

    def test_faq_command_does_not_increment_monthly_count(self):
        usage_counter = InMemoryUsageCounter()
        reply_client = InMemoryReplyClient()

        process_memo_event(
            _make_event(text="FAQ", user_id="u-1"), _MustNotBeCalledLlmClient(), reply_client,
            usage_counter=usage_counter, plan="スタンダード", month="2026-08",
        )

        self.assertEqual(usage_counter.get_count("u-1", "2026-08"), 0)

    def test_unrelated_text_falls_through_to_normal_generation_flow(self):
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(text="壁掛け型2.2kW、フィルター・熱交換器・送風ファンまで分解洗浄"),
            FixtureLlmClient("G1_basic"), reply_client,
        )

        self.assertIsNone(result.owner_faq_action)

    def test_faq_command_takes_precedence_over_generation_paused(self):
        from datetime import datetime, timezone

        profile_store = InMemoryUserProfileStore()
        profile_store.save(
            "u-1",
            UserProfile(
                business_name="テストエアコン工事店", business_type="独立系",
                email="owner@example.com", linked_at=datetime(2026, 8, 1, tzinfo=timezone.utc),
            ),
        )
        profile_store.set_trial_end_notified_at("u-1", datetime(2026, 8, 20, 5, 0, 0, tzinfo=timezone.utc))
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(text="FAQ", user_id="u-1"), _MustNotBeCalledLlmClient(), reply_client,
            profile_store=profile_store,
        )

        self.assertEqual(result.owner_faq_action, "menu")
        self.assertFalse(result.generation_paused)


class _FixedIntentClassifier:
    """常に固定の分類値を返すスタブ(chatbot-intent-router-webhook-wiring-design.md準拠、
    course-set-pashaの_FixedIntentClassifierと同じ位置づけ)。"""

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
    (chatbot-intent-router-webhook-wiring-design.md、フェーズ260。course-set-pashaの
    ChatbotIntentRouterWiringTest・フェーズ244相当を本venture向けに移植)。"""

    def test_without_intent_classifier_existing_behavior_is_unchanged(self):
        reply_client = InMemoryReplyClient()

        result = process_memo_event(_make_event(), FixtureLlmClient("G1_basic"), reply_client)

        self.assertIsNone(result.chatbot_intent)
        self.assertEqual(result.reply_text, format_reply_text(TEST_CASES["G1_basic"]))

    def test_faq_guidance_candidate_returns_faq_guidance_without_calling_llm(self):
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(text="料金プランを教えて"), _MustNotBeCalledLlmClient(), reply_client,
            intent_classifier=_FixedIntentClassifier("faq_guidance_candidate"),
        )

        self.assertTrue(result.handled)
        self.assertTrue(result.reply_sent)
        self.assertEqual(result.chatbot_intent, "faq_guidance_candidate")
        self.assertEqual(result.reply_text, render_faq_guidance_message())

    def test_faq_guidance_candidate_does_not_increment_monthly_count(self):
        usage_counter = InMemoryUsageCounter()
        reply_client = InMemoryReplyClient()

        process_memo_event(
            _make_event(text="料金プランを教えて", user_id="u-1"), _MustNotBeCalledLlmClient(),
            reply_client, usage_counter=usage_counter, plan="スタンダード", month="2026-08",
            intent_classifier=_FixedIntentClassifier("faq_guidance_candidate"),
        )

        self.assertEqual(usage_counter.get_count("u-1", "2026-08"), 0)

    def test_other_needs_human_notifies_owner_and_returns_customer_reply(self):
        from trial_end_scheduler import InMemoryLinePushClient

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
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(text="なんかいつもと違う気がする", user_id="u-1"), _MustNotBeCalledLlmClient(),
            reply_client, intent_classifier=_FixedIntentClassifier("other_needs_human"),
        )

        self.assertTrue(result.reply_sent)
        self.assertEqual(result.reply_text, OTHER_NEEDS_HUMAN_CUSTOMER_REPLY_TEXT)

    def test_completion_report_request_falls_through_and_appends_faq_followup_hint(self):
        reply_client = InMemoryReplyClient()
        classifier = _FixedIntentClassifier("completion_report_request")

        result = process_memo_event(
            _make_event(text="壁掛け型2.2kW、フィルター・熱交換器・送風ファンまで分解洗浄"),
            FixtureLlmClient("G1_basic"), reply_client, intent_classifier=classifier,
        )

        self.assertEqual(result.chatbot_intent, "completion_report_request")
        self.assertEqual(
            classifier.calls, ["壁掛け型2.2kW、フィルター・熱交換器・送風ファンまで分解洗浄"],
        )
        self.assertEqual(
            result.reply_text,
            f"{format_reply_text(TEST_CASES['G1_basic'])}\n\n他にご質問がありましたら「FAQ」とお送りください。",
        )

    def test_completion_report_request_does_not_append_hint_for_non_generated_status(self):
        reply_client = InMemoryReplyClient()

        result = process_memo_event(
            _make_event(text="こんにちは"), FixtureLlmClient("OOS1_reservation_question"), reply_client,
            intent_classifier=_FixedIntentClassifier("completion_report_request"),
        )

        self.assertFalse(result.reply_text.endswith("他にご質問がありましたら「FAQ」とお送りください。"))

    def test_intent_classification_retries_once_then_succeeds(self):
        reply_client = InMemoryReplyClient()
        classifier = _FlakyOnceIntentClassifier("faq_guidance_candidate")

        result = process_memo_event(
            _make_event(text="料金プランを教えて"), _MustNotBeCalledLlmClient(), reply_client,
            intent_classifier=classifier,
        )

        self.assertEqual(classifier.calls, 2)
        self.assertEqual(result.chatbot_intent, "faq_guidance_candidate")
        self.assertEqual(result.reply_text, render_faq_guidance_message())

    def test_intent_classification_falls_through_to_generation_after_retry_fails(self):
        reply_client = InMemoryReplyClient()
        classifier = _AlwaysFailingIntentClassifier()

        result = process_memo_event(
            _make_event(text="壁掛け型2.2kW、フィルター・熱交換器・送風ファンまで分解洗浄"),
            FixtureLlmClient("G1_basic"), reply_client, intent_classifier=classifier,
        )

        self.assertEqual(classifier.calls, 2)
        self.assertIsNone(result.chatbot_intent)
        self.assertEqual(result.reply_text, format_reply_text(TEST_CASES["G1_basic"]))
        self.assertFalse(result.reply_text.endswith("他にご質問がありましたら「FAQ」とお送りください。"))

    def test_intent_classification_failure_emits_warning_log(self):
        reply_client = InMemoryReplyClient()
        classifier = _AlwaysFailingIntentClassifier()

        with self.assertLogs("cloud_function_webhook", level="WARNING") as captured:
            process_memo_event(
                _make_event(text="壁掛け型2.2kW、フィルター・熱交換器・送風ファンまで分解洗浄"),
                FixtureLlmClient("G1_basic"), reply_client, intent_classifier=classifier,
            )

        self.assertEqual(len(captured.records), 1)
        record = captured.records[0]
        self.assertEqual(record.event, "chatbot_intent_classification_failed")
        self.assertEqual(
            record.memo_length, len("壁掛け型2.2kW、フィルター・熱交換器・送風ファンまで分解洗浄"),
        )
        self.assertNotIn("壁掛け型", record.getMessage())


class DispatchWebhookEventsIntentClassifierWiringTest(unittest.TestCase):
    """dispatch_webhook_events()からintent_classifier/escalation_push_clientが
    process_message_event()経由でprocess_memo_event()まで素通しされることの検証
    (フェーズ260)。"""

    def test_intent_classifier_and_escalation_push_client_are_passed_through(self):
        from datetime import datetime, timezone
        from trial_end_scheduler import InMemoryLinePushClient

        profile_store = InMemoryUserProfileStore()
        profile_store.save(
            "u-1",
            UserProfile(
                business_name="テストエアコン工事店", business_type="独立系",
                email="owner@example.com", linked_at=datetime(2026, 8, 1, tzinfo=timezone.utc),
            ),
        )
        linking_store = InMemoryLinkingCodeStore()
        reply_client = InMemoryReplyClient()
        push_client = InMemoryLinePushClient()
        events = [
            {
                "type": "message",
                "replyToken": "rt-1",
                "source": {"userId": "u-1"},
                "message": {"type": "text", "text": "なんかいつもと違う気がする"},
            }
        ]

        result = dispatch_webhook_events(
            events, reply_client=reply_client, llm_call=_MustNotBeCalledLlmClient(),
            profile_store=profile_store, linking_store=linking_store,
            now=datetime(2026, 9, 25, 0, 0, 0, tzinfo=timezone.utc),
            intent_classifier=_FixedIntentClassifier("other_needs_human"),
            escalation_push_client=push_client,
        )

        self.assertEqual(len(result.message_results), 1)
        self.assertEqual(result.message_results[0].reply_text, OTHER_NEEDS_HUMAN_CUSTOMER_REPLY_TEXT)
        self.assertEqual(len(push_client.sent), 1)

    def test_without_intent_classifier_dispatch_behavior_is_unchanged(self):
        from datetime import datetime, timezone

        profile_store = InMemoryUserProfileStore()
        profile_store.save(
            "u-1",
            UserProfile(
                business_name="テストエアコン工事店", business_type="独立系",
                email="owner@example.com", linked_at=datetime(2026, 8, 1, tzinfo=timezone.utc),
            ),
        )
        # 初回生成セルフチェック案内(first-generation-self-check-design.md)を素通りさせ、
        # 本テストの主眼(intent_classifier未指定時の既存挙動不変)以外の差分を混入させない。
        profile_store.set_trial_start_at("u-1", datetime(2026, 8, 1, tzinfo=timezone.utc))
        linking_store = InMemoryLinkingCodeStore()
        reply_client = InMemoryReplyClient()
        events = [
            {
                "type": "message",
                "replyToken": "rt-1",
                "source": {"userId": "u-1"},
                "message": {
                    "type": "text",
                    "text": "壁掛け型2.2kW、フィルター・熱交換器・送風ファンまで分解洗浄",
                },
            }
        ]

        result = dispatch_webhook_events(
            events, reply_client=reply_client, llm_call=FixtureLlmClient("G1_basic"),
            profile_store=profile_store, linking_store=linking_store,
            now=datetime(2026, 9, 25, 0, 0, 0, tzinfo=timezone.utc),
        )

        self.assertEqual(len(result.message_results), 1)
        self.assertEqual(result.message_results[0].reply_text, format_reply_text(TEST_CASES["G1_basic"]))


class LineWebhookEventIdIdempotencyTest(unittest.TestCase):
    """LINE Webhook `webhookEventId`べき等性チェックのテスト
    (line-webhook-event-id-idempotency-design.md、kura-pashaフェーズ286・287の横展開)。"""

    def test_dispatch_skips_already_processed_webhook_event_id(self):
        store = InMemoryLineWebhookEventIdStore()
        store.mark_processed("wh_evt_1")
        reply_client = InMemoryReplyClient()
        events = [{
            "type": "follow", "replyToken": "rt-1", "source": {"userId": "u-1"},
            "webhookEventId": "wh_evt_1",
        }]

        result = dispatch_webhook_events(
            events, reply_client=reply_client, webhook_event_id_store=store,
        )

        self.assertEqual(result.follow_results, [])
        self.assertEqual(result.duplicate_webhook_event_ids, ["wh_evt_1"])
        self.assertEqual(reply_client.sent, [])

    def test_dispatch_marks_webhook_event_id_processed_after_handling(self):
        store = InMemoryLineWebhookEventIdStore()
        events = [{
            "type": "follow", "replyToken": "rt-1", "source": {"userId": "u-1"},
            "webhookEventId": "wh_evt_2",
        }]

        result = dispatch_webhook_events(
            events, reply_client=InMemoryReplyClient(), webhook_event_id_store=store,
        )

        self.assertEqual(len(result.follow_results), 1)
        self.assertTrue(store.has_processed("wh_evt_2"))

    def test_second_delivery_of_same_webhook_event_id_is_noop(self):
        # LINE Webhook再送シナリオの再現: 同一webhookEventIdのeventが2回のdispatch呼び出し
        # (=2回のHTTPリクエスト)にまたがって届いても、2回目はハンドラ呼び出し・返信の
        # いずれも行われない。
        store = InMemoryLineWebhookEventIdStore()
        reply_client = InMemoryReplyClient()
        event = {
            "type": "follow", "replyToken": "rt-1", "source": {"userId": "u-1"},
            "webhookEventId": "wh_evt_3",
        }

        dispatch_webhook_events([event], reply_client=reply_client, webhook_event_id_store=store)
        result_2 = dispatch_webhook_events(
            [event], reply_client=reply_client, webhook_event_id_store=store,
        )

        self.assertEqual(result_2.follow_results, [])
        self.assertEqual(result_2.duplicate_webhook_event_ids, ["wh_evt_3"])
        self.assertEqual(len(reply_client.sent), 1)

    def test_without_webhook_event_id_store_processes_every_time(self):
        # webhook_event_id_store未指定(デフォルトNone)時は、既存呼び出し経路への後方互換
        # として従来通りべき等性チェックなしで毎回処理する。
        reply_client = InMemoryReplyClient()
        event = {
            "type": "follow", "replyToken": "rt-1", "source": {"userId": "u-1"},
            "webhookEventId": "wh_evt_4",
        }

        for _ in range(2):
            dispatch_webhook_events([event], reply_client=reply_client)

        self.assertEqual(len(reply_client.sent), 2)

    def test_dedup_skipped_when_webhook_event_id_missing(self):
        # webhookEventId欠落(またはstr以外)の場合はチェックをスキップし、従来通り処理する
        # (安全側に倒す)。
        store = InMemoryLineWebhookEventIdStore()
        events = [{"type": "follow", "replyToken": "rt-1", "source": {"userId": "u-1"}}]

        result = dispatch_webhook_events(
            events, reply_client=InMemoryReplyClient(), webhook_event_id_store=store,
        )

        self.assertEqual(len(result.follow_results), 1)
        self.assertEqual(result.duplicate_webhook_event_ids, [])

    def test_dedup_applies_to_unfollow_event_too(self):
        # unfollowは依存関係を問わず常に処理される種別だが、webhookEventIdべき等性チェックは
        # 種別を問わず一律に効く。
        store = InMemoryLineWebhookEventIdStore()
        store.mark_processed("wh_evt_unfollow")
        events = [{"type": "unfollow", "source": {"userId": "u-1"}, "webhookEventId": "wh_evt_unfollow"}]

        result = dispatch_webhook_events(events, webhook_event_id_store=store)

        self.assertEqual(result.unfollow_results, [])
        self.assertEqual(result.duplicate_webhook_event_ids, ["wh_evt_unfollow"])

    def test_dedup_applies_to_message_event_requiring_full_dependencies(self):
        # messageイベント(本venture固有: profile_store・linking_store必須)でも
        # べき等性チェックがハンドラ呼び出しより前に効くことを確認する。
        from datetime import datetime, timezone

        store = InMemoryLineWebhookEventIdStore()
        store.mark_processed("wh_evt_message")
        profile_store = InMemoryUserProfileStore()
        profile_store.save(
            "u-1",
            UserProfile(
                business_name="テストエアコン工事店", business_type="独立系",
                email="owner@example.com", linked_at=datetime(2026, 8, 1, tzinfo=timezone.utc),
            ),
        )
        reply_client = InMemoryReplyClient()
        events = [{
            "type": "message", "replyToken": "rt-1", "source": {"userId": "u-1"},
            "message": {"type": "text", "text": "壁掛け型2.2kW分解洗浄実施"},
            "webhookEventId": "wh_evt_message",
        }]

        result = dispatch_webhook_events(
            events, reply_client=reply_client, llm_call=FixtureLlmClient("G1_basic"),
            profile_store=profile_store, linking_store=InMemoryLinkingCodeStore(),
            now=datetime(2026, 9, 25, tzinfo=timezone.utc),
            webhook_event_id_store=store,
        )

        self.assertEqual(result.message_results, [])
        self.assertEqual(result.duplicate_webhook_event_ids, ["wh_evt_message"])
        self.assertEqual(reply_client.sent, [])

    def test_receive_webhook_passes_webhook_event_id_store_through_to_dispatch(self):
        store = InMemoryLineWebhookEventIdStore()
        store.mark_processed("wh_evt_receive")
        channel_secret = "test-channel-secret"
        body = (
            b'{"events": [{"type": "follow", "replyToken": "rt-1", '
            b'"source": {"userId": "u-1"}, "webhookEventId": "wh_evt_receive"}]}'
        )
        digest = hmac.new(channel_secret.encode("utf-8"), body, hashlib.sha256).digest()
        signature = base64.b64encode(digest).decode("utf-8")
        reply_client = InMemoryReplyClient()

        result = receive_webhook(
            body, signature, channel_secret, reply_client=reply_client,
            webhook_event_id_store=store,
        )

        self.assertEqual(result.status_code, 200)
        self.assertEqual(reply_client.sent, [])
        self.assertEqual(result.dispatch_result.duplicate_webhook_event_ids, ["wh_evt_receive"])

    def _linked_profile_store_for_enqueue_tests(self):
        from datetime import datetime, timezone

        profile_store = InMemoryUserProfileStore()
        profile_store.save(
            "u-linked",
            UserProfile(
                business_name="テストエアコン工事店", business_type="独立系",
                email="owner@example.com", linked_at=datetime(2026, 8, 20, tzinfo=timezone.utc),
            ),
        )
        return profile_store

    _CHANNEL_SECRET_FOR_ENQUEUE_TESTS = "test-channel-secret"

    def _receive_webhook_for_enqueue_tests(self, webhook_event_id, llm_call=None, **kwargs):
        """enqueue-fallback-owner-notification-design.md(aircon-pasha版)4節のテスト群が
        共有する、linked userの自由入力テキスト1件分のリクエストをreceive_webhook()へ渡す
        ヘルパー(DispatchWebhookEventsTaskQueueWiringTest._dispatch()のHTTP版。本クラスは
        ReceiveWebhookTestとは異なり_signature_for()を持たないため、同じ計算をここで行う)。"""
        from datetime import datetime, timezone

        body = json.dumps({
            "events": [{
                "type": "message", "replyToken": "rt-1",
                "source": {"userId": "u-linked"}, "webhookEventId": webhook_event_id,
                "message": {"type": "text", "text": "壁掛け型2.2kW分解洗浄実施"},
            }],
        }).encode("utf-8")
        channel_secret = self._CHANNEL_SECRET_FOR_ENQUEUE_TESTS
        digest = hmac.new(channel_secret.encode("utf-8"), body, hashlib.sha256).digest()
        signature = base64.b64encode(digest).decode("utf-8")

        return receive_webhook(
            body, signature, channel_secret,
            reply_client=InMemoryReplyClient(),
            llm_call=llm_call or _MustNotBeCalledLlmClient(),
            profile_store=self._linked_profile_store_for_enqueue_tests(),
            linking_store=InMemoryLinkingCodeStore(),
            now=datetime(2026, 9, 25, tzinfo=timezone.utc),
            **kwargs,
        )

    def test_receive_webhook_passes_task_queue_client_through_to_dispatch(self):
        """enqueue-fallback-owner-notification-design.md(aircon-pasha版)4節: これまで
        receive_webhook()がdispatch_webhook_events()へtask_queue_clientを橋渡ししていな
        かったギャップの解消を確認する(linked userの自由入力テキストがenqueueされる
        ことで、task_queue_clientが実際にdispatchまで届いていることを検証。enqueueが
        成功する場合はLLM呼び出しが発生しないことも併せて確認する)。"""
        task_queue_client = InMemoryTaskQueueClient()

        result = self._receive_webhook_for_enqueue_tests(
            "ev-linked-1", task_queue_client=task_queue_client,
        )

        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.dispatch_result.enqueued_webhook_event_ids, ["ev-linked-1"])

    def test_receive_webhook_sends_enqueue_fallback_owner_notification_when_configured(self):
        """enqueue-fallback-owner-notification-design.md(aircon-pasha版)4節:
        enqueue_fallback_owner_push_client指定時、dispatch結果のenqueue_fallback_
        webhook_event_idsが非空であればオーナーへdigest通知が送られることを確認する。"""
        from trial_end_scheduler import InMemoryLinePushClient

        class _FailingTaskQueueClient:
            def create_task(self, task_name, payload):
                raise RuntimeError("quota exceeded")

        owner_push_client = InMemoryLinePushClient()

        result = self._receive_webhook_for_enqueue_tests(
            "ev-fallback-1",
            llm_call=FixtureLlmClient("G1_basic"),
            task_queue_client=_FailingTaskQueueClient(),
            enqueue_fallback_owner_push_client=owner_push_client,
        )

        self.assertEqual(result.status_code, 200)
        self.assertEqual(
            result.dispatch_result.enqueue_fallback_webhook_event_ids, ["ev-fallback-1"],
        )
        self.assertEqual(len(owner_push_client.sent), 1)

    def test_receive_webhook_enqueue_fallback_owner_push_client_none_keeps_legacy_behavior(self):
        """enqueue_fallback_owner_push_client未指定時は、enqueue失敗が起きても追加の
        通知送信を一切行わない(既存の全オプション引数と同じ後方互換パターン)。"""

        class _FailingTaskQueueClient:
            def create_task(self, task_name, payload):
                raise RuntimeError("quota exceeded")

        result = self._receive_webhook_for_enqueue_tests(
            "ev-fallback-2",
            llm_call=FixtureLlmClient("G1_basic"),
            task_queue_client=_FailingTaskQueueClient(),
        )

        self.assertEqual(result.status_code, 200)
        self.assertEqual(
            result.dispatch_result.enqueue_fallback_webhook_event_ids, ["ev-fallback-2"],
        )


class LineWebhookEventIdStoreTtlTest(unittest.TestCase):
    """InMemoryLineWebhookEventIdStoreのTTL(kura-pashaフェーズ287の横展開)。"""

    def setUp(self):
        from datetime import datetime, timezone

        self._mar = datetime(2026, 3, 1, tzinfo=timezone.utc)

    def test_has_processed_true_within_ttl(self):
        from datetime import timedelta

        store = InMemoryLineWebhookEventIdStore(ttl_seconds=7 * 24 * 60 * 60)
        store.mark_processed("wh_evt_ttl_1", now=self._mar)

        self.assertTrue(store.has_processed("wh_evt_ttl_1", now=self._mar + timedelta(days=6)))

    def test_has_processed_false_after_ttl_expired(self):
        from datetime import timedelta

        store = InMemoryLineWebhookEventIdStore(ttl_seconds=7 * 24 * 60 * 60)
        store.mark_processed("wh_evt_ttl_2", now=self._mar)

        self.assertFalse(store.has_processed("wh_evt_ttl_2", now=self._mar + timedelta(days=8)))

    def test_expired_entry_can_be_reprocessed(self):
        from datetime import timedelta

        store = InMemoryLineWebhookEventIdStore(ttl_seconds=7 * 24 * 60 * 60)
        store.mark_processed("wh_evt_ttl_3", now=self._mar)
        store.has_processed("wh_evt_ttl_3", now=self._mar + timedelta(days=8))
        store.mark_processed("wh_evt_ttl_3", now=self._mar + timedelta(days=8))

        self.assertTrue(
            store.has_processed("wh_evt_ttl_3", now=self._mar + timedelta(days=8, hours=1))
        )

    def test_default_ttl_is_seven_days(self):
        self.assertEqual(DEFAULT_LINE_WEBHOOK_EVENT_ID_TTL_SECONDS, 7 * 24 * 60 * 60)


class _FailingLinePushClient:
    """InMemoryLinePushClientと異なり、常にLinePushDeliveryErrorを送出する検証用クライアント
    (course-set-pasha/prototype/test_cloud_function_webhook.pyの同名クラスと同じ位置づけ。
    本venture既存のLinePushClientはsend_flex_message()のみを公開するため、そちらを失敗
    させる)。"""

    def send_flex_message(self, user_id: str, alt_text: str, contents: dict) -> None:
        from trial_end_scheduler import LinePushDeliveryError

        raise LinePushDeliveryError("simulated outage")


class ProcessMemoEventAsyncTest(unittest.TestCase):
    """process_memo_event_async()(process-memo-event-async-split-design.md Function B相当、
    フェーズ381「残課題・次回候補(1)」の実装)の検証。process_memo_event()本体の分岐
    ロジックは変更していないため、ここでは「reply_clientの代わりにpush_client
    (PushBackedReplyClient経由のsend_flex_message())が使われる」という差し替え部分のみを
    確認する(分岐ロジック自体の網羅はProcessMemoEventTest等で検証済み)。"""

    def test_generated_case_sends_via_push_instead_of_reply(self):
        from trial_end_scheduler import InMemoryLinePushClient

        push_client = InMemoryLinePushClient()
        result = process_memo_event_async(
            _make_event(user_id="u-async-1"), FixtureLlmClient("G1_basic"), push_client,
        )

        self.assertTrue(result.handled)
        self.assertTrue(result.reply_sent)
        self.assertEqual(len(push_client.sent), 1)
        sent_user_id, sent_alt_text, sent_contents = push_client.sent[0]
        self.assertEqual(sent_user_id, "u-async-1")
        self.assertEqual(sent_contents["type"], "bubble")
        self.assertEqual(
            sent_contents["body"]["contents"][0]["text"], result.reply_text,
        )

    def test_event_without_reply_token_key_is_accepted(self):
        from trial_end_scheduler import InMemoryLinePushClient

        # Cloud Tasks経由ではreplyTokenが伝播されない設計(design.md「採用方式」)のため、
        # replyTokenキー自体が無いイベントでも動作する必要がある。
        event = {
            "source": {"userId": "u-async-2"},
            "message": {"type": "text", "text": "壁掛け型2.2kW、フィルター・熱交換器・送風ファンまで分解洗浄"},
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
        # 経路1.5(FAQ固定応答)もprocess_memo_event()本体の分岐は変更していないため、
        # Function B経由でも同じ分岐がそのまま動く(送信先がpushになる点のみ異なる)。
        from trial_end_scheduler import InMemoryLinePushClient

        push_client = InMemoryLinePushClient()
        event = _make_event(user_id="u-async-4", text="FAQ")

        result = process_memo_event_async(event, FixtureLlmClient("G1_basic"), push_client)

        self.assertEqual(result.owner_faq_action, "menu")
        self.assertEqual(len(push_client.sent), 1)

    def test_quick_reply_buttons_become_flex_footer(self):
        # 経路2の条件A(生成回数到達、ProcessMemoEventTrialEndConditionATestと同じ
        # profile_store事前準備)でQuickReplyButtonが添付されるケースでも、
        # PushBackedReplyClientがFlex Messageのfooterボタンへ詰め替えることを確認する。
        from datetime import datetime, timezone

        from trial_end_scheduler import InMemoryLinePushClient

        profile_store = InMemoryUserProfileStore()
        profile_store.save(
            "u-async-5",
            UserProfile(
                business_name="テストクリーニング", business_type="独立系",
                email="owner@example.com", linked_at=datetime(2026, 8, 1, tzinfo=timezone.utc),
                trial_start_at=datetime(2026, 8, 1, tzinfo=timezone.utc),
                trial_generation_count=TRIAL_GENERATION_LIMIT - 1,
            ),
        )
        push_client = InMemoryLinePushClient()

        result = process_memo_event_async(
            _make_event(user_id="u-async-5"), FixtureLlmClient("G1_basic"), push_client,
            profile_store=profile_store,
        )

        self.assertTrue(result.reply_sent)
        sent_contents = push_client.sent[0][2]
        self.assertIn("footer", sent_contents)
        footer_buttons = sent_contents["footer"]["contents"]
        self.assertEqual(len(footer_buttons), len(PLAN_TO_STRIPE_PRICE_ID_PLACEHOLDER))
        self.assertEqual(footer_buttons[0]["action"]["type"], "postback")


class IsSyncFaqMemoEventTest(unittest.TestCase):
    """is_sync_faq_memo_event()(process-memo-event-async-split-design.md「残課題・
    次回候補(2)」実装、フェーズ382)の検証。本関数は、design.mdが見落としていた
    process_message_event()の連携判定(未連携ユーザーはLLM呼び出し不要)も同期継続対象に
    含めるよう是正したもの。"""

    def _linked_profile_store(self):
        from datetime import datetime, timezone

        profile_store = InMemoryUserProfileStore()
        profile_store.save(
            "u-linked",
            UserProfile(
                business_name="テストクリーニング", business_type="独立系",
                email="owner@example.com", linked_at=datetime(2026, 8, 20, tzinfo=timezone.utc),
            ),
        )
        return profile_store

    def test_non_text_message_is_sync(self):
        event = {"source": {"userId": "u-linked"}, "message": {"type": "image"}}
        self.assertTrue(is_sync_faq_memo_event(event, self._linked_profile_store()))

    def test_unlinked_user_is_sync(self):
        # 未連携ユーザーの送信は連携コード判定(process_message_event())のみで完結し
        # LLM呼び出しを含まないため、enqueueの対象にしてはならない。
        event = _make_event(user_id="u-not-linked", text="ABC123")
        self.assertTrue(is_sync_faq_memo_event(event, InMemoryUserProfileStore()))

    def test_missing_user_id_is_sync(self):
        event = {"message": {"type": "text", "text": "FAQ"}}
        self.assertTrue(is_sync_faq_memo_event(event, self._linked_profile_store()))

    def test_linked_user_faq_menu_trigger_is_sync(self):
        event = _make_event(user_id="u-linked", text="FAQ")
        self.assertTrue(is_sync_faq_memo_event(event, self._linked_profile_store()))

    def test_linked_user_faq_item_code_is_sync(self):
        event = _make_event(user_id="u-linked", text="Q6")
        self.assertTrue(is_sync_faq_memo_event(event, self._linked_profile_store()))

    def test_linked_user_free_text_is_async(self):
        event = _make_event(user_id="u-linked")
        self.assertFalse(is_sync_faq_memo_event(event, self._linked_profile_store()))


class DispatchWebhookEventsTaskQueueWiringTest(unittest.TestCase):
    """dispatch_webhook_events()のtask_queue_client振り分け(process-memo-event-
    async-split-design.md「残課題・次回候補(2)」実装、フェーズ382)の検証。"""

    def _linked_profile_store(self):
        from datetime import datetime, timezone

        profile_store = InMemoryUserProfileStore()
        profile_store.save(
            "u-linked",
            UserProfile(
                business_name="テストクリーニング", business_type="独立系",
                email="owner@example.com", linked_at=datetime(2026, 8, 20, tzinfo=timezone.utc),
            ),
        )
        return profile_store

    def _dispatch(self, events, task_queue_client, profile_store=None, llm_call=None):
        from datetime import datetime, timezone

        return dispatch_webhook_events(
            events,
            reply_client=InMemoryReplyClient(),
            llm_call=llm_call or _MustNotBeCalledLlmClient(),
            profile_store=profile_store if profile_store is not None else self._linked_profile_store(),
            linking_store=InMemoryLinkingCodeStore(),
            now=datetime(2026, 8, 23, tzinfo=timezone.utc),
            task_queue_client=task_queue_client,
        )

    def test_faq_event_is_handled_synchronously_not_enqueued(self):
        task_queue_client = InMemoryTaskQueueClient()
        events = [{
            "type": "message", "replyToken": "rt-1", "webhookEventId": "ev-1",
            "source": {"userId": "u-linked"},
            "message": {"type": "text", "text": "FAQ"},
        }]

        result = self._dispatch(events, task_queue_client)

        self.assertEqual(len(result.message_results), 1)
        self.assertEqual(result.message_results[0].reply_text, render_owner_faq_menu_message())
        self.assertEqual(result.enqueued_webhook_event_ids, [])
        self.assertEqual(task_queue_client.created, {})

    def test_unlinked_user_event_is_handled_synchronously_not_enqueued(self):
        # 本テストが、design.mdの見落とし(process_message_event()の連携判定を
        # 考慮していなかった)を是正した根拠。誤ってenqueueされると連携コード解決自体が
        # 行われなくなる。
        task_queue_client = InMemoryTaskQueueClient()
        events = [{
            "type": "message", "replyToken": "rt-2", "webhookEventId": "ev-2",
            "source": {"userId": "u-not-linked"},
            "message": {"type": "text", "text": "ABC123"},
        }]

        result = self._dispatch(events, task_queue_client, profile_store=InMemoryUserProfileStore())

        self.assertEqual(len(result.message_results), 1)
        self.assertTrue(result.message_results[0].handled)
        self.assertEqual(result.enqueued_webhook_event_ids, [])
        self.assertEqual(task_queue_client.created, {})

    def test_linked_user_free_text_is_enqueued_not_processed_synchronously(self):
        task_queue_client = InMemoryTaskQueueClient()
        events = [{
            "type": "message", "replyToken": "rt-3", "webhookEventId": "ev-3",
            "source": {"userId": "u-linked"},
            "message": {"type": "text", "text": "壁掛け型2.2kW分解洗浄実施"},
        }]

        result = self._dispatch(events, task_queue_client)

        self.assertEqual(result.message_results, [])
        self.assertEqual(result.enqueued_webhook_event_ids, ["ev-3"])
        self.assertEqual(task_queue_client.created["aircon-pasha-event-ev-3"], events[0])

    def test_missing_webhook_event_id_falls_back_to_sync(self):
        task_queue_client = InMemoryTaskQueueClient()
        events = [{
            "type": "message", "replyToken": "rt-4",
            "source": {"userId": "u-linked"},
            "message": {"type": "text", "text": "壁掛け型2.2kW分解洗浄実施"},
        }]

        result = self._dispatch(events, task_queue_client, llm_call=FixtureLlmClient("G1_basic"))

        self.assertEqual(len(result.message_results), 1)
        self.assertEqual(result.enqueued_webhook_event_ids, [])

    def test_task_already_exists_is_treated_as_already_enqueued(self):
        task_queue_client = InMemoryTaskQueueClient()
        task_queue_client.created["aircon-pasha-event-ev-5"] = {"already": "queued"}
        events = [{
            "type": "message", "replyToken": "rt-5", "webhookEventId": "ev-5",
            "source": {"userId": "u-linked"},
            "message": {"type": "text", "text": "壁掛け型2.2kW分解洗浄実施"},
        }]

        result = self._dispatch(events, task_queue_client)

        self.assertEqual(result.message_results, [])
        self.assertEqual(result.enqueued_webhook_event_ids, [])

    def test_enqueue_failure_falls_back_to_sync_and_is_recorded(self):
        class _FailingTaskQueueClient:
            def create_task(self, task_name, payload):
                raise RuntimeError("quota exceeded")

        events = [{
            "type": "message", "replyToken": "rt-6", "webhookEventId": "ev-6",
            "source": {"userId": "u-linked"},
            "message": {"type": "text", "text": "壁掛け型2.2kW分解洗浄実施"},
        }]

        result = self._dispatch(events, _FailingTaskQueueClient(), llm_call=FixtureLlmClient("G1_basic"))

        self.assertEqual(len(result.message_results), 1)
        self.assertEqual(result.enqueue_fallback_webhook_event_ids, ["ev-6"])

    def test_enqueue_failure_emits_warning_log(self):
        # cloud-monitoring-alert-policy-design.md 7節(フェーズ385)準拠。
        class _FailingTaskQueueClient:
            def create_task(self, task_name, payload):
                raise RuntimeError("quota exceeded")

        events = [{
            "type": "message", "replyToken": "rt-6b", "webhookEventId": "ev-6b",
            "source": {"userId": "u-linked"},
            "message": {"type": "text", "text": "壁掛け型2.2kW分解洗浄実施"},
        }]

        with self.assertLogs("cloud_function_webhook", level="WARNING") as captured:
            self._dispatch(events, _FailingTaskQueueClient(), llm_call=FixtureLlmClient("G1_basic"))

        self.assertEqual(len(captured.records), 1)
        record = captured.records[0]
        self.assertEqual(record.event, "enqueue_fallback_occurred")
        self.assertEqual(record.webhook_event_id, "ev-6b")

    def test_task_queue_client_none_keeps_legacy_fully_synchronous_behavior(self):
        events = [{
            "type": "message", "replyToken": "rt-7", "webhookEventId": "ev-7",
            "source": {"userId": "u-linked"},
            "message": {"type": "text", "text": "壁掛け型2.2kW分解洗浄実施"},
        }]

        result = self._dispatch(events, None, llm_call=FixtureLlmClient("G1_basic"))

        self.assertEqual(len(result.message_results), 1)
        self.assertEqual(result.enqueued_webhook_event_ids, [])


if __name__ == "__main__":
    unittest.main()
