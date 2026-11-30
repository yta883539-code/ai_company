"""fleet-operator-store-firestore-adapter-design.md(フェーズ160)「3. 各メソッドの実装方針」の
**基盤グループ**(email・plan_id・stripe_customer_id〈順引き+逆引き〉・trial_start_atの
4フィールド、計9メソッド)の設計を実コードに落としたもの。aircon-pashaの
firestore_user_profile_adapter.py・kura-pashaのfirestore_workshop_adapter.pyと同型の方針を
踏襲し、google-cloud-firestore SDKを直接importしない(`firestore_client`に
`collection(name).document(id)`で取得したドキュメント参照が`get()`(`.exists`・`.to_dict()`を
持つSnapshotを返す)・`set(data, merge=...)`を持てば実SDKでもテスト用フェイクでも差し替え
可能)。

`FleetOperatorStoreProtocol`(prototype/trial_management.py)は本venture最大のProtocolで
15メソッドを持つが、design.md「一度に全メソッドを設計すると検討事項が発散するため、関連性の
高い最小グループから着手する」方針により、本モジュールは基盤グループ+トライアル終了判定
グループ(trial-generation-count-notified-at-firestore-adapter-design.md、フェーズ161)を
対象とする。残りのグループ(upgraded_at、canceled_at、deletion_confirmation系3、
all_internal_ids)は design.md 4節の次回候補として残っている。

design.md 3.2節の判断により、`set_stripe_customer_id`はFirestore版では旧IDの逆引き
エントリを明示的に削除する処理を持たない(`stripeCustomerId`フィールドが新IDで上書きされた
瞬間に旧IDでの単一フィールドクエリは自動的に0件になるため)。

trial-generation-count-notified-at-firestore-adapter-design.md 2節のコード例は実SDKの
`google.cloud.firestore.Increment`を前提にしているが、本モジュールは実SDK非依存方針を
維持するため、aircon-pashaのfirestore_user_profile_adapter.Incrementと同型の
センチネルをここでも定義する(「現在値への加算」という意味論だけを運ぶ軽量な値オブジェクト。
実SDK接続時はこのIncrementを`google.cloud.firestore.Increment`に読み替えるだけで済む)。

fleet-operator-store-upgraded-canceled-firestore-adapter-design.md(フェーズ162、解約/昇格
グループ)の設計に基づき、`upgraded_at`・`canceled_at`・`all_internal_ids`の計3メソッドも
本モジュールに実コード化する。`canceled_at`はdesign.md 2.2節の判断により`DELETE_FIELD`
センチネルではなく`null`書き込み案を採用する(フィールド自体は常に存在し、値が
`Timestamp`か`null`かのいずれかという単純化されたスキーマを保つため)。

フェーズ184: design.md 3節に残っていた削除候補系3メソッド(`deletion_confirmation_sent_at`・
`unreachable_at`・`unreachable_reason`)も本モジュールに実コード化する。`sent_at`・
`unreachable_at`はInMemoryFleetOperatorStore(trial_management.py)と同じ「常に上書き」方針
(呼び出し元は冪等ガードとしてget側を先に確認する規約に委ねる、trial_start_atと同じ考え方)。
`unreachable_reason`はdeletionConfirmationUnreachableReasonフィールドがstring | nullの
単純化されたスキーマ(firestore-data-model.md)のため、`canceled_at`と同じ`null`書き込み案
(DELETE_FIELDセンチネルは使わない)を踏襲する。

フェーズ218: payment-failure-event-order-guard-design.md(フェーズ216)5節が「実Firestore
接続後」待ちとしていた`payment_failure_event_time`を本モジュールに実コード化する。本モジュール
冒頭の方針(実SDK非依存、ダックタイピングのみに依存)により、他の15メソッド同様オーナー承認・
実クラウド接続を要さずに実装できることを発見した(`subscription_updated_event_time`・
`checkout_session_completed_event_time`・`subscription_lifecycle_event_time`の3フィールドは
本モジュール未対応のまま残っており、横展開の要否は次回候補とする)。

フェーズ219: フェーズ218次回候補(1)に対応し、`subscription_updated_event_time`・
`checkout_session_completed_event_time`・`subscription_lifecycle_event_time`の3フィールドも
同じダックタイピング方針で本モジュールに実コード化する。あわせて、この3フィールドが
firestore-data-model.mdに一度も記載されていなかった(`paymentFailureEventTime`のみ記載済み)
欠落も発見・是正した。3フィールドいずれも`payment_failure_event_time`と同じ「上書き可」方針
(trial_management.py各docstring参照)。

フェーズ229: first-daily-generation-confirmation-notice-design.md(フェーズ226)3節の
`first_daily_generation_notice_sent`(1フィールド、計2メソッド)を本モジュールに実コード化する。
`set_trial_end_notified_at`等と同じ「呼び出し順序の規約」方式(呼び出し元
`get_first_daily_generation_notice_if_due()`〈trial_management.py〉が未送信を確認した
直後にのみ呼ぶ)を踏襲する。
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional


class Increment:
    """design.md 2節の`firestore.Increment`相当の最小センチネル。実SDKを直接
    importしない本モジュールの方針を保つため、「現在値への加算」という意味論だけを
    運ぶ軽量な値オブジェクトとして定義する(実際の加算処理はFirestoreクライアント側
    〈実SDKまたはテスト用フェイク〉がこのセンチネルを見て行う)。
    """

    def __init__(self, value: int) -> None:
        self.value = value


class FirestoreFleetOperatorStore:
    """FleetOperatorStoreProtocolの実Firestore接続実装(基盤グループ: email・plan_id・
    stripe_customer_id〈順引き+逆引き〉・trial_start_atの4フィールド、計9メソッド+
    トライアル終了判定グループ: trial_generation_count・trial_end_notified_atの
    2フィールド、計4メソッド+解約/昇格グループ: upgraded_at・canceled_at・
    all_internal_idsの計3メソッド+削除候補グループ: deletion_confirmation_sent_at・
    unreachable_at・unreachable_reasonの計3メソッド+イベント配信順序ガードグループ:
    payment_failure_event_time(フェーズ218)・subscription_updated_event_time・
    checkout_session_completed_event_time・subscription_lifecycle_event_time
    (フェーズ219)の計8メソッド+点検者名キャッシュグループ: last_inspector_name
    (フェーズ262、計2メソッド))。fleet_operator/{internal_id}
    ドキュメントを読み書きする(firestore-data-model.md「1. fleet_operator/{internal_id}」)。
    """

    def __init__(self, firestore_client) -> None:
        self._client = firestore_client
        self._operators = firestore_client.collection("fleet_operator")

    def _doc_ref(self, internal_id: str):
        return self._operators.document(internal_id)

    def _get_field(self, internal_id: str, field: str):
        try:
            snapshot = self._doc_ref(internal_id).get()
        except Exception:
            # design.md 3.4節・access-token-store-firestore-adapter-design.mdと同じ
            # 安全側方針。一時的な接続エラーも「未設定」(None)に合流させる。
            return None
        if not snapshot.exists:
            return None
        return (snapshot.to_dict() or {}).get(field)

    def get_email(self, internal_id: str) -> "str | None":
        return self._get_field(internal_id, "email")

    def set_email(self, internal_id: str, value: str) -> None:
        self._doc_ref(internal_id).set({"email": value}, merge=True)

    def get_plan_id(self, internal_id: str) -> "str | None":
        return self._get_field(internal_id, "planId")

    def set_plan_id(self, internal_id: str, value: str) -> None:
        self._doc_ref(internal_id).set({"planId": value}, merge=True)

    def get_stripe_customer_id(self, internal_id: str) -> "str | None":
        return self._get_field(internal_id, "stripeCustomerId")

    def set_stripe_customer_id(self, internal_id: str, value: str) -> None:
        # design.md 3.2節: 旧逆引きエントリの明示的な削除は不要(Firestoreはライブ
        # クエリのため、上書きされた瞬間に旧IDでの単一フィールドクエリは自動的に0件になる)。
        self._doc_ref(internal_id).set({"stripeCustomerId": value}, merge=True)

    def get_internal_id_by_stripe_customer_id(
        self, stripe_customer_id: str
    ) -> "str | None":
        # design.md 3.3節: stripeCustomerIdフィールドへの単一フィールドクエリ。
        query = self._operators.where("stripeCustomerId", "==", stripe_customer_id).limit(1)
        docs = list(query.stream())
        return docs[0].id if docs else None

    def get_trial_start_at(self, internal_id: str) -> "datetime | None":
        return self._get_field(internal_id, "trialStartAt")

    def set_trial_start_at(self, internal_id: str, value: datetime) -> None:
        # design.md 3.4節(a): 「既に設定済みの場合は上書きしない」制約は素朴なupdate/set
        # では再現できないため、呼び出し側の規約(先にget_trial_start_at()で既存値の有無を
        # 確認してから呼ぶ)に委ねる方針を本フェーズで仮決めした(トランザクション導入は
        # 時期尚早な最適化と判断、4節に再検討の前提を残す)。本アダプタ自身は常に書き込む。
        self._doc_ref(internal_id).set({"trialStartAt": value}, merge=True)

    def get_trial_generation_count(self, internal_id: str) -> int:
        return self._get_field(internal_id, "trialGenerationCount") or 0

    def increment_trial_generation_count(self, internal_id: str) -> "tuple[int, int]":
        # design.md 2.1節: サーバー側アトミック加算(Increment)を正としつつ、戻り値
        # (before, after)は加算前後の素朴な読み取りで近似する(唯一の呼び出し元
        # record_generation_for_trial()〈trial_management.py:279〉は戻り値を破棄して
        # いるため、2回の読み取りの間に他の呼び出しが割り込むことによる不整合が実害を
        # 生むパスは現時点で存在しない)。
        before = self.get_trial_generation_count(internal_id)
        self._doc_ref(internal_id).set(
            {"trialGenerationCount": Increment(1)}, merge=True
        )
        after = self.get_trial_generation_count(internal_id)
        return before, after

    def get_trial_end_notified_at(self, internal_id: str) -> "datetime | None":
        return self._get_field(internal_id, "trialEndNotifiedAt")

    def set_trial_end_notified_at(self, internal_id: str, value: datetime) -> None:
        # design.md 3節: trial_start_atと同じ「呼び出し順序の規約」方式(a)。呼び出し元
        # should_notify_trial_end()→record_generation_and_get_trial_end_notice()は
        # get_trial_end_notified_at()で未設定を確認した直後にのみ本メソッドを呼ぶ構造の
        # ため、本アダプタ自身は常に書き込む(上書き防止はトランザクションではなく
        # 呼び出し順序の規約に委ねる)。
        self._doc_ref(internal_id).set({"trialEndNotifiedAt": value}, merge=True)

    def get_upgraded_at(self, internal_id: str) -> "datetime | None":
        return self._get_field(internal_id, "upgradedAt")

    def set_upgraded_at(self, internal_id: str, value: datetime) -> None:
        # design.md 2.1節: 上書き可(プラン変更のたびに何度でも書き換えてよい)。
        # trial_start_atのような「初回のみ」制約を持たないため、排他制御は不要。
        self._doc_ref(internal_id).set({"upgradedAt": value}, merge=True)

    def get_canceled_at(self, internal_id: str) -> "datetime | None":
        return self._get_field(internal_id, "canceledAt")

    def set_canceled_at(self, internal_id: str, value: "datetime | None") -> None:
        # design.md 2.2節: DELETE_FIELDセンチネルではなくnull書き込み案を採用する。
        # フィールドは常に存在し、値がTimestampかnullかのいずれかという単純化された
        # スキーマを保つ(get_canceled_atは未設定・null書き込み済みのいずれも区別せず
        # Noneとして返すため、呼び出し側の振る舞いはInMemory版のキー削除方式と一致する)。
        self._doc_ref(internal_id).set({"canceledAt": value}, merge=True)

    def all_internal_ids(self) -> "list[str]":
        # design.md 2.3節: コレクション全件スキャン(現在の想定事業者数規模では十分、
        # ページネーションは規模拡大時に再検討、kura-pasha/workshop-store-firestore-
        # adapter-design.mdのall_workshop_ids()相当と同じ結論を踏襲)。
        return [doc.id for doc in self._operators.stream()]

    def get_deletion_confirmation_sent_at(self, internal_id: str) -> "datetime | None":
        return self._get_field(internal_id, "deletionConfirmationSentAt")

    def set_deletion_confirmation_sent_at(self, internal_id: str, value: datetime) -> None:
        # trial_start_at・trial_end_notified_atと同じ「呼び出し順序の規約」方式。
        # 呼び出し元は未送信を確認した直後にのみ本メソッドを呼ぶため、本アダプタ自身は
        # 常に書き込む(上書き防止はトランザクションではなく呼び出し順序の規約に委ねる)。
        self._doc_ref(internal_id).set(
            {"deletionConfirmationSentAt": value}, merge=True
        )

    def get_deletion_confirmation_unreachable_at(self, internal_id: str) -> "datetime | None":
        return self._get_field(internal_id, "deletionConfirmationUnreachableAt")

    def set_deletion_confirmation_unreachable_at(
        self, internal_id: str, value: datetime
    ) -> None:
        # 同上。sent_atとunreachable_atは排他的に設定される(README.mdフェーズ注記)ため
        # 特別な整合性制御は不要。
        self._doc_ref(internal_id).set(
            {"deletionConfirmationUnreachableAt": value}, merge=True
        )

    def get_deletion_confirmation_unreachable_reason(
        self, internal_id: str
    ) -> "str | None":
        return self._get_field(internal_id, "deletionConfirmationUnreachableReason")

    def set_deletion_confirmation_unreachable_reason(
        self, internal_id: str, value: "str | None"
    ) -> None:
        # canceled_at(design.md 2.2節)と同じnull書き込み案を踏襲する。フィールドは
        # 常に存在し、値がstringかnullかのいずれかという単純化されたスキーマを保つ
        # (get側は未設定・null書き込み済みのいずれも区別せずNoneとして返す)。
        self._doc_ref(internal_id).set(
            {"deletionConfirmationUnreachableReason": value}, merge=True
        )

    def get_payment_failure_event_time(self, internal_id: str) -> "datetime | None":
        # payment-failure-event-order-guard-design.md(フェーズ216)。従来5節「残課題」は
        # 「実Firestore接続後」を前提としていたが、本アダプタ自身がgoogle-cloud-firestore
        # SDKを直接importしない設計(モジュール冒頭docstring参照、client.collection(name).
        # document(id).get()/.set()のダックタイピングのみに依存)のため、既存15メソッド同様
        # 実クラウド接続なしに実コード化できる(フェーズ218で発見・是正)。
        return self._get_field(internal_id, "paymentFailureEventTime")

    def set_payment_failure_event_time(self, internal_id: str, value: datetime) -> None:
        # design.md: upgraded_at・subscription_lifecycle_event_timeと同じ「上書き可」方針。
        # 呼び出し元(stripe_webhook._record_payment_failure_event_time())がstale判定後に
        # のみ呼ぶため、本アダプタ自身は常に書き込む。
        self._doc_ref(internal_id).set(
            {"paymentFailureEventTime": value}, merge=True
        )

    def get_subscription_updated_event_time(self, internal_id: str) -> "datetime | None":
        # subscription-updated-event-order-guard-design.md(フェーズ212)。フェーズ219で
        # 本モジュール冒頭の方針(実SDK非依存)に基づき実コード化(payment_failure_
        # event_timeと同じダックタイピングのみに依存)。
        return self._get_field(internal_id, "subscriptionUpdatedEventTime")

    def set_subscription_updated_event_time(self, internal_id: str, value: datetime) -> None:
        # design.md: 上書き可(呼び出し元がstale判定後にのみ呼ぶため、本アダプタ自身は
        # 常に書き込む)。
        self._doc_ref(internal_id).set(
            {"subscriptionUpdatedEventTime": value}, merge=True
        )

    def get_checkout_session_completed_event_time(self, internal_id: str) -> "datetime | None":
        # checkout-session-completed-event-order-guard-design.md(フェーズ213)。フェーズ219で
        # 実コード化。
        return self._get_field(internal_id, "checkoutSessionCompletedEventTime")

    def set_checkout_session_completed_event_time(
        self, internal_id: str, value: datetime
    ) -> None:
        # design.md: 上書き可。
        self._doc_ref(internal_id).set(
            {"checkoutSessionCompletedEventTime": value}, merge=True
        )

    def get_subscription_lifecycle_event_time(self, internal_id: str) -> "datetime | None":
        # subscription-lifecycle-event-order-guard-design.md(フェーズ214)。`customer.
        # subscription.deleted`・`customer.subscription.created`が共有するキー。
        # フェーズ219で実コード化。
        return self._get_field(internal_id, "subscriptionLifecycleEventTime")

    def set_subscription_lifecycle_event_time(
        self, internal_id: str, value: datetime
    ) -> None:
        # design.md: 上書き可。
        self._doc_ref(internal_id).set(
            {"subscriptionLifecycleEventTime": value}, merge=True
        )

    def get_first_daily_generation_notice_sent(self, internal_id: str) -> bool:
        # first-daily-generation-confirmation-notice-design.md(フェーズ226設計、
        # フェーズ229実装)。本モジュール冒頭の方針(実SDK非依存、ダックタイピングのみに
        # 依存)により、他メソッド同様オーナー承認・実クラウド接続を要さずに実装できる。
        return bool(self._get_field(internal_id, "firstDailyGenerationNoticeSent"))

    def set_first_daily_generation_notice_sent(self, internal_id: str) -> None:
        # trial_start_at・trial_end_notified_atと同じ「呼び出し順序の規約」方式。
        # 呼び出し元get_first_daily_generation_notice_if_due()が未送信を確認した直後に
        # のみ本メソッドを呼ぶため、本アダプタ自身は常に書き込む。
        self._doc_ref(internal_id).set(
            {"firstDailyGenerationNoticeSent": True}, merge=True
        )

    def get_last_inspector_name(self, internal_id: str) -> "str | None":
        # inspector-name-date-prefill-design.md(フェーズ261)3節。emailと同じ単純な
        # 文字列フィールド(常に上書き可)。
        return self._get_field(internal_id, "lastInspectorName")

    def set_last_inspector_name(self, internal_id: str, value: str) -> None:
        # set_emailと同じ方針(呼び出し順序の規約には依らず、常に上書きする)。
        self._doc_ref(internal_id).set({"lastInspectorName": value}, merge=True)

    def get_payment_failure_detected_at(self, internal_id: str) -> "datetime | None":
        # payment-failure-detected-at-firestore-adapter-design.md(フェーズ168)。従来5節
        # 「残課題」は「実Firestore接続後」を前提としていたが、本アダプタ自身がgoogle-
        # cloud-firestore SDKを直接importしない設計(モジュール冒頭docstring参照)のため、
        # payment_failure_event_time等と同様、実クラウド接続なしに実コード化できる
        # (フェーズ280で発見・是正)。
        return self._get_field(internal_id, "paymentFailureDetectedAt")

    def set_payment_failure_detected_at(
        self, internal_id: str, value: "datetime | None"
    ) -> None:
        # design.md 2節: `invoice.payment_failed`受信のたびに既存値を考慮せず上書きする
        # 「安全側」の設計のため常に書き込む。clear用の専用メソッドは持たず、
        # `None`書き込みで消去する(`canceled_at`と同じnull書き込み案)。
        self._doc_ref(internal_id).set(
            {"paymentFailureDetectedAt": value}, merge=True
        )

    def get_payment_failure_reminder_sent_at(self, internal_id: str) -> "datetime | None":
        # payment-failure-detected-at-firestore-adapter-design.md 6節(フェーズ173)。
        # フェーズ280で実コード化(方針はpayment_failure_detected_atと同一)。
        return self._get_field(internal_id, "paymentFailureReminderSentAt")

    def set_payment_failure_reminder_sent_at(
        self, internal_id: str, value: "datetime | None"
    ) -> None:
        # design.md 6節: `None`書き込みで消去し、決済復旧時に次サイクルで再送信できるように
        # する(payment_failure_detected_atと同じ方針)。
        self._doc_ref(internal_id).set(
            {"paymentFailureReminderSentAt": value}, merge=True
        )

    def get_payment_suspension_owner_notified_at(
        self, internal_id: str
    ) -> "datetime | None":
        # 同上(6節)。フェーズ280で実コード化。
        return self._get_field(internal_id, "paymentSuspensionOwnerNotifiedAt")

    def set_payment_suspension_owner_notified_at(
        self, internal_id: str, value: "datetime | None"
    ) -> None:
        # design.md 6節: payment_failure_reminder_sent_atと同じ方針(None書き込みで消去)。
        self._doc_ref(internal_id).set(
            {"paymentSuspensionOwnerNotifiedAt": value}, merge=True
        )
