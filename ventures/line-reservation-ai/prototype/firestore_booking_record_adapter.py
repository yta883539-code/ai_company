"""booking-record-store-design.md「MVPスコープの範囲外として残す点」に残っていた
InMemoryBookingRecordStoreのFirestoreアダプタを実コード化したもの。
firestore_conversation_state_adapter.py等と同型の方針を踏襲し、google-cloud-firestore
SDKを直接importしない(`firestore_client`が`collection(name)`→`document(id)`→
`collection(name)`...と辿って得たコレクション参照が`document()`(IDを渡さなければ
自動採番された新規ドキュメント参照を返す)・`where(field, op, value)`(チェーン可能な
Query、`.stream()`でSnapshot列を返す)を持てば実SDKでもテスト用フェイクでも差し替え可能)。

firestore-data-model.md 6節(本フェーズで新設)準拠、`stores/{storeId}/bookingRecords/{autoId}`
サブコレクションに1確定予約=1ドキュメントを追記型(append-only)で保存する。

他アダプタ(bookingSlots・conversations等)が`slotKey`文字列をそのままドキュメントIDに
しているのに対し、本コレクションはドキュメントIDを自動採番(`document()`を引数無しで
呼ぶ)にしている。理由は、InMemoryBookingRecordStore._recordsがlist(同一slot_keyの
レコードが複数存在しうる)である点をそのまま踏襲するため。同じ日時枠が
一度キャンセル・タイムアウトで解放された後に別の顧客が再度予約した場合、
record_confirmed()は新しいレコードを追記するだけで既存レコードを上書きしない
(booking-record-store-design.mdのstatus_override方式と同じく、来店履歴を消さない
設計方針)。slotKeyをドキュメントIDにすると2件目の確定でレコードが上書きされてしまい
この挙動を再現できないため、自動採番IDを採用した。

同じ理由で、record_cancelled()等のstatus更新系メソッドは`slotKey`フィールドでの
Where検索により該当レコードを特定する。同一slotKeyのレコードが複数ヒットしうる場合、
クエリが返した最初の1件のみを更新する(InMemoryBookingRecordStore._update_status()の
「listの先頭から線形探索して最初に一致した1件を更新する」挙動をそのまま踏襲したもので、
本アダプタが新たに持ち込んだ曖昧さではない)。

- `list_booking_entries()`はbookingDate(範囲)+statusOverride(等値)の複合条件のため
  Firestoreの複合インデックスを要求する。firestore-composite-index-plan.md索引#6
  (`statusOverride` ASC, `bookingDate` ASC、COLLECTIONスコープ)として本フェーズで追加した。
- `customer_records()`は全店舗横断の検索(InMemoryBookingRecordStore.customer_records()が
  store_idを受け取らず全レコードから検索する仕様をそのまま踏襲)のため、
  `collection_group("bookingRecords")`によるコレクショングループクエリを使う。
  customerNameのみの等値フィルタ1個なのでFirestoreの自動インデックス(単一フィールド、
  コレクショングループ含む)で足り、複合インデックスの追加は不要と判断した。
- `find_upcoming_bookings_for_customer()`はcustomerName等値+statusOverride等値の
  2条件だが、いずれも等値(範囲条件を含まない)のみの組み合わせはFirestoreの自動インデックスで
  賄えるため複合インデックスの追加は不要と判断した(firestore-composite-index-plan.mdの
  「等値+範囲、または複数フィールドへのorder_byの組み合わせでのみ複合インデックスが必要」
  という既存の整理方針に合わせた判断)。
- `count_confirmed_bookings()`・`count_unique_customers()`は全件ストリーム読み取りで
  数える素朴な実装にとどめた(Firestoreのcount()集約クエリを使えば読み取りコストを
  抑えられるが、firestore-traffic-cost-estimate.mdの残課題〈実測待ち〉と同様、
  本フェーズでは機能実装を優先し集約クエリへの置き換えは次回以降の課題として残す)。

読み取り・書き込み失敗時は例外を再raiseする(dunning_store・subscription_store・
cancellation_store・conversation_state_store等、課金・予約という業務記録の整合性に
関わるストアと同じ安全側方針。自動フォールバックは行わない)。
"""

from __future__ import annotations

import sys
from datetime import date
from pathlib import Path
from typing import Optional

sys.path.insert(0, str(Path(__file__).parent))

from engine import (  # noqa: E402
    BookingListEntry,
    CustomerBookingRecord,
    _slot_key_from_string,
    _slot_key_to_string,
)


class FirestoreBookingRecordStore:
    """InMemoryBookingRecordStoreと同じ最小インターフェースの実Firestore接続実装
    (firestore-data-model.md 6節、booking-record-store-design.md準拠)。
    """

    def __init__(self, firestore_client) -> None:
        self._client = firestore_client
        self._stores = firestore_client.collection("stores")

    def _records(self, store_id: str):
        return self._stores.document(store_id).collection("bookingRecords")

    def record_confirmed(self, store_id: str, slot_key: tuple, customer_name: str, menu: str) -> None:
        _, date_str, time_str = slot_key
        hours, minutes = (int(part) for part in time_str.split(":"))
        doc_ref = self._records(store_id).document()
        doc_ref.set(
            {
                "slotKey": _slot_key_to_string(slot_key),
                "bookingDate": date_str,
                "startMinutes": hours * 60 + minutes,
                "customerName": customer_name,
                "menu": menu,
                "statusOverride": None,
                "reminderReplied": False,
            }
        )

    def list_booking_entries(self, store_id: str, start_date: date, end_date: date) -> list[BookingListEntry]:
        query = (
            self._records(store_id)
            .where("statusOverride", "==", None)
            .where("bookingDate", ">=", start_date.isoformat())
            .where("bookingDate", "<=", end_date.isoformat())
        )
        entries = [self._to_list_entry(store_id, snapshot) for snapshot in query.stream()]
        entries.sort(key=lambda entry: (entry.booking_date, entry.start_minutes))
        return entries

    def count_confirmed_bookings(self, store_id: str) -> int:
        return sum(1 for _ in self._records(store_id).stream())

    def customer_records(self, customer_name: str) -> list[CustomerBookingRecord]:
        query = self._client.collection_group("bookingRecords").where("customerName", "==", customer_name)
        return [self._to_customer_record(snapshot) for snapshot in query.stream()]

    def find_upcoming_bookings_for_customer(self, store_id: str, customer_name: str) -> list[BookingListEntry]:
        query = (
            self._records(store_id)
            .where("customerName", "==", customer_name)
            .where("statusOverride", "==", None)
        )
        entries = [self._to_list_entry(store_id, snapshot) for snapshot in query.stream()]
        entries.sort(key=lambda entry: (entry.booking_date, entry.start_minutes))
        return entries

    def count_unique_customers(self, store_id: str) -> int:
        return len({snapshot.to_dict()["customerName"] for snapshot in self._records(store_id).stream()})

    def record_cancelled(self, store_id: str, slot_key: tuple, status: str) -> None:
        self._update_status(store_id, slot_key, status)

    def record_visited(self, store_id: str, slot_key: tuple) -> None:
        self._update_status(store_id, slot_key, "来店済み")

    def record_no_show_confirmed(self, store_id: str, slot_key: tuple) -> None:
        self._update_status(store_id, slot_key, "無断キャンセル確定")

    def record_reminder_replied(self, store_id: str, slot_key: tuple) -> None:
        snapshot = self._find_by_slot_key(store_id, slot_key)
        if snapshot is None:
            return
        snapshot.reference.update({"reminderReplied": True})

    def _update_status(self, store_id: str, slot_key: tuple, status: str) -> None:
        snapshot = self._find_by_slot_key(store_id, slot_key)
        if snapshot is None:
            return
        snapshot.reference.update({"statusOverride": status})

    def _find_by_slot_key(self, store_id: str, slot_key: tuple):
        query = self._records(store_id).where("slotKey", "==", _slot_key_to_string(slot_key))
        for snapshot in query.stream():
            return snapshot
        return None

    @staticmethod
    def _to_list_entry(store_id: str, snapshot) -> BookingListEntry:
        data = snapshot.to_dict()
        return BookingListEntry(
            booking_date=date.fromisoformat(data["bookingDate"]),
            start_minutes=data["startMinutes"],
            customer_name=data["customerName"],
            menu=data["menu"],
            store_id=store_id,
            # mark_booking_visited()/mark_booking_no_show_confirmed()がrecord_store.
            # record_visited()等へ書き戻す際に必要なため、Firestoreに保存したslotKey
            # 文字列からタプル形式を復元する(InMemory版はタプルをそのまま保持しているが、
            # Firestoreドキュメントには_slot_key_to_string()済みの文字列のみを保存しているため)。
            slot_key=_slot_key_from_string(store_id, data["slotKey"]),
        )

    @staticmethod
    def _to_customer_record(snapshot) -> CustomerBookingRecord:
        data = snapshot.to_dict()
        return CustomerBookingRecord(
            visit_date=date.fromisoformat(data["bookingDate"]),
            menu=data["menu"],
            status=data["statusOverride"] or "来店予定",
            reminder_replied=data["reminderReplied"],
        )
