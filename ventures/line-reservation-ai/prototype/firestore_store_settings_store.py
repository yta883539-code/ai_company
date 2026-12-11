"""runtime-dependency-switching-design.md 3.2節の設計を実コードに落としたもの。

`get_process_conversation_event_runtime_dependencies()`(conversation_event_processor_
assembly.py)の`store`引数が要求するStoreSettingsStoreProtocolのうち、
business_hours_assembly.build_availability_searcher_for_store()が実際に読み出す5フィールド
(businessHoursRaw・weekdayBusinessHoursRaw・closedWeekdays・closedDates・
slotIntervalMinutes)のget/setのみを実装する。firestore_store_profile_store.
FirestoreStoreProfileStoreのdocstringが採る「全メソッドではなく実装済みグループのみを
明記する」方針を踏襲し、concurrentCapacity・menus・messageTone・
repeatCustomerVisitThreshold・faqInfo・businessName・regionNameの各フィールド(design 6節・
7節・9節・10節、いずれも発火判定・会話処理フローの組み立てには未使用)は、
store-settings-save-flow-design.md側のGAS Webhookエントリポイント自体がまだ実装されて
いない(store_settings_save_flow.pyにmain()相当のHTTPハンドラが存在しない)ため、
本フェーズでは対象外として残す。

型変換に関する設計判断(design 3.2節には記載がなく、本フェーズで新たに確定):
- `weekdayBusinessHoursRaw`はInMemory実装(store_settings_save_flow.
  normalize_weekday_business_hours_raw())では`dict[int, str]`(キー: 0〜6の整数)だが、
  Firestoreのmap型フィールドはキーに文字列しか使えないため、書き込み時は`str(weekday)`に
  変換して保存する。読み出し時はbusiness_hours_assembly.parse_weekday_business_hours_raw()
  が`weekday_business_hours_raw.items()`のキーをそのまま`dict[int, ...]`の
  キーとして使う契約のため、`int(key)`へ変換して返す(非数値キー・0〜6範囲外キーは
  normalize_weekday_business_hours_raw()と同じ基準で黙って除外する安全側の防御的処理、
  実際には本アダプタ経由で書き込んだ値のみが読み出される想定のため通常到達しない)。
- 他4フィールド(businessHoursRaw: str、closedWeekdays: list[int]、closedDates:
  list[str]、slotIntervalMinutes: int)はいずれもFirestoreのスカラ/配列型にそのまま
  対応するため変換不要。
"""

from __future__ import annotations

from typing import Optional

from firestore_store_profile_store import FirestoreStoreProfileStore

_WEEKDAYS_PER_WEEK = 7


class FirestoreStoreSettingsStore(FirestoreStoreProfileStore):
    """StoreSettingsStoreProtocolの実Firestore接続実装(モジュールdocstring記載の
    5フィールドのみ)。FirestoreStoreProfileStoreを継承し、同じstores/{storeId}
    ドキュメントに追加フィールドとして書き込む(InMemoryStoreSettingsStoreが
    InMemoryStoreProfileStoreを継承して同じ考え方を取るのと対称)。
    """

    def get_business_hours_raw(self, user_id: str) -> str:
        try:
            snapshot = self._doc_ref(user_id).get()
        except Exception:
            # InMemory実装の未設定時デフォルト("")と揃える安全側フォールバック
            # (firestore_store_profile_store.pyの9節・15節等と同じ方針)。
            # build_availability_searcher_for_store()は空文字列を
            # BusinessHoursRawFormatError送出(オンボーディング未完了扱い)として扱う。
            return ""
        if not snapshot.exists:
            return ""
        return (snapshot.to_dict() or {}).get("businessHoursRaw", "")

    def set_business_hours_raw(self, user_id: str, business_hours_raw: str) -> None:
        if not user_id:
            raise ValueError("user_id must be a non-empty string")
        self._doc_ref(user_id).set(
            {"businessHoursRaw": business_hours_raw}, merge=True
        )

    def get_weekday_business_hours_raw(self, user_id: str) -> dict:
        try:
            snapshot = self._doc_ref(user_id).get()
        except Exception:
            return {}
        if not snapshot.exists:
            return {}
        raw = (snapshot.to_dict() or {}).get("weekdayBusinessHoursRaw", {})
        normalized: dict[int, str] = {}
        for raw_weekday, raw_value in dict(raw).items():
            try:
                weekday = int(raw_weekday)
            except (TypeError, ValueError):
                continue
            if weekday < 0 or weekday >= _WEEKDAYS_PER_WEEK:
                continue
            normalized[weekday] = raw_value
        return normalized

    def set_weekday_business_hours_raw(
        self, user_id: str, weekday_business_hours_raw: dict
    ) -> None:
        if not user_id:
            raise ValueError("user_id must be a non-empty string")
        # Firestoreのmap型はキーに文字列しか使えないため、ここで文字列化する
        # (モジュールdocstring参照)。
        string_keyed = {
            str(weekday): raw_value
            for weekday, raw_value in dict(weekday_business_hours_raw).items()
        }
        self._doc_ref(user_id).set(
            {"weekdayBusinessHoursRaw": string_keyed}, merge=True
        )

    def get_closed_weekdays(self, user_id: str) -> list:
        try:
            snapshot = self._doc_ref(user_id).get()
        except Exception:
            return []
        if not snapshot.exists:
            return []
        return list((snapshot.to_dict() or {}).get("closedWeekdays", []))

    def set_closed_weekdays(self, user_id: str, closed_weekdays: list) -> None:
        if not user_id:
            raise ValueError("user_id must be a non-empty string")
        self._doc_ref(user_id).set(
            {"closedWeekdays": list(closed_weekdays)}, merge=True
        )

    def get_closed_dates(self, user_id: str) -> list:
        try:
            snapshot = self._doc_ref(user_id).get()
        except Exception:
            return []
        if not snapshot.exists:
            return []
        return list((snapshot.to_dict() or {}).get("closedDates", []))

    def set_closed_dates(self, user_id: str, closed_dates: list) -> None:
        if not user_id:
            raise ValueError("user_id must be a non-empty string")
        self._doc_ref(user_id).set(
            {"closedDates": list(closed_dates)}, merge=True
        )

    def get_slot_interval_minutes(self, user_id: str) -> Optional[int]:
        try:
            snapshot = self._doc_ref(user_id).get()
        except Exception:
            # InMemory実装の未設定時デフォルト(None)と揃える。呼び出し元
            # (build_availability_searcher_for_store)はNoneを
            # default_slot_interval_minutes(30分)へフォールバックさせる。
            return None
        if not snapshot.exists:
            return None
        return (snapshot.to_dict() or {}).get("slotIntervalMinutes")

    def set_slot_interval_minutes(self, user_id: str, minutes: int) -> None:
        if not user_id:
            raise ValueError("user_id must be a non-empty string")
        self._doc_ref(user_id).set(
            {"slotIntervalMinutes": minutes}, merge=True
        )
