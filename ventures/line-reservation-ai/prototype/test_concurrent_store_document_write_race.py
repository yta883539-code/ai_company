"""concurrent-webhook-store-document-write-race-design.md(フェーズ続き473・474)の
再現→回帰確認テスト。

subscription_store(firestore_store_subscription_state_adapter)とcancellation_store
(firestore_store_cancellation_state_adapter)はいずれも同一stores/{storeId}ドキュメントを
get()→メモリ上でstate変更→書き込み、という同型の往復を行う。両者が共有するフィールド
(plan・messageTone・suspensionReason・lastSubscriptionEventTime)について、2つのWebhook
イベント(例: checkout.session.completed→subscription_store側、
customer.subscription.updated→cancellation_store側)がほぼ同時に到着し、片方がget()した後に
もう片方がset()を完了してから自分の書き込みを行うと、後勝ちの書き込みが「自分がget()した
時点の古い値」で相手の更新を上書きしてしまう(lost update)おそれがあった。

design.md 4節の対応案(b)(部分更新化)をフェーズ続き474で3アダプタ
(subscription_store・cancellation_store・dunning_store)に実装した。各アダプタは
`get()`した生データをstore_id単位でインスタンス内に記録しておき、書き込み時に実際に
変化したフィールドのみ`update()`する。本テストは、この修正によりlost updateが解消され
(Bが読んだ時点で変化していなかったmessageToneはBの書き込み対象に含まれず、Aが書いた
"gentle"が残る)ことを確認する回帰テストである(フェーズ続き473時点では逆に"standard"に
巻き戻ることを再現するテストだった)。
"""

import unittest

from firestore_store_cancellation_state_adapter import FirestoreStoreCancellationStateStore
from firestore_store_subscription_state_adapter import FirestoreStoreSubscriptionStateStore


class _FakeSnapshot:
    def __init__(self, exists: bool, data: dict | None):
        self.exists = exists
        self._data = data

    def to_dict(self):
        return self._data


class _FakeDocumentRef:
    def __init__(self, store: dict, doc_id: str):
        self._store = store
        self._doc_id = doc_id

    def get(self):
        data = self._store.get(self._doc_id)
        return _FakeSnapshot(exists=data is not None, data=dict(data) if data else None)

    def set(self, data: dict, merge: bool = False) -> None:
        if merge and self._doc_id in self._store:
            self._store[self._doc_id].update(data)
        else:
            self._store[self._doc_id] = dict(data)

    def update(self, data: dict) -> None:
        if self._doc_id not in self._store:
            raise KeyError(self._doc_id)
        self._store[self._doc_id].update(data)


class _FakeCollection:
    def __init__(self, name: str, store: dict):
        self._store = store

    def document(self, doc_id: str) -> _FakeDocumentRef:
        return _FakeDocumentRef(self._store, doc_id)


class _FakeFirestoreClient:
    """subscription_store・cancellation_storeの双方が同一インスタンスを共有する
    (実運用でも両adapterは同じFirestoreクライアント・同じstores/{storeId}ドキュメントを
    指すため、再現には同一バッキングストアを共有させる必要がある)。
    """

    def __init__(self):
        self._store: dict = {}

    def collection(self, name: str):
        return _FakeCollection(name, self._store)


class ConcurrentStoreDocumentWriteRaceTest(unittest.TestCase):
    def setUp(self):
        self.client = _FakeFirestoreClient()
        self.subscription_store = FirestoreStoreSubscriptionStateStore(self.client)
        self.cancellation_store = FirestoreStoreCancellationStateStore(self.client)
        self.client._store["store-1"] = {
            "ownerUserId": "owner-1",
            "plan": "スタンダードプラン",
            "messageTone": "standard",
            "suspensionReason": None,
            "lastSubscriptionEventTime": None,
        }

    def test_interleaved_writes_to_shared_fields_no_longer_lose_the_earlier_update(self):
        # T0: 2つのハンドラがそれぞれget()し、互いの変更をまだ見ていない状態を再現する。
        state_a = self.subscription_store.get_subscription_state("store-1")
        state_b = self.cancellation_store.get_cancellation_state("store-1")

        # ハンドラA(checkout.session.completed相当)がmessageToneを変更し先に書き込む。
        state_a.message_tone = "gentle"
        self.subscription_store.set_subscription_state("store-1", state_a)
        self.assertEqual(self.client._store["store-1"]["messageTone"], "gentle")

        # ハンドラB(customer.subscription.updated相当)はT0時点のmessageTone("standard")
        # を保持したまま、無関係なsuspension_reasonだけを変更して書き戻す。
        state_b.suspension_reason = "cancelled"
        self.cancellation_store.set_cancellation_state("store-1", state_b)

        stored = self.client._store["store-1"]
        # 意図した変更(suspensionReason)は正しく反映される。
        self.assertEqual(stored["suspensionReason"], "cancelled")
        # 部分更新化(design.md 4節(b)、フェーズ続き474)により、Bはmessage_toneを
        # 自分のget()時点の値("standard")から変更していないため書き込み対象に含めず、
        # Aが書き込んだ"gentle"が失われずに残る(lost updateの解消)。
        self.assertEqual(
            stored["messageTone"],
            "gentle",
            "部分更新化によりBがmessageToneを書き戻さなくなり、Aの更新が保持されるはず。",
        )

    def test_non_shared_fields_are_not_affected_by_the_race(self):
        # period_end_date(cancellation_store専用フィールド)はsubscription_storeが
        # 読み書きしないため、Aの書き込みの影響を受けない(競合は共有フィールドに限られる
        # ことの確認)。
        state_b = self.cancellation_store.get_cancellation_state("store-1")
        state_b.period_end_date = "2026-12-25"

        state_a = self.subscription_store.get_subscription_state("store-1")
        state_a.message_tone = "gentle"
        self.subscription_store.set_subscription_state("store-1", state_a)

        self.cancellation_store.set_cancellation_state("store-1", state_b)

        self.assertEqual(self.client._store["store-1"]["periodEndDate"], "2026-12-25")


if __name__ == "__main__":
    unittest.main()
