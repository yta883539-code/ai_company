#!/usr/bin/env python3
"""payment-failure-dunning-design.md(フェーズ167)3〜5節で設計した、決済失敗検知〜
猶予期間〜制限モードの状態遷移のうち、Stripe Webhook(`invoice.payment_failed`・
`invoice.payment_succeeded`)受信時に`fleet_operator`の状態を更新する部分を実行可能な
コードに落とし込んだもの。

本venture(forklift-pasha)は`subscription_status`列挙値を持たず、既存の
`is_trial_period_over`・`is_generation_paused`・`is_subscription_canceled`
(trial_management.py)と同じく、タイムスタンプ(`payment_failure_detected_at`)からの
都度計算で状態を表現する(design 1節)。判定対象は有料転換済み(`upgraded_at`設定済み)
かつ未解約(`canceled_at`未設定)の事業者のみとし、解約済みの場合は常に
`is_subscription_canceled()`側が優先する(design 3節)。

リマインド送信スケジューラ・運営者向け通知本体(送信判定・送信処理)は
payment_failure_reminder_scheduler.py側の対象(design 6節「残課題」(2)、フェーズ169)。
決済成功時の2フラグクリア配線は本モジュール`clear_payment_failure_on_success()`に
フェーズ170で追加済み。実Stripe接続・実メール送信サービス接続は引き続きオーナー
承認待ち(pending-approval.md参照)。
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Optional, Protocol

from trial_end_email_scheduler import EmailDeliveryError, EmailSenderClient

PAYMENT_FAILURE_GRACE_PERIOD_DAYS = 7  # design 3節、他venture4件と同じ暫定値


class PaymentFailureStoreProtocol(Protocol):
    """`fleet_operator`ドキュメントのうち`payment_failure_detected_at`・
    `upgraded_at`・`canceled_at`の3フィールドを対象にした薄いインターフェース
    (aircon-pasha/payment_failure.pyの`PaymentFailureStoreProtocol`と同じ位置づけ)。
    専用のInMemoryスタブは新設せず、`trial_management.InMemoryFleetOperatorStore`が
    構造的に(duck typing)本Protocolを満たす形にする。"""

    def get_payment_failure_detected_at(self, internal_id: str) -> Optional[datetime]:
        ...

    def set_payment_failure_detected_at(
        self, internal_id: str, value: Optional[datetime]
    ) -> None:
        ...

    def get_upgraded_at(self, internal_id: str) -> Optional[datetime]:
        ...

    def get_canceled_at(self, internal_id: str) -> Optional[datetime]:
        ...

    def get_payment_failure_reminder_sent_at(self, internal_id: str) -> Optional[datetime]:
        ...

    def set_payment_failure_reminder_sent_at(
        self, internal_id: str, value: Optional[datetime]
    ) -> None:
        ...

    def set_payment_suspension_owner_notified_at(
        self, internal_id: str, value: Optional[datetime]
    ) -> None:
        ...

    def get_email(self, internal_id: str) -> Optional[str]:
        ...


def mark_payment_failure_detected(
    store: PaymentFailureStoreProtocol, internal_id: str, event_time: datetime,
) -> datetime:
    """design 4・5節「決済失敗検知時(猶予期間開始)」: `invoice.payment_failed`受信時
    (`stripe_customer_id → internal_id`の逆引き後)に呼ぶ。Stripeスマートリトライによる
    複数回の失敗連続通知(design 2節)でも、既に設定済みなら最新の失敗日時で上書きする
    (aircon-pashaのmark_payment_failure_detected()と同じ「安全側」判断)。書き込んだ値を
    返す。
    """
    store.set_payment_failure_detected_at(internal_id, event_time)
    return event_time


def clear_payment_failure_on_success(
    store: PaymentFailureStoreProtocol, internal_id: str,
) -> bool:
    """design 4・5節「決済成功による復旧時」: `invoice.payment_succeeded`受信時
    (逆引き後)に呼ぶ。`payment_failure_detected_at`が未設定(通常の毎月課金成功)の場合は
    何もせず`False`を返す。設定済みの場合はクリアして`True`を返す(呼び出し側で
    `classify_payment_recovery()`による文言出し分けと組み合わせる)。あわせて
    `payment_failure_reminder_sent_at`・`payment_suspension_owner_notified_at`
    (payment-failure-reminder-scheduler-design.md、フェーズ169)も同時にクリアし、
    次回の決済失敗サイクルでリマインド・運営者通知が再送信できる状態に戻す
    (フェーズ169時点で未配線だった「決済失敗解消時の2フラグクリア」を本フェーズで解消)。
    """
    if store.get_payment_failure_detected_at(internal_id) is None:
        return False
    store.set_payment_failure_detected_at(internal_id, None)
    store.set_payment_failure_reminder_sent_at(internal_id, None)
    store.set_payment_suspension_owner_notified_at(internal_id, None)
    return True


def is_payment_suspended(
    internal_id: str,
    now: datetime,
    store: PaymentFailureStoreProtocol,
) -> bool:
    """design 3節の制限モード判定(段階3)。`payment_failure_detected_at`が設定済みで
    経過日数が`PAYMENT_FAILURE_GRACE_PERIOD_DAYS`以上の場合のみTrue。トライアル中
    (`upgraded_at`未設定)・解約済み(`canceled_at`設定済み)の場合は、決済失敗の状態が
    意味を持たないため常にFalse(design 3節「呼び出し側での優先順位」、
    `is_subscription_canceled()`側を先に判定する想定)。
    """
    if store.get_upgraded_at(internal_id) is None:
        return False
    if store.get_canceled_at(internal_id) is not None:
        return False
    detected_at = store.get_payment_failure_detected_at(internal_id)
    if detected_at is None:
        return False
    return now >= detected_at + timedelta(days=PAYMENT_FAILURE_GRACE_PERIOD_DAYS)


def classify_payment_recovery(
    detected_at: datetime,
    succeeded_at: datetime,
    reminder_sent_at: Optional[datetime] = None,
) -> str:
    """design 4節「決済成功による復旧時」の3分岐判定(フェーズ274、
    aircon-pashaのclassify_payment_recovery()と同じ考え方で3分岐化。
    `payment_failure_detection_notified_at`相当のフラグは本ventureに無いため、
    aircon-pashaの4分類のうち検知時通知フラグに関する分岐は採用せず、design 6節
    「残課題」記載どおり`payment_failure_reminder_sent_at`の有無のみで区別する)。
    `clear_payment_failure_on_success()`でクリアする"前"の`detected_at`・
    `reminder_sent_at`を使って判定すること(呼び出し順序は
    `handle_invoice_payment_succeeded()`参照)。戻り値は
    "recovered_from_suspension"(制限モードからの復旧、通知あり、「再開しました」)、
    "resolved_within_grace_period_notified"(猶予期間中だが既にリマインドを受け取って
    いた後の解消、通知あり、「解消しました」)、
    "resolved_within_grace_period_silent"(猶予期間中・リマインド未送信のまま解消、
    通知なし・状態のみクリア)のいずれか。
    """
    if succeeded_at >= detected_at + timedelta(days=PAYMENT_FAILURE_GRACE_PERIOD_DAYS):
        return "recovered_from_suspension"
    if reminder_sent_at is not None:
        return "resolved_within_grace_period_notified"
    return "resolved_within_grace_period_silent"


# design 4節「決済失敗検知時(猶予期間開始)」。
PAYMENT_FAILURE_DETECTED_EMAIL_NOTICE = (
    "【フォークリフトパシャっと】お支払いの確認をお願いします\n\n"
    "いつもご利用ありがとうございます。\n"
    "今回のお支払い手続きが完了できませんでした(カードの有効期限切れ・利用限度額等が"
    "考えられます)。\n\n"
    "現在、点検記録簿の整形・期限リマインドの生成は通常どおりご利用いただけます。\n"
    "7日以内にお支払い方法をご確認・更新いただけますようお願いします(ご契約時に"
    "ご案内した画面からご確認いただけます)。"
)

PAYMENT_FAILURE_DETECTED_EMAIL_SUBJECT = "【フォークリフトパシャっと】お支払いの確認をお願いします"


def send_payment_failure_detected_notice(
    internal_id: str,
    store: PaymentFailureStoreProtocol,
    email_client: Optional[EmailSenderClient],
) -> bool:
    """design 6節「残課題」に残っていた、決済失敗検知時(`invoice.payment_failed`受信時)
    の実送信配線(フェーズ277)。`handle_invoice_payment_failed()`(stripe_webhook.py)から、
    `mark_payment_failure_detected()`で状態を記録した"後"に呼ぶ想定(`send_payment_recovery_
    notice()`と異なり、ここでは取り消す対象の状態変更が無いため、記録自体は送信結果に
    関わらず先に確定させてよい。複数回の失敗連続通知〈design 2節〉のたびに毎回呼ばれ、
    Stripe再送時も同じ内容を再送するだけで副作用上の問題はない)。

    - `email_client`が未指定(`None`)の場合は、実メール送信手段の確定(オーナー承認待ち、
      pending-approval.md参照)前の既定動作としてTrueを返す(`send_payment_recovery_notice()`
      と同じ後方互換方針)。
    - `store.get_email()`が未設定の場合も送信対象がないためTrueを返す。
    - 送信自体に失敗した場合(`EmailDeliveryError`)のみFalseを返す。呼び出し側はこれを
      `error="send_failed"`として返し、`receive_stripe_webhook()`側で5xxを返すことで
      Stripe側の自動リトライに再送信を委ねる(`handle_invoice_payment_succeeded()`と
      同じ設計方針、フェーズ276参照)。
    """
    if email_client is None:
        return True
    to_email = store.get_email(internal_id)
    if not to_email:
        return True
    try:
        email_client.send_email(
            to_email,
            PAYMENT_FAILURE_DETECTED_EMAIL_SUBJECT,
            PAYMENT_FAILURE_DETECTED_EMAIL_NOTICE,
        )
    except EmailDeliveryError:
        return False
    return True


# design 4節「制限モード移行時」。生成リクエストへの応答として返す文言。
PAYMENT_SUSPENDED_NOTICE = (
    "お支払い手続きが確認できないため、点検記録簿の整形・期限リマインドの生成を"
    "一時停止しています。お支払い方法をご確認いただければ、確認完了後に自動で"
    "生成を再開します。"
)

# design 4節「決済成功による復旧時」。"recovered_from_suspension"の場合のみ送信する。
PAYMENT_RECOVERED_EMAIL_NOTICE = (
    "【フォークリフトパシャっと】お支払いを確認しました\n\n"
    "お支払い手続きが完了しました。ご不便をおかけしました。\n"
    "点検記録簿の整形・期限リマインドの生成を再開しましたので、引き続きよろしく"
    "お願いします。"
)

# design 4節「決済成功による復旧時」。"resolved_within_grace_period_notified"
# (猶予期間中だが既にリマインドを受け取っていた後の解消)の場合のみ送信する。生成自体は
# 止まっていないため「再開」ではなく「解消」と表現する(aircon-pashaのPAYMENT_CONFIRMED_
# IN_GRACE_MESSAGEと同じ考え方)。
PAYMENT_RESOLVED_IN_GRACE_EMAIL_NOTICE = (
    "【フォークリフトパシャっと】お支払いを確認しました\n\n"
    "お支払い手続きが完了しました。ご不便をおかけしました。\n"
    "点検記録簿の整形・期限リマインドの生成は止まっておりませんので、このまま"
    "引き続きよろしくお願いします。"
)

PAYMENT_RECOVERY_EMAIL_SUBJECT = "【フォークリフトパシャっと】お支払いを確認しました"


def send_payment_recovery_notice(
    internal_id: str,
    recovery_kind: Optional[str],
    store: PaymentFailureStoreProtocol,
    email_client: Optional[EmailSenderClient],
) -> bool:
    """design 6節「残課題」に残っていた、`classify_payment_recovery()`の判定結果に応じた
    復旧通知メールの実送信配線(フェーズ275)。`handle_invoice_payment_succeeded()`
    (stripe_webhook.py)から、`clear_payment_failure_on_success()`で状態をクリアする
    "前"に呼ぶ想定(送信失敗時に状態を残し、Webhook再送時の再試行に委ねるため)。

    - `recovery_kind`が`None`または"resolved_within_grace_period_silent"の場合は送信
      対象外のためTrueを返す(design 4節のとおり、猶予期間中・リマインド未送信のまま解消した
      場合は通知しない)。
    - `email_client`が未指定(`None`)の場合は、実メール送信手段の確定(オーナー承認待ち、
      pending-approval.md参照)前の既定動作としてTrueを返す(送信をスキップするのみで
      エラーにはしない、既存呼び出し元〈email_client省略〉との後方互換を保つ)。
    - `store.get_email()`が未設定の場合も、`payment_failure_reminder_scheduler.py`の
      `skipped_no_email`と同じ考え方でTrueを返す(通知先がないため送信自体を諦める)。
    - 送信自体に失敗した場合(`EmailDeliveryError`)のみFalseを返す。呼び出し側は状態を
      クリアせずに終えることで、次の`invoice.payment_succeeded`再送時に再試行されるように
      する(aircon-pasha/course-set-pashaの`handle_payment_succeeded()`と同じ設計方針)。
    """
    if recovery_kind is None or recovery_kind == "resolved_within_grace_period_silent":
        return True
    if email_client is None:
        return True
    to_email = store.get_email(internal_id)
    if not to_email:
        return True
    notice = (
        PAYMENT_RECOVERED_EMAIL_NOTICE
        if recovery_kind == "recovered_from_suspension"
        else PAYMENT_RESOLVED_IN_GRACE_EMAIL_NOTICE
    )
    try:
        email_client.send_email(to_email, PAYMENT_RECOVERY_EMAIL_SUBJECT, notice)
    except EmailDeliveryError:
        return False
    return True
