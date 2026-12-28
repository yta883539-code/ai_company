#!/usr/bin/env python3
"""cloud_function_webhook.pyの検証用テスト。`python3 test_cloud_function_webhook.py`で実行する。"""

import base64
import hashlib
import hmac
import logging
import random

from datetime import date, datetime, timedelta, timezone

import copy

from cloud_function_webhook import (
    ALREADY_SUBSCRIBED_NOTICE,
    API_FAILURE_FALLBACK_MESSAGE,
    CHARACTER_LIMIT_FALLBACK_MESSAGE,
    CONTRACTOR_ONLY_CANCELLATION_NOTICE,
    CONTRACTOR_ONLY_CHECKOUT_NOTICE,
    CONTRACTOR_ONLY_INVITE_NOTICE,
    CONTRACTOR_TRANSFER_TARGET_NOT_FOUND_NOTICE,
    DEFAULT_LINE_WEBHOOK_EVENT_ID_TTL_SECONDS,
    FIRST_GENERATION_NOTICE_MESSAGE,
    INVITE_ISSUANCE_MEMBER_LIMIT_REACHED_NOTICE,
    INVITE_JOIN_SUCCESS_MESSAGE,
    LINKING_REQUIRED_MESSAGE,
    LINKING_SUCCESS_MESSAGE,
    MEMBER_LIMIT_REACHED_MESSAGE,
    UPGRADE_REQUIRED_FOR_INVITE_NOTICE,
    OTHER_NEEDS_HUMAN_CUSTOMER_REPLY_TEXT,
    PAYMENT_SUSPENDED_NOTICE,
    PORTAL_LINK_UNAVAILABLE_FALLBACK,
    REMOVED_MEMBER_NOTICE,
    SUBSCRIPTION_CANCELED_NOTICE,
    PROFILE_COLLECTION_ASK_EMAIL_MESSAGE,
    PROFILE_COLLECTION_ASK_USAGE_TYPE_MESSAGE,
    PROFILE_COLLECTION_COMPLETED_MESSAGE,
    TRIAL_END_BUTTON_LABEL,
    TRIAL_END_QUICK_REPLY,
    TRIAL_PERIOD_OVER_NOTICE,
    TRIAL_PERIOD_OVER_NOTICE_NO_BUTTON,
    VALIDATION_FAILURE_FALLBACK_MESSAGE,
    InMemoryCheckoutSessionClient,
    InMemoryLineWebhookEventIdStore,
    InMemoryPortalLinkProvider,
    InMemoryReplyClient,
    InMemoryTaskQueueClient,
    LlmApiError,
    QuickReplyButton,
    ReplyApiError,
    deliver_enqueued_kura_message_task,
    dispatch_webhook_events,
    is_sync_kura_message_event,
    make_kura_message_task_name,
    format_checkout_reply_message,
    format_follow_welcome_message,
    format_limit_approaching_notice,
    format_trial_end_notification_message,
    format_workshop_invite_reply_message,
    process_follow_event,
    process_memo_event,
    process_message_event,
    process_message_event_async,
    PushBackedReplyClient,
    process_postback_event,
    process_unfollow_event,
    receive_webhook,
    verify_line_signature,
    check_message_length_within_line_limit,
    check_soft_length_threshold_for_monitoring,
    count_utf16_code_units,
    validate_llm_output,
)
from checkout_session import START_CHECKOUT_POSTBACK_DATA, build_start_checkout_postback_data
from chatbot_intent_router import (
    MEMO_PROCESSING_FAQ_FOLLOWUP_HINT,
    render_chatbot_faq_response_message,
)
from subscription_cancellation_notification import InMemoryLinePushClient, LinePushDeliveryError
from usage_counter_workshop import (
    MESSAGE_CONTEXT_CLOSURE_PERIOD_ACTIVE,
    MESSAGE_CONTEXT_CLOSURE_PERIOD_REGISTRATION_CONFIRMATION,
    MESSAGE_CONTEXT_CONTRACTOR_TRANSFER_CONFIRMATION,
    MESSAGE_CONTEXT_CONTRACTOR_TRANSFER_EXPIRED_NOTICE,
    MESSAGE_CONTEXT_MEMBER_RETENTION_NOTICE,
    ClosurePeriod,
    InMemoryUsageCounterStore,
    InMemoryUserProfileStore,
    InMemoryWorkshopStore,
    PendingClosurePeriodRegistration,
    PendingContractorTransfer,
    UsageCheckResult,
)
from owner_faq_router import (
    is_owner_faq_menu_trigger,
    render_owner_faq_answer_message,
    render_owner_faq_menu_message,
)
from validate_test_cases import TEST_CASES
from workshop_linking import (
    InMemoryLinkingCodeStore,
    create_workshop_from_linking_code,
    issue_invite_code_for_workshop,
    issue_linking_code_on_follow,
)

FEB = datetime(2026, 2, 1, 9, 0, 0)
MAR = datetime(2026, 3, 1, 9, 0, 0)

PASS = 0
FAIL = 0


def check(label: str, condition: bool) -> None:
    global PASS, FAIL
    if condition:
        PASS += 1
    else:
        FAIL += 1
        print(f"FAIL: {label}")


def _sign(body: bytes, channel_secret: str) -> str:
    digest = hmac.new(channel_secret.encode("utf-8"), body, hashlib.sha256).digest()
    return base64.b64encode(digest).decode("utf-8")


def test_verify_line_signature_accepts_correct_signature():
    body = b'{"events": []}'
    secret = "test_channel_secret"
    check("正しい署名はTrue", verify_line_signature(body, _sign(body, secret), secret) is True)


def test_verify_line_signature_rejects_wrong_signature():
    body = b'{"events": []}'
    secret = "test_channel_secret"
    wrong_signature = _sign(body, "different_secret")
    check("誤った署名はFalse", verify_line_signature(body, wrong_signature, secret) is False)


def test_verify_line_signature_rejects_tampered_body():
    secret = "test_channel_secret"
    signature = _sign(b'{"events": []}', secret)
    check(
        "署名生成後にbodyが改ざんされた場合はFalse",
        verify_line_signature(b'{"events": [1]}', signature, secret) is False,
    )


def test_verify_line_signature_rejects_missing_header():
    body = b'{"events": []}'
    secret = "test_channel_secret"
    check("署名ヘッダNoneはFalse", verify_line_signature(body, None, secret) is False)
    check("署名ヘッダ空文字列はFalse", verify_line_signature(body, "", secret) is False)


def test_in_memory_reply_client_records_sent_message_without_quick_reply():
    client = InMemoryReplyClient()
    client.reply("token1", "本文1")
    check("sentに1件記録", client.sent == [("token1", "本文1")])
    check("quick_replies_sentにNoneが1件記録", client.quick_replies_sent == [None])


def test_in_memory_reply_client_records_quick_reply():
    client = InMemoryReplyClient()
    button = QuickReplyButton(label="有料プランへ進む", postback_data=START_CHECKOUT_POSTBACK_DATA)
    client.reply("token2", "本文2", quick_reply=button)
    check("sentとquick_replies_sentのindexが対応", client.sent[0] == ("token2", "本文2"))
    check("quick_replies_sentにボタンが記録", client.quick_replies_sent[0] is button)


def test_trial_end_quick_reply_matches_default_checkout_postback_data():
    check("TRIAL_END_QUICK_REPLY.labelが定数と一致", TRIAL_END_QUICK_REPLY.label == TRIAL_END_BUTTON_LABEL)
    check(
        "TRIAL_END_QUICK_REPLY.postback_dataがcheckout_session.START_CHECKOUT_POSTBACK_DATAと一致"
        "(parse_start_checkout_postback_data()がDEFAULT_CHECKOUT_PLANとして解釈できる形式)",
        TRIAL_END_QUICK_REPLY.postback_data == START_CHECKOUT_POSTBACK_DATA,
    )


def test_format_trial_end_notification_message_includes_time_estimate_when_generation_count_positive():
    message = format_trial_end_notification_message(1)
    check("生成実績の回数が本文に含まれる", "受注内容整理メモ・納品案内・お手入れ案内の生成: 1回" in message)
    check("浮いた時間の行が含まれる(1回×20分=20分)", "浮いた事務作業時間の目安: 約20分" in message)
    check("ボタン誘導の文言が含まれる", "下のボタンから" in message)


def test_format_trial_end_notification_message_scales_minutes_with_count():
    message = format_trial_end_notification_message(3)
    check("複数回の場合は分数が回数分スケールする(3回×20分=60分)", "浮いた事務作業時間の目安: 約60分" in message)


def test_format_trial_end_notification_message_omits_time_estimate_when_generation_count_zero():
    message = format_trial_end_notification_message(0)
    check("生成実績0回が本文に含まれる", "受注内容整理メモ・納品案内・お手入れ案内の生成: 0回" in message)
    check("浮いた時間の行は省略される(訴求にならないため)", "浮いた事務作業時間の目安" not in message)


def test_format_trial_end_notification_message_does_not_embed_postback_data_or_url():
    message = format_trial_end_notification_message(1)
    check(
        "本文中にpostback_dataそのものは埋め込まれない(quickReplyとして別途添付する想定)",
        START_CHECKOUT_POSTBACK_DATA not in message,
    )
    check("本文中にURL(https)は含まれない", "https" not in message)


def test_format_trial_end_notification_message_rejects_negative_count():
    try:
        format_trial_end_notification_message(-1)
        check("負のgeneration_countでValueError", False)
    except ValueError:
        check("負のgeneration_countでValueError", True)


# ---------------------------------------------------------------------------
# format_limit_approaching_notice()(フェーズ73、limit-approaching-notification-design.md)
# ---------------------------------------------------------------------------

def _usage(monthly_limit: int, count_after_increment: int, overage_price_jpy: int = 250) -> UsageCheckResult:
    return UsageCheckResult(
        workshop_id="W_X", plan_id="light", month="2026-03",
        count_after_increment=count_after_increment, monthly_limit=monthly_limit,
        within_limit=count_after_increment <= monthly_limit, overage_price_jpy=overage_price_jpy,
    )


def test_format_limit_approaching_notice_at_remaining_one():
    message = format_limit_approaching_notice(_usage(3, 2, overage_price_jpy=250), False)
    check("残り1回到達時は通知文言を返す", message is not None)
    check("残り1回の文言を含む", "残り1回" in message)
    check("従量単価を埋め込む", "250円" in message)


def test_format_limit_approaching_notice_returns_none_before_threshold():
    check(
        "残り1回に達していない場合はNone(1回目/3回中)",
        format_limit_approaching_notice(_usage(3, 1), False) is None,
    )
    check(
        "残り1回に達していない場合はNone(5回目/8回中)",
        format_limit_approaching_notice(_usage(8, 5), False) is None,
    )


def test_format_limit_approaching_notice_returns_none_exactly_at_limit():
    check(
        "上限ちょうど(超過なし)の場合はNone",
        format_limit_approaching_notice(_usage(3, 3), False) is None,
    )


def test_format_limit_approaching_notice_on_overage():
    message = format_limit_approaching_notice(_usage(3, 4, overage_price_jpy=250), False)
    check("上限超過時は通知文言を返す", message is not None)
    check("上限超過の文言を含む", "上限を超えた" in message)
    check("従量単価を埋め込む", "250円" in message)


def test_format_limit_approaching_notice_guards_monthly_limit_le_one():
    check(
        "monthly_limit<=1の場合は「残り1回」判定を誤発火しない",
        format_limit_approaching_notice(_usage(1, 1), False) is None,
    )


# フェーズ74: is_trial=Trueの場合の文言分岐(limit-approaching-notification-design.md 6節)。


def test_format_limit_approaching_notice_trial_at_remaining_one():
    message = format_limit_approaching_notice(_usage(3, 2, overage_price_jpy=250), True)
    check("トライアル中・残り1回到達時は通知文言を返す", message is not None)
    check("トライアル中は残り1回の文言を含む", "残り1回" in message)
    check("トライアル中は追加料金の表現を含まない", "追加料金" not in message)
    check("トライアル中は従量単価を含まない", "250円" not in message)
    check("トライアル中は有料プラン申し込みを案内する", "有料プランへのお申し込みが必要です" in message)


def test_format_limit_approaching_notice_trial_on_overage():
    message = format_limit_approaching_notice(_usage(3, 4, overage_price_jpy=250), True)
    check("トライアル中・上限超過時は通知文言を返す", message is not None)
    check("トライアル中は追加料金の表現を含まない", "追加料金" not in message)
    check("トライアル中は従量単価を含まない", "250円" not in message)
    check("トライアル中は有料プラン申し込みを案内する", "有料プランへのお申し込みが必要です" in message)


def test_format_limit_approaching_notice_trial_returns_none_before_threshold():
    check(
        "トライアル中でも残り1回に達していない場合はNone",
        format_limit_approaching_notice(_usage(3, 1), True) is None,
    )


def test_format_limit_approaching_notice_trial_guards_monthly_limit_le_one():
    check(
        "トライアル中でもmonthly_limit<=1の場合は「残り1回」判定を誤発火しない",
        format_limit_approaching_notice(_usage(1, 1), True) is None,
    )


# ---------------------------------------------------------------------------
# process_memo_event()(フェーズ63)
# ---------------------------------------------------------------------------

def _make_event(
    text: str, *, reply_token: str = "reply-token-1", user_id: str = "U123",
    timestamp=None,
) -> dict:
    event = {
        "type": "message",
        "message": {"type": "text", "text": text},
        "replyToken": reply_token,
        "source": {"userId": user_id},
    }
    # フェーズ428: timestamp省略時は従来通りキー自体を持たない(既存呼び出し元の
    # 挙動・reference_date=None既定動作を変えないための後方互換)。
    if timestamp is not None:
        event["timestamp"] = timestamp
    return event


def _make_follow_event(*, reply_token: str = "reply-token-follow", user_id: str = "U123") -> dict:
    return {
        "type": "follow",
        "replyToken": reply_token,
        "source": {"userId": user_id},
    }


# ---------------------------------------------------------------------------
# _reference_date_from_event() / process_memo_event()へのreference_date配線(フェーズ428、
# closure-period-input-flow-design.md 5節・フェーズ426方針)
# ---------------------------------------------------------------------------

def test_reference_date_from_event_converts_line_timestamp_to_utc_date():
    from cloud_function_webhook import _reference_date_from_event

    # LINE Messaging APIのtimestampはUnixエポック"ミリ秒"。2026-03-01 12:00:00 UTC。
    millis = int(datetime(2026, 3, 1, 12, 0, 0, tzinfo=timezone.utc).timestamp() * 1000)
    check(
        "ミリ秒タイムスタンプをUTC日付のISO 8601文字列へ変換する",
        _reference_date_from_event({"timestamp": millis}) == "2026-03-01",
    )


def test_reference_date_from_event_returns_none_when_timestamp_missing():
    from cloud_function_webhook import _reference_date_from_event

    check(
        "timestampキーが欠落している場合はNone(既存event辞書との後方互換)",
        _reference_date_from_event({}) is None,
    )


def test_reference_date_from_event_returns_none_for_non_numeric_timestamp():
    from cloud_function_webhook import _reference_date_from_event

    check(
        "timestampが数値でない場合はNone(安全側フォールバック)",
        _reference_date_from_event({"timestamp": "not-a-number"}) is None,
    )


def test_process_memo_event_passes_reference_date_derived_from_event_timestamp_to_llm_call():
    # (d)通常生成経路(3ストア未接続、最も単純な既存テストと同じ形)でも、
    # event["timestamp"]から算出したreference_dateがLlmCallClient.generate()へ
    # 常時引数として渡ることを検証する(_StubLlmCall.calls[*][3])。
    millis = int(datetime(2026, 12, 25, 3, 0, 0, tzinfo=timezone.utc).timestamp() * 1000)
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"]])
    reply_client = InMemoryReplyClient()
    process_memo_event(_make_event("新規、ブリティッシュ、牛革", timestamp=millis), llm_call, reply_client)

    check(
        "event['timestamp']から算出したreference_dateがgenerate()へ渡る",
        llm_call.calls[0][3] == "2026-12-25",
    )


def test_process_memo_event_passes_none_reference_date_when_event_has_no_timestamp():
    # timestamp未設定の既存event辞書(他の大半のテストと同じ形)では、reference_date=Noneが
    # 渡る(reference_date導入前と同じ既存動作、回帰なし)。
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"]])
    reply_client = InMemoryReplyClient()
    process_memo_event(_make_event("新規、ブリティッシュ、牛革"), llm_call, reply_client)

    check(
        "timestamp未設定時はreference_date=Noneがgenerate()へ渡る",
        llm_call.calls[0][3] is None,
    )


def test_format_follow_welcome_message_embeds_linking_code():
    message = format_follow_welcome_message("ABC234")
    check("連携コードが本文に含まれる", "連携コード: ABC234" in message)
    check("トークに送信するよう案内している", "このトークに送信してください" in message)


def test_format_follow_welcome_message_mentions_faq_trigger_keyword():
    # owner-faq-routing-design.md 6節の残課題(「FAQ」という単語自体を契約者が思いつかない
    # 問題)への対応: ウェルカムメッセージ本文が実際にowner_faq_router側のトリガー
    # キーワードと一致することを確認する。
    message = format_follow_welcome_message("ABC234")
    check("FAQトリガーキーワードと一致する", is_owner_faq_menu_trigger("FAQ"))
    check("FAQ案内文が含まれる", "「FAQ」と送信" in message)


def test_process_follow_event_ignores_non_follow_event():
    result = process_follow_event(_make_event("メモです"), InMemoryLinkingCodeStore(), InMemoryReplyClient())
    check("follow以外はhandled=False", result.handled is False)
    check("follow以外は返信もしない", result.reply_sent is False)


def test_process_follow_event_issues_code_and_sends_welcome_message():
    linking_store = InMemoryLinkingCodeStore()
    reply_client = InMemoryReplyClient()
    now = datetime(2026, 9, 9, 12, 0, 0)
    result = process_follow_event(
        _make_follow_event(user_id="U_FOLLOW"), linking_store, reply_client, rng=random.Random(1), now=now,
    )
    check("handled=True", result.handled is True)
    check("返信が送られている", result.reply_sent is True)
    check("linking_codeが6文字返る", result.linking_code is not None and len(result.linking_code) == 6)
    check("pending_linksへ保存されている", linking_store.get(result.linking_code) == ("U_FOLLOW", now))
    check("返信本文にコードが埋め込まれている", f"連携コード: {result.linking_code}" in reply_client.sent[0][1])


def test_process_follow_event_without_user_id_does_not_reply():
    event = {"type": "follow", "replyToken": "r1", "source": {}}
    reply_client = InMemoryReplyClient()
    result = process_follow_event(event, InMemoryLinkingCodeStore(), reply_client)
    check("user_id欠落時はhandled=True", result.handled is True)
    check("user_id欠落時は返信しない", result.reply_sent is False)
    check("user_id欠落時はlinking_codeもNone", result.linking_code is None)
    check("実際に返信は送られていない", reply_client.sent == [])


def test_process_unfollow_event_ignores_non_unfollow_event():
    result = process_unfollow_event(_make_event("メモです"))
    check("unfollow以外はhandled=False", result.handled is False)


def test_process_unfollow_event_returns_handled_without_user_id():
    event = {"type": "unfollow", "source": {}}
    result = process_unfollow_event(event)
    check("user_id欠落でもhandled=True", result.handled is True)


def test_process_unfollow_event_returns_handled_for_known_user():
    event = {"type": "unfollow", "source": {"userId": "U_UNFOLLOW"}}
    result = process_unfollow_event(event)
    check("unfollowはhandled=True", result.handled is True)


def test_process_unfollow_event_of_a_linked_user_sets_is_following_false():
    # blocked-but-billing-detection-design.md(フェーズ80)。
    profile_store = InMemoryUserProfileStore()
    profile_store.link("U_UNFOLLOW", "W1")
    event = {"type": "unfollow", "source": {"userId": "U_UNFOLLOW"}}
    result = process_unfollow_event(event, profile_store=profile_store)
    check("unfollowはhandled=True", result.handled is True)
    check("is_followingがFalseに更新される", profile_store.get_is_following("U_UNFOLLOW") is False)


def test_process_unfollow_event_of_an_unlinked_user_does_not_touch_profile_store():
    # design 1節: workshop未作成のuser_id(profile未作成)はis_following自体を持つ意味が
    # 無いため対象外。
    profile_store = InMemoryUserProfileStore()
    event = {"type": "unfollow", "source": {"userId": "U_NEW"}}
    process_unfollow_event(event, profile_store=profile_store)
    check(
        "未連携user_idはis_followingが既定値Trueのまま",
        profile_store.get_is_following("U_NEW") is True,
    )


def test_process_follow_event_of_a_linked_user_resets_is_following_to_true():
    # blocked-but-billing-detection-design.md(フェーズ80)。
    linking_store = InMemoryLinkingCodeStore()
    profile_store = InMemoryUserProfileStore()
    profile_store.link("U_REFOLLOW", "W1")
    profile_store.set_is_following("U_REFOLLOW", False)
    reply_client = InMemoryReplyClient()
    event = _make_follow_event(user_id="U_REFOLLOW")

    process_follow_event(event, linking_store, reply_client, profile_store=profile_store)

    check("再フォローでis_followingがTrueに戻る", profile_store.get_is_following("U_REFOLLOW") is True)


def test_process_follow_event_of_a_linked_user_clears_blocked_but_billing_owner_notified_at():
    # blocked-but-billing-owner-notification-design.md(フェーズ81)6節「クリア配線」。
    linking_store = InMemoryLinkingCodeStore()
    profile_store = InMemoryUserProfileStore()
    profile_store.link("U_REFOLLOW2", "W1")
    profile_store.set_is_following("U_REFOLLOW2", False)
    workshop_store = InMemoryWorkshopStore()
    workshop_store.set_members("W1", "U_REFOLLOW2", [])
    workshop_store.set_profile_collection_step("W1", "completed")
    workshop_store.set_blocked_but_billing_owner_notified_at("W1", FEB)
    reply_client = InMemoryReplyClient()
    event = _make_follow_event(user_id="U_REFOLLOW2")

    process_follow_event(
        event,
        linking_store,
        reply_client,
        profile_store=profile_store,
        workshop_store=workshop_store,
    )

    check(
        "再フォローでblocked_but_billing_owner_notified_atがクリアされる",
        workshop_store.get_blocked_but_billing_owner_notified_at("W1") is None,
    )


def test_process_follow_event_of_a_linked_user_clears_deletion_confirmation_unreachable_at():
    # フェーズ241: aircon-pashaフェーズ320の「クリア配線」を本ventureに横展開。
    linking_store = InMemoryLinkingCodeStore()
    profile_store = InMemoryUserProfileStore()
    profile_store.link("U_REFOLLOW4", "W1")
    profile_store.set_is_following("U_REFOLLOW4", False)
    workshop_store = InMemoryWorkshopStore()
    workshop_store.set_members("W1", "U_REFOLLOW4", [])
    workshop_store.set_profile_collection_step("W1", "completed")
    workshop_store.set_deletion_confirmation_unreachable_at("W1", FEB)
    workshop_store.set_deletion_confirmation_unreachable_reason("W1", "not_following")
    reply_client = InMemoryReplyClient()
    event = _make_follow_event(user_id="U_REFOLLOW4")

    process_follow_event(
        event,
        linking_store,
        reply_client,
        profile_store=profile_store,
        workshop_store=workshop_store,
    )

    check(
        "再フォローでdeletion_confirmation_unreachable_atがクリアされる",
        workshop_store.get_deletion_confirmation_unreachable_at("W1") is None,
    )
    check(
        "再フォローでdeletion_confirmation_unreachable_reasonもクリアされる",
        workshop_store.get_deletion_confirmation_unreachable_reason("W1") is None,
    )


def test_process_follow_event_without_workshop_store_does_not_raise():
    # workshop_store省略時は従来通りクリアをスキップする(後方互換)。
    linking_store = InMemoryLinkingCodeStore()
    profile_store = InMemoryUserProfileStore()
    profile_store.link("U_REFOLLOW3", "W1")
    profile_store.set_is_following("U_REFOLLOW3", False)
    reply_client = InMemoryReplyClient()
    event = _make_follow_event(user_id="U_REFOLLOW3")

    result = process_follow_event(
        event, linking_store, reply_client, profile_store=profile_store
    )

    check("workshop_store省略時もhandled=True", result.handled is True)
    check("is_followingは更新される", profile_store.get_is_following("U_REFOLLOW3") is True)


def test_process_follow_event_of_an_unlinked_user_does_not_touch_profile_store():
    # design 1節: 未連携user_id(初回follow、profile未作成)はis_following復帰の対象外。
    linking_store = InMemoryLinkingCodeStore()
    profile_store = InMemoryUserProfileStore()
    reply_client = InMemoryReplyClient()
    event = _make_follow_event(user_id="U_NEW")

    result = process_follow_event(event, linking_store, reply_client, profile_store=profile_store)

    check("handled=True", result.handled is True)
    check("未連携user_idはget_workshop_idがNoneのまま", profile_store.get_workshop_id("U_NEW") is None)


class _StubLlmCall:
    """呼び出しのたびにinstancesを順に返すスタブ。空になったら最後の値を返し続ける。"""

    def __init__(self, instances):
        self._instances = list(instances)
        self.calls = []

    def generate(
        self, memo_text, retry_context=None, context=None, reference_date=None,
        existing_closure_period_start_date=None, existing_closure_period_end_date=None,
        candidate_start_date=None, candidate_end_date=None,
        existing_start_date=None, existing_end_date=None,
    ):
        self.calls.append((
            memo_text, retry_context, context, reference_date,
            existing_closure_period_start_date, existing_closure_period_end_date,
            candidate_start_date, candidate_end_date,
            existing_start_date, existing_end_date,
        ))
        if len(self._instances) > 1:
            return self._instances.pop(0)
        return self._instances[0]


class _AlwaysFailingLlmCall:
    def __init__(self):
        self.calls = 0

    def generate(
        self, memo_text, retry_context=None, context=None, reference_date=None,
        existing_closure_period_start_date=None, existing_closure_period_end_date=None,
        candidate_start_date=None, candidate_end_date=None,
        existing_start_date=None, existing_end_date=None,
    ):
        self.calls += 1
        raise LlmApiError("stub failure")


class _FlakyOnceLlmCall:
    """1回目はLlmApiErrorを送出し、2回目(即時リトライ)で成功するスタブ
    (api-call-failure-handling.md 方針1、_generate_with_api_retry()の成功系検証用)。"""

    def __init__(self, instance):
        self._instance = instance
        self.calls = 0

    def generate(
        self, memo_text, retry_context=None, context=None, reference_date=None,
        existing_closure_period_start_date=None, existing_closure_period_end_date=None,
        candidate_start_date=None, candidate_end_date=None,
        existing_start_date=None, existing_end_date=None,
    ):
        self.calls += 1
        if self.calls == 1:
            raise LlmApiError("stub failure")
        return self._instance


class _FlakyOnceReplyClient:
    """1回目はReplyApiErrorを送出し、2回目(即時リトライ)で成功するスタブ
    (api-call-failure-handling.md 方針2、_reply_with_retry()の成功系検証用)。"""

    def __init__(self):
        self.calls = 0
        self.sent = []
        self.quick_replies_sent = []

    def reply(self, reply_token, message_text, *, quick_reply=None):
        self.calls += 1
        if self.calls == 1:
            raise ReplyApiError("stub failure")
        self.sent.append((reply_token, message_text))
        self.quick_replies_sent.append(quick_reply)


class _AlwaysFailingReplyClient:
    """常にReplyApiErrorを送出するスタブ(api-call-failure-handling.md 方針2、
    2回とも失敗しreply_sent=Falseで諦めるケースの検証用)。"""

    def __init__(self):
        self.calls = 0

    def reply(self, reply_token, message_text, *, quick_reply=None):
        self.calls += 1
        raise ReplyApiError("stub failure")


def test_process_memo_event_ignores_non_text_message():
    reply_client = InMemoryReplyClient()
    result = process_memo_event(
        {"message": {"type": "image"}, "replyToken": "t", "source": {"userId": "U1"}},
        _StubLlmCall([TEST_CASES["G1_new_basic"]]),
        reply_client,
    )
    check("非テキストメッセージはhandled=False", result.handled is False)
    check("非テキストメッセージは返信しない", reply_client.sent == [])


def test_process_memo_event_generated_includes_three_outputs():
    reply_client = InMemoryReplyClient()
    result = process_memo_event(_make_event("新規、ブリティッシュ、牛革"), _StubLlmCall([TEST_CASES["G1_new_basic"]]), reply_client)
    check("generatedはhandled=True", result.handled is True)
    check("generatedは返信送信済み", result.reply_sent is True)
    check("受注内容整理メモの見出しを含む", "【受注内容整理メモ】" in result.reply_text)
    check("納品案内の下書きの見出しを含む", "【納品案内の下書き】" in result.reply_text)
    check("お手入れ案内の下書きの見出しを含む", "【お手入れ案内の下書き】" in result.reply_text)
    check("order_summary.bodyが含まれる", TEST_CASES["G1_new_basic"]["order_summary"]["body"] in result.reply_text)
    check("character_limit_exceeded=False(通常長)", result.character_limit_exceeded is False)


def test_count_utf16_code_units_counts_surrogate_pairs_as_two():
    # サロゲートペアとなる文字(絵文字等、U+10000以上)はUTF-16で2コード単位を消費する。
    check("ASCII文字はコードポイント数と一致", count_utf16_code_units("abc") == 3)
    check("サロゲートペア文字は2コード単位", count_utf16_code_units("\U0001F600") == 2)


def test_check_message_length_within_line_limit_boundary():
    check("5000文字ちょうどはTrue", check_message_length_within_line_limit("あ" * 5000) is True)
    check("5001文字はFalse", check_message_length_within_line_limit("あ" * 5001) is False)


def test_check_soft_length_threshold_for_monitoring_boundary():
    # character-limit-fallback-design.md「ソフト閾値監視」節。aircon-pasha/course-set-
    # pasha/line-reservation-aiと同じ暫定値(1,000文字)の境界確認。
    check("1000文字ちょうどはNone", check_soft_length_threshold_for_monitoring("あ" * 1000) is None)
    check("1001文字は長さを返す", check_soft_length_threshold_for_monitoring("あ" * 1001) == 1001)


def test_process_memo_event_generated_over_soft_threshold_logs_warning_but_sends_normally():
    # ソフト閾値(1,000文字)を超えるがハード上限(5,000文字)以内の場合、通常どおり
    # 下書きを送信し(フォールバックしない)、監視用の警告ログのみを出力することを確認する。
    over_soft_threshold = copy.deepcopy(TEST_CASES["G1_new_basic"])
    over_soft_threshold["delivery_notice"]["body"] = "あ" * 1200
    reply_client = InMemoryReplyClient()

    log_records = []
    handler = logging.Handler()
    handler.emit = log_records.append
    target_logger = logging.getLogger("cloud_function_webhook")
    previous_level = target_logger.level
    target_logger.addHandler(handler)
    target_logger.setLevel(logging.WARNING)
    try:
        result = process_memo_event(
            _make_event("新規、ブリティッシュ、牛革"), _StubLlmCall([over_soft_threshold]), reply_client,
        )
    finally:
        target_logger.removeHandler(handler)
        target_logger.setLevel(previous_level)

    check("ソフト閾値超過でもhandled=True", result.handled is True)
    check("ソフト閾値超過でも返信送信済み", result.reply_sent is True)
    check("character_limit_exceeded=False(ハード上限未満)", result.character_limit_exceeded is False)
    check("下書き本文はそのまま送信される", "【納品案内の下書き】" in reply_client.sent[0][1])
    check("soft_length_threshold_exceededのログが1件出力される", len(log_records) == 1)
    check("ログのevent値がsoft_length_threshold_exceeded", log_records[0].event == "soft_length_threshold_exceeded")
    check("ログのlengthが1,000文字超", log_records[0].length > 1000)


def test_process_memo_event_generated_over_limit_returns_character_limit_fallback():
    # character-limit-fallback-design.md(フェーズ83): 3出力連結後のテキストが
    # 5,000文字(UTF-16コード単位)を超える場合、下書きを送らずフォールバック文言を返す。
    over_limit = copy.deepcopy(TEST_CASES["G1_new_basic"])
    over_limit["delivery_notice"]["body"] = "あ" * 5000
    reply_client = InMemoryReplyClient()

    result = process_memo_event(_make_event("新規、ブリティッシュ、牛革"), _StubLlmCall([over_limit]), reply_client)

    check("文字数超過時もhandled=True", result.handled is True)
    check("文字数超過時も返信送信済み", result.reply_sent is True)
    check("返信はCHARACTER_LIMIT_FALLBACK_MESSAGE", result.reply_text == CHARACTER_LIMIT_FALLBACK_MESSAGE)
    check("character_limit_exceeded=True", result.character_limit_exceeded is True)
    check("下書き本文は送信しない", "【納品案内の下書き】" not in reply_client.sent[0][1])


def test_process_memo_event_generated_over_limit_omits_limit_notice_and_trial_end_notification():
    # 既存のLlmApiError・検証エラー時フォールバックと同じ扱い: limit_notice・
    # トライアル終了通知は付記しない(character-limit-fallback-design.md 検知・
    # フォールバックのフロー2.)。本来なら生涯最初の生成成功でtrial_end_notification_sent=True
    # になる条件(test_process_memo_event_appends_trial_end_notification_on_first_successと
    # 同じセットアップ)でも、文字数超過フォールバックが優先されることを確認する。
    over_limit = copy.deepcopy(TEST_CASES["G1_new_basic"])
    over_limit["delivery_notice"]["body"] = "あ" * 5000
    profiles, workshops, counters = _make_stores()
    profiles.link("U_CL1", "W_CL1")
    workshops.set_plan("W_CL1", "standard")
    workshops.set_members("W_CL1", "U_CL1", ["U_CL1"])
    workshops.set_profile_collection_step("W_CL1", "completed")

    reply_client = InMemoryReplyClient()
    result = process_memo_event(
        _make_event("新規、ブリティッシュ、牛革", user_id="U_CL1"),
        _StubLlmCall([over_limit]),
        reply_client,
        user_profile_store=profiles,
        workshop_store=workshops,
        usage_counter_store=counters,
        now=FEB,
    )

    check("文字数超過時はcharacter_limit_exceeded=True", result.character_limit_exceeded is True)
    check("トライアル終了通知は便乗しない", result.trial_end_notification_sent is False)
    check("上限接近CTAは添付しない", result.limit_notice_cta_attached is False)
    check("初回生成確認案内も便乗しない(フェーズ179)", result.first_generation_notice_sent is False)
    check(
        "workshop_store側も未送信のままフラグは立たない",
        workshops.get_first_generation_notice_sent("W_CL1") is False,
    )
    check("返信本文はCHARACTER_LIMIT_FALLBACK_MESSAGEそのもの", result.reply_text == CHARACTER_LIMIT_FALLBACK_MESSAGE)


def test_process_memo_event_out_of_scope_returns_message_as_is():
    reply_client = InMemoryReplyClient()
    result = process_memo_event(_make_event("会員は何人まで?"), _StubLlmCall([TEST_CASES["OOS1_membership_question"]]), reply_client)
    check("out_of_scopeはout_of_scope_messageをそのまま返す", result.reply_text == TEST_CASES["OOS1_membership_question"]["out_of_scope_message"])


def test_process_memo_event_insufficient_input_returns_missing_fields_request():
    reply_client = InMemoryReplyClient()
    result = process_memo_event(_make_event("鞍作って"), _StubLlmCall([TEST_CASES["II1_no_category"]]), reply_client)
    check("insufficient_inputはmissing_fields_requestをそのまま返す", result.reply_text == TEST_CASES["II1_no_category"]["missing_fields_request"])


def _cancellation_intent_case_with_portal_placeholder():
    """TEST_CASES["C1_cancellation_intent"]のbodyにはプレースホルダ文字列
    "{Stripeカスタマーポータル URL}" 自体が literal には含まれていない(文面例のみで、
    実際の置換対象マーカーはsubscription-cancellation-flow-design.md 「1. 解約意図検知時の
    案内メッセージ」記載の別の箇所)ため、置換ロジック(render_subscription_procedure_notice)
    自体の検証にはプレースホルダを明示的に含む合成フィクスチャを使う。"""
    from cloud_function_webhook import PORTAL_LINK_PLACEHOLDER

    case = {k: v for k, v in TEST_CASES["C1_cancellation_intent"].items()}
    notice = dict(case["subscription_procedure_notice"])
    notice["body"] = f"下記リンクから解約手続きをお願いいたします。\n{PORTAL_LINK_PLACEHOLDER}"
    case["subscription_procedure_notice"] = notice
    return case


def test_process_memo_event_cancellation_intent_replaces_portal_placeholder():
    reply_client = InMemoryReplyClient()
    provider = InMemoryPortalLinkProvider(url="https://billing.stripe.com/p/session/abc123")
    case = _cancellation_intent_case_with_portal_placeholder()
    result = process_memo_event(
        _make_event("解約したい"), _StubLlmCall([case]), reply_client,
        portal_link_provider=provider,
    )
    check("cancellation_intentはプレースホルダを実URLへ置換する", "https://billing.stripe.com/p/session/abc123" in result.reply_text)
    check("cancellation_intentはプレースホルダ文字列を残さない", "{Stripeカスタマーポータル URL}" not in result.reply_text)


def test_process_memo_event_cancellation_intent_falls_back_when_provider_missing():
    reply_client = InMemoryReplyClient()
    case = _cancellation_intent_case_with_portal_placeholder()
    result = process_memo_event(_make_event("解約したい"), _StubLlmCall([case]), reply_client)
    check("provider未接続時は安全側フォールバック文言を返す", result.reply_text == PORTAL_LINK_UNAVAILABLE_FALLBACK)


def test_process_memo_event_cancellation_unclear_does_not_need_provider():
    reply_client = InMemoryReplyClient()
    result = process_memo_event(_make_event("やめようかな"), _StubLlmCall([TEST_CASES["C3_cancellation_unclear"]]), reply_client)
    check("cancellation_unclearはincludes_portal_link=Falseのためbodyをそのまま返す", result.reply_text == TEST_CASES["C3_cancellation_unclear"]["subscription_procedure_notice"]["body"])


def test_process_memo_event_cancellation_intent_rejects_non_contractor():
    """フェーズ続き334: subscription-cancellation-flow-design.md「複数職人プラン固有の
    論点」の仮決め方針(契約者本人以外からの解約意図表明には「契約者様にご確認ください」
    趣旨の案内に留める)が、checkout_intent分岐と同じ契約者チェックとして配線されたことを
    検証する(フェーズ続き333で発見した未配線への対応)。"""
    profiles, workshops, _ = _make_stores()
    profiles.link("U_CONTRACTOR", "W_CANCEL_MULTI")
    workshops.set_plan("W_CANCEL_MULTI", "multi_craftsman")
    workshops.set_members("W_CANCEL_MULTI", "U_CONTRACTOR", ["U_CONTRACTOR", "U_MEMBER"])
    workshops.set_profile_collection_step("W_CANCEL_MULTI", "completed")
    profiles.link("U_MEMBER", "W_CANCEL_MULTI")
    reply_client = InMemoryReplyClient()

    result = process_memo_event(
        _make_event("解約したい", user_id="U_MEMBER"),
        _StubLlmCall([TEST_CASES["C1_cancellation_intent"]]), reply_client,
        user_profile_store=profiles, workshop_store=workshops,
    )
    check("契約者以外はCONTRACTOR_ONLY_CANCELLATION_NOTICEを返す", result.reply_text == CONTRACTOR_ONLY_CANCELLATION_NOTICE)


def test_process_memo_event_downgrade_intent_rejects_non_contractor():
    profiles, workshops, _ = _make_stores()
    profiles.link("U_CONTRACTOR", "W_DOWNGRADE_MULTI")
    workshops.set_plan("W_DOWNGRADE_MULTI", "multi_craftsman")
    workshops.set_members("W_DOWNGRADE_MULTI", "U_CONTRACTOR", ["U_CONTRACTOR", "U_MEMBER"])
    workshops.set_profile_collection_step("W_DOWNGRADE_MULTI", "completed")
    profiles.link("U_MEMBER", "W_DOWNGRADE_MULTI")
    reply_client = InMemoryReplyClient()

    result = process_memo_event(
        _make_event("プラン下げたい", user_id="U_MEMBER"),
        _StubLlmCall([TEST_CASES["C2_downgrade_intent"]]), reply_client,
        user_profile_store=profiles, workshop_store=workshops,
    )
    check("契約者以外はdowngrade_intentでもCONTRACTOR_ONLY_CANCELLATION_NOTICEを返す", result.reply_text == CONTRACTOR_ONLY_CANCELLATION_NOTICE)


def test_process_memo_event_cancellation_intent_allows_contractor_with_stores_connected():
    """3依存(user_profile_store・workshop_store)が揃っていても、契約者本人からの
    cancellation_intentは従来通りsubscription_procedure_notice.bodyを返す(回帰確認)。"""
    profiles, workshops, _ = _make_stores()
    _link_contractor_workshop(profiles, workshops, "U_CONTRACTOR", "W_CANCEL_SOLO")
    reply_client = InMemoryReplyClient()
    provider = InMemoryPortalLinkProvider(url="https://billing.stripe.com/p/session/solo123")
    case = _cancellation_intent_case_with_portal_placeholder()

    result = process_memo_event(
        _make_event("解約したい", user_id="U_CONTRACTOR"),
        _StubLlmCall([case]), reply_client,
        user_profile_store=profiles, workshop_store=workshops, portal_link_provider=provider,
    )
    check("契約者本人は従来通りポータルURL案内を返す", "https://billing.stripe.com/p/session/solo123" in result.reply_text)
    check("契約者本人はCONTRACTOR_ONLY_CANCELLATION_NOTICEを返さない", result.reply_text != CONTRACTOR_ONLY_CANCELLATION_NOTICE)


def test_process_memo_event_cancellation_intent_unlinked_user_unaffected_by_contractor_check():
    """未連携user_id(workshop_id=None)の場合は契約者判定自体が成立しないため、
    契約者チェック分岐を素通りし従来通りsubscription_procedure_notice.bodyを返す。"""
    profiles, workshops, _ = _make_stores()
    reply_client = InMemoryReplyClient()

    result = process_memo_event(
        _make_event("解約したい", user_id="U_UNLINKED"),
        _StubLlmCall([TEST_CASES["C1_cancellation_intent"]]), reply_client,
        user_profile_store=profiles, workshop_store=workshops,
    )
    check(
        "未連携user_idはCONTRACTOR_ONLY_CANCELLATION_NOTICEではなく従来のportal_link_provider未接続"
        "フォールバック(PORTAL_LINK_UNAVAILABLE_FALLBACK)を返す(C1はincludes_portal_link=True)",
        result.reply_text == PORTAL_LINK_UNAVAILABLE_FALLBACK,
    )


def test_process_memo_event_checkout_intent_returns_notice_body():
    reply_client = InMemoryReplyClient()
    result = process_memo_event(_make_event("有料プラン始めたい"), _StubLlmCall([TEST_CASES["CO1_checkout_intent"]]), reply_client)
    check("checkout_intentはcheckout_notice.bodyを返す", result.reply_text == TEST_CASES["CO1_checkout_intent"]["checkout_notice"]["body"])
    check("checkout_session_client未接続時はcheckout_urlを発行しない", result.checkout_url is None)


# course-set-pashaフェーズ241が発見した「schema statusにフィールドを追加したまま
# format_reply_text()への配線を忘れる」バグ(ValueErrorで契約者への返信が失敗する)が
# 本ventureにも存在しないか横断確認したところ、workshop_invite_request/
# workshop_invite_request_unclear(2026-09-13 01:00 UTC追加、厳守事項7c)がformat_reply_text()に
# 一度も配線されていなかった(cloud_function_webhook.py側で修正・本テストで検知するテストも
# 今回新規追加)。checkout_intent同様、workshop_invite_notice.bodyをそのまま返すだけで
# includes_invite_codeは常にfalseのためURLプレースホルダ置換相当の処理は不要。
def test_process_memo_event_workshop_invite_request_returns_notice_body():
    reply_client = InMemoryReplyClient()
    result = process_memo_event(_make_event("職人を追加したい"), _StubLlmCall([TEST_CASES["WIR1_workshop_invite_request"]]), reply_client)
    check("workshop_invite_requestはworkshop_invite_notice.bodyを返す", result.reply_text == TEST_CASES["WIR1_workshop_invite_request"]["workshop_invite_notice"]["body"])


def test_process_memo_event_workshop_invite_request_unclear_returns_notice_body():
    reply_client = InMemoryReplyClient()
    result = process_memo_event(_make_event("追加できる?"), _StubLlmCall([TEST_CASES["WIR2_workshop_invite_request_unclear"]]), reply_client)
    check("workshop_invite_request_unclearはworkshop_invite_notice.bodyを返す", result.reply_text == TEST_CASES["WIR2_workshop_invite_request_unclear"]["workshop_invite_notice"]["body"])


# closure-period-input-flow-design.md(フェーズ417)6節「次回候補」のWebhookハンドラ配線
# (751行目付近のcontractor_transfer分岐と対称の位置)。schema側に5状態・2フィールドを
# 追加したまま(フェーズ418)format_reply_text()への配線を忘れる、WIR1/WIR2と同型の
# 既知バグパターンを踏襲しないための回帰テスト(フェーズ続き504)。
def test_process_memo_event_closure_period_registration_selection_returns_notice_body():
    reply_client = InMemoryReplyClient()
    result = process_memo_event(
        _make_event("年末年始は12/29〜1/5まで休業します"),
        _StubLlmCall([TEST_CASES["CP1_closure_period_registration_selection"]]),
        reply_client,
    )
    check(
        "closure_period_registration_selectionはclosure_period_notice.bodyを返す",
        result.reply_text == TEST_CASES["CP1_closure_period_registration_selection"]["closure_period_notice"]["body"],
    )


def test_process_memo_event_closure_period_registration_selection_writes_pending_registration():
    """kura-pashaフェーズ422で是正した配線漏れの検証。contractor_transfer側で
    フェーズ420〜421に発見・是正した配線漏れ(start_pending_contractor_transferが
    未呼び出しで確認フロー自体が到達不能だった)と同型のバグが、closure_period_
    registration側ではset_pending_closure_period_registration()自体が本venture
    作成時から一度も呼び出されていないという、より根本的な形で存在していたことの
    回帰テスト。status=closure_period_registration_selectionかつworkshop_storeが
    渡されている場合、closure_period_notice.start_date/end_dateでstart_pending_
    closure_period_registration()を呼び出し、pending_closure_period_registration
    (date型に変換済み)が書き込まれることを確認する。"""
    profiles, workshops, counters = _make_stores()
    profiles.link("U_CP_CRAFTSMAN", "W_CP")
    workshops.set_plan("W_CP", "standard")
    workshops.set_members("W_CP", "U_CP_CRAFTSMAN", ["U_CP_CRAFTSMAN"])
    workshops.set_profile_collection_step("W_CP", "completed")
    workshops.set_trial_start_at("W_CP", FEB)
    workshops.set_trial_generation_used("W_CP", True)
    workshops.set_subscription_status("W_CP", "active")

    reply_client = InMemoryReplyClient()
    result = process_memo_event(
        _make_event("年末年始は12/29〜1/5まで休業します", user_id="U_CP_CRAFTSMAN"),
        _StubLlmCall([TEST_CASES["CP1_closure_period_registration_selection"]]), reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        now=FEB,
    )
    check(
        "pending書き込み後もLLMのclosure_period_notice.bodyをそのまま返す",
        result.reply_text == TEST_CASES["CP1_closure_period_registration_selection"]["closure_period_notice"]["body"],
    )
    pending = workshops.get_pending_closure_period_registration("W_CP")
    check("pending_closure_period_registrationが新規に書き込まれる(フェーズ421までの配線漏れの是正)", pending is not None)
    check(
        "start_date/end_dateはclosure_period_notice.start_date/end_dateをdate型に変換した値",
        pending is not None and pending.start_date == date(2026, 12, 29) and pending.end_date == date(2027, 1, 5),
    )


def test_process_memo_event_closure_period_registration_unclear_returns_notice_body():
    reply_client = InMemoryReplyClient()
    result = process_memo_event(
        _make_event("年末年始しばらく休みます"),
        _StubLlmCall([TEST_CASES["CP2_closure_period_registration_unclear"]]),
        reply_client,
    )
    check(
        "closure_period_registration_unclearはclosure_period_notice.bodyを返す",
        result.reply_text == TEST_CASES["CP2_closure_period_registration_unclear"]["closure_period_notice"]["body"],
    )


def test_process_memo_event_closure_period_registration_confirmed_returns_confirmation_body():
    reply_client = InMemoryReplyClient()
    result = process_memo_event(
        _make_event("はい"),
        _StubLlmCall([TEST_CASES["CPC1_closure_period_registration_confirmed"]]),
        reply_client,
    )
    check(
        "closure_period_registration_confirmedはclosure_period_confirmation.bodyを返す",
        result.reply_text == TEST_CASES["CPC1_closure_period_registration_confirmed"]["closure_period_confirmation"]["body"],
    )


def test_process_memo_event_closure_period_registration_cancelled_returns_confirmation_body():
    reply_client = InMemoryReplyClient()
    result = process_memo_event(
        _make_event("いいえ"),
        _StubLlmCall([TEST_CASES["CPC2_closure_period_registration_cancelled"]]),
        reply_client,
    )
    check(
        "closure_period_registration_cancelledはclosure_period_confirmation.bodyを返す",
        result.reply_text == TEST_CASES["CPC2_closure_period_registration_cancelled"]["closure_period_confirmation"]["body"],
    )


def test_process_memo_event_closure_period_registration_reconfirm_unclear_returns_confirmation_body():
    reply_client = InMemoryReplyClient()
    result = process_memo_event(
        _make_event("んー"),
        _StubLlmCall([TEST_CASES["CPC3_closure_period_registration_reconfirm_unclear"]]),
        reply_client,
    )
    check(
        "closure_period_registration_reconfirm_unclearはclosure_period_confirmation.bodyを返す",
        result.reply_text
        == TEST_CASES["CPC3_closure_period_registration_reconfirm_unclear"]["closure_period_confirmation"]["body"],
    )


# kura-pashaフェーズ423: closure-period-input-flow-design.md3節の確認応答受信後の
# apply_closure_period_registration()/cancel_pending_closure_period_registration()
# 呼び出し配線(is_closure_period_registration_confirmation_context()・
# MESSAGE_CONTEXT_CLOSURE_PERIOD_REGISTRATION_CONFIRMATION・
# _process_closure_period_registration_confirmation()を新設)の検証。上記の
# test_process_memo_event_closure_period_registration_confirmed_returns_confirmation_body
# 等はworkshop_store未指定(format_reply_text()のみの検証)だったため、3ストアを
# 実際に渡してcontractor_transfer_confirmation系(916行目付近)と対称に検証する。
def test_process_memo_event_wires_closure_period_registration_confirmation_confirmed_from_store():
    """契約者本人がpending_closure_period_registration存在時に返信した場合、
    is_closure_period_registration_confirmation_context()経由で(b2)の文脈が
    LLM呼び出しへ注入され、status=closure_period_registration_confirmedなら
    apply_closure_period_registration()でclosure_periodが実際に更新されることを
    確認する(_process_contractor_transfer_confirmationと同型)。"""
    profiles, workshops, counters = _make_stores()
    profiles.link("U_CPC_CONTRACTOR", "W_CPC")
    workshops.set_plan("W_CPC", "standard")
    workshops.set_members("W_CPC", "U_CPC_CONTRACTOR", ["U_CPC_CONTRACTOR"])
    workshops.set_profile_collection_step("W_CPC", "completed")
    workshops.set_pending_closure_period_registration(
        "W_CPC",
        PendingClosurePeriodRegistration(start_date=date(2026, 12, 29), end_date=date(2027, 1, 5)),
    )

    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["CPC1_closure_period_registration_confirmed"]])
    result = process_memo_event(
        _make_event("はい、お願いします", user_id="U_CPC_CONTRACTOR"),
        llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        now=FEB,
    )

    check(
        "肯定応答時はclosure_period_confirmation.bodyを返す",
        result.reply_text
        == TEST_CASES["CPC1_closure_period_registration_confirmed"]["closure_period_confirmation"]["body"],
    )
    check(
        "closure_period_registration_confirmation_sent=True",
        result.closure_period_registration_confirmation_sent is True,
    )
    check(
        "LLM呼び出しに(b2)の文脈(kindのみ)が注入される",
        llm_call.calls[0][2] == {"kind": MESSAGE_CONTEXT_CLOSURE_PERIOD_REGISTRATION_CONFIRMATION},
    )
    check(
        "closure_periodが実際に新しい期間で更新される",
        workshops.get_closure_period("W_CPC") == ClosurePeriod(date(2026, 12, 29), date(2027, 1, 5)),
    )
    check(
        "確定処理によりpending_closure_period_registrationは削除される",
        workshops.get_pending_closure_period_registration("W_CPC") is None,
    )
    check(
        "この経路ではprocess_generation_request()を経由しないためusage_counterは加算されない",
        counters.get("W_CPC") is None,
    )
    check(
        "(b2)経路のLLM呼び出しにcandidate_start_date/candidate_end_dateが"
        "pending_closure_period_registrationの値で渡る(フェーズ432)",
        llm_call.calls[0][6] == "2026-12-29" and llm_call.calls[0][7] == "2027-01-05",
    )
    check(
        "closure_period未設定時はexisting_start_date/existing_end_dateがNoneで渡る(フェーズ432)",
        llm_call.calls[0][8] is None and llm_call.calls[0][9] is None,
    )


def test_process_memo_event_wires_closure_period_registration_confirmation_candidate_and_existing_dates_when_set():
    """フェーズ432で新規配線したcandidate_start_date・candidate_end_date・
    existing_start_date・existing_end_dateのうち、closure_periodが既に設定済みの
    workshopでは既存期間の値がexisting_start_date/existing_end_dateとしてLLM呼び
    出しへ渡ることを確認する(confirmed_from_storeテストはclosure_period未設定の
    ケースのみを検証していたため、設定済みケースを別テストとして補う)。"""
    profiles, workshops, counters = _make_stores()
    profiles.link("U_CPC_CONTRACTOR5", "W_CPC5")
    workshops.set_plan("W_CPC5", "standard")
    workshops.set_members("W_CPC5", "U_CPC_CONTRACTOR5", ["U_CPC_CONTRACTOR5"])
    workshops.set_profile_collection_step("W_CPC5", "completed")
    workshops.set_closure_period("W_CPC5", ClosurePeriod(date(2026, 8, 10), date(2026, 8, 13)))
    workshops.set_pending_closure_period_registration(
        "W_CPC5",
        PendingClosurePeriodRegistration(start_date=date(2026, 12, 29), end_date=date(2027, 1, 5)),
    )

    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["CPC1_closure_period_registration_confirmed"]])
    process_memo_event(
        _make_event("はい、お願いします", user_id="U_CPC_CONTRACTOR5"),
        llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        now=FEB,
    )

    check(
        "candidate_start_date/candidate_end_dateはpending値のまま渡る(既存期間の有無と無関係)",
        llm_call.calls[0][6] == "2026-12-29" and llm_call.calls[0][7] == "2027-01-05",
    )
    check(
        "closure_period設定済み時はexisting_start_date/existing_end_dateに現在値が渡る(フェーズ432)",
        llm_call.calls[0][8] == "2026-08-10" and llm_call.calls[0][9] == "2026-08-13",
    )


def test_process_memo_event_wires_closure_period_registration_confirmation_cancelled_from_store():
    """status=closure_period_registration_cancelledの場合、cancel_pending_closure_
    period_registration()でpending_closure_period_registrationのみ削除され、
    closure_periodは更新されないことを確認する(design 3節)。"""
    profiles, workshops, counters = _make_stores()
    profiles.link("U_CPC_CONTRACTOR2", "W_CPC2")
    workshops.set_plan("W_CPC2", "standard")
    workshops.set_members("W_CPC2", "U_CPC_CONTRACTOR2", ["U_CPC_CONTRACTOR2"])
    workshops.set_profile_collection_step("W_CPC2", "completed")
    workshops.set_closure_period("W_CPC2", ClosurePeriod(date(2026, 8, 10), date(2026, 8, 13)))
    workshops.set_pending_closure_period_registration(
        "W_CPC2",
        PendingClosurePeriodRegistration(start_date=date(2026, 12, 29), end_date=date(2027, 1, 5)),
    )

    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["CPC2_closure_period_registration_cancelled"]])
    result = process_memo_event(
        _make_event("やっぱりキャンセルでお願いします", user_id="U_CPC_CONTRACTOR2"),
        llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        now=FEB,
    )

    check(
        "否定応答時はclosure_period_confirmation.bodyを返す",
        result.reply_text
        == TEST_CASES["CPC2_closure_period_registration_cancelled"]["closure_period_confirmation"]["body"],
    )
    check(
        "closure_period_registration_confirmation_sent=True",
        result.closure_period_registration_confirmation_sent is True,
    )
    check(
        "キャンセル時は既存closure_periodを更新しない",
        workshops.get_closure_period("W_CPC2") == ClosurePeriod(date(2026, 8, 10), date(2026, 8, 13)),
    )
    check(
        "キャンセル時もpending_closure_period_registrationは削除される",
        workshops.get_pending_closure_period_registration("W_CPC2") is None,
    )


def test_process_memo_event_wires_closure_period_registration_confirmation_reconfirm_unclear_from_store():
    """status=closure_period_registration_reconfirm_unclearの場合、
    pending_closure_period_registrationを維持したまま何もしないことを確認する
    (design 3節、本venture側はexpires_atを持たないため次回以降も判定対象)。"""
    profiles, workshops, counters = _make_stores()
    profiles.link("U_CPC_CONTRACTOR3", "W_CPC3")
    workshops.set_plan("W_CPC3", "standard")
    workshops.set_members("W_CPC3", "U_CPC_CONTRACTOR3", ["U_CPC_CONTRACTOR3"])
    workshops.set_profile_collection_step("W_CPC3", "completed")
    workshops.set_pending_closure_period_registration(
        "W_CPC3",
        PendingClosurePeriodRegistration(start_date=date(2026, 12, 29), end_date=date(2027, 1, 5)),
    )

    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["CPC3_closure_period_registration_reconfirm_unclear"]])
    result = process_memo_event(
        _make_event("んー", user_id="U_CPC_CONTRACTOR3"),
        llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        now=FEB,
    )

    check(
        "不明瞭応答時はclosure_period_confirmation.bodyを返す",
        result.reply_text
        == TEST_CASES["CPC3_closure_period_registration_reconfirm_unclear"]["closure_period_confirmation"]["body"],
    )
    check(
        "closure_period_registration_confirmation_sent=True",
        result.closure_period_registration_confirmation_sent is True,
    )
    check(
        "不明瞭時はclosure_periodを更新しない(未設定のまま)",
        workshops.get_closure_period("W_CPC3") is None,
    )
    check(
        "不明瞭時はpending_closure_period_registrationを維持する",
        workshops.get_pending_closure_period_registration("W_CPC3") is not None,
    )


def test_process_memo_event_does_not_trigger_closure_period_registration_confirmation_for_non_contractor_sender():
    """is_closure_period_registration_confirmation_context()は送信者がcontractor_
    user_idと一致しない場合Falseを返す(design 3節・5節)ため、契約者以外からの
    メッセージでは(b2)は発火せず通常の生成フローに進むことを確認する(回帰確認)。"""
    profiles, workshops, counters = _make_stores()
    profiles.link("U_CPC_OTHER", "W_CPC4")
    workshops.set_plan("W_CPC4", "standard")
    workshops.set_members("W_CPC4", "U_CPC_CONTRACTOR4", ["U_CPC_CONTRACTOR4", "U_CPC_OTHER"])
    workshops.set_profile_collection_step("W_CPC4", "completed")
    workshops.set_pending_closure_period_registration(
        "W_CPC4",
        PendingClosurePeriodRegistration(start_date=date(2026, 12, 29), end_date=date(2027, 1, 5)),
    )

    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"]])
    result = process_memo_event(
        _make_event("新規、ブリティッシュ、牛革", user_id="U_CPC_OTHER"),
        llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        now=FEB,
    )

    check(
        "契約者以外からの返信では(b2)は発火せず通常生成が行われる",
        result.reply_text is not None and "受注内容整理メモ" in result.reply_text,
    )
    check(
        "closure_period_registration_confirmation_sent=False",
        result.closure_period_registration_confirmation_sent is False,
    )
    check("通常生成経路ではLLM呼び出しにcontextが渡らない", llm_call.calls[0][2] is None)


# ---------------------------------------------------------------------------
# process_memo_event() の checkout_intent 実Checkout Session発行(フェーズ72)
#
# checkout-initiation-flow-design.md 5節末尾で次の課題として残していた
# 「意図検知(メッセージでcheckout_intentを検知した経路)からの実際のCheckout Session
# 発行(handle_checkout_intentのmessage event側配線)」に対応する。process_postback_event()
# と共通のresolve_checkout_intent()を、status=checkout_intentかつcheckout_session_client・
# user_profile_store・workshop_storeの3つが揃った場合のみ呼び出す設計のテスト。
# ---------------------------------------------------------------------------

def test_process_memo_event_checkout_intent_issues_real_checkout_session_when_connected():
    profiles, workshops, _ = _make_stores()
    _link_contractor_workshop(profiles, workshops, "U_CONTRACTOR", "W_MEMO_CHECKOUT")
    reply_client = InMemoryReplyClient()
    checkout_client = InMemoryCheckoutSessionClient()

    result = process_memo_event(
        _make_event("有料プラン始めたい", user_id="U_CONTRACTOR"),
        _StubLlmCall([TEST_CASES["CO1_checkout_intent"]]), reply_client,
        user_profile_store=profiles, workshop_store=workshops, checkout_session_client=checkout_client,
    )
    check("3依存が揃うとcheckout_notice.bodyではなく実URL案内を返す", result.reply_text == format_checkout_reply_message(result.checkout_url))
    check("checkout_urlがInMemoryCheckoutSessionClientの固定URL", result.checkout_url == "https://checkout.stripe.com/stub-session")
    check("client_reference_idはworkshop_id", checkout_client.calls[0]["client_reference_id"] == "W_MEMO_CHECKOUT")
    check("plan_id未指定(メッセージ起点)時はDEFAULT_CHECKOUT_PLAN(standard)が使われる", checkout_client.calls[0]["line_items"][0]["price"].endswith("standard_PLACEHOLDER"))


def test_process_memo_event_checkout_intent_requires_linking_when_unlinked_with_client_connected():
    profiles, workshops, _ = _make_stores()
    reply_client = InMemoryReplyClient()
    checkout_client = InMemoryCheckoutSessionClient()

    result = process_memo_event(
        _make_event("有料プラン始めたい", user_id="U_UNLINKED"),
        _StubLlmCall([TEST_CASES["CO1_checkout_intent"]]), reply_client,
        user_profile_store=profiles, workshop_store=workshops, checkout_session_client=checkout_client,
    )
    check("未連携user_idはLINKING_REQUIRED_MESSAGEを返す", result.reply_text == LINKING_REQUIRED_MESSAGE)
    check("未連携user_idはCheckout Sessionを作らない", checkout_client.calls == [])


def test_process_memo_event_checkout_intent_rejects_non_contractor():
    profiles, workshops, _ = _make_stores()
    profiles.link("U_CONTRACTOR", "W_MEMO_MULTI")
    workshops.set_plan("W_MEMO_MULTI", "multi_craftsman")
    workshops.set_members("W_MEMO_MULTI", "U_CONTRACTOR", ["U_CONTRACTOR", "U_MEMBER"])
    workshops.set_profile_collection_step("W_MEMO_MULTI", "completed")
    profiles.link("U_MEMBER", "W_MEMO_MULTI")
    reply_client = InMemoryReplyClient()
    checkout_client = InMemoryCheckoutSessionClient()

    result = process_memo_event(
        _make_event("有料プラン始めたい", user_id="U_MEMBER"),
        _StubLlmCall([TEST_CASES["CO1_checkout_intent"]]), reply_client,
        user_profile_store=profiles, workshop_store=workshops, checkout_session_client=checkout_client,
    )
    check("契約者以外はCONTRACTOR_ONLY_CHECKOUT_NOTICEを返す", result.reply_text == CONTRACTOR_ONLY_CHECKOUT_NOTICE)
    check("契約者以外はCheckout Sessionを作らない", checkout_client.calls == [])


def test_process_memo_event_checkout_intent_rejects_when_already_subscribed():
    profiles, workshops, _ = _make_stores()
    _link_contractor_workshop(profiles, workshops, "U_CONTRACTOR", "W_MEMO_ACTIVE")
    workshops.set_subscription_status("W_MEMO_ACTIVE", "active")
    reply_client = InMemoryReplyClient()
    checkout_client = InMemoryCheckoutSessionClient()

    result = process_memo_event(
        _make_event("有料プラン始めたい", user_id="U_CONTRACTOR"),
        _StubLlmCall([TEST_CASES["CO1_checkout_intent"]]), reply_client,
        user_profile_store=profiles, workshop_store=workshops, checkout_session_client=checkout_client,
    )
    check("契約中(active)はALREADY_SUBSCRIBED_NOTICEを返す", result.reply_text == ALREADY_SUBSCRIBED_NOTICE)
    check("契約中(active)はCheckout Sessionを作らない", checkout_client.calls == [])


def test_process_memo_event_pricing_inquiry_does_not_issue_checkout_session():
    profiles, workshops, _ = _make_stores()
    _link_contractor_workshop(profiles, workshops, "U_CONTRACTOR", "W_MEMO_PRICING")
    reply_client = InMemoryReplyClient()
    checkout_client = InMemoryCheckoutSessionClient()

    result = process_memo_event(
        _make_event("料金はいくらですか", user_id="U_CONTRACTOR"),
        _StubLlmCall([TEST_CASES["CO2_pricing_inquiry"]]), reply_client,
        user_profile_store=profiles, workshop_store=workshops, checkout_session_client=checkout_client,
    )
    check("pricing_inquiryはcheckout_session_client接続時もcheckout_notice.bodyのまま", result.reply_text == TEST_CASES["CO2_pricing_inquiry"]["checkout_notice"]["body"])
    check("pricing_inquiryはCheckout Sessionを作らない", checkout_client.calls == [])


# ---------------------------------------------------------------------------
# process_memo_event() の workshop_invite_request 実招待コード発行(フェーズ192)
#
# resolve_checkout_intent()(フェーズ72)と非対称に、workshop_invite_request検知後に
# 実際にissue_invite_code_for_workshop()を呼び出すcall site自体が本フェーズまで存在
# しておらず、invite_store等を接続してもworkshop_invite_notice.bodyの一次応答文言しか
# 返らなかった(実際の招待コードが発行・案内されない)バグを検証する。
# ---------------------------------------------------------------------------

def test_process_memo_event_workshop_invite_request_issues_real_invite_code_when_connected():
    profiles, workshops, _ = _make_stores()
    workshop_id, contractor_id = _make_multi_craftsman_workshop(profiles, workshops, workshop_id="W_MEMO_INVITE")
    reply_client = InMemoryReplyClient()
    invite_store = InMemoryLinkingCodeStore()

    result = process_memo_event(
        _make_event("職人を追加したい", user_id=contractor_id),
        _StubLlmCall([TEST_CASES["WIR1_workshop_invite_request"]]), reply_client,
        user_profile_store=profiles, workshop_store=workshops, invite_store=invite_store,
        rng=random.Random(1),
    )
    issued_codes = invite_store.items()
    check("招待コードがちょうど1件発行・保存される", len(issued_codes) == 1)
    code, resolved_workshop_id, _issued_at = issued_codes[0]
    check("保存された招待コードの解決先はworkshop_id", resolved_workshop_id == workshop_id)
    check(
        "3依存が揃うとworkshop_invite_notice.bodyではなく実招待コード案内を返す",
        result.reply_text == format_workshop_invite_reply_message(code),
    )


def test_process_memo_event_workshop_invite_request_requires_linking_when_unlinked_with_store_connected():
    profiles, workshops, _ = _make_stores()
    reply_client = InMemoryReplyClient()
    invite_store = InMemoryLinkingCodeStore()

    result = process_memo_event(
        _make_event("職人を追加したい", user_id="U_UNLINKED"),
        _StubLlmCall([TEST_CASES["WIR1_workshop_invite_request"]]), reply_client,
        user_profile_store=profiles, workshop_store=workshops, invite_store=invite_store,
        rng=random.Random(1),
    )
    check("未連携user_idはLINKING_REQUIRED_MESSAGEを返す", result.reply_text == LINKING_REQUIRED_MESSAGE)
    check("未連携user_idは招待コードを発行しない", invite_store.items() == [])


def test_process_memo_event_workshop_invite_request_rejects_non_contractor():
    profiles, workshops, _ = _make_stores()
    workshop_id, contractor_id = _make_multi_craftsman_workshop(profiles, workshops, workshop_id="W_MEMO_INVITE_MEMBER")
    workshops.set_members(workshop_id, contractor_id, [contractor_id, "U_MEMBER"])
    workshops.set_profile_collection_step(workshop_id, "completed")
    profiles.link("U_MEMBER", workshop_id)
    reply_client = InMemoryReplyClient()
    invite_store = InMemoryLinkingCodeStore()

    result = process_memo_event(
        _make_event("職人を追加したい", user_id="U_MEMBER"),
        _StubLlmCall([TEST_CASES["WIR1_workshop_invite_request"]]), reply_client,
        user_profile_store=profiles, workshop_store=workshops, invite_store=invite_store,
        rng=random.Random(1),
    )
    check("契約者以外はCONTRACTOR_ONLY_INVITE_NOTICEを返す", result.reply_text == CONTRACTOR_ONLY_INVITE_NOTICE)
    check("契約者以外は招待コードを発行しない", invite_store.items() == [])


def test_process_memo_event_workshop_invite_request_requires_upgrade_for_standard_plan():
    profiles, workshops, _ = _make_stores()
    _link_contractor_workshop(profiles, workshops, "U_CONTRACTOR", "W_MEMO_INVITE_STANDARD")
    reply_client = InMemoryReplyClient()
    invite_store = InMemoryLinkingCodeStore()

    result = process_memo_event(
        _make_event("職人を追加したい", user_id="U_CONTRACTOR"),
        _StubLlmCall([TEST_CASES["WIR1_workshop_invite_request"]]), reply_client,
        user_profile_store=profiles, workshop_store=workshops, invite_store=invite_store,
        rng=random.Random(1),
    )
    check("standardプランはUPGRADE_REQUIRED_FOR_INVITE_NOTICEを返す", result.reply_text == UPGRADE_REQUIRED_FOR_INVITE_NOTICE)
    check("standardプランは招待コードを発行しない", invite_store.items() == [])


def test_process_memo_event_workshop_invite_request_rejects_when_member_limit_reached():
    profiles, workshops, _ = _make_stores()
    workshop_id, contractor_id = _make_multi_craftsman_workshop(profiles, workshops, workshop_id="W_MEMO_INVITE_FULL")
    workshops.set_members(workshop_id, contractor_id, [contractor_id, "U_M2", "U_M3", "U_M4", "U_M5"])
    workshops.set_profile_collection_step(workshop_id, "completed")
    reply_client = InMemoryReplyClient()
    invite_store = InMemoryLinkingCodeStore()

    result = process_memo_event(
        _make_event("職人を追加したい", user_id=contractor_id),
        _StubLlmCall([TEST_CASES["WIR1_workshop_invite_request"]]), reply_client,
        user_profile_store=profiles, workshop_store=workshops, invite_store=invite_store,
        rng=random.Random(1),
    )
    check(
        "人数上限到達時はINVITE_ISSUANCE_MEMBER_LIMIT_REACHED_NOTICEを返す",
        result.reply_text == INVITE_ISSUANCE_MEMBER_LIMIT_REACHED_NOTICE,
    )
    check("人数上限到達時は招待コードを発行しない", invite_store.items() == [])


def test_process_memo_event_workshop_invite_request_unclear_does_not_issue_code_when_connected():
    profiles, workshops, _ = _make_stores()
    workshop_id, contractor_id = _make_multi_craftsman_workshop(profiles, workshops, workshop_id="W_MEMO_INVITE_UNCLEAR")
    reply_client = InMemoryReplyClient()
    invite_store = InMemoryLinkingCodeStore()

    result = process_memo_event(
        _make_event("追加できる?", user_id=contractor_id),
        _StubLlmCall([TEST_CASES["WIR2_workshop_invite_request_unclear"]]), reply_client,
        user_profile_store=profiles, workshop_store=workshops, invite_store=invite_store,
        rng=random.Random(1),
    )
    check(
        "workshop_invite_request_unclearはinvite_store接続時もworkshop_invite_notice.bodyのまま",
        result.reply_text == TEST_CASES["WIR2_workshop_invite_request_unclear"]["workshop_invite_notice"]["body"],
    )
    check("workshop_invite_request_unclearは招待コードを発行しない", invite_store.items() == [])


def test_process_memo_event_contractor_transfer_expired_notice_returns_body():
    reply_client = InMemoryReplyClient()
    result = process_memo_event(_make_event("(自動注入文脈)"), _StubLlmCall([TEST_CASES["CTE1_contractor_transfer_expired_notice"]]), reply_client)
    check(
        "contractor_transfer_expired_noticeはcontractor_transfer_expired_notice.bodyを返す",
        result.reply_text == TEST_CASES["CTE1_contractor_transfer_expired_notice"]["contractor_transfer_expired_notice"]["body"],
    )


def test_process_memo_event_contractor_transfer_selection_writes_pending_transfer_when_member_matches():
    """フェーズ420で発見した配線漏れ(start_pending_contractor_transferが未呼び出し)を
    フェーズ421で是正したことの検証。status=contractor_transfer_selectionかつ
    specified_member_nameが既存メンバーの表示名と一致する場合、
    resolve_contractor_transfer_target()経由でcandidate_user_idを特定し、
    start_pending_contractor_transfer()でpending_contractor_transferを書き込む
    ことを確認する(これにより次回メッセージでis_contractor_transfer_confirmation_
    context()経由の確認文脈(b)へ遷移できるようになる)。"""
    profiles, workshops, counters = _make_stores()
    profiles.link("U_CT_CONTRACTOR", "W_CT")
    workshops.set_plan("W_CT", "multi_craftsman")
    workshops.set_members(
        "W_CT", "U_CT_CONTRACTOR", ["U_CT_CONTRACTOR", "U_CANDIDATE"],
        display_names={"U_CANDIDATE": "山田"},
    )
    workshops.set_profile_collection_step("W_CT", "completed")
    workshops.set_trial_start_at("W_CT", FEB)
    workshops.set_trial_generation_used("W_CT", True)
    workshops.set_subscription_status("W_CT", "active")

    reply_client = InMemoryReplyClient()
    result = process_memo_event(
        _make_event("契約者を山田さんに交代したいです", user_id="U_CT_CONTRACTOR"),
        _StubLlmCall([TEST_CASES["CT1_contractor_transfer_selection"]]), reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        now=FEB,
    )
    check(
        "一致する場合はLLMのcontractor_transfer_notice.bodyをそのまま返す",
        result.reply_text == TEST_CASES["CT1_contractor_transfer_selection"]["contractor_transfer_notice"]["body"],
    )
    pending = workshops.get_pending_contractor_transfer("W_CT")
    check("pending_contractor_transferが新規に書き込まれる(フェーズ420までの配線漏れの是正)", pending is not None)
    check("pendingのcandidate_user_idはresolve_contractor_transfer_targetが返したuser_id", pending is not None and pending.candidate_user_id == "U_CANDIDATE")
    check("pendingのcandidate_member_nameはLLMが転記したspecified_member_name", pending is not None and pending.candidate_member_name == "山田")
    check("expires_atはrequested_at(=now)+既定expiry_hours", pending is not None and pending.expires_at > FEB)


def test_process_memo_event_contractor_transfer_selection_rejects_when_member_not_found():
    """specified_member_nameがworkshopの既存メンバーのいずれの表示名とも一致しない場合
    (まだ参加していない第三者を指定した場合を含む)、LLMのcontractor_transfer_notice.body
    (確定手続きが進むかのような文言)をそのまま返さず、CT2フィクスチャ
    (contractor_transfer_unclear)と同文のCONTRACTOR_TRANSFER_TARGET_NOT_FOUND_NOTICEへ
    差し替えること、およびpending_contractor_transferを書き込まないことを確認する。"""
    profiles, workshops, counters = _make_stores()
    profiles.link("U_CT2_CONTRACTOR", "W_CT2")
    workshops.set_plan("W_CT2", "multi_craftsman")
    workshops.set_members(
        "W_CT2", "U_CT2_CONTRACTOR", ["U_CT2_CONTRACTOR", "U_OTHER"],
        display_names={"U_OTHER": "田中"},
    )
    workshops.set_profile_collection_step("W_CT2", "completed")
    workshops.set_trial_start_at("W_CT2", FEB)
    workshops.set_trial_generation_used("W_CT2", True)
    workshops.set_subscription_status("W_CT2", "active")

    reply_client = InMemoryReplyClient()
    result = process_memo_event(
        # CT1フィクスチャのspecified_member_nameは「山田」だが、本workshopのメンバー
        # 表示名は「田中」のみのため一致しない。
        _make_event("契約者を山田さんに交代したいです", user_id="U_CT2_CONTRACTOR"),
        _StubLlmCall([TEST_CASES["CT1_contractor_transfer_selection"]]), reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        now=FEB,
    )
    check(
        "一致しない場合はCONTRACTOR_TRANSFER_TARGET_NOT_FOUND_NOTICEへ差し替える",
        result.reply_text == CONTRACTOR_TRANSFER_TARGET_NOT_FOUND_NOTICE,
    )
    check("一致しない場合はpending_contractor_transferを書き込まない", workshops.get_pending_contractor_transfer("W_CT2") is None)


def test_process_memo_event_retries_once_on_validation_error_then_succeeds():
    broken = dict(TEST_CASES["G1_new_basic"])
    broken["delivery_notice"] = dict(broken["delivery_notice"])
    broken["delivery_notice"]["category"] = "repair"  # 厳守事項4違反(category不一致)
    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([broken, TEST_CASES["G1_new_basic"]])
    result = process_memo_event(_make_event("新規、ブリティッシュ、牛革"), llm_call, reply_client)
    check("1回目の検証エラー後、再生成して成功する", result.reply_sent is True)
    check("retried=Trueが記録される", result.retried is True)
    check("再生成は都度1回だけ(合計2回呼ばれる)", len(llm_call.calls) == 2)
    check("2回目の呼び出しにretry_contextが渡される", llm_call.calls[1][1] is not None)


def test_process_memo_event_falls_back_after_second_validation_error():
    broken = dict(TEST_CASES["G1_new_basic"])
    broken["delivery_notice"] = dict(broken["delivery_notice"])
    broken["delivery_notice"]["category"] = "repair"
    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([broken, broken])
    result = process_memo_event(_make_event("新規、ブリティッシュ、牛革"), llm_call, reply_client)
    check("2回とも検証エラーならフォールバック文言を返す", result.reply_text == VALIDATION_FAILURE_FALLBACK_MESSAGE)
    check("validation_errorsが記録される", len(result.validation_errors) > 0)
    check("再生成は1回のみ(合計2回呼ばれる、3回目は呼ばれない)", len(llm_call.calls) == 2)


def test_process_memo_event_falls_back_after_llm_api_error_retried_once():
    reply_client = InMemoryReplyClient()
    llm_call = _AlwaysFailingLlmCall()
    result = process_memo_event(_make_event("新規、ブリティッシュ、牛革"), llm_call, reply_client)
    check("LLM API呼び出し失敗時はAPI_FAILURE_FALLBACK_MESSAGEを返す", result.reply_text == API_FAILURE_FALLBACK_MESSAGE)
    check("api_failure=Trueが記録される", result.api_failure is True)
    check("即時リトライは1回のみ(合計2回呼ばれる)", llm_call.calls == 2)


def test_process_memo_event_succeeds_after_llm_api_error_retried_once():
    # api-call-failure-handling.md 方針1: 1回目のLLM API呼び出し失敗は即時リトライで
    # 救済され、通常どおりgeneratedとして処理が続く(api_failure=Falseのまま)。
    reply_client = InMemoryReplyClient()
    llm_call = _FlakyOnceLlmCall(TEST_CASES["G1_new_basic"])
    result = process_memo_event(_make_event("新規、ブリティッシュ、牛革"), llm_call, reply_client)
    check("リトライ成功時はhandled=True", result.handled is True)
    check("リトライ成功時は返信送信済み", result.reply_sent is True)
    check("リトライ成功時はapi_failure=False", result.api_failure is False)
    check("即時リトライ後に成功(合計2回呼ばれる)", llm_call.calls == 2)


def test_process_memo_event_succeeds_after_reply_api_error_retried_once():
    # api-call-failure-handling.md 方針2: Reply API呼び出し失敗も即時1回のみリトライされ、
    # 成功すれば通常どおりreply_sent=Trueとして扱われる。
    reply_client = _FlakyOnceReplyClient()
    result = process_memo_event(
        _make_event("新規、ブリティッシュ、牛革"), _StubLlmCall([TEST_CASES["G1_new_basic"]]), reply_client
    )
    check("Reply APIリトライ成功時もhandled=True", result.handled is True)
    check("Reply APIリトライ成功時は返信送信済み", result.reply_sent is True)
    check("即時リトライ後に成功(合計2回呼ばれる)", reply_client.calls == 2)


def test_process_memo_event_gives_up_after_reply_api_error_exhausts_retry():
    # api-call-failure-handling.md 方針2: Reply APIが即時リトライ後も失敗し続ける場合、
    # 代替の送達手段(Push API)を持たないため例外を投げずreply_sent=Falseで諦める。
    reply_client = _AlwaysFailingReplyClient()
    result = process_memo_event(
        _make_event("新規、ブリティッシュ、牛革"), _StubLlmCall([TEST_CASES["G1_new_basic"]]), reply_client
    )
    check("Reply API連続失敗時もhandled=True", result.handled is True)
    check("Reply API連続失敗時はreply_sent=False", result.reply_sent is False)
    check("Reply API連続失敗時はreply_textもNone", result.reply_text is None)
    check("即時リトライは1回のみ(合計2回呼ばれる)", reply_client.calls == 2)


# ---------------------------------------------------------------------------
# process_memo_event()のusage_counter_workshop.py連携(フェーズ64)
# ---------------------------------------------------------------------------

def _make_stores():
    return InMemoryUserProfileStore(), InMemoryWorkshopStore(), InMemoryUsageCounterStore()


def test_process_memo_event_blocks_with_trial_period_over_notice():
    profiles, workshops, counters = _make_stores()
    profiles.link("U_TRIAL_OVER", "W_TRIAL_OVER")
    workshops.set_plan("W_TRIAL_OVER", "standard")
    workshops.set_members("W_TRIAL_OVER", "U_TRIAL_OVER", ["U_TRIAL_OVER"])
    workshops.set_profile_collection_step("W_TRIAL_OVER", "completed")
    workshops.set_trial_start_at("W_TRIAL_OVER", FEB)
    workshops.set_trial_generation_used("W_TRIAL_OVER", True)

    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"]])
    result = process_memo_event(
        _make_event("新規、ブリティッシュ、牛革", user_id="U_TRIAL_OVER"),
        llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        now=MAR,
    )
    check("トライアル終了時はTRIAL_PERIOD_OVER_NOTICEを返す", result.reply_text == TRIAL_PERIOD_OVER_NOTICE)
    check("トライアル終了時はgeneration_paused=True", result.generation_paused is True)
    check("トライアル終了時はLLMを呼び出さない", llm_call.calls == [])
    check(
        "トライアル終了時はTRIAL_END_QUICK_REPLYを添付する",
        reply_client.quick_replies_sent[0] is TRIAL_END_QUICK_REPLY,
    )


class _NoQuickReplySupportReplyClient(InMemoryReplyClient):
    """quick_replyを実際に添付できない`ReplyClient`実装の検証用スタブ。

    フェーズ400でPushBackedReplyClient.supports_quick_reply が True に戻った後も、
    `can_attach_button = getattr(reply_client, "supports_quick_reply", True)`分岐
    自体(TRIAL_PERIOD_OVER_NOTICE_NO_BUTTON等への出し分け)は他の実装のために残して
    あるため、その分岐が引き続き正しく動作することを本クライアントで直接確認する。
    """

    supports_quick_reply = False


def test_process_memo_event_blocks_with_trial_period_over_notice_no_button_when_unsupported():
    # フェーズ400: PushBackedReplyClient経由では本分岐はもう通らなくなったが、
    # supports_quick_reply=Falseを公言する`ReplyClient`実装全般に対する分岐自体は
    # 残しているため、直接のReplyClient実装で動作を確認する。
    profiles, workshops, counters = _make_stores()
    profiles.link("U_TRIAL_OVER_NOBTN", "W_TRIAL_OVER_NOBTN")
    workshops.set_plan("W_TRIAL_OVER_NOBTN", "standard")
    workshops.set_members("W_TRIAL_OVER_NOBTN", "U_TRIAL_OVER_NOBTN", ["U_TRIAL_OVER_NOBTN"])
    workshops.set_profile_collection_step("W_TRIAL_OVER_NOBTN", "completed")
    workshops.set_trial_start_at("W_TRIAL_OVER_NOBTN", FEB)
    workshops.set_trial_generation_used("W_TRIAL_OVER_NOBTN", True)

    reply_client = _NoQuickReplySupportReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"]])
    result = process_memo_event(
        _make_event("新規、ブリティッシュ、牛革", user_id="U_TRIAL_OVER_NOBTN"),
        llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        now=MAR,
    )
    check(
        "supports_quick_reply=False時はTRIAL_PERIOD_OVER_NOTICE_NO_BUTTONを返す",
        result.reply_text == TRIAL_PERIOD_OVER_NOTICE_NO_BUTTON,
    )
    check(
        "supports_quick_reply=False時はquick_replyを渡さない(None)",
        reply_client.quick_replies_sent[0] is None,
    )


def test_process_memo_event_allows_generation_when_subscription_active_despite_trial_over():
    profiles, workshops, counters = _make_stores()
    profiles.link("U_ACTIVE", "W_ACTIVE")
    workshops.set_plan("W_ACTIVE", "standard")
    workshops.set_members("W_ACTIVE", "U_ACTIVE", ["U_ACTIVE"])
    workshops.set_profile_collection_step("W_ACTIVE", "completed")
    workshops.set_trial_start_at("W_ACTIVE", FEB)
    workshops.set_trial_generation_used("W_ACTIVE", True)
    workshops.set_subscription_status("W_ACTIVE", "active")

    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"]])
    result = process_memo_event(
        _make_event("新規、ブリティッシュ、牛革", user_id="U_ACTIVE"),
        llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        now=MAR,
    )
    check("有償契約中(active)はトライアル終了後も通常どおり生成できる", result.reply_sent is True)
    check("有償契約中は通常の生成本文を返す", "【受注内容整理メモ】" in result.reply_text)
    check("有償契約中は生成一時停止フラグが立たない", result.generation_paused is False)


# ---------------------------------------------------------------------------
# new-year-closure-notice-design.md フェーズ416: (d)generation_request経路への
# closure_period_active文脈注入(closure_notice_suffix生成のためのLLM入力コンテキスト)
# ---------------------------------------------------------------------------

def test_process_memo_event_injects_closure_period_active_context_when_within_period():
    profiles, workshops, counters = _make_stores()
    profiles.link("U_CLOSURE", "W_CLOSURE")
    workshops.set_plan("W_CLOSURE", "standard")
    workshops.set_members("W_CLOSURE", "U_CLOSURE", ["U_CLOSURE"])
    workshops.set_profile_collection_step("W_CLOSURE", "completed")
    workshops.set_trial_start_at("W_CLOSURE", FEB)
    workshops.set_trial_generation_used("W_CLOSURE", True)
    workshops.set_subscription_status("W_CLOSURE", "active")
    workshops.set_closure_period(
        "W_CLOSURE", ClosurePeriod(start_date=date(2026, 12, 29), end_date=date(2027, 1, 5))
    )

    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"]])
    result = process_memo_event(
        _make_event("新規、ブリティッシュ、牛革", user_id="U_CLOSURE"),
        llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        now=datetime(2027, 1, 1, 9, 0, 0),
    )
    check("休業期間中(開始日〜終了日の範囲内)でも通常どおり生成できる", result.reply_sent is True)
    check(
        "休業期間中はclosure_period_active文脈をLLM呼び出しへ渡す",
        llm_call.calls[0][2] == {
            "kind": MESSAGE_CONTEXT_CLOSURE_PERIOD_ACTIVE,
            "closure_end_date": "2027-01-05",
        },
    )


def test_process_memo_event_omits_closure_context_outside_closure_period():
    profiles, workshops, counters = _make_stores()
    profiles.link("U_CLOSURE_OUT", "W_CLOSURE_OUT")
    workshops.set_plan("W_CLOSURE_OUT", "standard")
    workshops.set_members("W_CLOSURE_OUT", "U_CLOSURE_OUT", ["U_CLOSURE_OUT"])
    workshops.set_profile_collection_step("W_CLOSURE_OUT", "completed")
    workshops.set_trial_start_at("W_CLOSURE_OUT", FEB)
    workshops.set_trial_generation_used("W_CLOSURE_OUT", True)
    workshops.set_subscription_status("W_CLOSURE_OUT", "active")
    workshops.set_closure_period(
        "W_CLOSURE_OUT", ClosurePeriod(start_date=date(2026, 12, 29), end_date=date(2027, 1, 5))
    )

    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"]])
    result = process_memo_event(
        _make_event("新規、ブリティッシュ、牛革", user_id="U_CLOSURE_OUT"),
        llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        now=datetime(2027, 1, 10, 9, 0, 0),
    )
    check("登録済みの休業期間の範囲外では通常どおり生成できる", result.reply_sent is True)
    check(
        "休業期間の範囲外ではcontextを渡さない(既存動作を変えない)",
        llm_call.calls[0][2] is None,
    )


def test_process_memo_event_omits_closure_context_when_closure_period_not_set():
    # closure_periodを一度も設定していないworkshop(既存の大多数)で挙動が変わらない
    # ことを確認する回帰テスト。
    profiles, workshops, counters = _make_stores()
    profiles.link("U_CLOSURE_UNSET", "W_CLOSURE_UNSET")
    workshops.set_plan("W_CLOSURE_UNSET", "standard")
    workshops.set_members("W_CLOSURE_UNSET", "U_CLOSURE_UNSET", ["U_CLOSURE_UNSET"])
    workshops.set_profile_collection_step("W_CLOSURE_UNSET", "completed")
    workshops.set_trial_start_at("W_CLOSURE_UNSET", FEB)
    workshops.set_trial_generation_used("W_CLOSURE_UNSET", True)
    workshops.set_subscription_status("W_CLOSURE_UNSET", "active")

    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"]])
    result = process_memo_event(
        _make_event("新規、ブリティッシュ、牛革", user_id="U_CLOSURE_UNSET"),
        llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        now=MAR,
    )
    check("closure_period未設定時も通常どおり生成できる", result.reply_sent is True)
    check("closure_period未設定時はcontextを渡さない", llm_call.calls[0][2] is None)
    check(
        "closure_period未設定時はexisting_closure_period_*もNone(フェーズ431)",
        llm_call.calls[0][4] is None and llm_call.calls[0][5] is None,
    )


# ---------------------------------------------------------------------------
# closure-period-input-flow-design.md 4節(フェーズ424確定)・フェーズ431:
# (d)generation_request経路への既存closure_period現在値のLLM入力コンテキスト注入
# (closure_period_active文脈〈今日が休業期間内か〉とは独立な、常時算出される補助値)
# ---------------------------------------------------------------------------

def test_process_memo_event_passes_existing_closure_period_when_within_period():
    profiles, workshops, counters = _make_stores()
    profiles.link("U_EXISTING_CLOSURE", "W_EXISTING_CLOSURE")
    workshops.set_plan("W_EXISTING_CLOSURE", "standard")
    workshops.set_members("W_EXISTING_CLOSURE", "U_EXISTING_CLOSURE", ["U_EXISTING_CLOSURE"])
    workshops.set_profile_collection_step("W_EXISTING_CLOSURE", "completed")
    workshops.set_trial_start_at("W_EXISTING_CLOSURE", FEB)
    workshops.set_trial_generation_used("W_EXISTING_CLOSURE", True)
    workshops.set_subscription_status("W_EXISTING_CLOSURE", "active")
    workshops.set_closure_period(
        "W_EXISTING_CLOSURE", ClosurePeriod(start_date=date(2026, 12, 29), end_date=date(2027, 1, 5))
    )

    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"]])
    result = process_memo_event(
        _make_event("新規、ブリティッシュ、牛革", user_id="U_EXISTING_CLOSURE"),
        llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        now=datetime(2027, 1, 1, 9, 0, 0),
    )
    check("休業期間中でも通常どおり生成できる", result.reply_sent is True)
    check(
        "休業期間中はexisting_closure_period_start_dateに現在値が渡る",
        llm_call.calls[0][4] == "2026-12-29",
    )
    check(
        "休業期間中はexisting_closure_period_end_dateに現在値が渡る",
        llm_call.calls[0][5] == "2027-01-05",
    )


def test_process_memo_event_passes_existing_closure_period_when_outside_period():
    # closure_period_active文脈(今日が範囲内か)とは独立に、今日が範囲外でも
    # 既存closure_period自体が設定済みであれば現在値を渡すことを確認する
    # (closure_period_notice.bodyの4節2パターン分岐は「設定済みか否か」のみに
    # 依存し、「今日が範囲内か」には依存しないため)。
    profiles, workshops, counters = _make_stores()
    profiles.link("U_EXISTING_CLOSURE_OUT", "W_EXISTING_CLOSURE_OUT")
    workshops.set_plan("W_EXISTING_CLOSURE_OUT", "standard")
    workshops.set_members("W_EXISTING_CLOSURE_OUT", "U_EXISTING_CLOSURE_OUT", ["U_EXISTING_CLOSURE_OUT"])
    workshops.set_profile_collection_step("W_EXISTING_CLOSURE_OUT", "completed")
    workshops.set_trial_start_at("W_EXISTING_CLOSURE_OUT", FEB)
    workshops.set_trial_generation_used("W_EXISTING_CLOSURE_OUT", True)
    workshops.set_subscription_status("W_EXISTING_CLOSURE_OUT", "active")
    workshops.set_closure_period(
        "W_EXISTING_CLOSURE_OUT", ClosurePeriod(start_date=date(2026, 12, 29), end_date=date(2027, 1, 5))
    )

    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"]])
    result = process_memo_event(
        _make_event("新規、ブリティッシュ、牛革", user_id="U_EXISTING_CLOSURE_OUT"),
        llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        now=datetime(2027, 1, 10, 9, 0, 0),
    )
    check("休業期間の範囲外でも通常どおり生成できる", result.reply_sent is True)
    check("休業期間の範囲外ではclosure_period_active文脈は渡らない(既存動作)", llm_call.calls[0][2] is None)
    check(
        "休業期間の範囲外でも既存closure_periodの現在値は渡る(設定済みのため)",
        llm_call.calls[0][4] == "2026-12-29" and llm_call.calls[0][5] == "2027-01-05",
    )


def test_process_memo_event_blocks_with_payment_suspended_notice_after_grace_period():
    profiles, workshops, counters = _make_stores()
    profiles.link("U_PAY_SUSPENDED", "W_PAY_SUSPENDED")
    workshops.set_plan("W_PAY_SUSPENDED", "standard")
    workshops.set_members("W_PAY_SUSPENDED", "U_PAY_SUSPENDED", ["U_PAY_SUSPENDED"])
    workshops.set_profile_collection_step("W_PAY_SUSPENDED", "completed")
    workshops.set_trial_start_at("W_PAY_SUSPENDED", FEB)
    workshops.set_trial_generation_used("W_PAY_SUSPENDED", True)
    workshops.set_subscription_status("W_PAY_SUSPENDED", "past_due")
    workshops.set_payment_failure_detected_at("W_PAY_SUSPENDED", MAR)

    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"]])
    result = process_memo_event(
        _make_event("新規、ブリティッシュ、牛革", user_id="U_PAY_SUSPENDED"),
        llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        now=MAR + timedelta(days=8),
    )
    check("猶予期間超過時はPAYMENT_SUSPENDED_NOTICEを返す", result.reply_text == PAYMENT_SUSPENDED_NOTICE)
    check("猶予期間超過時はpayment_suspended=True", result.payment_suspended is True)
    check("猶予期間超過時はLLMを呼び出さない", llm_call.calls == [])


def test_process_memo_event_allows_generation_within_payment_failure_grace_period():
    profiles, workshops, counters = _make_stores()
    profiles.link("U_PAY_GRACE", "W_PAY_GRACE")
    workshops.set_plan("W_PAY_GRACE", "standard")
    workshops.set_members("W_PAY_GRACE", "U_PAY_GRACE", ["U_PAY_GRACE"])
    workshops.set_profile_collection_step("W_PAY_GRACE", "completed")
    workshops.set_trial_start_at("W_PAY_GRACE", FEB)
    workshops.set_trial_generation_used("W_PAY_GRACE", True)
    workshops.set_subscription_status("W_PAY_GRACE", "past_due")
    workshops.set_payment_failure_detected_at("W_PAY_GRACE", MAR)

    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"]])
    result = process_memo_event(
        _make_event("新規、ブリティッシュ、牛革", user_id="U_PAY_GRACE"),
        llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        now=MAR + timedelta(days=3),
    )
    check("猶予期間内は通常どおり生成できる", result.reply_sent is True)
    check("猶予期間内は生成一時停止フラグが立たない", result.payment_suspended is False)


def test_process_memo_event_blocks_with_subscription_canceled_notice():
    """フェーズ401: process_generation_request()が送出するSubscriptionCanceledErrorを
    process_memo_event()がこれまで捕捉しておらず、未処理例外のまま呼び出し元へ伝播して
    いた欠落への回帰テスト(解約確定済みworkshopからのメッセージでcrashしない)。
    """
    profiles, workshops, counters = _make_stores()
    profiles.link("U_CANCELED", "W_CANCELED")
    workshops.set_plan("W_CANCELED", "standard")
    workshops.set_members("W_CANCELED", "U_CANCELED", ["U_CANCELED"])
    workshops.set_profile_collection_step("W_CANCELED", "completed")
    workshops.set_trial_start_at("W_CANCELED", FEB)
    workshops.set_trial_generation_used("W_CANCELED", True)
    workshops.set_subscription_status("W_CANCELED", "canceled")

    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"]])
    result = process_memo_event(
        _make_event("新規、ブリティッシュ、牛革", user_id="U_CANCELED"),
        llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        now=MAR,
    )
    check("解約確定済みはSUBSCRIPTION_CANCELED_NOTICEを返す", result.reply_text == SUBSCRIPTION_CANCELED_NOTICE)
    check("解約確定済みはsubscription_canceled=True", result.subscription_canceled is True)
    check("解約確定済みはLLMを呼び出さない", llm_call.calls == [])


def test_process_memo_event_blocks_with_removed_member_notice():
    """フェーズ401: process_generation_request()が送出するMemberRemovedErrorを
    process_memo_event()がこれまで捕捉しておらず、未処理例外のまま呼び出し元へ伝播して
    いた欠落への回帰テスト(縮小処理で除外されたメンバー自身からのメッセージでcrashしない)。
    """
    profiles, workshops, counters = _make_stores()
    profiles.link("CONTRACTOR_401", "W_401_REMOVED")
    profiles.link("MEMBER_401", "W_401_REMOVED")
    workshops.set_plan("W_401_REMOVED", "multi_craftsman")
    workshops.set_members("W_401_REMOVED", "CONTRACTOR_401", ["CONTRACTOR_401", "MEMBER_401"])
    workshops.set_profile_collection_step("W_401_REMOVED", "completed")
    workshops.set_pending_reduction_effective_at("W_401_REMOVED", FEB)

    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"]])
    result = process_memo_event(
        _make_event("新規、ブリティッシュ、牛革", user_id="MEMBER_401"),
        llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        now=MAR,
    )
    check("除外済みメンバーはREMOVED_MEMBER_NOTICEを返す", result.reply_text == REMOVED_MEMBER_NOTICE)
    check("除外済みメンバーはmember_removed=True", result.member_removed is True)
    check("除外済みメンバーはLLMを呼び出さない", llm_call.calls == [])


def test_process_memo_event_blocks_with_linking_required_message_when_unlinked_reaches_context():
    """フェーズ401: process_message_event()のlinking_enabled判定が通常は未連携user_idを
    process_memo_event()へ到達させないが、select_message_context()自体はworkshop_id未設定
    (未連携)の場合にWorkshopNotLinkedErrorを送出する設計のため、process_memo_event()を
    直接呼び出す呼び出し元(linking_storeのみ未接続という構成等)に対する安全側の回帰テスト。
    """
    profiles, workshops, counters = _make_stores()
    # U_UNLINKEDはprofiles.link()されていない(workshop_id未設定)。

    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"]])
    result = process_memo_event(
        _make_event("新規、ブリティッシュ、牛革", user_id="U_UNLINKED"),
        llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        now=MAR,
    )
    check("未連携user_idはLINKING_REQUIRED_MESSAGEを返す", result.reply_text == LINKING_REQUIRED_MESSAGE)
    check("未連携user_idはworkshop_not_linked=True", result.workshop_not_linked is True)
    check("未連携user_idはLLMを呼び出さない", llm_call.calls == [])


def test_process_memo_event_appends_trial_end_notification_on_first_success():
    profiles, workshops, counters = _make_stores()
    profiles.link("U_FIRST", "W_FIRST")
    workshops.set_plan("W_FIRST", "standard")
    workshops.set_members("W_FIRST", "U_FIRST", ["U_FIRST"])
    workshops.set_profile_collection_step("W_FIRST", "completed")

    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"]])
    result = process_memo_event(
        _make_event("新規、ブリティッシュ、牛革", user_id="U_FIRST"),
        llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        now=FEB,
    )
    check("生涯最初の生成成功でtrial_end_notification_sent=True", result.trial_end_notification_sent is True)
    check(
        "返信本文末尾にトライアル終了通知が便乗する",
        format_trial_end_notification_message(1) in result.reply_text,
    )
    check(
        "トライアル終了通知にはTRIAL_END_QUICK_REPLYを添付する",
        reply_client.quick_replies_sent[0] is TRIAL_END_QUICK_REPLY,
    )
    check("trial_generation_usedがTrueへ更新される", workshops.get_trial_generation_used("W_FIRST") is True)
    check("trial_end_notified_atがnowで書き込まれる", workshops.get_trial_end_notified_at("W_FIRST") == FEB)
    check("usage_counter_storeにも加算される", counters.get("W_FIRST") is not None)


def test_process_memo_event_does_not_append_trial_end_notification_on_second_success():
    profiles, workshops, counters = _make_stores()
    profiles.link("U_SECOND", "W_SECOND")
    workshops.set_plan("W_SECOND", "standard")
    workshops.set_members("W_SECOND", "U_SECOND", ["U_SECOND"])
    workshops.set_profile_collection_step("W_SECOND", "completed")

    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"]])
    process_memo_event(
        _make_event("新規、ブリティッシュ、牛革", user_id="U_SECOND"),
        llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        now=FEB,
    )
    second_result = process_memo_event(
        _make_event("新規、ブリティッシュ、牛革", user_id="U_SECOND"),
        llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        now=MAR,
    )
    check("2回目の生成成功ではtrial_end_notification_sent=False", second_result.trial_end_notification_sent is False)
    check(
        "2回目の返信本文にはトライアル終了通知が含まれない",
        format_trial_end_notification_message(1) not in second_result.reply_text,
    )
    check("2回目もquick_replyは付与しない", reply_client.quick_replies_sent[1] is None)


# ---------------------------------------------------------------------------
# first-generation-self-check-notification-design.md(フェーズ178設計・フェーズ179実装)
# ---------------------------------------------------------------------------

def test_process_memo_event_appends_first_generation_notice_on_first_generated_success():
    profiles, workshops, counters = _make_stores()
    profiles.link("U_FGN1", "W_FGN1")
    workshops.set_plan("W_FGN1", "standard")
    workshops.set_members("W_FGN1", "U_FGN1", ["U_FGN1"])
    workshops.set_profile_collection_step("W_FGN1", "completed")

    reply_client = InMemoryReplyClient()
    result = process_memo_event(
        _make_event("新規、ブリティッシュ、牛革", user_id="U_FGN1"),
        _StubLlmCall([TEST_CASES["G1_new_basic"]]), reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        now=FEB,
    )
    check("workshop初回生成成功でfirst_generation_notice_sent=True", result.first_generation_notice_sent is True)
    check(
        "返信本文末尾に確認案内が付記される",
        FIRST_GENERATION_NOTICE_MESSAGE in result.reply_text,
    )
    check(
        "workshop_store側もTrueへ更新される",
        workshops.get_first_generation_notice_sent("W_FGN1") is True,
    )


def test_process_memo_event_does_not_append_first_generation_notice_on_second_generated_success():
    profiles, workshops, counters = _make_stores()
    profiles.link("U_FGN2", "W_FGN2")
    workshops.set_plan("W_FGN2", "standard")
    workshops.set_members("W_FGN2", "U_FGN2", ["U_FGN2"])
    workshops.set_profile_collection_step("W_FGN2", "completed")

    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"], TEST_CASES["G2_repair_with_remarks"]])
    process_memo_event(
        _make_event("新規、ブリティッシュ、牛革", user_id="U_FGN2"),
        llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        now=FEB,
    )
    second_result = process_memo_event(
        _make_event("修理、ベルト", user_id="U_FGN2"),
        llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        now=MAR,
    )
    check("2回目の生成成功ではfirst_generation_notice_sent=False", second_result.first_generation_notice_sent is False)
    check(
        "2回目の返信本文には確認案内が含まれない",
        FIRST_GENERATION_NOTICE_MESSAGE not in second_result.reply_text,
    )


def test_process_memo_event_does_not_append_first_generation_notice_for_other_member_after_contractor_already_notified():
    """workshop単位判定(3節2.): 契約者の初回生成で案内が付記された後、同じworkshopの
    別メンバーが初めて送信しても付記されないことを確認する(ユーザー単位ではなく
    workshop単位の判定基準であることの検証)。"""
    profiles, workshops, counters = _make_stores()
    profiles.link("U_FGN3_CONTRACTOR", "W_FGN3")
    profiles.link("U_FGN3_MEMBER", "W_FGN3")
    workshops.set_plan("W_FGN3", "multi_craftsman")
    workshops.set_members("W_FGN3", "U_FGN3_CONTRACTOR", ["U_FGN3_CONTRACTOR", "U_FGN3_MEMBER"])
    workshops.set_profile_collection_step("W_FGN3", "completed")

    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"], TEST_CASES["G2_repair_with_remarks"]])
    process_memo_event(
        _make_event("新規、ブリティッシュ、牛革", user_id="U_FGN3_CONTRACTOR"),
        llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        now=FEB,
    )
    member_result = process_memo_event(
        _make_event("修理、ベルト", user_id="U_FGN3_MEMBER"),
        llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        now=FEB,
    )
    check(
        "契約者の初回生成後は別メンバーの初回送信でも付記しない",
        member_result.first_generation_notice_sent is False,
    )
    check(
        "別メンバーの返信本文にも確認案内は含まれない",
        FIRST_GENERATION_NOTICE_MESSAGE not in member_result.reply_text,
    )


def test_process_memo_event_first_generation_notice_still_due_after_earlier_out_of_scope_reply():
    """status="generated"以外(out_of_scope等)の応答は「最初のstatus="generated"成功」を
    消費しないことを確認する(3節「判定基準」)。"""
    profiles, workshops, counters = _make_stores()
    profiles.link("U_FGN4", "W_FGN4")
    workshops.set_plan("W_FGN4", "standard")
    workshops.set_members("W_FGN4", "U_FGN4", ["U_FGN4"])
    workshops.set_profile_collection_step("W_FGN4", "completed")

    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["OOS1_membership_question"], TEST_CASES["G1_new_basic"]])
    first_result = process_memo_event(
        _make_event("会員は何人まで?", user_id="U_FGN4"),
        llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        now=FEB,
    )
    check("out_of_scope応答ではfirst_generation_notice_sent=False", first_result.first_generation_notice_sent is False)

    second_result = process_memo_event(
        _make_event("新規、ブリティッシュ、牛革", user_id="U_FGN4"),
        llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        now=FEB,
    )
    check(
        "その後の最初のgenerated成功ではfirst_generation_notice_sent=True",
        second_result.first_generation_notice_sent is True,
    )
    check(
        "確認案内が付記される",
        FIRST_GENERATION_NOTICE_MESSAGE in second_result.reply_text,
    )


def test_process_memo_event_wires_contractor_transfer_expired_notice_from_store():
    """message-context-selection-design.md 6節が指摘していた配線漏れのうち(a)分を
    フェーズ108で解消したことの検証(以前のtest_process_memo_event_contractor_transfer_
    expired_notice_returns_body()はformat_reply_text()の文面抽出のみをスタブで検証して
    おり、check_and_expire_pending_contractor_transfer()による実際の検出経路は未検証
    だった)。workshop_storeへ期限切れ済みのpending_contractor_transferを設定した状態で
    process_memo_event()を呼び、process_generation_request()を経由せずLLM呼び出しへ
    (a)の文脈が注入され、contractor_transfer_expired_notice.bodyが返信されることを
    確認する。"""
    profiles, workshops, counters = _make_stores()
    profiles.link("U_CTE", "W_CTE")
    workshops.set_plan("W_CTE", "standard")
    workshops.set_members("W_CTE", "U_CTE", ["U_CTE"])
    workshops.set_profile_collection_step("W_CTE", "completed")
    workshops.set_pending_contractor_transfer(
        "W_CTE",
        PendingContractorTransfer(
            candidate_user_id="U_CANDIDATE",
            candidate_member_name="山田",
            requested_at=FEB,
            expires_at=FEB + timedelta(hours=24),
        ),
    )

    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["CTE1_contractor_transfer_expired_notice"]])
    result = process_memo_event(
        _make_event("いつもお世話になっております", user_id="U_CTE"),
        llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        now=FEB + timedelta(hours=25),  # expires_at(FEB+24h)を過ぎている
    )

    check(
        "期限切れpendingを検出した場合、contractor_transfer_expired_notice.bodyを返す",
        result.reply_text
        == TEST_CASES["CTE1_contractor_transfer_expired_notice"]["contractor_transfer_expired_notice"]["body"],
    )
    check("contractor_transfer_expired_notice_sent=True", result.contractor_transfer_expired_notice_sent is True)
    check(
        "LLM呼び出しに(a)の文脈(kind・candidate_member_name)が注入される",
        llm_call.calls[0][2]
        == {"kind": MESSAGE_CONTEXT_CONTRACTOR_TRANSFER_EXPIRED_NOTICE, "candidate_member_name": "山田"},
    )
    check(
        "この経路ではprocess_generation_request()を経由しないためusage_counterは加算されない",
        counters.get("W_CTE") is None,
    )
    check(
        "pending_contractor_transferは期限切れ検出により削除される(1回限りの受動案内)",
        workshops.get_pending_contractor_transfer("W_CTE") is None,
    )


def test_process_memo_event_does_not_trigger_expired_notice_when_transfer_still_valid():
    """期限内のpending_contractor_transferでは(a)は発火せず、通常の生成フローに進む
    (フェーズ108の新規分岐が誤って早期リターンしないことの回帰確認)。

    送信者はあえて契約者本人以外のメンバーとする(フェーズ109で(b)契約者交代・
    再確認応答検知が実配線されたため、契約者本人が送信者だと2節の条件を満たし
    (b)の文脈注入経路(test_process_memo_event_wires_contractor_transfer_confirmation_
    *_from_store()参照)へ迂回してしまい、本来検証したい(a)単体の回帰確認にならない
    ため、両者を切り分ける)。"""
    profiles, workshops, counters = _make_stores()
    profiles.link("U_CTV", "W_CTV")
    profiles.link("U_CTV_MEMBER", "W_CTV")
    workshops.set_plan("W_CTV", "standard")
    workshops.set_members("W_CTV", "U_CTV", ["U_CTV", "U_CTV_MEMBER"])
    workshops.set_profile_collection_step("W_CTV", "completed")
    workshops.set_pending_contractor_transfer(
        "W_CTV",
        PendingContractorTransfer(
            candidate_user_id="U_CANDIDATE",
            candidate_member_name="次郎",
            requested_at=FEB,
            expires_at=FEB + timedelta(hours=24),
        ),
    )

    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"]])
    result = process_memo_event(
        _make_event("新規、ブリティッシュ、牛革", user_id="U_CTV_MEMBER"),
        llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        now=FEB + timedelta(hours=1),  # expires_at(FEB+24h)より前
    )

    check(
        "期限内のpendingでは(a)は発火せず通常生成が行われる",
        result.reply_text is not None and "受注内容整理メモ" in result.reply_text,
    )
    check("contractor_transfer_expired_notice_sent=False", result.contractor_transfer_expired_notice_sent is False)
    check(
        "期限内はpending_contractor_transferが維持される",
        workshops.get_pending_contractor_transfer("W_CTV") is not None,
    )
    check("通常生成経路ではLLM呼び出しにcontextが渡らない", llm_call.calls[0][2] is None)


def test_process_memo_event_wires_contractor_transfer_confirmation_confirmed_from_store():
    """message-context-selection-design.md 6節が指摘していた配線漏れのうち(b)分を
    フェーズ109で解消したことの検証。契約者本人が期限内に返信した場合、
    is_contractor_transfer_confirmation_context()経由で(b)の文脈がLLM呼び出しへ注入され、
    status=contractor_transfer_confirmedならapply_contractor_transfer()で
    contractor_user_idが実際に更新されることを確認する。"""
    profiles, workshops, counters = _make_stores()
    profiles.link("U_CTC_CONTRACTOR", "W_CTC")
    workshops.set_plan("W_CTC", "standard")
    workshops.set_members(
        "W_CTC", "U_CTC_CONTRACTOR", ["U_CTC_CONTRACTOR", "U_CANDIDATE"],
        display_names={"U_CANDIDATE": "山田"},
    )
    workshops.set_profile_collection_step("W_CTC", "completed")
    workshops.set_pending_contractor_transfer(
        "W_CTC",
        PendingContractorTransfer(
            candidate_user_id="U_CANDIDATE",
            candidate_member_name="山田",
            requested_at=FEB,
            expires_at=FEB + timedelta(hours=24),
        ),
    )

    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["CTC1_contractor_transfer_confirmed"]])
    result = process_memo_event(
        _make_event("はい、お願いします", user_id="U_CTC_CONTRACTOR"),
        llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        now=FEB + timedelta(hours=1),  # expires_at(FEB+24h)以内
    )

    check(
        "肯定応答時はcontractor_transfer_confirmation.bodyを返す",
        result.reply_text
        == TEST_CASES["CTC1_contractor_transfer_confirmed"]["contractor_transfer_confirmation"]["body"],
    )
    check("contractor_transfer_confirmation_sent=True", result.contractor_transfer_confirmation_sent is True)
    check(
        "LLM呼び出しに(b)の文脈(kind・candidate_member_name)が注入される",
        llm_call.calls[0][2]
        == {"kind": MESSAGE_CONTEXT_CONTRACTOR_TRANSFER_CONFIRMATION, "candidate_member_name": "山田"},
    )
    check("contractor_user_idが候補者へ実際に更新される", workshops.get_contractor_user_id("W_CTC") == "U_CANDIDATE")
    check(
        "確定処理によりpending_contractor_transferは削除される",
        workshops.get_pending_contractor_transfer("W_CTC") is None,
    )
    check(
        "この経路ではprocess_generation_request()を経由しないためusage_counterは加算されない",
        counters.get("W_CTC") is None,
    )


def test_process_memo_event_wires_contractor_transfer_confirmation_cancelled_from_store():
    """status=contractor_transfer_cancelledの場合、cancel_pending_contractor_transfer()で
    pending_contractor_transferのみ削除され、contractor_user_idは更新されないことを確認する
    (design 3節)。"""
    profiles, workshops, counters = _make_stores()
    profiles.link("U_CTC_CONTRACTOR2", "W_CTC2")
    workshops.set_plan("W_CTC2", "standard")
    workshops.set_members(
        "W_CTC2", "U_CTC_CONTRACTOR2", ["U_CTC_CONTRACTOR2", "U_CANDIDATE2"],
        display_names={"U_CANDIDATE2": "鈴木"},
    )
    workshops.set_profile_collection_step("W_CTC2", "completed")
    workshops.set_pending_contractor_transfer(
        "W_CTC2",
        PendingContractorTransfer(
            candidate_user_id="U_CANDIDATE2",
            candidate_member_name="鈴木",
            requested_at=FEB,
            expires_at=FEB + timedelta(hours=24),
        ),
    )

    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["CTC2_contractor_transfer_cancelled"]])
    result = process_memo_event(
        _make_event("やっぱりキャンセルでお願いします", user_id="U_CTC_CONTRACTOR2"),
        llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        now=FEB + timedelta(hours=1),
    )

    check(
        "否定応答時はcontractor_transfer_confirmation.bodyを返す",
        result.reply_text
        == TEST_CASES["CTC2_contractor_transfer_cancelled"]["contractor_transfer_confirmation"]["body"],
    )
    check("contractor_transfer_confirmation_sent=True", result.contractor_transfer_confirmation_sent is True)
    check(
        "キャンセル時はcontractor_user_idを更新しない",
        workshops.get_contractor_user_id("W_CTC2") == "U_CTC_CONTRACTOR2",
    )
    check(
        "キャンセル時もpending_contractor_transferは削除される",
        workshops.get_pending_contractor_transfer("W_CTC2") is None,
    )


def test_process_memo_event_wires_contractor_transfer_confirmation_reconfirm_unclear_from_store():
    """status=contractor_transfer_reconfirm_unclearの場合、pending_contractor_transferを
    維持したまま何もしないことを確認する(design 3節、期限内であれば次回も判定対象)。"""
    profiles, workshops, counters = _make_stores()
    profiles.link("U_CTC_CONTRACTOR3", "W_CTC3")
    workshops.set_plan("W_CTC3", "standard")
    workshops.set_members(
        "W_CTC3", "U_CTC_CONTRACTOR3", ["U_CTC_CONTRACTOR3", "U_CANDIDATE3"],
        display_names={"U_CANDIDATE3": "佐藤"},
    )
    workshops.set_profile_collection_step("W_CTC3", "completed")
    workshops.set_pending_contractor_transfer(
        "W_CTC3",
        PendingContractorTransfer(
            candidate_user_id="U_CANDIDATE3",
            candidate_member_name="佐藤",
            requested_at=FEB,
            expires_at=FEB + timedelta(hours=24),
        ),
    )

    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["CTC3_contractor_transfer_reconfirm_unclear"]])
    result = process_memo_event(
        _make_event("ところで別件ですが", user_id="U_CTC_CONTRACTOR3"),
        llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        now=FEB + timedelta(hours=1),
    )

    check(
        "不明瞭応答時はcontractor_transfer_confirmation.bodyを返す",
        result.reply_text
        == TEST_CASES["CTC3_contractor_transfer_reconfirm_unclear"]["contractor_transfer_confirmation"]["body"],
    )
    check("contractor_transfer_confirmation_sent=True", result.contractor_transfer_confirmation_sent is True)
    check(
        "不明瞭時はcontractor_user_idを更新しない",
        workshops.get_contractor_user_id("W_CTC3") == "U_CTC_CONTRACTOR3",
    )
    check(
        "不明瞭時はpending_contractor_transferを維持する(期限内なら次回も判定対象)",
        workshops.get_pending_contractor_transfer("W_CTC3") is not None,
    )


def test_process_memo_event_does_not_trigger_confirmation_for_non_contractor_sender():
    """is_contractor_transfer_confirmation_context()は送信者がcontractor_user_idと
    一致しない場合Falseを返す(design 2節)ため、契約者以外からのメッセージでは(b)は
    発火せず通常の生成フローに進むことを確認する(回帰確認)。"""
    profiles, workshops, counters = _make_stores()
    profiles.link("U_CTC_OTHER", "W_CTC4")
    workshops.set_plan("W_CTC4", "standard")
    workshops.set_members(
        "W_CTC4", "U_CTC_CONTRACTOR4", ["U_CTC_CONTRACTOR4", "U_CTC_OTHER"],
    )
    workshops.set_profile_collection_step("W_CTC4", "completed")
    workshops.set_pending_contractor_transfer(
        "W_CTC4",
        PendingContractorTransfer(
            candidate_user_id="U_CTC_OTHER",
            candidate_member_name="次郎",
            requested_at=FEB,
            expires_at=FEB + timedelta(hours=24),
        ),
    )

    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"]])
    result = process_memo_event(
        _make_event("新規、ブリティッシュ、牛革", user_id="U_CTC_OTHER"),
        llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        now=FEB + timedelta(hours=1),
    )

    check(
        "契約者以外からの返信では(b)は発火せず通常生成が行われる",
        result.reply_text is not None and "受注内容整理メモ" in result.reply_text,
    )
    check("contractor_transfer_confirmation_sent=False", result.contractor_transfer_confirmation_sent is False)
    check("通常生成経路ではLLM呼び出しにcontextが渡らない", llm_call.calls[0][2] is None)


def test_process_memo_event_wires_member_retention_notice_selection_from_store():
    """message-context-selection-design.md 6節が指摘していた配線漏れのうち(c)分を
    フェーズ110で解消したことの検証。契約者本人が縮小猶予期間中(pending_member_
    reduction_effective_at設定済み)に返信した場合、(c)の文脈(kind=member_retention_
    notice、メンバー一覧・名前は渡さない)がLLM呼び出しへ注入され、
    status=member_retention_selectionならset_specified_retention_member_name()で
    specified_member_nameが実際に記録されることを確認する。"""
    profiles, workshops, counters = _make_stores()
    profiles.link("U_MRN_CONTRACTOR", "W_MRN")
    workshops.set_plan("W_MRN", "standard")
    workshops.set_members(
        "W_MRN", "U_MRN_CONTRACTOR", ["U_MRN_CONTRACTOR", "U_MRN_MEMBER"],
        display_names={"U_MRN_MEMBER": "田中"},
    )
    workshops.set_profile_collection_step("W_MRN", "completed")
    workshops.set_pending_reduction_effective_at("W_MRN", FEB + timedelta(days=5))

    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["M1_member_retention_selection"]])
    result = process_memo_event(
        _make_event("田中さんを残してください", user_id="U_MRN_CONTRACTOR"),
        llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        now=FEB + timedelta(hours=1),  # effective_at(FEB+5日)より前(猶予期間中)
    )

    check(
        "明確な指定時はmember_retention_notice.bodyを返す",
        result.reply_text == TEST_CASES["M1_member_retention_selection"]["member_retention_notice"]["body"],
    )
    check("member_retention_notice_sent=True", result.member_retention_notice_sent is True)
    check(
        "LLM呼び出しに(c)の文脈(kindのみ、メンバー一覧・名前は渡さない)が注入される",
        llm_call.calls[0][2] == {"kind": MESSAGE_CONTEXT_MEMBER_RETENTION_NOTICE},
    )
    check(
        "specified_member_nameが実際に記録される",
        workshops.get_specified_retention_member_name("W_MRN") == "田中",
    )
    check(
        "この時点ではまだmember_user_idsは縮小されない(design 3節、反映は次回都度チェック時)",
        workshops.get_member_user_ids("W_MRN") == ["U_MRN_CONTRACTOR", "U_MRN_MEMBER"],
    )
    check(
        "この経路ではprocess_generation_request()を経由しないためusage_counterは加算されない",
        counters.get("W_MRN") is None,
    )


def test_process_memo_event_wires_member_retention_notice_unclear_from_store():
    """status=member_retention_unclearの場合、set_specified_retention_member_name()は
    呼び出されず(specified_member_nameを記録せず)、意思確認一言のみを返すことを確認する
    (design 3節、次回メッセージでも再度判定対象とする)。"""
    profiles, workshops, counters = _make_stores()
    profiles.link("U_MRN_CONTRACTOR2", "W_MRN2")
    workshops.set_plan("W_MRN2", "standard")
    workshops.set_members("W_MRN2", "U_MRN_CONTRACTOR2", ["U_MRN_CONTRACTOR2", "U_MRN_MEMBER2"])
    workshops.set_profile_collection_step("W_MRN2", "completed")
    workshops.set_pending_reduction_effective_at("W_MRN2", FEB + timedelta(days=5))

    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["M2_member_retention_unclear"]])
    result = process_memo_event(
        _make_event("メンバーの件ですが", user_id="U_MRN_CONTRACTOR2"),
        llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        now=FEB + timedelta(hours=1),
    )

    check(
        "不明確な場合はmember_retention_notice.bodyを返す",
        result.reply_text == TEST_CASES["M2_member_retention_unclear"]["member_retention_notice"]["body"],
    )
    check("member_retention_notice_sent=True", result.member_retention_notice_sent is True)
    check(
        "不明確な場合はspecified_member_nameを記録しない",
        workshops.get_specified_retention_member_name("W_MRN2") is None,
    )
    check(
        "pending_member_reduction_effective_atは維持される(期限内なら次回も判定対象)",
        workshops.get_pending_reduction_effective_at("W_MRN2") is not None,
    )


def test_process_memo_event_does_not_trigger_member_retention_for_non_contractor_sender():
    """(c)は送信者が契約者本人の場合に限られる(design 1節(c))ため、猶予期間中でも
    契約者以外からのメッセージでは(c)は発火せず通常の生成フローに進むことを確認する
    (回帰確認)。"""
    profiles, workshops, counters = _make_stores()
    profiles.link("U_MRN_OTHER", "W_MRN3")
    workshops.set_plan("W_MRN3", "standard")
    workshops.set_members("W_MRN3", "U_MRN_CONTRACTOR3", ["U_MRN_CONTRACTOR3", "U_MRN_OTHER"])
    workshops.set_profile_collection_step("W_MRN3", "completed")
    workshops.set_pending_reduction_effective_at("W_MRN3", FEB + timedelta(days=5))

    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"]])
    result = process_memo_event(
        _make_event("新規、ブリティッシュ、牛革", user_id="U_MRN_OTHER"),
        llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        now=FEB + timedelta(hours=1),
    )

    check(
        "契約者以外からのメッセージでは(c)は発火せず通常生成が行われる",
        result.reply_text is not None and "受注内容整理メモ" in result.reply_text,
    )
    check("member_retention_notice_sent=False", result.member_retention_notice_sent is False)
    check("通常生成経路ではLLM呼び出しにcontextが渡らない", llm_call.calls[0][2] is None)


def test_process_memo_event_appends_limit_approaching_and_overage_notices():
    """limit-approaching-notification-design.md 2節: ライトプラン(月3回)で4回連続生成し、
    2回目(残り1回)・4回目(上限超過)にのみ通知が付記されることを確認する。"""
    profiles, workshops, counters = _make_stores()
    profiles.link("U_LIMIT", "W_LIMIT")
    workshops.set_plan("W_LIMIT", "light")
    workshops.set_members("W_LIMIT", "U_LIMIT", ["U_LIMIT"])
    workshops.set_profile_collection_step("W_LIMIT", "completed")
    workshops.set_subscription_status("W_LIMIT", "active")

    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"]] * 4)
    results = [
        process_memo_event(
            _make_event("新規、ブリティッシュ、牛革", user_id="U_LIMIT"),
            llm_call, reply_client,
            user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
            now=FEB,
        )
        for _ in range(4)
    ]
    check("1回目(3回中)は残り1回通知を含まない", "残り1回" not in results[0].reply_text)
    check("2回目(3回中、残り1回)は通知を含む", "残り1回" in results[1].reply_text)
    check("3回目(上限ちょうど)は通知を含まない", "残り1回" not in results[2].reply_text and "上限を超えた" not in results[2].reply_text)
    check("4回目(上限超過)は超過通知を含む", "上限を超えた" in results[3].reply_text)
    check("超過分の従量単価(250円)を含む", "250円" in results[3].reply_text)


def test_process_memo_event_appends_trial_wording_when_subscription_not_active():
    """フェーズ74・limit-approaching-notification-design.md 6節: subscription_statusが
    "active"でない(デフォルトの"trialing"のまま、仮plan_idで上限判定が行われている)workshop
    では、「追加料金」ではなくトライアル終了後の有料プラン申し込みを案内する文言になる
    ことを確認する(set_subscription_status()を呼ばず既定値"trialing"のままにする点が
    test_process_memo_event_appends_limit_approaching_and_overage_notices()との差分)。"""
    profiles, workshops, counters = _make_stores()
    profiles.link("U_TRIAL_LIMIT", "W_TRIAL_LIMIT")
    workshops.set_plan("W_TRIAL_LIMIT", "light")
    workshops.set_members("W_TRIAL_LIMIT", "U_TRIAL_LIMIT", ["U_TRIAL_LIMIT"])
    workshops.set_profile_collection_step("W_TRIAL_LIMIT", "completed")

    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"]] * 4)
    results = [
        process_memo_event(
            _make_event("新規、ブリティッシュ、牛革", user_id="U_TRIAL_LIMIT"),
            llm_call, reply_client,
            user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
            now=FEB,
        )
        for _ in range(4)
    ]
    check("トライアル中2回目は残り1回通知を含む", "残り1回" in results[1].reply_text)
    check("トライアル中2回目は追加料金の表現を含まない", "追加料金" not in results[1].reply_text)
    check(
        "トライアル中2回目は有料プラン申し込みを案内する",
        "有料プランへのお申し込みが必要です" in results[1].reply_text,
    )
    check("トライアル中4回目は上限超過通知を含む", "上限に達しました" in results[3].reply_text)
    check("トライアル中4回目は追加料金の表現を含まない", "追加料金" not in results[3].reply_text)
    check("トライアル中4回目は従量単価(250円)を含まない", "250円" not in results[3].reply_text)
    check(
        "トライアル中2回目(残り1回)にはCTAボタンを添付する",
        reply_client.quick_replies_sent[1] is TRIAL_END_QUICK_REPLY,
    )
    check("トライアル中2回目はlimit_notice_cta_attached=True", results[1].limit_notice_cta_attached is True)
    check(
        "トライアル中4回目(上限超過)にもCTAボタンを添付する",
        reply_client.quick_replies_sent[3] is TRIAL_END_QUICK_REPLY,
    )
    check("トライアル中4回目はlimit_notice_cta_attached=True", results[3].limit_notice_cta_attached is True)
    check(
        "トライアル中1回目は生涯最初の生成としてCTAボタンを添付する(limit_noticeとは無関係)",
        reply_client.quick_replies_sent[0] is TRIAL_END_QUICK_REPLY,
    )
    check("トライアル中1回目はlimit_notice_cta_attached=False(trial_end側の添付)", results[0].limit_notice_cta_attached is False)
    check("トライアル中3回目(通知なし)はCTAボタンを添付しない", reply_client.quick_replies_sent[2] is None)


def test_process_memo_event_does_not_attach_cta_for_active_subscription_limit_notice():
    """フェーズ75・limit-approaching-notification-design.md 7節: 既に有償契約済み
    (subscription_status="active")で従量課金が発生するケースでは、
    「有料プランへ進む」ボタンは不要なため添付しないことを確認する
    (test_process_memo_event_appends_limit_approaching_and_overage_notices()と同じ
    シナリオにquick_reply添付有無の確認を追加する)。"""
    profiles, workshops, counters = _make_stores()
    profiles.link("U_LIMIT_ACTIVE", "W_LIMIT_ACTIVE")
    workshops.set_plan("W_LIMIT_ACTIVE", "light")
    workshops.set_members("W_LIMIT_ACTIVE", "U_LIMIT_ACTIVE", ["U_LIMIT_ACTIVE"])
    workshops.set_profile_collection_step("W_LIMIT_ACTIVE", "completed")
    workshops.set_subscription_status("W_LIMIT_ACTIVE", "active")

    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"]] * 4)
    results = [
        process_memo_event(
            _make_event("新規、ブリティッシュ、牛革", user_id="U_LIMIT_ACTIVE"),
            llm_call, reply_client,
            user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
            now=FEB,
        )
        for _ in range(4)
    ]
    check("契約中2回目(残り1回)にはCTAボタンを添付しない", reply_client.quick_replies_sent[1] is None)
    check("契約中2回目はlimit_notice_cta_attached=False", results[1].limit_notice_cta_attached is False)
    check("契約中4回目(上限超過)にもCTAボタンを添付しない", reply_client.quick_replies_sent[3] is None)
    check("契約中4回目はlimit_notice_cta_attached=False", results[3].limit_notice_cta_attached is False)


def test_process_memo_event_trial_limit_notice_is_unreachable_for_real_onboarded_workshop():
    """フェーズ76・limit-approaching-notification-design.md 8節: フェーズ73〜75の
    is_trial=True向け「残り1回」/上限超過通知(・そのCTAボタン添付)は、
    test_process_memo_event_appends_trial_wording_when_subscription_not_active()等の
    テストのように4回連続で生成が成功する状態を前提としているが、その前提自体が
    `create_workshop_from_linking_code()`(実際のオンボーディング経路)を通って作られた
    workshopでは成立しないことを確認する。上記テストは`workshops.set_trial_start_at()`を
    一度も呼ばないため`is_trial_period_over()`が常にFalseのまま(design 8節の発見)だが、
    実際のworkshopはcraftsman-account-linking-design.md 7節の通り作成時に
    `trial_start_at=now`が設定されるため、`trial_generation_used`が1回目の生成成功時点で
    Trueになった直後、2回目の生成リクエストは`format_limit_approaching_notice()`
    (`limit_notice`)に到達する前に`TrialPeriodOverError`で遮断される
    (`process_generation_request()`の判定順序、design 8節)。"""
    linking_store = InMemoryLinkingCodeStore()
    profiles, workshops, counters = _make_stores()
    linking_store.save("ABC234", "U_REAL_ONBOARD", FEB)
    creation = create_workshop_from_linking_code(
        "ABC234", linking_store, profiles, workshops, FEB,
    )
    check("実オンボーディング経路でworkshop作成に成功する", creation.ok)
    # 本テストの主題(トライアル終了判定の遮断順序)はプロフィール収集3問シーケンス
    # (フェーズ続き318でWebhookハンドラへ配線済み)の対象外のため、3問シーケンスが
    # 既に完了済みの状態を明示的に模す(craftsman-profile-collection-design.md 3節)。
    workshops.set_profile_collection_step(creation.workshop_id, "completed")

    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"]] * 2)
    first = process_memo_event(
        _make_event("新規、ブリティッシュ、牛革", user_id="U_REAL_ONBOARD"),
        llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        now=FEB,
    )
    check("1回目(生涯最初)は生成に成功する(残り1回通知は含まない)", "残り1回" not in (first.reply_text or ""))
    check("1回目でtrial_generation_usedがTrueになる", workshops.get_trial_generation_used(creation.workshop_id))

    second = process_memo_event(
        _make_event("新規、ブリティッシュ、牛革", user_id="U_REAL_ONBOARD"),
        llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        now=FEB,
    )
    check(
        "2回目はformat_limit_approaching_notice(is_trial=True)ではなくTRIAL_PERIOD_OVER_NOTICEで遮断される",
        second.reply_text == TRIAL_PERIOD_OVER_NOTICE,
    )
    check("2回目はgeneration_paused=True(LLM呼び出し前に遮断)", second.generation_paused is True)
    check("2回目はLLMを呼び出さない(1回目分の1呼び出しのみ)", len(llm_call.calls) == 1)


def test_process_memo_event_skips_store_integration_when_stores_not_provided():
    """従来通りuser_profile_store等を渡さない場合は、ストア連携をスキップし
    LLM呼び出し前のブロック判定・トライアル終了通知の便乗のいずれも発生しないことを
    確認する(後方互換性、フェーズ63以前の呼び出し方が引き続き動作する)。"""
    reply_client = InMemoryReplyClient()
    result = process_memo_event(
        _make_event("新規、ブリティッシュ、牛革", user_id="U_NO_STORES"),
        _StubLlmCall([TEST_CASES["G1_new_basic"]]), reply_client,
    )
    check("ストア未接続時は通常どおり生成できる", result.reply_sent is True)
    check("ストア未接続時はtrial_end_notification_sent=False", result.trial_end_notification_sent is False)
    check("ストア未接続時はgeneration_paused=False", result.generation_paused is False)
    check("ストア未接続時はpayment_suspended=False", result.payment_suspended is False)


# ---------------------------------------------------------------------------
# プロフィール収集3問シーケンスのWebhookハンドラ配線(フェーズ続き318)
#
# craftsman-profile-collection-design.md 3節・4節が次フェーズ候補として残していた
# 「Webhookハンドラへの分岐配線」のテスト。workshop新規作成直後(`set_members`による
# `profile_collection_step="awaiting_name"`初期化、フェーズ続き317)から3問に順に答えていく
# 流れをprocess_memo_event()経由で確認する。いずれもLLMを一切呼び出さないことを
# `llm_call.calls == []`で確認する(design.md 3節、固定の決定的な状態機械)。
# ---------------------------------------------------------------------------

def test_process_memo_event_awaiting_name_saves_workshop_name_and_asks_email():
    profiles, workshops, counters = _make_stores()
    profiles.link("U_PC1", "W_PC1")
    workshops.set_members("W_PC1", "U_PC1", ["U_PC1"])

    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([])
    result = process_memo_event(
        _make_event("鞍工房たなか", user_id="U_PC1"),
        llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        now=FEB,
    )
    check("awaiting_name応答はworkshop_nameとして保存される", workshops.get_workshop_name("W_PC1") == "鞍工房たなか")
    check("awaiting_name応答後はawaiting_emailへ進む", workshops.get_profile_collection_step("W_PC1") == "awaiting_email")
    check("返信は次の質問(連絡先メール)文言", result.reply_text == PROFILE_COLLECTION_ASK_EMAIL_MESSAGE)
    check("awaiting_name応答はLLMを呼び出さない", llm_call.calls == [])
    check("awaiting_name応答はhandled=True", result.handled is True)
    check("awaiting_name応答はprofile_collection_reply_sent=True", result.profile_collection_reply_sent is True)


def test_process_memo_event_awaiting_email_with_none_answer_leaves_contact_email_unset():
    profiles, workshops, counters = _make_stores()
    profiles.link("U_PC2", "W_PC2")
    workshops.set_members("W_PC2", "U_PC2", ["U_PC2"])
    workshops.set_profile_collection_step("W_PC2", "awaiting_email")

    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([])
    result = process_memo_event(
        _make_event("なし", user_id="U_PC2"),
        llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        now=FEB,
    )
    check("「なし」回答時はcontact_emailを設定しない(Noneのまま)", workshops.get_contact_email("W_PC2") is None)
    check("「なし」回答後もawaiting_usage_typeへ進む", workshops.get_profile_collection_step("W_PC2") == "awaiting_usage_type")
    check("返信は次の質問(利用形態)文言", result.reply_text == PROFILE_COLLECTION_ASK_USAGE_TYPE_MESSAGE)
    check("「なし」回答時もLLMを呼び出さない", llm_call.calls == [])


def test_process_memo_event_awaiting_email_with_actual_email_saves_it():
    profiles, workshops, counters = _make_stores()
    profiles.link("U_PC3", "W_PC3")
    workshops.set_members("W_PC3", "U_PC3", ["U_PC3"])
    workshops.set_profile_collection_step("W_PC3", "awaiting_email")

    reply_client = InMemoryReplyClient()
    result = process_memo_event(
        _make_event("tanaka@example.com", user_id="U_PC3"),
        _StubLlmCall([]), reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        now=FEB,
    )
    check("メールアドレス回答はcontact_emailとして保存される", workshops.get_contact_email("W_PC3") == "tanaka@example.com")
    check("メールアドレス回答後はawaiting_usage_typeへ進む", workshops.get_profile_collection_step("W_PC3") == "awaiting_usage_type")


def test_process_memo_event_awaiting_usage_type_solo_answer_normalizes_to_solo():
    profiles, workshops, counters = _make_stores()
    profiles.link("U_PC4", "W_PC4")
    workshops.set_members("W_PC4", "U_PC4", ["U_PC4"])
    workshops.set_profile_collection_step("W_PC4", "awaiting_usage_type")

    reply_client = InMemoryReplyClient()
    result = process_memo_event(
        _make_event("個人のみ", user_id="U_PC4"),
        _StubLlmCall([]), reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        now=FEB,
    )
    check("「個人のみ」はexpected_usage_type='solo'に正規化される", workshops.get_expected_usage_type("W_PC4") == "solo")
    check("3問目完了後はcompletedへ進む", workshops.get_profile_collection_step("W_PC4") == "completed")
    check("返信は完了案内文言", result.reply_text == PROFILE_COLLECTION_COMPLETED_MESSAGE)


def test_process_memo_event_awaiting_usage_type_multiple_answer_normalizes_to_multiple():
    profiles, workshops, counters = _make_stores()
    profiles.link("U_PC5", "W_PC5")
    workshops.set_members("W_PC5", "U_PC5", ["U_PC5"])
    workshops.set_profile_collection_step("W_PC5", "awaiting_usage_type")

    result = process_memo_event(
        _make_event("複数人で利用予定", user_id="U_PC5"),
        _StubLlmCall([]), InMemoryReplyClient(),
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        now=FEB,
    )
    check("「複数人で利用予定」はexpected_usage_type='multiple'に正規化される", workshops.get_expected_usage_type("W_PC5") == "multiple")
    check("3問目完了後はcompletedへ進む(複数回答側)", workshops.get_profile_collection_step("W_PC5") == "completed")


def test_process_memo_event_awaiting_usage_type_freeform_answer_stored_as_is():
    profiles, workshops, counters = _make_stores()
    profiles.link("U_PC6", "W_PC6")
    workshops.set_members("W_PC6", "U_PC6", ["U_PC6"])
    workshops.set_profile_collection_step("W_PC6", "awaiting_usage_type")

    process_memo_event(
        _make_event("まだ未定です", user_id="U_PC6"),
        _StubLlmCall([]), InMemoryReplyClient(),
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        now=FEB,
    )
    check(
        "定型2択に当たらない自由記述はそのまま保存される(design.md 3節)",
        workshops.get_expected_usage_type("W_PC6") == "まだ未定です",
    )


def test_process_memo_event_proceeds_to_normal_generation_after_profile_collection_completed():
    profiles, workshops, counters = _make_stores()
    profiles.link("U_PC7", "W_PC7")
    workshops.set_plan("W_PC7", "light")
    workshops.set_members("W_PC7", "U_PC7", ["U_PC7"])
    workshops.set_profile_collection_step("W_PC7", "completed")

    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"]])
    result = process_memo_event(
        _make_event("新規、ブリティッシュ、牛革", user_id="U_PC7"),
        llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        now=FEB,
    )
    check("completed後は通常の受注メモ生成に進む", "【受注内容整理メモ】" in (result.reply_text or ""))
    check("completed後はLLMを1回呼び出す", len(llm_call.calls) == 1)
    check("completed後はprofile_collection_reply_sent=False", result.profile_collection_reply_sent is False)


def test_process_memo_event_profile_collection_unaffected_by_unlinked_user():
    """未連携のuser_id(workshop_id未解決)の場合は本分岐自体をスキップすることを確認する。
    usage_counter_storeは意図的に渡さず(4.のprocess_generation_request連携ブロックも
    スキップさせ)、本分岐単体の後方互換性のみを検証する(WorkshopNotLinkedErrorの
    扱いは別の既存の課題であり本テストの対象外)。"""
    profiles, workshops, _ = _make_stores()

    result = process_memo_event(
        _make_event("新規、ブリティッシュ、牛革", user_id="U_PC_UNLINKED"),
        _StubLlmCall([TEST_CASES["G1_new_basic"]]), InMemoryReplyClient(),
        user_profile_store=profiles, workshop_store=workshops,
        now=FEB,
    )
    check("未連携user_idはプロフィール収集分岐をスキップする", result.profile_collection_reply_sent is False)
    check("未連携user_idは通常どおり生成できる(フォールスルー)", result.reply_sent is True)


# ---------------------------------------------------------------------------
# process_message_event()(フェーズ69)
# ---------------------------------------------------------------------------

def test_process_message_event_delegates_when_stores_not_provided():
    """3ストアが1つでも欠けている場合は連携判定を行わず、従来通りprocess_memo_event()へ
    直接委譲する(後方互換、フェーズ68以前の呼び出し方が引き続き動作する)。"""
    reply_client = InMemoryReplyClient()
    result = process_message_event(
        _make_event("新規、ブリティッシュ、牛革", user_id="U_NO_LINKING"),
        _StubLlmCall([TEST_CASES["G1_new_basic"]]), reply_client,
    )
    check("ストア未接続時は通常どおり生成できる", result.reply_sent is True)
    check("ストア未接続時は生成本文がそのまま返る", "【受注内容整理メモ】" in result.reply_text)


def test_process_message_event_delegates_when_user_already_linked():
    profiles, workshops, counters = _make_stores()
    profiles.link("U_LINKED", "W_LINKED")
    workshops.set_plan("W_LINKED", "standard")
    workshops.set_members("W_LINKED", "U_LINKED", ["U_LINKED"])
    workshops.set_profile_collection_step("W_LINKED", "completed")
    linking_store = InMemoryLinkingCodeStore()

    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"]])
    result = process_message_event(
        _make_event("新規、ブリティッシュ、牛革", user_id="U_LINKED"),
        llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        linking_store=linking_store,
    )
    check("連携済みuser_idは通常どおり生成できる", result.reply_sent is True)
    check("連携済みuser_idは生成本文がそのまま返る", "【受注内容整理メモ】" in result.reply_text)
    check("連携済みuser_idはLLMが呼ばれる", len(llm_call.calls) == 1)


def test_process_message_event_contractor_faq_trigger_returns_menu_without_llm_call():
    profiles, workshops, counters = _make_stores()
    profiles.link("U_LINKED", "W_LINKED")
    workshops.set_plan("W_LINKED", "standard")
    workshops.set_members("W_LINKED", "U_LINKED", ["U_LINKED"])
    workshops.set_profile_collection_step("W_LINKED", "completed")
    linking_store = InMemoryLinkingCodeStore()

    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"]])
    result = process_message_event(
        _make_event("FAQ", user_id="U_LINKED"),
        llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        linking_store=linking_store,
    )
    check("契約者のFAQトリガーはhandled=True", result.handled is True)
    check("契約者のFAQトリガーはメニュー本文を返す", result.reply_text == render_owner_faq_menu_message())
    check("契約者のFAQトリガーはLLMを呼び出さない", llm_call.calls == [])


def test_process_message_event_contractor_faq_item_code_returns_answer_without_llm_call():
    profiles, workshops, counters = _make_stores()
    profiles.link("U_LINKED", "W_LINKED")
    workshops.set_plan("W_LINKED", "standard")
    workshops.set_members("W_LINKED", "U_LINKED", ["U_LINKED"])
    workshops.set_profile_collection_step("W_LINKED", "completed")
    linking_store = InMemoryLinkingCodeStore()

    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"]])
    result = process_message_event(
        _make_event("Q7", user_id="U_LINKED"),
        llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        linking_store=linking_store,
    )
    check("契約者のQ7送信はhandled=True", result.handled is True)
    check("契約者のQ7送信は回答本文を返す", result.reply_text == render_owner_faq_answer_message("Q7"))
    check("契約者のQ7送信はLLMを呼び出さない", llm_call.calls == [])


def test_process_message_event_non_contractor_member_faq_trigger_falls_back_to_generation():
    profiles, workshops, counters = _make_stores()
    profiles.link("U_MEMBER", "W_LINKED")
    workshops.set_plan("W_LINKED", "multi_craftsman")
    workshops.set_members("W_LINKED", "U_CONTRACTOR", ["U_CONTRACTOR", "U_MEMBER"])
    workshops.set_profile_collection_step("W_LINKED", "completed")
    linking_store = InMemoryLinkingCodeStore()

    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"]])
    result = process_message_event(
        _make_event("FAQ", user_id="U_MEMBER"),
        llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        linking_store=linking_store,
    )
    check("契約者以外の「FAQ」送信は通常の生成フローに委譲される", len(llm_call.calls) == 1)
    check("契約者以外の「FAQ」送信はFAQメニューを返さない", result.reply_text != render_owner_faq_menu_message())


# ---------------------------------------------------------------------------
# chatbot_intent_classifier/escalation_push_clientの配線
# (chatbot-intent-classification-wiring-design.md、_maybe_handle_owner_faq_command()の
# 次段としてprocess_message_event()へ挿入)
# ---------------------------------------------------------------------------

class _FixedChatbotIntentClassifier:
    """常に固定の分類値を返すスタブ。"""

    def __init__(self, intent):
        self.intent = intent
        self.calls = []

    def classify(self, memo_text):
        self.calls.append(memo_text)
        return self.intent


class _FlakyOnceChatbotIntentClassifier:
    """1回目のclassify()呼び出しでLlmApiErrorを送出し、2回目(即時リトライ)は
    固定の分類値を返すスタブ(_FlakyOnceLlmCallと同じパターン)。"""

    def __init__(self, intent):
        self.intent = intent
        self.calls = 0

    def classify(self, memo_text):
        self.calls += 1
        if self.calls == 1:
            raise LlmApiError("stub failure")
        return self.intent


class _AlwaysFailingChatbotIntentClassifier:
    """常にLlmApiErrorを送出するスタブ(即時リトライしても解消しないパターンの検証用)。"""

    def __init__(self):
        self.calls = 0

    def classify(self, memo_text):
        self.calls += 1
        raise LlmApiError("stub failure")


def _linked_contractor_event(text, *, user_id="U_LINKED"):
    profiles, workshops, counters = _make_stores()
    profiles.link(user_id, "W_LINKED")
    workshops.set_plan("W_LINKED", "standard")
    workshops.set_members("W_LINKED", user_id, [user_id])
    workshops.set_profile_collection_step("W_LINKED", "completed")
    workshops.set_subscription_status("W_LINKED", "active")
    # 生涯最初の生成完了時のトライアル終了通知・上限接近通知の便乗付記
    # (process_memo_event() 5.・6.)がFAQ折り返し文言判定のテストへ混入しないよう、
    # 既にトライアル生成実績ありの状態にしておく(test_process_memo_event_allows_
    # generation_when_subscription_active_despite_trial_overと同じ考え方)。
    workshops.set_trial_generation_used("W_LINKED", True)
    # フェーズ続き343是正: 上記と同じ理由で、first-generation-self-check-notification-
    # design.md(フェーズ178設計・フェーズ179実装)による「そのworkshop最初のstatus=
    # generated成功時のみ付記される確認案内」(FIRST_GENERATION_NOTICE_MESSAGE)も
    # 本fixture作成時点(フェーズ69)には存在せず上記コメントの対象外だったため未対応
    # だったが、実際には同種の便乗付記としてFAQ折り返し文言判定テストの末尾一致判定に
    # 混入していた(test_process_message_event_memo_processing_request_falls_through_
    # and_appends_followup_hintが`__main__`呼び出しリストから漏れて一度も実行されて
    # いなかったため、フェーズ続き342是正までこの不整合は未発覚だった)。
    workshops.set_first_generation_notice_sent("W_LINKED")
    linking_store = InMemoryLinkingCodeStore()
    return _make_event(text, user_id=user_id), profiles, workshops, counters, linking_store


def test_process_message_event_without_chatbot_intent_classifier_behavior_is_unchanged():
    event, profiles, workshops, counters, linking_store = _linked_contractor_event("新規、ブリティッシュ、牛革")
    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"]])

    result = process_message_event(
        event, llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        linking_store=linking_store,
    )
    check("chatbot_intent_classifier未指定時はchatbot_intentがNone", result.chatbot_intent is None)
    check("chatbot_intent_classifier未指定時は通常通りLLMが呼ばれる", len(llm_call.calls) == 1)


def test_process_message_event_faq_cancel_returns_q3_answer_without_llm_call():
    event, profiles, workshops, counters, linking_store = _linked_contractor_event("解約するとどうなりますか")
    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"]])

    result = process_message_event(
        event, llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        linking_store=linking_store,
        chatbot_intent_classifier=_FixedChatbotIntentClassifier("faq_cancel"),
    )
    check("faq_cancelはhandled=True", result.handled is True)
    check("faq_cancelはchatbot_intentへ記録される", result.chatbot_intent == "faq_cancel")
    check(
        "faq_cancelはQ3の回答をそのまま返す",
        result.reply_text == render_chatbot_faq_response_message("faq_cancel"),
    )
    check("faq_cancelはLLMを呼び出さない", llm_call.calls == [])


def test_process_message_event_faq_plan_returns_menu_without_llm_call():
    event, profiles, workshops, counters, linking_store = _linked_contractor_event("プランを変更したい")
    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"]])

    result = process_message_event(
        event, llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        linking_store=linking_store,
        chatbot_intent_classifier=_FixedChatbotIntentClassifier("faq_plan"),
    )
    check("faq_plan(複数項目にまたがり単一コードに定まらない)はメニュー全体を返す",
          result.reply_text == render_chatbot_faq_response_message("faq_plan"))
    check("faq_planはLLMを呼び出さない", llm_call.calls == [])


def test_process_message_event_other_needs_human_notifies_owner_and_returns_customer_reply():
    event, profiles, workshops, counters, linking_store = _linked_contractor_event(
        "この鞍のひび割れ、直りますかね",
    )
    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"]])
    push_client = InMemoryLinePushClient()

    result = process_message_event(
        event, llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        linking_store=linking_store,
        chatbot_intent_classifier=_FixedChatbotIntentClassifier("other_needs_human"),
        escalation_push_client=push_client,
    )
    check("other_needs_humanはchatbot_intentへ記録される", result.chatbot_intent == "other_needs_human")
    check("other_needs_humanは職人向け定型応答を返す", result.reply_text == OTHER_NEEDS_HUMAN_CUSTOMER_REPLY_TEXT)
    check("other_needs_humanは運営者へ1件通知する", len(push_client.sent) == 1)
    check("other_needs_humanはLLMを呼び出さない", llm_call.calls == [])


def test_process_message_event_other_needs_human_without_push_client_skips_notification_safely():
    event, profiles, workshops, counters, linking_store = _linked_contractor_event(
        "この鞍のひび割れ、直りますかね",
    )
    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"]])

    result = process_message_event(
        event, llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        linking_store=linking_store,
        chatbot_intent_classifier=_FixedChatbotIntentClassifier("other_needs_human"),
    )
    check(
        "escalation_push_client未接続時は運営者通知を送らず定型応答のみ返す",
        result.reply_text == OTHER_NEEDS_HUMAN_CUSTOMER_REPLY_TEXT,
    )
    check("escalation_push_client未接続時もLLMは呼び出さない", llm_call.calls == [])


def test_process_message_event_memo_processing_request_falls_through_and_appends_followup_hint():
    event, profiles, workshops, counters, linking_store = _linked_contractor_event("新規、ブリティッシュ、牛革")
    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"]])
    classifier = _FixedChatbotIntentClassifier("memo_processing_request")

    result = process_message_event(
        event, llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        linking_store=linking_store,
        chatbot_intent_classifier=classifier,
    )
    check("memo_processing_requestは既存の生成フローへフォールスルーする", len(llm_call.calls) == 1)
    check(
        "memo_processing_requestはprocess_memo_event()委譲のためchatbot_intentはNoneのまま",
        result.chatbot_intent is None,
    )
    check(
        "memo_processing_requestは返信文末尾にFAQ折り返し文言が付記される",
        result.reply_text.endswith(MEMO_PROCESSING_FAQ_FOLLOWUP_HINT),
    )


def test_process_message_event_chatbot_intent_classification_retries_once_then_succeeds():
    event, profiles, workshops, counters, linking_store = _linked_contractor_event("解約するとどうなりますか")
    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"]])
    classifier = _FlakyOnceChatbotIntentClassifier("faq_cancel")

    result = process_message_event(
        event, llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        linking_store=linking_store,
        chatbot_intent_classifier=classifier,
    )
    check("classify()は即時1回リトライされる", classifier.calls == 2)
    check("リトライ成功後は通常通りルーティングされる", result.chatbot_intent == "faq_cancel")


def test_process_message_event_chatbot_intent_classification_falls_through_to_generation_after_retry_fails():
    event, profiles, workshops, counters, linking_store = _linked_contractor_event("新規、ブリティッシュ、牛革")
    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"]])
    classifier = _AlwaysFailingChatbotIntentClassifier()

    result = process_message_event(
        event, llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        linking_store=linking_store,
        chatbot_intent_classifier=classifier,
    )
    check("classify()が2回とも失敗した場合は即時1回リトライで打ち切る", classifier.calls == 2)
    check("分類失敗時は既存の生成フローへフォールスルーする", len(llm_call.calls) == 1)
    check(
        "分類失敗時はmemo_processing_request扱いではないためFAQ折り返し文言を付記しない",
        not result.reply_text.endswith(MEMO_PROCESSING_FAQ_FOLLOWUP_HINT),
    )


# ---------------------------------------------------------------------------
# process_message_event_async() / PushBackedReplyClient
# (webhook-async-two-function-design.md「残課題・次回候補(1)」の実装)
# ---------------------------------------------------------------------------

class _FailingLinePushClient:
    """InMemoryLinePushClientと異なり、常にLinePushDeliveryErrorを送出する検証用クライアント
    (他モジュールの同名クラスと同じ位置づけ)。"""

    def send_message(self, user_id: str, text: str, *, quick_reply=None) -> None:
        raise LinePushDeliveryError("simulated outage")


def test_process_message_event_async_sends_memo_generation_via_push_instead_of_reply():
    # process_message_event()・process_memo_event()本体のロジックは変更していないため、
    # ここでは「reply_clientの代わりにpush_clientが使われる」という差し替え部分のみを
    # 確認する(分岐ロジック自体の網羅はProcessMessageEventTest等で検証済み)。
    event, profiles, workshops, counters, linking_store = _linked_contractor_event("新規、ブリティッシュ、牛革")
    push_client = InMemoryLinePushClient()
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"]])

    result = process_message_event_async(
        event, llm_call, push_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        linking_store=linking_store,
    )
    check("Function B経由でも生成は成功する", result.reply_sent is True)
    check("返信本文がpush_client.sentへ記録される", push_client.sent == [("U_LINKED", result.reply_text)])


def test_process_message_event_async_event_without_reply_token_key_is_accepted():
    # Cloud Tasks経由ではreplyTokenが伝播されない設計(design.md「採用方式」)のため、
    # replyTokenキー自体が無いイベントでも動作する必要がある。
    event, profiles, workshops, counters, linking_store = _linked_contractor_event("新規、ブリティッシュ、牛革")
    del event["replyToken"]
    check("replyTokenキーが無いイベントであることの前提確認", "replyToken" not in event)
    push_client = InMemoryLinePushClient()
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"]])

    result = process_message_event_async(
        event, llm_call, push_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        linking_store=linking_store,
    )
    check("replyTokenキー欠落でも処理できる", result.reply_sent is True)
    check("送信先user_idはevent['source']['userId']から特定される", push_client.sent[0][0] == "U_LINKED")


def test_process_message_event_async_push_failure_retries_once_then_gives_up():
    event, profiles, workshops, counters, linking_store = _linked_contractor_event("新規、ブリティッシュ、牛革")
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"]])

    result = process_message_event_async(
        event, llm_call, _FailingLinePushClient(),
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        linking_store=linking_store,
    )
    check("push送信が2回とも失敗した場合はreply_sent=False", result.reply_sent is False)
    check("push送信が2回とも失敗した場合はreply_textもNone", result.reply_text is None)


def test_process_message_event_async_faq_route_still_handled_via_push():
    # 経路2a(契約者FAQ固定応答)もprocess_message_event()本体の分岐は変更していないため、
    # Function B経由でも同じ分岐がそのまま動く(送信先がpushになる点のみ異なる)。
    event, profiles, workshops, counters, linking_store = _linked_contractor_event("FAQ")
    push_client = InMemoryLinePushClient()
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"]])

    result = process_message_event_async(
        event, llm_call, push_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        linking_store=linking_store,
    )
    check("FAQトリガーはhandled=True", result.handled is True)
    check("FAQトリガーはメニュー本文がpushで送信される", push_client.sent == [("U_LINKED", render_owner_faq_menu_message())])
    check("FAQトリガーはLLMを呼び出さない", llm_call.calls == [])


def test_process_message_event_async_forwards_quick_reply_to_push_client():
    # subscription_cancellation_notification.LinePushClient.send_message()にquick_reply
    # 対応を追加した根本対応後(フェーズ400): PushBackedReplyClient.supports_quick_reply は
    # Trueに戻り、process_memo_event()側は通常どおりTRIAL_PERIOD_OVER_NOTICE(ボタンへの
    # 言及あり)・quick_reply=TRIAL_END_QUICK_REPLYを使う。push_client.send_message()は
    # これを読み捨てず実際にquick_replies_sentへ記録することを確認する
    # (フェーズ続き393時点のtest_process_message_event_async_drops_quick_reply_without_error
    # を置き換え)。
    profiles, workshops, counters = _make_stores()
    profiles.link("U_TRIAL_OVER_ASYNC", "W_TRIAL_OVER_ASYNC")
    workshops.set_plan("W_TRIAL_OVER_ASYNC", "standard")
    workshops.set_members("W_TRIAL_OVER_ASYNC", "U_TRIAL_OVER_ASYNC", ["U_TRIAL_OVER_ASYNC"])
    workshops.set_profile_collection_step("W_TRIAL_OVER_ASYNC", "completed")
    workshops.set_trial_start_at("W_TRIAL_OVER_ASYNC", FEB)
    workshops.set_trial_generation_used("W_TRIAL_OVER_ASYNC", True)
    linking_store = InMemoryLinkingCodeStore()
    push_client = InMemoryLinePushClient()
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"]])

    result = process_message_event_async(
        _make_event("新規、ブリティッシュ、牛革", user_id="U_TRIAL_OVER_ASYNC"),
        llm_call, push_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        linking_store=linking_store,
        now=MAR,
    )
    check("トライアル終了時はTRIAL_PERIOD_OVER_NOTICE(ボタン言及あり)がpushで送信される",
          push_client.sent == [("U_TRIAL_OVER_ASYNC", TRIAL_PERIOD_OVER_NOTICE)])
    check("quick_replyはpush_client側にも読み捨てられず記録される",
          push_client.quick_replies_sent == [TRIAL_END_QUICK_REPLY])
    check("Function B経由でもLLMは呼び出さない", llm_call.calls == [])


def test_process_message_event_async_first_success_trial_end_notice_keeps_button_reference():
    # フェーズ400根本対応後: 生涯最初の生成成功時に便乗するトライアル終了通知
    # (format_trial_end_notification_message())も、Function B経由(can_attach_button=True に
    # 戻った)では通常どおり「下のボタンから」への言及を含む文言が使われ、push_client側へも
    # quick_replyが実際に添付されることを確認する(test_process_message_event_async_first_
    # success_trial_end_notice_has_no_button_referenceを置き換え)。
    profiles, workshops, counters = _make_stores()
    profiles.link("U_FIRST_ASYNC", "W_FIRST_ASYNC")
    workshops.set_plan("W_FIRST_ASYNC", "standard")
    workshops.set_members("W_FIRST_ASYNC", "U_FIRST_ASYNC", ["U_FIRST_ASYNC"])
    workshops.set_profile_collection_step("W_FIRST_ASYNC", "completed")
    linking_store = InMemoryLinkingCodeStore()
    push_client = InMemoryLinePushClient()
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"]])

    result = process_message_event_async(
        _make_event("新規、ブリティッシュ、牛革", user_id="U_FIRST_ASYNC"),
        llm_call, push_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        linking_store=linking_store,
        now=FEB,
    )
    check("生涯最初の生成成功でtrial_end_notification_sent=True", result.trial_end_notification_sent is True)
    check(
        "push本文に『下のボタンから』への言及が含まれる(ボタン添付可能に戻ったため)",
        "下のボタンから" in (result.reply_text or ""),
    )
    check(
        "push本文にはボタン添付版の文言が便乗する",
        format_trial_end_notification_message(1, can_attach_button=True) in (result.reply_text or ""),
    )
    check("push_client.sentにも同じ本文が記録される", push_client.sent == [("U_FIRST_ASYNC", result.reply_text)])
    check("push_client.quick_replies_sentにもTRIAL_END_QUICK_REPLYが記録される",
          push_client.quick_replies_sent == [TRIAL_END_QUICK_REPLY])


def test_push_backed_reply_client_reply_forwards_quick_reply_argument():
    # PushBackedReplyClient.reply()自体の単体確認(上記は統合経路からの確認)。
    # フェーズ400根本対応後は読み捨てず、push_client.send_message()へそのまま転送する。
    push_client = InMemoryLinePushClient()
    client = PushBackedReplyClient(push_client, "U_DIRECT")

    client.reply("unused-reply-token", "本文のみ送信確認", quick_reply=TRIAL_END_QUICK_REPLY)

    check("本文はpush送信される", push_client.sent == [("U_DIRECT", "本文のみ送信確認")])
    check("quick_replyは読み捨てられずpush_client側へ転送される",
          push_client.quick_replies_sent == [TRIAL_END_QUICK_REPLY])


def test_push_backed_reply_client_reply_wraps_push_delivery_error_as_reply_api_error():
    client = PushBackedReplyClient(_FailingLinePushClient(), "U_DIRECT")
    try:
        client.reply("unused-reply-token", "本文")
        check("LinePushDeliveryErrorはReplyApiErrorへ変換されて再送出される", False)
    except ReplyApiError:
        check("LinePushDeliveryErrorはReplyApiErrorへ変換されて再送出される", True)


def test_process_message_event_creates_workshop_on_valid_linking_code():
    profiles, workshops, counters = _make_stores()
    linking_store = InMemoryLinkingCodeStore()
    now = datetime(2026, 9, 9, 12, 0, 0)
    code = issue_linking_code_on_follow("U_NEW", linking_store, now, random.Random(1))

    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"]])
    result = process_message_event(
        _make_event(code, user_id="U_NEW"),
        llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        linking_store=linking_store, now=now,
    )
    check("有効な連携コード送信時はhandled=True", result.handled is True)
    check("有効な連携コード送信時は返信送信済み", result.reply_sent is True)
    check("有効な連携コード送信時はLINKING_SUCCESS_MESSAGEを返す", result.reply_text == LINKING_SUCCESS_MESSAGE)
    check("有効な連携コード送信時はLLMを呼び出さない(依頼メモとして処理しない)", llm_call.calls == [])
    check("user_profileにworkshop_idが紐付く", profiles.get_workshop_id("U_NEW") is not None)
    check("連携コードは使い切りで消費される", linking_store.get(code) is None)


def test_process_message_event_replies_linking_required_on_invalid_text():
    profiles, workshops, counters = _make_stores()
    linking_store = InMemoryLinkingCodeStore()

    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"]])
    result = process_message_event(
        _make_event("新規、ブリティッシュ、牛革", user_id="U_UNLINKED"),
        llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        linking_store=linking_store,
    )
    check("未連携かつコード不一致時はLINKING_REQUIRED_MESSAGEを返す", result.reply_text == LINKING_REQUIRED_MESSAGE)
    check("未連携かつコード不一致時はLLMを呼び出さない", llm_call.calls == [])
    check("未連携かつコード不一致時はworkshopが作られない", profiles.get_workshop_id("U_UNLINKED") is None)


def test_process_message_event_replies_linking_required_when_user_id_missing():
    profiles, workshops, counters = _make_stores()
    linking_store = InMemoryLinkingCodeStore()
    event = {
        "type": "message",
        "message": {"type": "text", "text": "ABC234"},
        "replyToken": "r1",
        "source": {},
    }
    reply_client = InMemoryReplyClient()
    result = process_message_event(
        event, _StubLlmCall([TEST_CASES["G1_new_basic"]]), reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        linking_store=linking_store,
    )
    check("user_id欠落時はLINKING_REQUIRED_MESSAGEを返す", result.reply_text == LINKING_REQUIRED_MESSAGE)


# ---------------------------------------------------------------------------
# process_message_event()の招待コード解決(フェーズ98、design 11.3節)
# ---------------------------------------------------------------------------

def _make_multi_craftsman_workshop(profiles, workshops, *, workshop_id="W_MULTI", contractor_id="U_CONTRACTOR"):
    profiles.link(contractor_id, workshop_id)
    workshops.set_members(workshop_id, contractor_id, [contractor_id])
    workshops.set_profile_collection_step(workshop_id, "completed")
    workshops.set_plan(workshop_id, "multi_craftsman")
    return workshop_id, contractor_id


def test_process_message_event_joins_workshop_on_valid_invite_code():
    profiles, workshops, counters = _make_stores()
    workshop_id, contractor_id = _make_multi_craftsman_workshop(profiles, workshops)
    linking_store = InMemoryLinkingCodeStore()
    invite_store = InMemoryLinkingCodeStore()
    now = datetime(2026, 9, 12, 12, 0, 0)
    issuance = issue_invite_code_for_workshop(
        workshop_id, contractor_id, workshops, invite_store, now, random.Random(1),
    )
    check("招待コード発行に成功する(事前条件)", issuance.ok is True)

    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"]])
    result = process_message_event(
        _make_event(issuance.code, user_id="U_NEW_CRAFTSMAN"),
        llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        linking_store=linking_store, invite_store=invite_store, now=now,
    )
    check("有効な招待コード送信時はhandled=True", result.handled is True)
    check("有効な招待コード送信時は返信送信済み", result.reply_sent is True)
    check(
        "有効な招待コード送信時はINVITE_JOIN_SUCCESS_MESSAGEを返す",
        result.reply_text == INVITE_JOIN_SUCCESS_MESSAGE,
    )
    check("有効な招待コード送信時はLLMを呼び出さない(依頼メモとして処理しない)", llm_call.calls == [])
    check(
        "招待された職人は対象workshopに紐付く",
        profiles.get_workshop_id("U_NEW_CRAFTSMAN") == workshop_id,
    )
    check("招待コードは使い切りで消費される", invite_store.get(issuance.code) is None)


def test_process_message_event_falls_back_to_linking_required_when_invite_store_not_provided():
    profiles, workshops, counters = _make_stores()
    workshop_id, contractor_id = _make_multi_craftsman_workshop(profiles, workshops)
    linking_store = InMemoryLinkingCodeStore()
    invite_store = InMemoryLinkingCodeStore()
    now = datetime(2026, 9, 12, 12, 0, 0)
    issuance = issue_invite_code_for_workshop(
        workshop_id, contractor_id, workshops, invite_store, now, random.Random(1),
    )

    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"]])
    result = process_message_event(
        _make_event(issuance.code, user_id="U_NEW_CRAFTSMAN"),
        llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        linking_store=linking_store, now=now,
    )
    check(
        "invite_store未指定時は招待コードでもLINKING_REQUIRED_MESSAGEを返す(後方互換)",
        result.reply_text == LINKING_REQUIRED_MESSAGE,
    )
    check(
        "invite_store未指定時は招待コードを送ってもworkshopへ加入しない",
        profiles.get_workshop_id("U_NEW_CRAFTSMAN") is None,
    )
    check("招待コード自体は未指定時も消費されず残る", invite_store.get(issuance.code) is not None)


def test_process_message_event_replies_linking_required_when_invite_code_invalid():
    profiles, workshops, counters = _make_stores()
    linking_store = InMemoryLinkingCodeStore()
    invite_store = InMemoryLinkingCodeStore()

    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"]])
    result = process_message_event(
        _make_event("XXXXXX", user_id="U_UNLINKED"),
        llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        linking_store=linking_store, invite_store=invite_store,
    )
    check(
        "連携コード・招待コードいずれとしても解決できない場合はLINKING_REQUIRED_MESSAGEを返す",
        result.reply_text == LINKING_REQUIRED_MESSAGE,
    )
    check("LLMを呼び出さない", llm_call.calls == [])


def test_process_message_event_replies_member_limit_reached_message_when_workshop_full():
    """design 11.8節(フェーズ103): 発行時点(4名)では上限未満だったが、コード解決までの
    間に別経路で5人目が加わり上限(MAX_MEMBER_COUNT=5)に達したケース(design 11.7節が
    多重防御の対象としていたシナリオ)。コード自体は有効に解決できるため、LINKING_
    REQUIRED_MESSAGEではなくMEMBER_LIMIT_REACHED_MESSAGEを返すべきことを確認する。"""
    profiles, workshops, counters = _make_stores()
    workshop_id, contractor_id = _make_multi_craftsman_workshop(profiles, workshops)
    workshops.set_members(
        workshop_id, contractor_id, [contractor_id, "U_M2", "U_M3"],
    )
    workshops.set_profile_collection_step(workshop_id, "completed")
    linking_store = InMemoryLinkingCodeStore()
    invite_store = InMemoryLinkingCodeStore()
    now = datetime(2026, 9, 13, 5, 0, 0)
    issuance = issue_invite_code_for_workshop(
        workshop_id, contractor_id, workshops, invite_store, now, random.Random(1),
    )
    check("4名(上限未満)の時点では招待コード発行に成功する(事前条件)", issuance.ok is True)

    workshops.set_members(
        workshop_id, contractor_id, [contractor_id, "U_M2", "U_M3", "U_M4", "U_M5"],
    )
    workshops.set_profile_collection_step(workshop_id, "completed")
    check(
        "コード解決前に別経路で5名(上限)に達している(事前条件)",
        len(workshops.get_member_user_ids(workshop_id)) == 5,
    )

    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"]])
    result = process_message_event(
        _make_event(issuance.code, user_id="U_NEW_CRAFTSMAN"),
        llm_call, reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        linking_store=linking_store, invite_store=invite_store, now=now,
    )
    check(
        "上限到達済みworkshopへの招待コード送信時はMEMBER_LIMIT_REACHED_MESSAGEを返す",
        result.reply_text == MEMBER_LIMIT_REACHED_MESSAGE,
    )
    check(
        "上限到達時は新規メンバーとして加入しない",
        profiles.get_workshop_id("U_NEW_CRAFTSMAN") is None,
    )


# ---------------------------------------------------------------------------
# process_postback_event()(フェーズ71)
# ---------------------------------------------------------------------------

def _make_postback_event(
    data: str, *, reply_token: str = "reply-token-postback", user_id: str = "U_CONTRACTOR"
) -> dict:
    return {
        "type": "postback",
        "postback": {"data": data},
        "replyToken": reply_token,
        "source": {"userId": user_id},
    }


def _link_contractor_workshop(profiles, workshops, user_id: str, workshop_id: str) -> None:
    """process_postback_event()のテスト共通セットアップ: user_idを契約者とするworkshopを
    連携する(profiles.link()・workshops.set_members()の組み合わせ)。"""
    profiles.link(user_id, workshop_id)
    workshops.set_plan(workshop_id, "standard")
    workshops.set_members(workshop_id, user_id, [user_id])
    workshops.set_profile_collection_step(workshop_id, "completed")


def test_process_postback_event_ignores_unknown_postback_data():
    profiles, workshops, _ = _make_stores()
    reply_client = InMemoryReplyClient()
    checkout_client = InMemoryCheckoutSessionClient()
    result = process_postback_event(
        _make_postback_event("action=unknown"), checkout_client, reply_client, profiles, workshops,
    )
    check("未知のpostback dataはhandled=False", result.handled is False)
    check("未知のpostback dataは返信しない", result.reply_sent is False)
    check("未知のpostback dataはCheckout Sessionを作らない", checkout_client.calls == [])


def test_process_postback_event_creates_checkout_session_for_linked_contractor():
    profiles, workshops, _ = _make_stores()
    _link_contractor_workshop(profiles, workshops, "U_CONTRACTOR", "W_CHECKOUT")
    reply_client = InMemoryReplyClient()
    checkout_client = InMemoryCheckoutSessionClient()

    result = process_postback_event(
        _make_postback_event(START_CHECKOUT_POSTBACK_DATA, user_id="U_CONTRACTOR"),
        checkout_client, reply_client, profiles, workshops,
    )
    check("契約者本人・未契約workshopではhandled=True", result.handled is True)
    check("Checkout SessionのURLが返信される", result.reply_sent is True)
    check("checkout_urlがInMemoryCheckoutSessionClientの固定URL", result.checkout_url == "https://checkout.stripe.com/stub-session")
    check(
        "返信本文はformat_checkout_reply_message()と一致する",
        reply_client.sent[0][1] == format_checkout_reply_message(result.checkout_url),
    )
    check("プラン未指定時はDEFAULT_CHECKOUT_PLAN(standard)でparamsが組み立てられる", checkout_client.calls[0]["line_items"][0]["price"].endswith("standard_PLACEHOLDER"))
    check("client_reference_idはworkshop_id", checkout_client.calls[0]["client_reference_id"] == "W_CHECKOUT")
    check("既存stripe_customer_idが無い場合はcustomerキーを含まない", "customer" not in checkout_client.calls[0])


def test_process_postback_event_uses_plan_id_from_postback_data():
    profiles, workshops, _ = _make_stores()
    _link_contractor_workshop(profiles, workshops, "U_CONTRACTOR", "W_LIGHT")
    reply_client = InMemoryReplyClient()
    checkout_client = InMemoryCheckoutSessionClient()

    process_postback_event(
        _make_postback_event(build_start_checkout_postback_data("light"), user_id="U_CONTRACTOR"),
        checkout_client, reply_client, profiles, workshops,
    )
    check(
        "plan=light指定時はlightプランのStripe Price IDが使われる",
        checkout_client.calls[0]["line_items"][0]["price"].endswith("light_PLACEHOLDER"),
    )


def test_process_postback_event_reuses_existing_stripe_customer_id():
    profiles, workshops, _ = _make_stores()
    _link_contractor_workshop(profiles, workshops, "U_CONTRACTOR", "W_REPEAT")
    workshops.set_stripe_customer_id("W_REPEAT", "cus_existing123")
    reply_client = InMemoryReplyClient()
    checkout_client = InMemoryCheckoutSessionClient()

    process_postback_event(
        _make_postback_event(START_CHECKOUT_POSTBACK_DATA, user_id="U_CONTRACTOR"),
        checkout_client, reply_client, profiles, workshops,
    )
    check("既存stripe_customer_idがある場合はcustomerキーに設定される", checkout_client.calls[0]["customer"] == "cus_existing123")


def test_process_postback_event_replies_linking_required_when_unlinked():
    profiles, workshops, _ = _make_stores()
    reply_client = InMemoryReplyClient()
    checkout_client = InMemoryCheckoutSessionClient()

    result = process_postback_event(
        _make_postback_event(START_CHECKOUT_POSTBACK_DATA, user_id="U_UNLINKED"),
        checkout_client, reply_client, profiles, workshops,
    )
    check("未連携user_idはhandled=True", result.handled is True)
    check("未連携user_idはLINKING_REQUIRED_MESSAGEを返す", reply_client.sent[0][1] == LINKING_REQUIRED_MESSAGE)
    check("未連携user_idはCheckout Sessionを作らない", checkout_client.calls == [])


def test_process_postback_event_replies_linking_required_when_user_id_missing():
    profiles, workshops, _ = _make_stores()
    reply_client = InMemoryReplyClient()
    checkout_client = InMemoryCheckoutSessionClient()
    event = {"type": "postback", "postback": {"data": START_CHECKOUT_POSTBACK_DATA}, "replyToken": "r1", "source": {}}

    result = process_postback_event(event, checkout_client, reply_client, profiles, workshops)
    check("user_id欠落時もhandled=True", result.handled is True)
    check("user_id欠落時はLINKING_REQUIRED_MESSAGEを返す", reply_client.sent[0][1] == LINKING_REQUIRED_MESSAGE)


def test_process_postback_event_rejects_non_contractor_member():
    profiles, workshops, _ = _make_stores()
    profiles.link("U_CONTRACTOR", "W_MULTI")
    workshops.set_plan("W_MULTI", "multi_craftsman")
    workshops.set_members("W_MULTI", "U_CONTRACTOR", ["U_CONTRACTOR", "U_MEMBER"])
    workshops.set_profile_collection_step("W_MULTI", "completed")
    profiles.link("U_MEMBER", "W_MULTI")
    reply_client = InMemoryReplyClient()
    checkout_client = InMemoryCheckoutSessionClient()

    result = process_postback_event(
        _make_postback_event(START_CHECKOUT_POSTBACK_DATA, user_id="U_MEMBER"),
        checkout_client, reply_client, profiles, workshops,
    )
    check("契約者以外はhandled=True", result.handled is True)
    check("契約者以外はCONTRACTOR_ONLY_CHECKOUT_NOTICEを返す", reply_client.sent[0][1] == CONTRACTOR_ONLY_CHECKOUT_NOTICE)
    check("契約者以外はCheckout Sessionを作らない", checkout_client.calls == [])


def test_process_postback_event_rejects_when_already_subscribed():
    profiles, workshops, _ = _make_stores()
    _link_contractor_workshop(profiles, workshops, "U_CONTRACTOR", "W_ACTIVE_CHECKOUT")
    workshops.set_subscription_status("W_ACTIVE_CHECKOUT", "active")
    reply_client = InMemoryReplyClient()
    checkout_client = InMemoryCheckoutSessionClient()

    result = process_postback_event(
        _make_postback_event(START_CHECKOUT_POSTBACK_DATA, user_id="U_CONTRACTOR"),
        checkout_client, reply_client, profiles, workshops,
    )
    check("契約中(active)はhandled=True", result.handled is True)
    check("契約中(active)はALREADY_SUBSCRIBED_NOTICEを返す", reply_client.sent[0][1] == ALREADY_SUBSCRIBED_NOTICE)
    check("契約中(active)はCheckout Sessionを作らない", checkout_client.calls == [])


# ---------------------------------------------------------------------------
# dispatch_webhook_events() / receive_webhook()(フェーズ65、フェーズ71でpostbackを追加)
# ---------------------------------------------------------------------------

def test_dispatch_webhook_events_routes_message_event_to_process_memo_event():
    reply_client = InMemoryReplyClient()
    llm_call = _StubLlmCall([TEST_CASES["G1_new_basic"]])
    result = dispatch_webhook_events(
        [_make_event("新規、ブリティッシュ、牛革")],
        llm_call=llm_call,
        reply_client=reply_client,
    )
    check("message1件がmessage_resultsに1件記録される", len(result.message_results) == 1)
    check("message_resultsの中身はhandled=True", result.message_results[0].handled is True)
    check("ignored_typesは空", result.ignored_types == [])
    check("実際に返信が送られている", len(reply_client.sent) == 1)


def test_dispatch_webhook_events_routes_valid_linking_code_to_workshop_creation():
    """フェーズ69: dispatch_webhook_events()がlinking_store等を渡された場合、messageの
    委譲先がprocess_message_event()になり、連携コード送信をworkshop作成として処理できる
    ことをdispatch経由で確認する。"""
    profiles, workshops, counters = _make_stores()
    linking_store = InMemoryLinkingCodeStore()
    now = datetime(2026, 9, 9, 12, 0, 0)
    code = issue_linking_code_on_follow("U_DISPATCH_NEW", linking_store, now, random.Random(2))

    reply_client = InMemoryReplyClient()
    result = dispatch_webhook_events(
        [_make_event(code, user_id="U_DISPATCH_NEW")],
        llm_call=_StubLlmCall([TEST_CASES["G1_new_basic"]]),
        reply_client=reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        linking_store=linking_store, now=now,
    )
    check("連携コード送信はmessage_resultsに1件記録される", len(result.message_results) == 1)
    check("連携コード送信はLINKING_SUCCESS_MESSAGEを返す", result.message_results[0].reply_text == LINKING_SUCCESS_MESSAGE)
    check("連携コード送信でworkshopが作られる", profiles.get_workshop_id("U_DISPATCH_NEW") is not None)


def test_dispatch_webhook_events_records_ignored_types_for_non_message_events():
    events = [
        {"type": "follow", "source": {"userId": "U1"}},
        {"type": "unfollow", "source": {"userId": "U2"}},
        {"type": "postback", "postback": {"data": "action=start_checkout"}},
    ]
    result = dispatch_webhook_events(
        events, llm_call=_StubLlmCall([TEST_CASES["G1_new_basic"]]), reply_client=InMemoryReplyClient(),
    )
    check("follow/unfollow/postbackはmessage_resultsに含まれない", result.message_results == [])
    check("unfollowはフェーズ70からunfollow_resultsに1件記録される", len(result.unfollow_results) == 1)
    check(
        "ignored_typesにはfollow・postbackのみ記録される(unfollowは常に処理されるため対象外)",
        result.ignored_types == ["follow", "postback"],
    )


def test_dispatch_webhook_events_routes_unfollow_event_to_process_unfollow_event():
    result = dispatch_webhook_events(
        [{"type": "unfollow", "source": {"userId": "U_UNFOLLOW_DISPATCH"}}],
    )
    check("unfollow1件がunfollow_resultsに1件記録される", len(result.unfollow_results) == 1)
    check("unfollow_resultsの中身はhandled=True", result.unfollow_results[0].handled is True)
    check("ignored_typesは空", result.ignored_types == [])


def test_dispatch_webhook_events_wires_user_profile_store_through_to_is_following():
    # blocked-but-billing-detection-design.md(フェーズ80)。dispatch_webhook_events()
    # 経由でもfollow/unfollow両方のis_following更新が実際に届くことの確認。
    profile_store = InMemoryUserProfileStore()
    profile_store.link("U_DISPATCH", "W1")

    dispatch_webhook_events(
        [{"type": "unfollow", "source": {"userId": "U_DISPATCH"}}],
        user_profile_store=profile_store,
    )
    check(
        "unfollow配線でis_followingがFalseになる",
        profile_store.get_is_following("U_DISPATCH") is False,
    )

    dispatch_webhook_events(
        [_make_follow_event(user_id="U_DISPATCH")],
        reply_client=InMemoryReplyClient(),
        linking_store=InMemoryLinkingCodeStore(),
        user_profile_store=profile_store,
        rng=random.Random(5),
    )
    check(
        "follow配線でis_followingがTrueに戻る",
        profile_store.get_is_following("U_DISPATCH") is True,
    )


def test_dispatch_webhook_events_wires_workshop_store_through_to_owner_notified_at_clear():
    # blocked-but-billing-owner-notification-design.md(フェーズ81)6節。dispatch_webhook_
    # events()経由でも再フォロー時のblocked_but_billing_owner_notified_atクリアが実際に
    # 届くことの確認。
    profile_store = InMemoryUserProfileStore()
    profile_store.link("U_DISPATCH2", "W1")
    profile_store.set_is_following("U_DISPATCH2", False)
    workshop_store = InMemoryWorkshopStore()
    workshop_store.set_members("W1", "U_DISPATCH2", [])
    workshop_store.set_profile_collection_step("W1", "completed")
    workshop_store.set_blocked_but_billing_owner_notified_at("W1", FEB)

    dispatch_webhook_events(
        [_make_follow_event(user_id="U_DISPATCH2")],
        reply_client=InMemoryReplyClient(),
        linking_store=InMemoryLinkingCodeStore(),
        user_profile_store=profile_store,
        workshop_store=workshop_store,
        rng=random.Random(6),
    )
    check(
        "follow配線でblocked_but_billing_owner_notified_atがクリアされる",
        workshop_store.get_blocked_but_billing_owner_notified_at("W1") is None,
    )


def test_dispatch_webhook_events_skips_message_when_llm_call_missing():
    result = dispatch_webhook_events(
        [_make_event("新規、ブリティッシュ、牛革")], llm_call=None, reply_client=InMemoryReplyClient(),
    )
    check("llm_call未接続時はmessage_resultsが空", result.message_results == [])


def test_dispatch_webhook_events_skips_message_when_reply_client_missing():
    result = dispatch_webhook_events(
        [_make_event("新規、ブリティッシュ、牛革")],
        llm_call=_StubLlmCall([TEST_CASES["G1_new_basic"]]),
        reply_client=None,
    )
    check("reply_client未接続時はmessage_resultsが空", result.message_results == [])


def test_dispatch_webhook_events_passes_store_kwargs_through_to_process_memo_event():
    profiles, workshops, counters = _make_stores()
    profiles.link("U_WS", "W_WS")
    workshops.set_plan("W_WS", "standard")
    workshops.set_members("W_WS", "U_WS", ["U_WS"])
    workshops.set_profile_collection_step("W_WS", "completed")

    reply_client = InMemoryReplyClient()
    result = dispatch_webhook_events(
        [_make_event("新規、ブリティッシュ、牛革", user_id="U_WS")],
        llm_call=_StubLlmCall([TEST_CASES["G1_new_basic"]]),
        reply_client=reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        now=FEB,
    )
    check(
        "workshop連携済みuser_idではストア連携が実際に働く(trial_end_notification_sent=True)",
        result.message_results[0].trial_end_notification_sent is True,
    )


def test_dispatch_webhook_events_routes_follow_event_to_process_follow_event():
    linking_store = InMemoryLinkingCodeStore()
    reply_client = InMemoryReplyClient()
    result = dispatch_webhook_events(
        [_make_follow_event(user_id="U_FOLLOW_DISPATCH")],
        reply_client=reply_client,
        linking_store=linking_store,
        rng=random.Random(3),
    )
    check("follow1件がfollow_resultsに1件記録される", len(result.follow_results) == 1)
    check("follow_resultsの中身はhandled=True", result.follow_results[0].handled is True)
    check("ignored_typesは空", result.ignored_types == [])
    check("実際に返信が送られている", len(reply_client.sent) == 1)


def test_dispatch_webhook_events_skips_follow_when_linking_store_missing():
    result = dispatch_webhook_events(
        [_make_follow_event()], reply_client=InMemoryReplyClient(), linking_store=None,
    )
    check("linking_store未接続時はfollow_resultsが空", result.follow_results == [])
    check("linking_store未接続時はignored_typesに記録される", result.ignored_types == ["follow"])


def test_dispatch_webhook_events_skips_follow_when_reply_client_missing():
    result = dispatch_webhook_events(
        [_make_follow_event()], reply_client=None, linking_store=InMemoryLinkingCodeStore(),
    )
    check("reply_client未接続時はfollow_resultsが空", result.follow_results == [])
    check("reply_client未接続時はignored_typesに記録される", result.ignored_types == ["follow"])


def test_dispatch_webhook_events_routes_postback_event_to_process_postback_event():
    profiles, workshops, _ = _make_stores()
    _link_contractor_workshop(profiles, workshops, "U_CONTRACTOR", "W_DISPATCH_CHECKOUT")
    reply_client = InMemoryReplyClient()
    checkout_client = InMemoryCheckoutSessionClient()

    result = dispatch_webhook_events(
        [_make_postback_event(START_CHECKOUT_POSTBACK_DATA, user_id="U_CONTRACTOR")],
        reply_client=reply_client,
        user_profile_store=profiles, workshop_store=workshops,
        checkout_session_client=checkout_client,
    )
    check("postback1件がpostback_resultsに1件記録される", len(result.postback_results) == 1)
    check("postback_resultsの中身はhandled=True", result.postback_results[0].handled is True)
    check("ignored_typesは空", result.ignored_types == [])
    check("実際に返信が送られている", len(reply_client.sent) == 1)


def test_dispatch_webhook_events_skips_postback_when_checkout_session_client_missing():
    profiles, workshops, _ = _make_stores()
    result = dispatch_webhook_events(
        [_make_postback_event(START_CHECKOUT_POSTBACK_DATA)],
        reply_client=InMemoryReplyClient(),
        user_profile_store=profiles, workshop_store=workshops,
        checkout_session_client=None,
    )
    check("checkout_session_client未接続時はpostback_resultsが空", result.postback_results == [])
    check("checkout_session_client未接続時はignored_typesに記録される", result.ignored_types == ["postback"])


def test_dispatch_webhook_events_skips_postback_when_user_profile_store_missing():
    _, workshops, _ = _make_stores()
    result = dispatch_webhook_events(
        [_make_postback_event(START_CHECKOUT_POSTBACK_DATA)],
        reply_client=InMemoryReplyClient(),
        user_profile_store=None, workshop_store=workshops,
        checkout_session_client=InMemoryCheckoutSessionClient(),
    )
    check("user_profile_store未接続時はpostback_resultsが空", result.postback_results == [])
    check("user_profile_store未接続時はignored_typesに記録される", result.ignored_types == ["postback"])


def test_dispatch_webhook_events_skips_postback_when_workshop_store_missing():
    profiles, _, _ = _make_stores()
    result = dispatch_webhook_events(
        [_make_postback_event(START_CHECKOUT_POSTBACK_DATA)],
        reply_client=InMemoryReplyClient(),
        user_profile_store=profiles, workshop_store=None,
        checkout_session_client=InMemoryCheckoutSessionClient(),
    )
    check("workshop_store未接続時はpostback_resultsが空", result.postback_results == [])
    check("workshop_store未接続時はignored_typesに記録される", result.ignored_types == ["postback"])


def test_dispatch_webhook_events_skips_postback_when_reply_client_missing():
    profiles, workshops, _ = _make_stores()
    result = dispatch_webhook_events(
        [_make_postback_event(START_CHECKOUT_POSTBACK_DATA)],
        reply_client=None,
        user_profile_store=profiles, workshop_store=workshops,
        checkout_session_client=InMemoryCheckoutSessionClient(),
    )
    check("reply_client未接続時はpostback_resultsが空", result.postback_results == [])
    check("reply_client未接続時はignored_typesに記録される", result.ignored_types == ["postback"])


# ---------------------------------------------------------------------------
# webhookEventIdべき等性チェック(フェーズ286、line-webhook-event-id-idempotency-design.md)
# ---------------------------------------------------------------------------

def test_dispatch_webhook_events_skips_already_processed_webhook_event_id():
    store = InMemoryLineWebhookEventIdStore()
    store.mark_processed("wh_evt_1")
    event = _make_event("新規、ブリティッシュ、牛革")
    event["webhookEventId"] = "wh_evt_1"
    reply_client = InMemoryReplyClient()
    result = dispatch_webhook_events(
        [event],
        llm_call=_StubLlmCall([TEST_CASES["G1_new_basic"]]),
        reply_client=reply_client,
        webhook_event_id_store=store,
    )
    check("処理済みwebhookEventIdのeventはmessage_resultsに記録されない", result.message_results == [])
    check("duplicate_webhook_event_idsに記録される", result.duplicate_webhook_event_ids == ["wh_evt_1"])
    check("返信も送られない(副作用ゼロ)", reply_client.sent == [])


def test_dispatch_webhook_events_marks_webhook_event_id_processed_after_handling():
    store = InMemoryLineWebhookEventIdStore()
    event = _make_event("新規、ブリティッシュ、牛革")
    event["webhookEventId"] = "wh_evt_2"
    result = dispatch_webhook_events(
        [event],
        llm_call=_StubLlmCall([TEST_CASES["G1_new_basic"]]),
        reply_client=InMemoryReplyClient(),
        webhook_event_id_store=store,
    )
    check("1回目はmessage_resultsに記録される", len(result.message_results) == 1)
    check("1回目の処理後、ストアに処理済みとして記録される", store.has_processed("wh_evt_2") is True)


def test_dispatch_webhook_events_second_delivery_of_same_webhook_event_id_is_noop():
    # LINE Webhook再送シナリオの再現: 同一webhookEventIdのeventが2回のdispatch呼び出し
    # (=2回のHTTPリクエスト)にまたがって届いても、2回目はLLM呼び出し・返信のいずれも
    # 行われないことを確認する(ストアはプロセス内で永続する想定のためInMemory実装でも
    # 同一テスト内では再現できる)。
    store = InMemoryLineWebhookEventIdStore()
    event = _make_event("新規、ブリティッシュ、牛革")
    event["webhookEventId"] = "wh_evt_3"
    reply_client = InMemoryReplyClient()
    dispatch_webhook_events(
        [event],
        llm_call=_StubLlmCall([TEST_CASES["G1_new_basic"]]),
        reply_client=reply_client,
        webhook_event_id_store=store,
    )
    result_2 = dispatch_webhook_events(
        [event],
        llm_call=_StubLlmCall([TEST_CASES["G1_new_basic"]]),
        reply_client=reply_client,
        webhook_event_id_store=store,
    )
    check("2回目はmessage_resultsが空", result_2.message_results == [])
    check("2回目はduplicate_webhook_event_idsに記録される", result_2.duplicate_webhook_event_ids == ["wh_evt_3"])
    check("返信は1回目の1件のみ(2回目は送られない)", len(reply_client.sent) == 1)


def test_dispatch_webhook_events_without_webhook_event_id_store_processes_every_time():
    # webhook_event_id_store未指定(デフォルトNone)時は、既存呼び出し経路への後方互換として
    # 従来通りべき等性チェックなしで毎回処理する。
    event = _make_event("新規、ブリティッシュ、牛革")
    event["webhookEventId"] = "wh_evt_4"
    reply_client = InMemoryReplyClient()
    for _ in range(2):
        dispatch_webhook_events(
            [event],
            llm_call=_StubLlmCall([TEST_CASES["G1_new_basic"], TEST_CASES["G1_new_basic"]]),
            reply_client=reply_client,
        )
    check("store未指定時は2回とも返信が送られる", len(reply_client.sent) == 2)


def test_dispatch_webhook_events_skips_dedup_when_webhook_event_id_missing():
    # webhookEventId欠落(またはstr以外)の場合はStripe版と同じ理由でチェックをスキップし、
    # 従来通り処理する(安全側に倒す)。
    store = InMemoryLineWebhookEventIdStore()
    event = _make_event("新規、ブリティッシュ、牛革")
    result = dispatch_webhook_events(
        [event],
        llm_call=_StubLlmCall([TEST_CASES["G1_new_basic"]]),
        reply_client=InMemoryReplyClient(),
        webhook_event_id_store=store,
    )
    check("webhookEventId欠落時も通常通り処理される", len(result.message_results) == 1)
    check("duplicate_webhook_event_idsには記録されない", result.duplicate_webhook_event_ids == [])


def test_dispatch_webhook_events_dedup_applies_to_unfollow_event_too():
    # unfollowは依存関係を問わず常に処理される種別だが、webhookEventIdべき等性チェックは
    # 種別を問わず一律に効く(設計1節)ことを確認する。
    store = InMemoryLineWebhookEventIdStore()
    store.mark_processed("wh_evt_unfollow")
    event = {"type": "unfollow", "source": {"userId": "U_DEDUP"}, "webhookEventId": "wh_evt_unfollow"}
    result = dispatch_webhook_events([event], webhook_event_id_store=store)
    check("処理済みunfollowイベントはunfollow_resultsに記録されない", result.unfollow_results == [])
    check("duplicate_webhook_event_idsに記録される", result.duplicate_webhook_event_ids == ["wh_evt_unfollow"])


# ---------------------------------------------------------------------------
# dispatch_webhook_events()のtask_queue_client対応
# (webhook-async-two-function-design.md「残課題・次回候補(2)」の実装、フェーズ302)
# ---------------------------------------------------------------------------

def test_make_kura_message_task_name_uses_expected_prefix():
    check(
        "kura-pasha-event-プレフィックス",
        make_kura_message_task_name("wh-evt-1") == "kura-pasha-event-wh-evt-1",
    )


def test_make_kura_message_task_name_rejects_empty_webhook_event_id():
    try:
        make_kura_message_task_name("")
        check("空文字列はValueError", False)
    except ValueError:
        check("空文字列はValueError", True)


def test_make_kura_message_task_name_rejects_disallowed_characters():
    try:
        make_kura_message_task_name("wh/evt 1")
        check("Cloud Tasksで許可されない文字はValueError", False)
    except ValueError:
        check("Cloud Tasksで許可されない文字はValueError", True)


def test_is_sync_kura_message_event_true_for_non_text_message():
    event = {"type": "message", "message": {"type": "image"}, "source": {"userId": "U1"}}
    profiles, workshops, _ = _make_stores()
    check(
        "非テキストは常に同期(linking_enabled有無を問わない)",
        is_sync_kura_message_event(
            event, user_profile_store=profiles, workshop_store=workshops,
            linking_store=InMemoryLinkingCodeStore(),
        ) is True,
    )
    check(
        "非テキストは3ストア未接続でも同期",
        is_sync_kura_message_event(
            event, user_profile_store=None, workshop_store=None, linking_store=None,
        ) is True,
    )


def test_is_sync_kura_message_event_false_when_linking_disabled_and_text():
    event = _make_event("新規、ブリティッシュ、牛革")
    check(
        "テキストかつ3ストアいずれか欠落(linking_enabled偽)は非同期",
        is_sync_kura_message_event(
            event, user_profile_store=None, workshop_store=InMemoryWorkshopStore(),
            linking_store=InMemoryLinkingCodeStore(),
        ) is False,
    )


def test_is_sync_kura_message_event_true_for_unlinked_user():
    profiles, workshops, _ = _make_stores()
    event = _make_event("ABC234", user_id="U_UNLINKED")
    check(
        "未連携user_idは連携コード解決のため同期",
        is_sync_kura_message_event(
            event, user_profile_store=profiles, workshop_store=workshops,
            linking_store=InMemoryLinkingCodeStore(),
        ) is True,
    )


def test_is_sync_kura_message_event_true_for_owner_faq_command():
    profiles, workshops, _ = _make_stores()
    profiles.link("U_OWNER", "W_FAQ")
    workshops.set_members("W_FAQ", "U_OWNER", ["U_OWNER"])
    workshops.set_profile_collection_step("W_FAQ", "completed")
    event = _make_event("FAQ", user_id="U_OWNER")
    check(
        "契約者からのFAQコマンドは同期",
        is_sync_kura_message_event(
            event, user_profile_store=profiles, workshop_store=workshops,
            linking_store=InMemoryLinkingCodeStore(),
        ) is True,
    )


def test_is_sync_kura_message_event_false_for_owner_non_faq_text():
    profiles, workshops, _ = _make_stores()
    profiles.link("U_OWNER2", "W_FAQ2")
    workshops.set_members("W_FAQ2", "U_OWNER2", ["U_OWNER2"])
    workshops.set_profile_collection_step("W_FAQ2", "completed")
    event = _make_event("新規、ブリティッシュ、牛革", user_id="U_OWNER2")
    check(
        "契約者からの通常メモ入力(FAQ不一致)は非同期",
        is_sync_kura_message_event(
            event, user_profile_store=profiles, workshop_store=workshops,
            linking_store=InMemoryLinkingCodeStore(),
        ) is False,
    )


def test_is_sync_kura_message_event_false_for_non_contractor_member():
    profiles, workshops, _ = _make_stores()
    profiles.link("U_MEMBER", "W_FAQ3")
    workshops.set_members("W_FAQ3", "U_OWNER3", ["U_OWNER3", "U_MEMBER"])
    workshops.set_profile_collection_step("W_FAQ3", "completed")
    event = _make_event("FAQ", user_id="U_MEMBER")
    check(
        "契約者以外からのFAQ文字列一致は非同期(契約者本人判定自体で不一致になるため)",
        is_sync_kura_message_event(
            event, user_profile_store=profiles, workshop_store=workshops,
            linking_store=InMemoryLinkingCodeStore(),
        ) is False,
    )


def test_dispatch_webhook_events_faq_command_is_still_replied_synchronously_with_task_queue():
    profiles, workshops, _ = _make_stores()
    profiles.link("U_OWNER", "W_FAQ")
    workshops.set_members("W_FAQ", "U_OWNER", ["U_OWNER"])
    workshops.set_profile_collection_step("W_FAQ", "completed")
    reply_client = InMemoryReplyClient()
    queue = InMemoryTaskQueueClient()
    event = _make_event("FAQ", user_id="U_OWNER")
    event["webhookEventId"] = "wh-evt-faq"

    result = dispatch_webhook_events(
        [event],
        llm_call=_StubLlmCall([TEST_CASES["G1_new_basic"]]),
        reply_client=reply_client,
        user_profile_store=profiles, workshop_store=workshops,
        linking_store=InMemoryLinkingCodeStore(),
        task_queue_client=queue,
    )
    check("FAQコマンドはmessage_resultsに同期で記録される", len(result.message_results) == 1)
    check("enqueueはされない", result.enqueued_webhook_event_ids == [])
    check("その場で返信される", len(reply_client.sent) == 1)
    check("Cloud Tasksキューには積まれない", queue.created == {})


def test_dispatch_webhook_events_non_faq_text_is_enqueued_not_replied():
    profiles, workshops, _ = _make_stores()
    profiles.link("U_OWNER", "W_MEMO")
    workshops.set_members("W_MEMO", "U_OWNER", ["U_OWNER"])
    workshops.set_profile_collection_step("W_MEMO", "completed")
    reply_client = InMemoryReplyClient()
    queue = InMemoryTaskQueueClient()
    event = _make_event("新規、ブリティッシュ、牛革", user_id="U_OWNER")
    event["webhookEventId"] = "wh-evt-memo"

    result = dispatch_webhook_events(
        [event],
        llm_call=_StubLlmCall([TEST_CASES["G1_new_basic"]]),
        reply_client=reply_client,
        user_profile_store=profiles, workshop_store=workshops,
        linking_store=InMemoryLinkingCodeStore(),
        task_queue_client=queue,
    )
    check("通常メモ入力はmessage_resultsに記録されない(Function Bへenqueue)", result.message_results == [])
    check("enqueued_webhook_event_idsに記録される", result.enqueued_webhook_event_ids == ["wh-evt-memo"])
    check("その場では返信されない", reply_client.sent == [])
    check("kura-pasha-event-プレフィックスでenqueueされる", "kura-pasha-event-wh-evt-memo" in queue.created)


def test_dispatch_webhook_events_enqueued_event_is_not_marked_processed_yet():
    # design「べき等性の再配置」節: enqueue成功イベントはFunction A内ではmark_processed()
    # を呼ばない(Function Bの呼び出し成功後に呼ぶ設計のため)。
    profiles, workshops, _ = _make_stores()
    profiles.link("U_OWNER", "W_MEMO2")
    workshops.set_members("W_MEMO2", "U_OWNER", ["U_OWNER"])
    workshops.set_profile_collection_step("W_MEMO2", "completed")
    webhook_event_id_store = InMemoryLineWebhookEventIdStore()
    event = _make_event("新規、ブリティッシュ、牛革", user_id="U_OWNER")
    event["webhookEventId"] = "wh-evt-not-yet-marked"

    dispatch_webhook_events(
        [event],
        llm_call=_StubLlmCall([TEST_CASES["G1_new_basic"]]),
        reply_client=InMemoryReplyClient(),
        user_profile_store=profiles, workshop_store=workshops,
        linking_store=InMemoryLinkingCodeStore(),
        task_queue_client=InMemoryTaskQueueClient(),
        webhook_event_id_store=webhook_event_id_store,
    )
    check(
        "enqueueされたイベントはFunction A内ではまだ処理済みマークされない",
        webhook_event_id_store.has_processed("wh-evt-not-yet-marked") is False,
    )


def test_dispatch_webhook_events_duplicate_message_task_name_is_skipped_without_error():
    profiles, workshops, _ = _make_stores()
    profiles.link("U_OWNER", "W_DUP")
    workshops.set_members("W_DUP", "U_OWNER", ["U_OWNER"])
    workshops.set_profile_collection_step("W_DUP", "completed")
    reply_client = InMemoryReplyClient()
    queue = InMemoryTaskQueueClient()
    event = _make_event("新規、ブリティッシュ、牛革", user_id="U_OWNER")
    event["webhookEventId"] = "wh-evt-dup"

    first = dispatch_webhook_events(
        [event], llm_call=_StubLlmCall([TEST_CASES["G1_new_basic"]]), reply_client=reply_client,
        user_profile_store=profiles, workshop_store=workshops,
        linking_store=InMemoryLinkingCodeStore(), task_queue_client=queue,
    )
    second = dispatch_webhook_events(
        [event], llm_call=_StubLlmCall([TEST_CASES["G1_new_basic"]]), reply_client=reply_client,
        user_profile_store=profiles, workshop_store=workshops,
        linking_store=InMemoryLinkingCodeStore(), task_queue_client=queue,
    )
    check("1回目はenqueueされる", first.enqueued_webhook_event_ids == ["wh-evt-dup"])
    check("同名タスクの2回目はenqueueされず例外にもならない", second.enqueued_webhook_event_ids == [])


def test_dispatch_webhook_events_missing_webhook_event_id_falls_back_to_sync():
    profiles, workshops, _ = _make_stores()
    profiles.link("U_OWNER", "W_NOID")
    workshops.set_members("W_NOID", "U_OWNER", ["U_OWNER"])
    workshops.set_profile_collection_step("W_NOID", "completed")
    reply_client = InMemoryReplyClient()
    queue = InMemoryTaskQueueClient()
    event = _make_event("新規、ブリティッシュ、牛革", user_id="U_OWNER")

    result = dispatch_webhook_events(
        [event], llm_call=_StubLlmCall([TEST_CASES["G1_new_basic"]]), reply_client=reply_client,
        user_profile_store=profiles, workshop_store=workshops,
        linking_store=InMemoryLinkingCodeStore(), task_queue_client=queue,
    )
    check("webhookEventId欠落時は同期処理にフォールバックする", len(result.message_results) == 1)
    check("enqueueはされない", result.enqueued_webhook_event_ids == [])
    check("キューには積まれない", queue.created == {})


def test_dispatch_webhook_events_without_task_queue_client_processes_synchronously():
    # task_queue_client未指定時は従来通り全件同期処理される(後方互換)。
    profiles, workshops, _ = _make_stores()
    profiles.link("U_OWNER", "W_LEGACY")
    workshops.set_members("W_LEGACY", "U_OWNER", ["U_OWNER"])
    workshops.set_profile_collection_step("W_LEGACY", "completed")
    reply_client = InMemoryReplyClient()
    event = _make_event("新規、ブリティッシュ、牛革", user_id="U_OWNER")
    event["webhookEventId"] = "wh-evt-legacy"

    result = dispatch_webhook_events(
        [event], llm_call=_StubLlmCall([TEST_CASES["G1_new_basic"]]), reply_client=reply_client,
        user_profile_store=profiles, workshop_store=workshops,
        linking_store=InMemoryLinkingCodeStore(),
    )
    check("task_queue_client未指定時は同期処理される", len(result.message_results) == 1)
    check("enqueued_webhook_event_idsは空", result.enqueued_webhook_event_ids == [])


def test_dispatch_webhook_events_enqueue_transient_error_falls_back_to_sync_without_raising():
    class FlakyTaskQueueClient:
        def create_task(self, task_name, payload):
            raise ConnectionError("simulated Cloud Tasks transient failure")

    profiles, workshops, _ = _make_stores()
    profiles.link("U_OWNER", "W_FLAKY")
    workshops.set_members("W_FLAKY", "U_OWNER", ["U_OWNER"])
    workshops.set_profile_collection_step("W_FLAKY", "completed")
    reply_client = InMemoryReplyClient()
    event = _make_event("新規、ブリティッシュ、牛革", user_id="U_OWNER")
    event["webhookEventId"] = "wh-evt-flaky"

    result = dispatch_webhook_events(
        [event], llm_call=_StubLlmCall([TEST_CASES["G1_new_basic"]]), reply_client=reply_client,
        user_profile_store=profiles, workshop_store=workshops,
        linking_store=InMemoryLinkingCodeStore(), task_queue_client=FlakyTaskQueueClient(),
    )
    check("一時的エラー時は同期処理にフォールバックする", len(result.message_results) == 1)
    check("enqueued_webhook_event_idsには記録されない", result.enqueued_webhook_event_ids == [])
    check("enqueue_fallback_webhook_event_idsに記録される", result.enqueue_fallback_webhook_event_ids == ["wh-evt-flaky"])


def test_dispatch_webhook_events_logs_enqueue_fallback_occurred():
    # cloud-monitoring-alert-policy-design.md 5節(フェーズ続き306)が参照する
    # 構造化ログ(event: "enqueue_fallback_occurred")が実際に出力されることを確認する。
    class FlakyTaskQueueClient:
        def create_task(self, task_name, payload):
            raise ConnectionError("simulated Cloud Tasks transient failure")

    profiles, workshops, _ = _make_stores()
    profiles.link("U_OWNER", "W_FLAKY_LOG")
    workshops.set_members("W_FLAKY_LOG", "U_OWNER", ["U_OWNER"])
    workshops.set_profile_collection_step("W_FLAKY_LOG", "completed")
    reply_client = InMemoryReplyClient()
    event = _make_event("新規、ブリティッシュ、牛革", user_id="U_OWNER")
    event["webhookEventId"] = "wh-evt-flaky-log"

    log_records = []
    handler = logging.Handler()
    handler.emit = log_records.append
    target_logger = logging.getLogger("cloud_function_webhook")
    previous_level = target_logger.level
    target_logger.addHandler(handler)
    target_logger.setLevel(logging.WARNING)
    try:
        result = dispatch_webhook_events(
            [event], llm_call=_StubLlmCall([TEST_CASES["G1_new_basic"]]), reply_client=reply_client,
            user_profile_store=profiles, workshop_store=workshops,
            linking_store=InMemoryLinkingCodeStore(), task_queue_client=FlakyTaskQueueClient(),
        )
    finally:
        target_logger.removeHandler(handler)
        target_logger.setLevel(previous_level)

    check("enqueue_fallback_webhook_event_idsに記録される", result.enqueue_fallback_webhook_event_ids == ["wh-evt-flaky-log"])
    check("enqueue_fallback_occurredのログが1件出力される", len(log_records) == 1)
    check("ログのevent値がenqueue_fallback_occurred", log_records[0].event == "enqueue_fallback_occurred")
    check("ログのwebhook_event_idが一致する", log_records[0].webhook_event_id == "wh-evt-flaky-log")


# ---------------------------------------------------------------------------
# deliver_enqueued_kura_message_task()
# (webhook-async-two-function-design.md「残課題・次回候補(4)」が「Cloud Tasks自体は
#  スタブ(InMemoryキュー相当)で机上検証可能」と見込んでいた部分、Function A(enqueue)→
#  Function B(process_message_event_async())への配信を実GCP接続なしに机上検証する)
# ---------------------------------------------------------------------------

def test_deliver_enqueued_kura_message_task_end_to_end_from_queue_payload():
    # Function Aがenqueueしたpayload(queue.created[task_name])をそのままFunction Bの
    # 入力として配信できること(Function A/B間のpayload形状の整合性)を確認する。
    profiles, workshops, counters = _make_stores()
    profiles.link("U_LINKED2", "W_LINKED2")
    workshops.set_plan("W_LINKED2", "standard")
    workshops.set_members("W_LINKED2", "U_LINKED2", ["U_LINKED2"])
    workshops.set_profile_collection_step("W_LINKED2", "completed")
    workshops.set_subscription_status("W_LINKED2", "active")
    workshops.set_trial_generation_used("W_LINKED2", True)
    linking_store = InMemoryLinkingCodeStore()
    queue = InMemoryTaskQueueClient()
    webhook_event_id_store = InMemoryLineWebhookEventIdStore()
    event = _make_event("新規、ブリティッシュ、牛革", user_id="U_LINKED2")
    event["webhookEventId"] = "wh-evt-deliver-e2e"

    dispatch_webhook_events(
        [event],
        llm_call=_StubLlmCall([TEST_CASES["G1_new_basic"]]),
        reply_client=InMemoryReplyClient(),
        user_profile_store=profiles, workshop_store=workshops,
        linking_store=linking_store, task_queue_client=queue,
        webhook_event_id_store=webhook_event_id_store,
    )
    check("Function Aでenqueueされている", "kura-pasha-event-wh-evt-deliver-e2e" in queue.created)
    delivered_payload = queue.created["kura-pasha-event-wh-evt-deliver-e2e"]

    push_client = InMemoryLinePushClient()
    result = deliver_enqueued_kura_message_task(
        delivered_payload,
        _StubLlmCall([TEST_CASES["G1_new_basic"]]),
        push_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        linking_store=linking_store,
        webhook_event_id_store=webhook_event_id_store,
    )
    check("Function B配信経由で生成・push送信される", result.reply_sent is True)
    check("push送信先はenqueueされたevent.source.userId", push_client.sent[0][0] == "U_LINKED2")
    check(
        "Function B呼び出し成功後にmark_processedが呼ばれる",
        webhook_event_id_store.has_processed("wh-evt-deliver-e2e") is True,
    )


def test_deliver_enqueued_kura_message_task_without_event_id_store_skips_marking():
    event, profiles, workshops, counters, linking_store = _linked_contractor_event("新規、ブリティッシュ、牛革")
    event["webhookEventId"] = "wh-evt-deliver-no-store"
    push_client = InMemoryLinePushClient()

    result = deliver_enqueued_kura_message_task(
        event, _StubLlmCall([TEST_CASES["G1_new_basic"]]), push_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        linking_store=linking_store,
    )
    check("webhook_event_id_store未指定でも配信自体は成功する(後方互換)", result.reply_sent is True)


class _FailingWorkshopStore:
    """select_message_context()等の内部処理がworkshop_storeの何らかのメソッドへ到達すると
    常に例外を送出する検証用スタブ(Firestoreアダプタ側の未捕捉の接続障害を模す。
    LlmApiError・TrialPeriodOverError・PaymentSuspendedErrorのような既知の業務エラーとは
    異なり、process_memo_event()・select_message_context()はこの種の例外を捕捉せず
    そのまま呼び出し元へ伝播させる設計であることを確認する)。"""

    def __getattr__(self, name):
        raise ConnectionError("simulated Firestore outage")


def test_deliver_enqueued_kura_message_task_does_not_mark_processed_on_failure():
    # Function B呼び出し自体が未捕捉の例外(Firestoreアダプタの接続障害等)で失敗した場合、
    # mark_processed()は呼ばれず、例外はそのまま再送出される(Cloud Tasks側の自動リトライに
    # 委ねる設計、design「べき等性の再配置」節参照)。LLM API呼び出し自体の失敗
    # (LlmApiError)はprocess_memo_event()内で捕捉されフォールバック応答に変換されるため
    # (api_failure=True、例外は伝播しない)、本テストでは業務ロジックが捕捉しない種類の
    # 失敗(ストアアダプタの未捕捉例外)を用いる。
    event, profiles, workshops, counters, linking_store = _linked_contractor_event("新規、ブリティッシュ、牛革")
    event["webhookEventId"] = "wh-evt-deliver-fail"
    webhook_event_id_store = InMemoryLineWebhookEventIdStore()
    push_client = InMemoryLinePushClient()

    raised = False
    try:
        deliver_enqueued_kura_message_task(
            event, _StubLlmCall([TEST_CASES["G1_new_basic"]]), push_client,
            user_profile_store=profiles, workshop_store=_FailingWorkshopStore(), usage_counter_store=counters,
            linking_store=linking_store,
            webhook_event_id_store=webhook_event_id_store,
        )
    except ConnectionError:
        raised = True
    check("Function B呼び出し失敗時は例外が再送出される", raised is True)
    check(
        "呼び出し失敗時はmark_processedが呼ばれず未処理のまま残る(リトライ可能)",
        webhook_event_id_store.has_processed("wh-evt-deliver-fail") is False,
    )
    check("失敗時はpushも送信されない", push_client.sent == [])


def test_receive_webhook_passes_webhook_event_id_store_through_to_dispatch():
    store = InMemoryLineWebhookEventIdStore()
    store.mark_processed("wh_evt_receive")
    event = _make_event("新規、ブリティッシュ、牛革")
    event["webhookEventId"] = "wh_evt_receive"
    body = _webhook_body([event])
    signature = _sign(body, _TEST_CHANNEL_SECRET)
    reply_client = InMemoryReplyClient()
    result = receive_webhook(
        body, signature, _TEST_CHANNEL_SECRET,
        llm_call=_StubLlmCall([TEST_CASES["G1_new_basic"]]),
        reply_client=reply_client,
        webhook_event_id_store=store,
    )
    check("receive_webhook経由でも200が返る(重複排除は200応答に影響しない)", result.status_code == 200)
    check("重複のため返信は送られない", reply_client.sent == [])
    check(
        "dispatch_resultのduplicate_webhook_event_idsに記録される",
        result.dispatch_result.duplicate_webhook_event_ids == ["wh_evt_receive"],
    )


# ---------------------------------------------------------------------------
# receive_webhook()のtask_queue_client/enqueue_fallback_owner_push_client橋渡し
# (フェーズ続き305、enqueue-fallback-owner-notification-design.md〈鞍パシャッと版〉。
# aircon-pashaフェーズ384で発見された「receive_webhook()がtask_queue_clientを
# dispatch_webhook_events()へ橋渡ししていなかった」ギャップが本ventureにも存在していたため、
# 併せて再発防止テストを置く)
# ---------------------------------------------------------------------------

def test_receive_webhook_passes_task_queue_client_through_to_dispatch():
    profiles, workshops, _ = _make_stores()
    profiles.link("U_OWNER", "W_RECEIVE_QUEUE")
    workshops.set_members("W_RECEIVE_QUEUE", "U_OWNER", ["U_OWNER"])
    workshops.set_profile_collection_step("W_RECEIVE_QUEUE", "completed")
    queue = InMemoryTaskQueueClient()
    event = _make_event("新規、ブリティッシュ、牛革", user_id="U_OWNER")
    event["webhookEventId"] = "wh-evt-receive-queue"
    body = _webhook_body([event])
    signature = _sign(body, _TEST_CHANNEL_SECRET)

    result = receive_webhook(
        body, signature, _TEST_CHANNEL_SECRET,
        llm_call=_StubLlmCall([TEST_CASES["G1_new_basic"]]),
        reply_client=InMemoryReplyClient(),
        user_profile_store=profiles, workshop_store=workshops,
        linking_store=InMemoryLinkingCodeStore(),
        task_queue_client=queue,
    )
    check("receive_webhook経由でも200が返る", result.status_code == 200)
    check(
        "receive_webhook経由でもtask_queue_clientがdispatch_webhook_eventsへ橋渡しされ"
        "enqueueされる(修正前は常に同期処理されていた)",
        result.dispatch_result.enqueued_webhook_event_ids == ["wh-evt-receive-queue"],
    )


def test_receive_webhook_sends_owner_notification_on_enqueue_fallback():
    class FlakyTaskQueueClient:
        def create_task(self, task_name, payload):
            raise ConnectionError("simulated Cloud Tasks transient failure")

    profiles, workshops, _ = _make_stores()
    profiles.link("U_OWNER", "W_RECEIVE_FALLBACK")
    workshops.set_members("W_RECEIVE_FALLBACK", "U_OWNER", ["U_OWNER"])
    workshops.set_profile_collection_step("W_RECEIVE_FALLBACK", "completed")
    event = _make_event("新規、ブリティッシュ、牛革", user_id="U_OWNER")
    event["webhookEventId"] = "wh-evt-receive-fallback"
    body = _webhook_body([event])
    signature = _sign(body, _TEST_CHANNEL_SECRET)
    owner_push_client = InMemoryLinePushClient()

    result = receive_webhook(
        body, signature, _TEST_CHANNEL_SECRET,
        llm_call=_StubLlmCall([TEST_CASES["G1_new_basic"]]),
        reply_client=InMemoryReplyClient(),
        user_profile_store=profiles, workshop_store=workshops,
        linking_store=InMemoryLinkingCodeStore(),
        task_queue_client=FlakyTaskQueueClient(),
        enqueue_fallback_owner_push_client=owner_push_client,
    )
    check(
        "enqueue失敗時は同期処理へフォールバックしつつ200を返す",
        result.status_code == 200
        and result.dispatch_result.enqueue_fallback_webhook_event_ids
        == ["wh-evt-receive-fallback"],
    )
    check("オーナーへenqueueフォールバックのdigest通知が1件送られる", len(owner_push_client.sent) == 1)
    check(
        "通知文言にwebhookEventIdが含まれる",
        "wh-evt-receive-fallback" in owner_push_client.sent[0][1],
    )


def test_receive_webhook_without_enqueue_fallback_owner_push_client_does_not_raise():
    class FlakyTaskQueueClient:
        def create_task(self, task_name, payload):
            raise ConnectionError("simulated Cloud Tasks transient failure")

    profiles, workshops, _ = _make_stores()
    profiles.link("U_OWNER", "W_RECEIVE_FALLBACK_NONE")
    workshops.set_members("W_RECEIVE_FALLBACK_NONE", "U_OWNER", ["U_OWNER"])
    workshops.set_profile_collection_step("W_RECEIVE_FALLBACK_NONE", "completed")
    event = _make_event("新規、ブリティッシュ、牛革", user_id="U_OWNER")
    event["webhookEventId"] = "wh-evt-receive-fallback-none"
    body = _webhook_body([event])
    signature = _sign(body, _TEST_CHANNEL_SECRET)

    result = receive_webhook(
        body, signature, _TEST_CHANNEL_SECRET,
        llm_call=_StubLlmCall([TEST_CASES["G1_new_basic"]]),
        reply_client=InMemoryReplyClient(),
        user_profile_store=profiles, workshop_store=workshops,
        linking_store=InMemoryLinkingCodeStore(),
        task_queue_client=FlakyTaskQueueClient(),
    )
    check(
        "enqueue_fallback_owner_push_client未指定でも例外にならず200を返す(後方互換)",
        result.status_code == 200,
    )


# ---------------------------------------------------------------------------
# InMemoryLineWebhookEventIdStoreのTTL(フェーズ287、
# line-webhook-event-id-idempotency-design.md 4節「TTL設計」を解消)
# ---------------------------------------------------------------------------

_TTL_MAR = datetime(2026, 3, 1, tzinfo=timezone.utc)


def test_line_webhook_event_id_store_has_processed_true_within_ttl():
    store = InMemoryLineWebhookEventIdStore(ttl_seconds=7 * 24 * 60 * 60)
    store.mark_processed("wh_evt_ttl_1", now=_TTL_MAR)
    check(
        "TTL(7日)以内なら処理済みのまま",
        store.has_processed("wh_evt_ttl_1", now=_TTL_MAR + timedelta(days=6)) is True,
    )


def test_line_webhook_event_id_store_has_processed_false_after_ttl_expired():
    store = InMemoryLineWebhookEventIdStore(ttl_seconds=7 * 24 * 60 * 60)
    store.mark_processed("wh_evt_ttl_2", now=_TTL_MAR)
    check(
        "TTL(7日)を過ぎるとFirestore側で失効済みの状態と同じく未処理扱いに戻る",
        store.has_processed("wh_evt_ttl_2", now=_TTL_MAR + timedelta(days=8)) is False,
    )


def test_line_webhook_event_id_store_expired_entry_can_be_reprocessed():
    # TTL失効後は再度mark_processedできる(再送がその時点で来ても通常通り処理される)。
    store = InMemoryLineWebhookEventIdStore(ttl_seconds=7 * 24 * 60 * 60)
    store.mark_processed("wh_evt_ttl_3", now=_TTL_MAR)
    store.has_processed("wh_evt_ttl_3", now=_TTL_MAR + timedelta(days=8))
    store.mark_processed("wh_evt_ttl_3", now=_TTL_MAR + timedelta(days=8))
    check(
        "失効後の再処理が新たなprocessed_atで記録される",
        store.has_processed("wh_evt_ttl_3", now=_TTL_MAR + timedelta(days=8, hours=1)) is True,
    )


def test_line_webhook_event_id_store_default_ttl_is_seven_days():
    check(
        "デフォルトTTLは7日(604800秒)",
        DEFAULT_LINE_WEBHOOK_EVENT_ID_TTL_SECONDS == 7 * 24 * 60 * 60,
    )


def test_dispatch_webhook_events_treats_ttl_expired_webhook_event_id_as_new():
    # dispatch_webhook_events経由でも、TTL失効済みのwebhookEventIdは重複とみなされず
    # 通常通り処理される(店側ロジックはhas_processedの戻り値のみに依存しているため、
    # ストア側のTTL実装がそのまま反映されることの結合確認)。
    store = InMemoryLineWebhookEventIdStore(ttl_seconds=7 * 24 * 60 * 60)
    store.mark_processed("wh_evt_ttl_dispatch", now=_TTL_MAR)
    event = _make_event("新規、ブリティッシュ、牛革")
    event["webhookEventId"] = "wh_evt_ttl_dispatch"
    reply_client = InMemoryReplyClient()
    result = dispatch_webhook_events(
        [event],
        llm_call=_StubLlmCall([TEST_CASES["G1_new_basic"]]),
        reply_client=reply_client,
        webhook_event_id_store=store,
    )
    check(
        "TTL失効後は重複とみなされず処理される",
        result.duplicate_webhook_event_ids == [] and len(result.message_results) == 1,
    )


_TEST_CHANNEL_SECRET = "test-channel-secret"


def _webhook_body(events: list) -> bytes:
    import json

    return json.dumps({"events": events}).encode("utf-8")


def test_receive_webhook_rejects_invalid_signature():
    body = _webhook_body([_make_event("新規、ブリティッシュ、牛革")])
    result = receive_webhook(body, "invalid-signature", _TEST_CHANNEL_SECRET)
    check("署名不正時は401", result.status_code == 401)
    check("errorはinvalid_signature", result.error == "invalid_signature")
    check("dispatch_resultはNoneのまま", result.dispatch_result is None)


def test_receive_webhook_rejects_missing_signature_header():
    body = _webhook_body([_make_event("新規、ブリティッシュ、牛革")])
    result = receive_webhook(body, None, _TEST_CHANNEL_SECRET)
    check("署名ヘッダ欠落時も401", result.status_code == 401)


def test_receive_webhook_rejects_invalid_json():
    body = b"not-a-json-body"
    signature = _sign(body, _TEST_CHANNEL_SECRET)
    result = receive_webhook(body, signature, _TEST_CHANNEL_SECRET)
    check("不正JSON時は400", result.status_code == 400)
    check("errorはinvalid_json", result.error == "invalid_json")


def test_receive_webhook_rejects_missing_events_key():
    import json

    body = json.dumps({"not_events": []}).encode("utf-8")
    signature = _sign(body, _TEST_CHANNEL_SECRET)
    result = receive_webhook(body, signature, _TEST_CHANNEL_SECRET)
    check("eventsキー欠落時は400", result.status_code == 400)
    check("errorはmissing_events", result.error == "missing_events")


def test_receive_webhook_dispatches_message_event_on_success():
    body = _webhook_body([_make_event("新規、ブリティッシュ、牛革")])
    signature = _sign(body, _TEST_CHANNEL_SECRET)
    reply_client = InMemoryReplyClient()
    result = receive_webhook(
        body, signature, _TEST_CHANNEL_SECRET,
        llm_call=_StubLlmCall([TEST_CASES["G1_new_basic"]]),
        reply_client=reply_client,
    )
    check("署名・JSON・events全て正常時は200", result.status_code == 200)
    check("dispatch_resultにmessage_resultsが1件ある", len(result.dispatch_result.message_results) == 1)
    check("実際に返信が送られている", len(reply_client.sent) == 1)


def test_receive_webhook_dispatches_postback_event_on_success():
    profiles, workshops, _ = _make_stores()
    _link_contractor_workshop(profiles, workshops, "U_CONTRACTOR", "W_RECEIVE_CHECKOUT")
    body = _webhook_body([_make_postback_event(START_CHECKOUT_POSTBACK_DATA, user_id="U_CONTRACTOR")])
    signature = _sign(body, _TEST_CHANNEL_SECRET)
    reply_client = InMemoryReplyClient()
    result = receive_webhook(
        body, signature, _TEST_CHANNEL_SECRET,
        reply_client=reply_client,
        user_profile_store=profiles, workshop_store=workshops,
        checkout_session_client=InMemoryCheckoutSessionClient(),
    )
    check("postbackイベントも200で処理される", result.status_code == 200)
    check("dispatch_resultにpostback_resultsが1件ある", len(result.dispatch_result.postback_results) == 1)
    check("実際に返信が送られている", len(reply_client.sent) == 1)


def test_receive_webhook_forwards_invite_store_to_dispatch():
    """フェーズ192で発見・修正したバグの再発防止テスト: receive_webhook()は
    dispatch_webhook_events()・process_message_event()には既に存在した`invite_store`
    引数自体を持たず、常にNoneのまま(招待コード解決が無効化された状態でしか実HTTP
    エントリポイントへ到達できない)だった。実際に招待コード送信メッセージを
    receive_webhook()経由で処理させ、workshopへの参加が完了することを確認する。"""
    profiles, workshops, counters = _make_stores()
    workshop_id, contractor_id = _make_multi_craftsman_workshop(profiles, workshops, workshop_id="W_RECEIVE_INVITE")
    invite_store = InMemoryLinkingCodeStore()
    linking_store = InMemoryLinkingCodeStore()
    now = datetime(2026, 9, 27, 12, 0, 0)
    issuance = issue_invite_code_for_workshop(
        workshop_id, contractor_id, workshops, invite_store, now, random.Random(1),
    )
    check("招待コード発行に成功する(事前条件)", issuance.ok is True)

    body = _webhook_body([_make_event(issuance.code, user_id="U_NEW_CRAFTSMAN_RECEIVE")])
    signature = _sign(body, _TEST_CHANNEL_SECRET)
    reply_client = InMemoryReplyClient()
    result = receive_webhook(
        body, signature, _TEST_CHANNEL_SECRET,
        llm_call=_StubLlmCall([TEST_CASES["G1_new_basic"]]),
        reply_client=reply_client,
        user_profile_store=profiles, workshop_store=workshops, usage_counter_store=counters,
        linking_store=linking_store, invite_store=invite_store,
        now=now,
    )
    check("receive_webhook経由でも200", result.status_code == 200)
    check(
        "receive_webhook経由でも招待コードで対象workshopへ参加できる",
        profiles.get_workshop_id("U_NEW_CRAFTSMAN_RECEIVE") == workshop_id,
    )
    check("招待コードは使い切りで消費される", invite_store.get(issuance.code) is None)


def test_receive_webhook_with_all_dependencies_none_does_not_raise():
    body = _webhook_body([_make_event("新規、ブリティッシュ、牛革")])
    signature = _sign(body, _TEST_CHANNEL_SECRET)
    result = receive_webhook(body, signature, _TEST_CHANNEL_SECRET)
    check("依存関係が全て未接続でも200かつignored扱いにならず例外なし", result.status_code == 200)
    check("llm_call未接続のためmessage_resultsは空", result.dispatch_result.message_results == [])


def test_validate_llm_output_accepts_clean_generated_instance():
    errors = validate_llm_output(TEST_CASES["G1_new_basic"])
    check("スキーマ適合・後処理チェックとも問題ない出力はエラーなし", errors == [])


def test_validate_llm_output_now_runs_post_generation_checks():
    # フェーズ続き382で発見・是正: run_all_checks()はpost_generation_checks.py自身
    # (作成時から存在)にのみ定義されており、validate_llm_output()には配線されて
    # いなかった(event-komiguai-pasha/cross-venture-isolated-module-audit.mdの
    # oshien-pashaと同型の配線漏れ)。絵文字混入という、スキーマ上は合法だが
    # run_all_checks側でしか検出できない違反を仕込み、配線後に正しく検出されることを
    # 確認する(配線前は常にerrors == []だった)。
    instance = copy.deepcopy(TEST_CASES["G1_new_basic"])
    instance["order_summary"]["body"] += "✨"
    errors = validate_llm_output(instance)
    check("絵文字混入がrun_all_checks経由で検出される", any("絵文字" in e for e in errors))


if __name__ == "__main__":
    test_verify_line_signature_accepts_correct_signature()
    test_verify_line_signature_rejects_wrong_signature()
    test_verify_line_signature_rejects_tampered_body()
    test_verify_line_signature_rejects_missing_header()
    test_in_memory_reply_client_records_sent_message_without_quick_reply()
    test_in_memory_reply_client_records_quick_reply()
    test_trial_end_quick_reply_matches_default_checkout_postback_data()
    test_format_trial_end_notification_message_includes_time_estimate_when_generation_count_positive()
    test_format_trial_end_notification_message_scales_minutes_with_count()
    test_format_trial_end_notification_message_omits_time_estimate_when_generation_count_zero()
    test_format_trial_end_notification_message_does_not_embed_postback_data_or_url()
    test_format_trial_end_notification_message_rejects_negative_count()
    test_format_limit_approaching_notice_at_remaining_one()
    test_format_limit_approaching_notice_returns_none_before_threshold()
    test_format_limit_approaching_notice_returns_none_exactly_at_limit()
    test_format_limit_approaching_notice_on_overage()
    test_format_limit_approaching_notice_guards_monthly_limit_le_one()
    test_format_limit_approaching_notice_trial_at_remaining_one()
    test_format_limit_approaching_notice_trial_on_overage()
    test_format_limit_approaching_notice_trial_returns_none_before_threshold()
    test_format_limit_approaching_notice_trial_guards_monthly_limit_le_one()
    test_reference_date_from_event_converts_line_timestamp_to_utc_date()
    test_reference_date_from_event_returns_none_when_timestamp_missing()
    test_reference_date_from_event_returns_none_for_non_numeric_timestamp()
    test_process_memo_event_passes_reference_date_derived_from_event_timestamp_to_llm_call()
    test_process_memo_event_passes_none_reference_date_when_event_has_no_timestamp()
    test_format_follow_welcome_message_embeds_linking_code()
    test_format_follow_welcome_message_mentions_faq_trigger_keyword()
    test_process_follow_event_ignores_non_follow_event()
    test_process_follow_event_issues_code_and_sends_welcome_message()
    test_process_follow_event_without_user_id_does_not_reply()
    test_process_unfollow_event_ignores_non_unfollow_event()
    test_process_unfollow_event_returns_handled_without_user_id()
    test_process_unfollow_event_returns_handled_for_known_user()
    test_process_unfollow_event_of_a_linked_user_sets_is_following_false()
    test_process_unfollow_event_of_an_unlinked_user_does_not_touch_profile_store()
    test_process_follow_event_of_a_linked_user_resets_is_following_to_true()
    test_process_follow_event_of_a_linked_user_clears_blocked_but_billing_owner_notified_at()
    test_process_follow_event_of_a_linked_user_clears_deletion_confirmation_unreachable_at()
    test_process_follow_event_without_workshop_store_does_not_raise()
    test_process_follow_event_of_an_unlinked_user_does_not_touch_profile_store()
    test_process_memo_event_ignores_non_text_message()
    test_process_memo_event_generated_includes_three_outputs()
    test_count_utf16_code_units_counts_surrogate_pairs_as_two()
    test_check_message_length_within_line_limit_boundary()
    test_check_soft_length_threshold_for_monitoring_boundary()
    test_process_memo_event_generated_over_soft_threshold_logs_warning_but_sends_normally()
    test_process_memo_event_generated_over_limit_returns_character_limit_fallback()
    test_process_memo_event_generated_over_limit_omits_limit_notice_and_trial_end_notification()
    test_process_memo_event_out_of_scope_returns_message_as_is()
    test_process_memo_event_insufficient_input_returns_missing_fields_request()
    test_process_memo_event_cancellation_intent_replaces_portal_placeholder()
    test_process_memo_event_cancellation_intent_falls_back_when_provider_missing()
    test_process_memo_event_cancellation_unclear_does_not_need_provider()
    test_process_memo_event_cancellation_intent_rejects_non_contractor()
    test_process_memo_event_downgrade_intent_rejects_non_contractor()
    test_process_memo_event_cancellation_intent_allows_contractor_with_stores_connected()
    test_process_memo_event_cancellation_intent_unlinked_user_unaffected_by_contractor_check()
    test_process_memo_event_checkout_intent_returns_notice_body()
    test_process_memo_event_workshop_invite_request_returns_notice_body()
    test_process_memo_event_workshop_invite_request_unclear_returns_notice_body()
    test_process_memo_event_closure_period_registration_selection_returns_notice_body()
    test_process_memo_event_closure_period_registration_selection_writes_pending_registration()
    test_process_memo_event_closure_period_registration_unclear_returns_notice_body()
    test_process_memo_event_closure_period_registration_confirmed_returns_confirmation_body()
    test_process_memo_event_closure_period_registration_cancelled_returns_confirmation_body()
    test_process_memo_event_closure_period_registration_reconfirm_unclear_returns_confirmation_body()
    test_process_memo_event_wires_closure_period_registration_confirmation_confirmed_from_store()
    test_process_memo_event_wires_closure_period_registration_confirmation_candidate_and_existing_dates_when_set()
    test_process_memo_event_wires_closure_period_registration_confirmation_cancelled_from_store()
    test_process_memo_event_wires_closure_period_registration_confirmation_reconfirm_unclear_from_store()
    test_process_memo_event_does_not_trigger_closure_period_registration_confirmation_for_non_contractor_sender()
    # フェーズ431で新規発見: 以下5件はいずれも定義済みだったが本`if __name__`ブロックへの
    # 呼び出し追加が漏れており、これまで一度も実行されないまま「既存テストN件いずれも
    # パス」と記録され続けていた(本スクリプトは`unittest.TestCase`ベースではなく、
    # ここに列挙した関数のみを実行する素朴な方式のため、呼び出し漏れがあっても
    # SyntaxError等では検出されない)。
    test_process_memo_event_injects_closure_period_active_context_when_within_period()
    test_process_memo_event_omits_closure_context_outside_closure_period()
    test_process_memo_event_omits_closure_context_when_closure_period_not_set()
    test_process_memo_event_passes_existing_closure_period_when_within_period()
    test_process_memo_event_passes_existing_closure_period_when_outside_period()
    test_process_memo_event_checkout_intent_issues_real_checkout_session_when_connected()
    test_process_memo_event_checkout_intent_requires_linking_when_unlinked_with_client_connected()
    test_process_memo_event_checkout_intent_rejects_non_contractor()
    test_process_memo_event_checkout_intent_rejects_when_already_subscribed()
    test_process_memo_event_pricing_inquiry_does_not_issue_checkout_session()
    test_process_memo_event_workshop_invite_request_issues_real_invite_code_when_connected()
    test_process_memo_event_workshop_invite_request_requires_linking_when_unlinked_with_store_connected()
    test_process_memo_event_workshop_invite_request_rejects_non_contractor()
    test_process_memo_event_workshop_invite_request_requires_upgrade_for_standard_plan()
    test_process_memo_event_workshop_invite_request_rejects_when_member_limit_reached()
    test_process_memo_event_workshop_invite_request_unclear_does_not_issue_code_when_connected()
    test_process_memo_event_contractor_transfer_expired_notice_returns_body()
    test_process_memo_event_contractor_transfer_selection_writes_pending_transfer_when_member_matches()
    test_process_memo_event_contractor_transfer_selection_rejects_when_member_not_found()
    test_process_memo_event_retries_once_on_validation_error_then_succeeds()
    test_process_memo_event_falls_back_after_second_validation_error()
    test_process_memo_event_falls_back_after_llm_api_error_retried_once()
    test_process_memo_event_succeeds_after_llm_api_error_retried_once()
    test_process_memo_event_succeeds_after_reply_api_error_retried_once()
    test_process_memo_event_gives_up_after_reply_api_error_exhausts_retry()
    test_process_memo_event_blocks_with_trial_period_over_notice()
    test_process_memo_event_blocks_with_trial_period_over_notice_no_button_when_unsupported()
    test_process_memo_event_allows_generation_when_subscription_active_despite_trial_over()
    test_process_memo_event_blocks_with_payment_suspended_notice_after_grace_period()
    test_process_memo_event_allows_generation_within_payment_failure_grace_period()
    test_process_memo_event_blocks_with_subscription_canceled_notice()
    test_process_memo_event_blocks_with_removed_member_notice()
    test_process_memo_event_blocks_with_linking_required_message_when_unlinked_reaches_context()
    test_process_memo_event_appends_trial_end_notification_on_first_success()
    test_process_memo_event_does_not_append_trial_end_notification_on_second_success()
    test_process_memo_event_appends_first_generation_notice_on_first_generated_success()
    test_process_memo_event_does_not_append_first_generation_notice_on_second_generated_success()
    test_process_memo_event_does_not_append_first_generation_notice_for_other_member_after_contractor_already_notified()
    test_process_memo_event_first_generation_notice_still_due_after_earlier_out_of_scope_reply()
    test_process_memo_event_wires_contractor_transfer_expired_notice_from_store()
    test_process_memo_event_does_not_trigger_expired_notice_when_transfer_still_valid()
    test_process_memo_event_wires_contractor_transfer_confirmation_confirmed_from_store()
    test_process_memo_event_wires_contractor_transfer_confirmation_cancelled_from_store()
    test_process_memo_event_wires_contractor_transfer_confirmation_reconfirm_unclear_from_store()
    test_process_memo_event_does_not_trigger_confirmation_for_non_contractor_sender()
    test_process_memo_event_wires_member_retention_notice_selection_from_store()
    test_process_memo_event_wires_member_retention_notice_unclear_from_store()
    test_process_memo_event_does_not_trigger_member_retention_for_non_contractor_sender()
    test_process_memo_event_appends_limit_approaching_and_overage_notices()
    test_process_memo_event_appends_trial_wording_when_subscription_not_active()
    test_process_memo_event_does_not_attach_cta_for_active_subscription_limit_notice()
    test_process_memo_event_trial_limit_notice_is_unreachable_for_real_onboarded_workshop()
    test_process_memo_event_skips_store_integration_when_stores_not_provided()
    test_process_memo_event_awaiting_name_saves_workshop_name_and_asks_email()
    test_process_memo_event_awaiting_email_with_none_answer_leaves_contact_email_unset()
    test_process_memo_event_awaiting_email_with_actual_email_saves_it()
    test_process_memo_event_awaiting_usage_type_solo_answer_normalizes_to_solo()
    test_process_memo_event_awaiting_usage_type_multiple_answer_normalizes_to_multiple()
    test_process_memo_event_awaiting_usage_type_freeform_answer_stored_as_is()
    test_process_memo_event_proceeds_to_normal_generation_after_profile_collection_completed()
    test_process_memo_event_profile_collection_unaffected_by_unlinked_user()
    test_process_message_event_delegates_when_stores_not_provided()
    test_process_message_event_delegates_when_user_already_linked()
    test_process_message_event_contractor_faq_trigger_returns_menu_without_llm_call()
    test_process_message_event_contractor_faq_item_code_returns_answer_without_llm_call()
    test_process_message_event_non_contractor_member_faq_trigger_falls_back_to_generation()
    test_process_message_event_without_chatbot_intent_classifier_behavior_is_unchanged()
    test_process_message_event_faq_cancel_returns_q3_answer_without_llm_call()
    test_process_message_event_faq_plan_returns_menu_without_llm_call()
    test_process_message_event_other_needs_human_notifies_owner_and_returns_customer_reply()
    test_process_message_event_other_needs_human_without_push_client_skips_notification_safely()
    test_process_message_event_memo_processing_request_falls_through_and_appends_followup_hint()
    test_process_message_event_chatbot_intent_classification_retries_once_then_succeeds()
    test_process_message_event_chatbot_intent_classification_falls_through_to_generation_after_retry_fails()
    test_process_message_event_async_sends_memo_generation_via_push_instead_of_reply()
    test_process_message_event_async_event_without_reply_token_key_is_accepted()
    test_process_message_event_async_push_failure_retries_once_then_gives_up()
    test_process_message_event_async_faq_route_still_handled_via_push()
    test_process_message_event_async_forwards_quick_reply_to_push_client()
    test_process_message_event_async_first_success_trial_end_notice_keeps_button_reference()
    test_push_backed_reply_client_reply_forwards_quick_reply_argument()
    test_push_backed_reply_client_reply_wraps_push_delivery_error_as_reply_api_error()
    test_process_message_event_creates_workshop_on_valid_linking_code()
    test_process_message_event_replies_linking_required_on_invalid_text()
    test_process_message_event_replies_linking_required_when_user_id_missing()
    test_process_message_event_joins_workshop_on_valid_invite_code()
    test_process_message_event_falls_back_to_linking_required_when_invite_store_not_provided()
    test_process_message_event_replies_linking_required_when_invite_code_invalid()
    test_process_message_event_replies_member_limit_reached_message_when_workshop_full()
    test_process_postback_event_ignores_unknown_postback_data()
    test_process_postback_event_creates_checkout_session_for_linked_contractor()
    test_process_postback_event_uses_plan_id_from_postback_data()
    test_process_postback_event_reuses_existing_stripe_customer_id()
    test_process_postback_event_replies_linking_required_when_unlinked()
    test_process_postback_event_replies_linking_required_when_user_id_missing()
    test_process_postback_event_rejects_non_contractor_member()
    test_process_postback_event_rejects_when_already_subscribed()
    test_dispatch_webhook_events_routes_message_event_to_process_memo_event()
    test_dispatch_webhook_events_routes_valid_linking_code_to_workshop_creation()
    test_dispatch_webhook_events_records_ignored_types_for_non_message_events()
    test_dispatch_webhook_events_routes_unfollow_event_to_process_unfollow_event()
    test_dispatch_webhook_events_wires_user_profile_store_through_to_is_following()
    test_dispatch_webhook_events_wires_workshop_store_through_to_owner_notified_at_clear()
    test_dispatch_webhook_events_skips_message_when_llm_call_missing()
    test_dispatch_webhook_events_skips_message_when_reply_client_missing()
    test_dispatch_webhook_events_passes_store_kwargs_through_to_process_memo_event()
    test_dispatch_webhook_events_routes_follow_event_to_process_follow_event()
    test_dispatch_webhook_events_skips_follow_when_linking_store_missing()
    test_dispatch_webhook_events_skips_follow_when_reply_client_missing()
    test_dispatch_webhook_events_routes_postback_event_to_process_postback_event()
    test_dispatch_webhook_events_skips_postback_when_checkout_session_client_missing()
    test_dispatch_webhook_events_skips_postback_when_user_profile_store_missing()
    test_dispatch_webhook_events_skips_postback_when_workshop_store_missing()
    test_dispatch_webhook_events_skips_postback_when_reply_client_missing()
    test_dispatch_webhook_events_skips_already_processed_webhook_event_id()
    test_dispatch_webhook_events_marks_webhook_event_id_processed_after_handling()
    test_dispatch_webhook_events_second_delivery_of_same_webhook_event_id_is_noop()
    test_dispatch_webhook_events_without_webhook_event_id_store_processes_every_time()
    test_dispatch_webhook_events_skips_dedup_when_webhook_event_id_missing()
    test_dispatch_webhook_events_dedup_applies_to_unfollow_event_too()
    test_make_kura_message_task_name_uses_expected_prefix()
    test_make_kura_message_task_name_rejects_empty_webhook_event_id()
    test_make_kura_message_task_name_rejects_disallowed_characters()
    test_is_sync_kura_message_event_true_for_non_text_message()
    test_is_sync_kura_message_event_false_when_linking_disabled_and_text()
    test_is_sync_kura_message_event_true_for_unlinked_user()
    test_is_sync_kura_message_event_true_for_owner_faq_command()
    test_is_sync_kura_message_event_false_for_owner_non_faq_text()
    test_is_sync_kura_message_event_false_for_non_contractor_member()
    test_dispatch_webhook_events_faq_command_is_still_replied_synchronously_with_task_queue()
    test_dispatch_webhook_events_non_faq_text_is_enqueued_not_replied()
    test_dispatch_webhook_events_enqueued_event_is_not_marked_processed_yet()
    test_dispatch_webhook_events_duplicate_message_task_name_is_skipped_without_error()
    test_dispatch_webhook_events_missing_webhook_event_id_falls_back_to_sync()
    test_dispatch_webhook_events_without_task_queue_client_processes_synchronously()
    test_dispatch_webhook_events_enqueue_transient_error_falls_back_to_sync_without_raising()
    test_dispatch_webhook_events_logs_enqueue_fallback_occurred()
    test_deliver_enqueued_kura_message_task_end_to_end_from_queue_payload()
    test_deliver_enqueued_kura_message_task_without_event_id_store_skips_marking()
    test_deliver_enqueued_kura_message_task_does_not_mark_processed_on_failure()
    test_receive_webhook_passes_webhook_event_id_store_through_to_dispatch()
    test_receive_webhook_passes_task_queue_client_through_to_dispatch()
    test_receive_webhook_sends_owner_notification_on_enqueue_fallback()
    test_receive_webhook_without_enqueue_fallback_owner_push_client_does_not_raise()
    test_line_webhook_event_id_store_has_processed_true_within_ttl()
    test_line_webhook_event_id_store_has_processed_false_after_ttl_expired()
    test_line_webhook_event_id_store_expired_entry_can_be_reprocessed()
    test_line_webhook_event_id_store_default_ttl_is_seven_days()
    test_dispatch_webhook_events_treats_ttl_expired_webhook_event_id_as_new()
    test_receive_webhook_rejects_invalid_signature()
    test_receive_webhook_rejects_missing_signature_header()
    test_receive_webhook_rejects_invalid_json()
    test_receive_webhook_rejects_missing_events_key()
    test_receive_webhook_dispatches_message_event_on_success()
    test_receive_webhook_dispatches_postback_event_on_success()
    test_receive_webhook_forwards_invite_store_to_dispatch()
    test_receive_webhook_with_all_dependencies_none_does_not_raise()
    test_validate_llm_output_accepts_clean_generated_instance()
    test_validate_llm_output_now_runs_post_generation_checks()
    print(f"PASS={PASS} FAIL={FAIL}")
    if FAIL:
        raise SystemExit(1)
