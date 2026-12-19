"""concurrent-webhook-store-document-write-race-design.md(フェーズ続き473)の再現テスト。

subscription_store(firestore_store_subscription_state_adapter)とcancellation_store
(firestore_store_cancellation_state_adapter)はいずれも同一stores/{storeId}ドキュメントを
get()→メモリ上でstate変更→set(merge=True)で全読み取りフィールドを無条件に書き戻す、という
同型の往復を行う。両者が共有するフィールド(plan・messageTone・suspensionReason・
lastSubscriptionEventTime)について、2つのWebhookイベント(例: checkout.session.completed→
subscription_store側、customer.subscription.updated→cancellation_store側)がほぼ同時に
到着し、片方がget()した後にもう片方がset()を完了してから自分のset()を行うと、後勝ちの
set()が「自分がget()した時点の古い値」で相手の更新を上書きしてしまう(lost update)。

本テストは、この競合が実際に起こることを現行実装で再現するものであり、修正を検証するもの
ではない(design.md 4節の対応案(b)採用後は、同じ手順でlost updateが解消されることを
確認する回帰テストとして転用する想定)。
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

    def test_interleaved_writes_to_shared_fields_lose_the_earlier_update(self):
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
        # しかし共有フィールドmessageToneは、Bがget()した時点の古い値"standard"で
        # 上書きされ、Aが書き込んだ"gentle"が失われる(lost update)。これは現行実装の
        # バグ的挙動であり、本テストはその再現記録である。
        self.assertEqual(
            stored["messageTone"],
            "standard",
            "既知の競合: Bのget()時点の古い値でAの更新が上書きされ消えることを記録する"
            "再現テスト(design.md 4節(b)採用後は値が'gentle'のまま残るよう修正する想定)。",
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
