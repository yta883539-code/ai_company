#!/usr/bin/env python3
"""
payment-failure-dunning-design.md 4節末尾の「決済成功による復旧通知」を、決済代行
サービスのWebhook(`payment_succeeded`)を直接トリガーとする経路として実装したもの。
フェーズ続き114の`cloud_function_send_dunning_notifications.py`(Cloud Scheduler起動で
検知時・リマインド・制限モード移行の3種類を送る経路)がスコープ外としていた残りの経路。

位置づけ:
- 決済代行サービスとの契約・実際のWebhookエンドポイント公開・Firestore書き込み・LINE
  Push Message APIでの送信は「アカウント作成」「支払い」に該当し、引き続きオーナー承認待ち
  (pending-approval.md参照)。本モジュールは実クラウド接続なしで検証可能な「判断・配線
  ロジック自体」のみを実装する。
- 店舗の状態は`cloud_function_send_dunning_notifications.py`の`StoreDunningState`を
  そのまま再利用する(同じstoresドキュメントの同じフィールドを読み書きするため)。

設計上の判断(本モジュールで新たに確定した点):
- 4節末尾は復旧通知の送信条件を「`suspension_reason`が`payment_failed`の場合のみ」と
  していたが、この条件だと猶予期間中(検知通知は届いているが、まだ制限モードに入っていない)に
  決済が成功したケースで通知が一切送られず、検知通知を受け取ったオーナーが解決したか
  分からないまま放置される。かといって復旧文言をそのまま流用すると「新規のご予約受付を
  再開しました」となり、実際には一度も止まっていない受付が止まっていたかのような誤解を
  与える。そのため次の3分岐とし、猶予期間中用の文言を新設した
  (`render_payment_confirmed_in_grace_message()`)。
    1. `suspension_reason == "payment_failed"` → 復旧通知(受付再開を伝える)
    2. 猶予期間中(検知済み)かつdunning通知を1通以上送信済み → 猶予期間中用の完了通知
    3. 猶予期間中だがdunning通知を未送信 → オーナーは決済失敗自体を知らないため通知しない
       (状態のリセットのみ行う)
- dunning中でない店舗の`payment_succeeded`(毎月の正常な課金成功)は通知しない。
  Webhookの再送で復旧通知が二重に届かない冪等性も、状態リセット後は本分岐に落ちることで
  自然に担保される(reminder-scheduler-design.mdの冪等性の考え方と同じく、送信済みかどうかを
  状態そのものから判定する)。
- 送信に失敗した場合は状態を一切変更せずに返す。呼び出し側がHTTP 5xxを返して決済代行
  サービスのWebhookリトライに委ねれば、次の再送で同じ分岐に入り再送信される。

命名について(フェーズ続き440追記): ファイル名が`cloud_function_`接頭辞のままだが、
本モジュールは個別デプロイ対象ではなく、`stripe_webhook_entry_point.py`の統合エントリ
ポイント(`receive_stripe_webhook()`)が呼び出すハンドラ本体の実装モジュールとして現役で
使われている。デプロイ単位の一覧はdeployment-runbook.mdステップ4を参照。
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Optional

sys.path.insert(0, str(Path(__file__).parent))

from cloud_function_process_event import (  # noqa: E402
    LinePushClient,
    LinePushDeliveryError,
)
from cloud_function_send_dunning_notifications import StoreDunningState  # noqa: E402
from dunning_notification_scheduler import (  # noqa: E402
    render_payment_confirmed_in_grace_message,
    render_recovery_message,
)

# classify_payment_succeeded()が返す分類。
OUTCOME_RECOVERED_FROM_SUSPENSION = "recovered_from_suspension"
OUTCOME_CONFIRMED_IN_GRACE = "confirmed_in_grace"
OUTCOME_SILENT_RESET = "silent_reset"
OUTCOME_NO_DUNNING = "no_dunning"

# handle_payment_succeeded()のみが返す、送信失敗を表す分類。
OUTCOME_SEND_FAILED = "send_failed"

# handle_payment_succeeded()のみが返す、イベント順序入れ替わりによりスキップした分類
# (payment-failure-detected-at-event-order-guard-design.md参照)。
OUTCOME_STALE_EVENT = "stale_event"


@dataclass
class PaymentSucceededResult:
    """1回の`payment_succeeded`Webhook処理の結果(呼び出し側のログ・HTTPステータス判断用)。

    outcomeがOUTCOME_SEND_FAILEDの場合、状態は変更されていないため呼び出し側は
    5xxを返してWebhookのリトライに委ねる。outcomeがOUTCOME_STALE_EVENTの場合も
    同様に状態は変更されていない(遅延配信されたイベントを丸ごとスキップしたため)。
    """

    outcome: str
    notified: bool = False
    state_reset: bool = False
    stale: bool = False


def classify_payment_succeeded(state: StoreDunningState) -> str:
    """店舗の現在の状態から、決済成功時にどの通知経路に該当するかを判定する。"""
    if state.suspension_reason == "payment_failed":
        return OUTCOME_RECOVERED_FROM_SUSPENSION
    if state.payment_failure_detected_at is None:
        return OUTCOME_NO_DUNNING
    if state.sent_event_keys:
        return OUTCOME_CONFIRMED_IN_GRACE
    return OUTCOME_SILENT_RESET


def _clear_dunning_state(state: StoreDunningState) -> None:
    """決済成功を受けてdunning進行状態を初期化する。

    `suspension_reason`は"payment_failed"のときだけ解除する。"trial_unselected"等の
    別要因による休止モード(dormant-mode-renotification-design.md)は決済成功とは無関係の
    ため、ここで解除してしまうと本来止めるべき受付を再開させてしまう。
    """
    state.payment_failure_detected_at = None
    state.sent_event_keys = set()
    if state.suspension_reason == "payment_failed":
        state.suspension_reason = None


def handle_payment_succeeded(
    state: StoreDunningState,
    push_client: LinePushClient,
    event_created_at: Optional[datetime] = None,
) -> PaymentSucceededResult:
    """決済代行サービスの`payment_succeeded`Webhook受信時の処理本体。

    引数のstateは呼び出し元でFirestoreから読み取った当該店舗の状態を想定し、
    本関数は必要な通知送信と状態の書き換えを行う(実際のFirestore書き戻しは呼び出し側)。

    `event_created_at`(payment-failure-detected-at-event-order-guard-design.md、
    subscription-event-order-guard-design.mdの横展開)は、Stripeイベントの`created`
    (Webhook配信順序ではなくイベント発生順序)。`handle_payment_failed()`が検知した
    dunning進行中の状態よりも古い(=遅延配信された)`payment_succeeded`が届いた場合に、
    実際にはまだ解決していない決済失敗を誤って解除してしまう欠落を防ぐため、
    `state.last_payment_event_time`以前(同時刻含む)であれば状態更新・通知のいずれも
    行わずOUTCOME_STALE_EVENTを返す(既存2ハンドラと同じ「stale全体スキップ」方針)。
    `event_created_at`省略時(`None`)は従来通りこのチェックを行わない(既存呼び出し
    経路への後方互換措置)。
    """
    if (
        event_created_at is not None
        and state.last_payment_event_time is not None
        and event_created_at <= state.last_payment_event_time
    ):
        return PaymentSucceededResult(outcome=OUTCOME_STALE_EVENT, stale=True)

    outcome = classify_payment_succeeded(state)

    if outcome == OUTCOME_NO_DUNNING:
        return PaymentSucceededResult(outcome=outcome)

    if outcome == OUTCOME_SILENT_RESET:
        _clear_dunning_state(state)
        if event_created_at is not None:
            state.last_payment_event_time = event_created_at
        return PaymentSucceededResult(outcome=outcome, state_reset=True)

    if outcome == OUTCOME_RECOVERED_FROM_SUSPENSION:
        text = render_recovery_message(state.message_tone)
    else:
        text = render_payment_confirmed_in_grace_message(state.message_tone)

    try:
        push_client.send_message(state.owner_line_user_id, text)
    except LinePushDeliveryError:
        return PaymentSucceededResult(outcome=OUTCOME_SEND_FAILED)

    _clear_dunning_state(state)
    if event_created_at is not None:
        state.last_payment_event_time = event_created_at
    return PaymentSucceededResult(outcome=outcome, notified=True, state_reset=True)


def handle_payment_failed(
    state: StoreDunningState,
    event_time: datetime,
    event_created_at: Optional[datetime] = None,
) -> bool:
    """決済代行サービスの`invoice.payment_failed`Webhook受信時の処理本体
    (stripe-webhook-event-dispatch-design.md 4節)。

    フェーズ続き159で新設。従来、`payment_failure_detected_at`(本モジュールの
    `classify_payment_succeeded()`や`cloud_function_send_dunning_notifications.py`が読む
    dunningスケジュールの起点)を実際に書き込むハンドラが本venture内のどこにも存在せず、
    `_demo()`が手動でこのフィールドを埋めたStoreDunningStateを使って検証していただけだった
    という欠落を埋める。

    - 既に`payment_failure_detected_at`が設定済み(dunning進行中)の場合は何もせず`False`。
      Stripeは決済失敗を複数回リトライしうるため、2回目以降の`invoice.payment_failed`で
      検知時刻を上書きするとdunningスケジュールの起点がずれてしまう(冪等性を状態そのもので
      担保する既存方針`classify_payment_succeeded()`と同じ考え方)。
    - `suspension_reason == "trial_unselected"`(既存の別の休止経路)の場合も何もせず
      `False`。cloud_function_subscription_activated_webhook.pyの`classify_subscription_
      activated()`が`payment_failed`側の状態に触れないのと対称に、本関数も
      `trial_unselected`側の状態には触れない。
    - それ以外は`payment_failure_detected_at`にevent_timeを設定し`True`を返す(呼び出し側で
      Firestoreへ書き戻すことでdunningスケジュールが起動する)。

    `event_time`(検知時刻、dunningスケジュールの起点として使う実務上の値。処理時刻`now`を
    渡す既存の呼び出し方を変更しない)とは別に、`event_created_at`
    (payment-failure-detected-at-event-order-guard-design.md)を追加した。こちらは
    Stripeイベントの`created`を渡す想定の、順序判定専用の値。`handle_payment_succeeded()`が
    既にこの失敗より新しい`event_created_at`を適用済み(=決済成功で解決済み)の場合、
    遅延配信された古い`invoice.payment_failed`で解決済みのdunningを誤って再開させない
    ため、`state.last_payment_event_time`以前(同時刻含む)であれば状態を変更せず`False`
    を返す。`event_created_at`省略時は従来通りチェックしない(後方互換)。
    """
    if (
        event_created_at is not None
        and state.last_payment_event_time is not None
        and event_created_at <= state.last_payment_event_time
    ):
        return False
    if state.payment_failure_detected_at is not None:
        return False
    if state.suspension_reason == "trial_unselected":
        return False
    state.payment_failure_detected_at = event_time
    if event_created_at is not None:
        state.last_payment_event_time = event_created_at
    return True


def _demo() -> None:
    from datetime import datetime

    from cloud_function_process_event import InMemoryLinePushClient
    from dunning_notification_scheduler import DUNNING_CONFIG_A_7DAYS

    push = InMemoryLinePushClient()
    store = StoreDunningState(
        store_id="store-1",
        owner_line_user_id="owner-line-1",
        payment_failure_detected_at=datetime(2026, 8, 17, 10, 0),
        config=DUNNING_CONFIG_A_7DAYS,
        payment_page_url="https://example.com/billing",
        suspension_reason="payment_failed",
        sent_event_keys={"detected", "reminder:final", "suspended"},
    )

    # 1) 制限モードからの復旧: 受付再開を伝える復旧通知が届き、状態が初期化される。
    print("1回目(制限モードからの復旧):", handle_payment_succeeded(store, push))
    print("  状態:", store.suspension_reason, store.payment_failure_detected_at)

    # 2) Webhook再送: 既に初期化済みのため二重送信されない(冪等性の確認)。
    print("2回目(Webhook再送):", handle_payment_succeeded(store, push))

    # 3) 猶予期間中(検知通知のみ送信済み)の決済成功: 受付再開とは書かない文言を送る。
    in_grace = StoreDunningState(
        store_id="store-2",
        owner_line_user_id="owner-line-2",
        payment_failure_detected_at=datetime(2026, 8, 18, 9, 0),
        config=DUNNING_CONFIG_A_7DAYS,
        payment_page_url="https://example.com/billing",
        sent_event_keys={"detected"},
    )
    print("3回目(猶予期間中の決済成功):", handle_payment_succeeded(in_grace, push))

    print("送信済みログ件数:", len(push.sent))
    for _, text in push.sent:
        print("---")
        print(text)


if __name__ == "__main__":
    _demo()
