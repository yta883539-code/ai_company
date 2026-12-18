#!/usr/bin/env python3
"""store_settings_save_flow.pyの単体テスト。
store-settings-save-flow-design.mdで設計した、owner-settings-wireframe.mdの保存処理から
オンボーディング完了判定への結線を検証する。"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from cloud_function_process_event import InMemoryLinePushClient  # noqa: E402
from store_settings_save_flow import (  # noqa: E402
    InMemoryStoreSettingsStore,
    build_store_faq_menu,
    handle_store_settings_submission,
    normalize_business_name,
    normalize_closed_dates,
    normalize_faq_info,
    normalize_menus,
    normalize_message_tone,
    normalize_region_name,
    normalize_repeat_customer_visit_threshold,
    normalize_store_faq_info,
    normalize_weekday_business_hours_raw,
)


def _complete_payload(**overrides):
    payload = dict(
        user_id="Uowner123",
        closed_weekdays=[6],
        business_hours_raw="10:00-19:00",
        slot_interval_minutes_raw="30分",
        concurrent_capacity_raw="1",
        menus=[{"name": "カット", "duration_minutes": 60}],
    )
    payload.update(overrides)
    return payload


class NormalizeMenusTest(unittest.TestCase):
    def test_drops_menus_with_empty_or_missing_name(self):
        normalized = normalize_menus(
            [
                {"name": "カット", "duration_minutes": 60},
                {"name": "  ", "duration_minutes": 30},
                {"duration_minutes": 30},
                "not-a-dict",
            ]
        )
        self.assertEqual(normalized, [{"name": "カット", "duration_minutes": 60}])

    def test_non_list_input_returns_empty_list(self):
        self.assertEqual(normalize_menus(None), [])
        self.assertEqual(normalize_menus("カット"), [])


class BuildStoreFaqMenuTest(unittest.TestCase):
    """menu-pricing-faq-topic-decision.md対応(フェーズ続き467)。"""

    def test_price_displayed_items_include_numeric_price(self):
        menu = build_store_faq_menu(
            [{"name": "カット", "duration_minutes": 60, "price_displayed": True, "price_raw": "4000円"}]
        )
        self.assertEqual(
            menu, [{"name": "カット", "price_displayed": True, "price": 4000}]
        )

    def test_price_displayed_item_with_comma_grouped_price_raw(self):
        # フェーズ続き468(menu-pricing-faq-topic-decision.md「残る既知の限界」対応):
        # _extract_positive_int()が桁区切りカンマ表記("4,000円")を正しく4000として
        # 抽出できるようになったことの確認。
        menu = build_store_faq_menu(
            [{"name": "トリートメント", "price_displayed": True, "price_raw": "4,000円"}]
        )
        self.assertEqual(
            menu, [{"name": "トリートメント", "price_displayed": True, "price": 4000}]
        )

    def test_price_not_displayed_item_omits_price(self):
        menu = build_store_faq_menu(
            [{"name": "カラー", "duration_minutes": 120, "price_displayed": False, "price_raw": "8000"}]
        )
        self.assertEqual(
            menu, [{"name": "カラー", "price_displayed": False, "price": None}]
        )

    def test_price_displayed_but_unextractable_falls_back_to_price_none(self):
        menu = build_store_faq_menu(
            [{"name": "トリートメント", "price_displayed": True, "price_raw": "要相談"}]
        )
        self.assertEqual(
            menu, [{"name": "トリートメント", "price_displayed": False, "price": None}]
        )

    def test_drops_items_with_empty_or_missing_name(self):
        menu = build_store_faq_menu(
            [
                {"name": "カット", "price_displayed": True, "price_raw": "4000"},
                {"name": "  ", "price_displayed": True, "price_raw": "1000"},
                {"price_displayed": True, "price_raw": "1000"},
            ]
        )
        self.assertEqual(menu, [{"name": "カット", "price_displayed": True, "price": 4000}])

    def test_no_valid_items_returns_none(self):
        self.assertIsNone(build_store_faq_menu([]))
        self.assertIsNone(build_store_faq_menu(None))
        self.assertIsNone(build_store_faq_menu([{"name": "  "}]))


class NormalizeMessageToneTest(unittest.TestCase):
    def test_valid_values_pass_through(self):
        self.assertEqual(normalize_message_tone("formal"), "formal")
        self.assertEqual(normalize_message_tone("casual"), "casual")

    def test_invalid_or_missing_falls_back_to_standard(self):
        self.assertEqual(normalize_message_tone("丁寧"), "standard")
        self.assertEqual(normalize_message_tone(None), "standard")


class NormalizeRepeatCustomerVisitThresholdTest(unittest.TestCase):
    def test_extracts_digits_from_display_string(self):
        self.assertEqual(normalize_repeat_customer_visit_threshold("5回"), 5)

    def test_unparseable_falls_back_to_default_three(self):
        self.assertEqual(normalize_repeat_customer_visit_threshold("未定"), 3)
        self.assertEqual(normalize_repeat_customer_visit_threshold(None), 3)


class NormalizeFaqInfoTest(unittest.TestCase):
    def test_full_payload_is_normalized(self):
        faq_info = normalize_faq_info(
            {
                "faq_address": "  ○○駅から徒歩5分  ",
                "faq_parking_available": "あり",
                "faq_parking_capacity_raw": "3台",
                "faq_payment_methods": ["現金", "クレジット", "仮想通貨"],
            }
        )
        self.assertEqual(
            faq_info,
            {
                "address": "○○駅から徒歩5分",
                "parking": "あり(3台)",
                "paymentMethods": ["現金", "クレジット"],
            },
        )

    def test_parking_capacity_with_comma_grouped_digits(self):
        # フェーズ続き468: _extract_positive_int()の桁区切りカンマ対応により、
        # "1,200台"のような表記でも正しく1200台として抽出できることの確認。
        faq_info = normalize_faq_info(
            {"faq_parking_available": "あり", "faq_parking_capacity_raw": "1,200台"}
        )
        self.assertEqual(faq_info["parking"], "あり(1200台)")

    def test_parking_without_capacity_still_recorded_as_available(self):
        faq_info = normalize_faq_info(
            {"faq_parking_available": "あり", "faq_parking_capacity_raw": "未定"}
        )
        self.assertEqual(faq_info["parking"], "あり")

    def test_no_parking_is_recorded(self):
        faq_info = normalize_faq_info({"faq_parking_available": "なし"})
        self.assertEqual(faq_info["parking"], "なし")

    def test_empty_payload_leaves_fields_blank_not_erroring(self):
        faq_info = normalize_faq_info({})
        self.assertEqual(
            faq_info, {"address": "", "parking": "", "paymentMethods": []}
        )


class NormalizeStoreFaqInfoTest(unittest.TestCase):
    """normalize_store_faq_info()は、normalize_faq_info()(オーナー向け確認表示用の文字列表現)
    とは別に、cloud_function_process_event.ConversationEventProcessorが直接参照する
    store_faq_info形(parkingはavailable/capacityのdict、payment_methodsはスネークケース)を
    返す(フェーズ続き465のFAQ情報配線バグ是正)。"""

    def test_full_payload_is_normalized_to_customer_facing_shape(self):
        store_faq_info = normalize_store_faq_info(
            {
                "faq_address": "  ○○駅から徒歩5分  ",
                "faq_parking_available": "あり",
                "faq_parking_capacity_raw": "3台",
                "faq_payment_methods": ["現金", "クレジット", "仮想通貨"],
            }
        )
        self.assertEqual(
            store_faq_info,
            {
                "address": "○○駅から徒歩5分",
                "parking": {"available": True, "capacity": "3"},
                "payment_methods": ["現金", "クレジット"],
            },
        )

    def test_parking_available_without_capacity_omits_capacity_digits(self):
        store_faq_info = normalize_store_faq_info(
            {"faq_parking_available": "あり", "faq_parking_capacity_raw": "未定"}
        )
        self.assertEqual(
            store_faq_info["parking"], {"available": True, "capacity": ""}
        )

    def test_parking_unavailable_is_recorded_as_available_false(self):
        store_faq_info = normalize_store_faq_info({"faq_parking_available": "なし"})
        self.assertEqual(
            store_faq_info["parking"], {"available": False, "capacity": ""}
        )

    def test_empty_payload_omits_unset_keys(self):
        self.assertEqual(normalize_store_faq_info({}), {})

    def test_business_hours_raw_present_adds_hours_key_in_simple_form(self):
        # フェーズ続き466: hours-other-faq-topic-resolution.md「次回候補(1)」対応。
        store_faq_info = normalize_store_faq_info(
            {"business_hours_raw": "10:00-19:00", "closed_weekdays": [6]}
        )
        self.assertEqual(
            store_faq_info["hours"],
            {"open_minutes": 600, "close_minutes": 1140, "closed_weekdays": frozenset({6})},
        )

    def test_weekday_override_adds_hours_key_in_weekly_form(self):
        store_faq_info = normalize_store_faq_info(
            {
                "business_hours_raw": "10:00-19:00",
                "closed_weekdays": [],
                "weekday_business_hours_raw": {5: "10:00-15:00", 6: "定休日"},
            }
        )
        self.assertEqual(
            store_faq_info["hours"],
            {
                "default_ranges": [(600, 1140)],
                "weekday_ranges": {5: [(600, 900)]},
                "closed_weekdays": frozenset({6}),
            },
        )

    def test_business_hours_raw_unset_omits_hours_key(self):
        store_faq_info = normalize_store_faq_info({"faq_address": "住所のみ"})
        self.assertNotIn("hours", store_faq_info)

    def test_business_hours_raw_malformed_omits_hours_key(self):
        store_faq_info = normalize_store_faq_info({"business_hours_raw": "10時-19時"})
        self.assertNotIn("hours", store_faq_info)

    def test_menus_present_adds_menu_key(self):
        # フェーズ続き467: menu-pricing-faq-topic-decision.md対応、README「次回候補(2)」。
        store_faq_info = normalize_store_faq_info(
            {
                "menus": [
                    {
                        "name": "カット",
                        "duration_minutes": 60,
                        "price_displayed": True,
                        "price_raw": "4000",
                    },
                    {
                        "name": "カラー",
                        "duration_minutes": 120,
                        "price_displayed": False,
                        "price_raw": "8000",
                    },
                ]
            }
        )
        self.assertEqual(
            store_faq_info["menu"],
            [
                {"name": "カット", "price_displayed": True, "price": 4000},
                {"name": "カラー", "price_displayed": False, "price": None},
            ],
        )

    def test_menus_empty_omits_menu_key(self):
        store_faq_info = normalize_store_faq_info({"faq_address": "住所のみ"})
        self.assertNotIn("menu", store_faq_info)


class NormalizeWeekdayBusinessHoursRawTest(unittest.TestCase):
    def test_string_and_int_weekday_keys_are_both_accepted(self):
        result = normalize_weekday_business_hours_raw(
            {"weekday_business_hours_raw": {"5": "10:00-15:00", 6: "定休日"}}
        )
        self.assertEqual(result, {5: "10:00-15:00", 6: "定休日"})

    def test_out_of_range_and_non_integer_weekday_keys_are_dropped(self):
        result = normalize_weekday_business_hours_raw(
            {
                "weekday_business_hours_raw": {
                    "7": "10:00-15:00",
                    "-1": "10:00-15:00",
                    "月曜": "9:00-19:00",
                }
            }
        )
        self.assertEqual(result, {})

    def test_blank_or_non_string_values_are_dropped(self):
        result = normalize_weekday_business_hours_raw(
            {"weekday_business_hours_raw": {"0": "", "1": "   ", "2": 900}}
        )
        self.assertEqual(result, {})

    def test_toggle_off_or_missing_field_returns_empty_dict(self):
        self.assertEqual(normalize_weekday_business_hours_raw({}), {})
        self.assertEqual(
            normalize_weekday_business_hours_raw(
                {"weekday_business_hours_raw": "10:00-19:00"}
            ),
            {},
        )


class NormalizeClosedDatesTest(unittest.TestCase):
    def test_valid_dates_are_kept_in_order(self):
        result = normalize_closed_dates(
            {"closed_dates": ["2026-09-15", "2026-12-31"]}
        )
        self.assertEqual(result, ["2026-09-15", "2026-12-31"])

    def test_duplicate_dates_are_deduplicated_keeping_first_occurrence(self):
        result = normalize_closed_dates(
            {"closed_dates": ["2026-09-15", "2026-09-15", "2026-12-31"]}
        )
        self.assertEqual(result, ["2026-09-15", "2026-12-31"])

    def test_blank_and_non_string_entries_are_dropped(self):
        result = normalize_closed_dates(
            {"closed_dates": ["2026-09-15", "", "   ", None, 20260915]}
        )
        self.assertEqual(result, ["2026-09-15"])

    def test_missing_or_non_list_field_returns_empty_list(self):
        self.assertEqual(normalize_closed_dates({}), [])
        self.assertEqual(
            normalize_closed_dates({"closed_dates": "2026-09-15"}), []
        )


class NormalizeBusinessNameTest(unittest.TestCase):
    def test_strips_surrounding_whitespace(self):
        self.assertEqual(normalize_business_name("  〇〇美容室  "), "〇〇美容室")

    def test_missing_or_non_string_value_returns_empty_string(self):
        self.assertEqual(normalize_business_name(None), "")
        self.assertEqual(normalize_business_name(123), "")

    def test_whitespace_only_value_returns_empty_string(self):
        self.assertEqual(normalize_business_name("   "), "")


class NormalizeRegionNameTest(unittest.TestCase):
    def test_strips_surrounding_whitespace(self):
        self.assertEqual(normalize_region_name("  渋谷  "), "渋谷")

    def test_missing_or_non_string_value_returns_empty_string(self):
        self.assertEqual(normalize_region_name(None), "")
        self.assertEqual(normalize_region_name(123), "")

    def test_whitespace_only_value_returns_empty_string(self):
        self.assertEqual(normalize_region_name("   "), "")


class HandleStoreSettingsSubmissionTest(unittest.TestCase):
    def setUp(self):
        self.store = InMemoryStoreSettingsStore()
        self.push_client = InMemoryLinePushClient()

    def _call(self, payload=None, **kwargs):
        params = dict(
            payload=payload if payload is not None else _complete_payload(),
            store=self.store,
            payment_page_url="https://example.com/pay/Uowner123",
            push_client=self.push_client,
        )
        params.update(kwargs)
        return handle_store_settings_submission(**params)

    def test_rejects_missing_user_id(self):
        result = self._call(payload=_complete_payload(user_id=""))
        self.assertFalse(result.ok)
        self.assertIn("user_id", result.error)
        self.assertEqual(self.push_client.sent, [])

    def test_rejects_non_list_closed_weekdays(self):
        result = self._call(payload=_complete_payload(closed_weekdays="6"))
        self.assertFalse(result.ok)
        self.assertIn("closed_weekdays", result.error)

    def test_writes_normalized_fields_to_store(self):
        self._call()
        self.assertEqual(
            self.store.get_business_hours_raw("Uowner123"), "10:00-19:00"
        )
        self.assertEqual(self.store.get_closed_weekdays("Uowner123"), [6])
        self.assertEqual(self.store.get_slot_interval_minutes("Uowner123"), 30)
        self.assertEqual(self.store.get_concurrent_capacity("Uowner123"), 1)
        self.assertEqual(
            self.store.get_menus("Uowner123"),
            [{"name": "カット", "duration_minutes": 60}],
        )

    def test_writes_business_name_to_store(self):
        self._call(payload=_complete_payload(business_name_raw="  〇〇美容室  "))
        self.assertEqual(self.store.get_business_name("Uowner123"), "〇〇美容室")
        self.assertEqual(self.store.get_business_hours_raw("Uowner123"), "10:00-19:00")

    def test_missing_business_name_raw_writes_empty_string(self):
        self._call()
        self.assertEqual(self.store.get_business_name("Uowner123"), "")

    def test_result_includes_normalized_business_name(self):
        result = self._call(payload=_complete_payload(business_name_raw="〇〇美容室"))
        self.assertEqual(result.business_name, "〇〇美容室")

    def test_writes_region_name_to_store(self):
        self._call(payload=_complete_payload(region_name_raw="  渋谷  "))
        self.assertEqual(self.store.get_region_name("Uowner123"), "渋谷")
        self.assertEqual(self.store.get_business_hours_raw("Uowner123"), "10:00-19:00")

    def test_missing_region_name_raw_writes_empty_string(self):
        self._call()
        self.assertEqual(self.store.get_region_name("Uowner123"), "")

    def test_result_includes_normalized_region_name(self):
        result = self._call(payload=_complete_payload(region_name_raw="渋谷"))
        self.assertEqual(result.region_name, "渋谷")

    def test_writes_message_tone_repeat_threshold_and_faq_info_to_store(self):
        self._call(
            payload=_complete_payload(
                message_tone_raw="formal",
                repeat_customer_visit_threshold_raw="5回",
                faq_address="○○駅から徒歩5分",
                faq_parking_available="あり",
                faq_parking_capacity_raw="3",
                faq_payment_methods=["現金"],
            )
        )
        self.assertEqual(self.store.get_message_tone("Uowner123"), "formal")
        self.assertEqual(
            self.store.get_repeat_customer_visit_threshold("Uowner123"), 5
        )
        self.assertEqual(
            self.store.get_faq_info("Uowner123"),
            {
                "address": "○○駅から徒歩5分",
                "parking": "あり(3台)",
                "paymentMethods": ["現金"],
            },
        )
        # フェーズ続き465是正: 顧客向けFAQ応答ロジック(cloud_function_process_event.
        # ConversationEventProcessor)が実際に読むget_store_faq_info()側にも同じ内容が
        # 配線されていることを確認する(従来set_faq_info()のみ呼ばれ、ここが常に空dictの
        # ままだったバグの再発防止)。
        # フェーズ続き466: _complete_payload()既定のbusiness_hours_raw="10:00-19:00"・
        # closed_weekdays=[6](曜日別上書きなし・単一区間)から、"hours"キーも
        # open_minutes/close_minutes形で組み立てられることを確認する。
        # フェーズ続き467: _complete_payload()既定のmenus=[{"name": "カット", ...}]
        # (price_displayed未指定)から、"menu"キーも名称のみ(price_displayed: False)の
        # 形で組み立てられることを確認する。
        self.assertEqual(
            self.store.get_store_faq_info("Uowner123"),
            {
                "address": "○○駅から徒歩5分",
                "parking": {"available": True, "capacity": "3"},
                "payment_methods": ["現金"],
                "hours": {
                    "open_minutes": 600,
                    "close_minutes": 1140,
                    "closed_weekdays": frozenset({6}),
                },
                "menu": [{"name": "カット", "price_displayed": False, "price": None}],
            },
        )

    def test_writes_weekday_business_hours_raw_and_closed_dates_to_store(self):
        result = self._call(
            payload=_complete_payload(
                weekday_business_hours_raw={"5": "10:00-15:00"},
                closed_dates=["2026-09-15", "2026-09-15"],
            )
        )
        self.assertEqual(
            self.store.get_weekday_business_hours_raw("Uowner123"),
            {5: "10:00-15:00"},
        )
        self.assertEqual(
            self.store.get_closed_dates("Uowner123"), ["2026-09-15"]
        )
        self.assertEqual(result.weekday_business_hours_raw, {5: "10:00-15:00"})
        self.assertEqual(result.closed_dates, ["2026-09-15"])

    def test_optional_fields_default_when_omitted(self):
        result = self._call()
        self.assertEqual(result.message_tone, "standard")
        self.assertEqual(result.repeat_customer_visit_threshold, 3)
        self.assertEqual(
            result.faq_info, {"address": "", "parking": "", "paymentMethods": []}
        )
        self.assertEqual(result.weekday_business_hours_raw, {})
        self.assertEqual(result.closed_dates, [])
        self.assertEqual(self.store.get_message_tone("Uowner123"), "standard")

    def test_optional_fields_do_not_affect_dispatch_judgment(self):
        result = self._call(
            payload=_complete_payload(
                closed_weekdays=[0, 1, 2, 3, 4, 5, 6],
                message_tone_raw="formal",
                repeat_customer_visit_threshold_raw="10回",
            )
        )
        self.assertFalse(result.business_hours_configured)
        self.assertFalse(result.onboarding_completion_message_dispatched)
        # 判定には使われないが、書き込み自体は行われる。
        self.assertEqual(self.store.get_message_tone("Uowner123"), "formal")

    def test_dispatches_onboarding_completion_message_when_first_complete(self):
        result = self._call()
        self.assertTrue(result.ok)
        self.assertTrue(result.business_hours_configured)
        self.assertEqual(result.slot_interval_minutes, 30)
        self.assertEqual(result.concurrent_capacity, 1)
        self.assertEqual(result.menu_count, 1)
        self.assertTrue(result.onboarding_completion_message_dispatched)
        self.assertEqual(len(self.push_client.sent), 1)

    def test_does_not_dispatch_when_all_days_closed(self):
        result = self._call(
            payload=_complete_payload(closed_weekdays=[0, 1, 2, 3, 4, 5, 6])
        )
        self.assertFalse(result.business_hours_configured)
        self.assertFalse(result.onboarding_completion_message_dispatched)
        self.assertEqual(self.push_client.sent, [])

    def test_does_not_dispatch_when_menus_empty(self):
        result = self._call(payload=_complete_payload(menus=[]))
        self.assertFalse(result.onboarding_completion_message_dispatched)
        self.assertEqual(self.push_client.sent, [])

    def test_unparseable_slot_interval_is_treated_as_unset_but_still_saved_fields(
        self,
    ):
        result = self._call(
            payload=_complete_payload(slot_interval_minutes_raw="未定")
        )
        self.assertIsNone(result.slot_interval_minutes)
        self.assertFalse(result.onboarding_completion_message_dispatched)
        # 予約枠の間隔以外の項目は正しく保存され続ける(部分的な入力ミスで
        # 他の設定項目まで巻き込んで失敗しない、design 5節の全体上書き方針とは別軸の話)。
        self.assertEqual(self.store.get_menus("Uowner123"), [
            {"name": "カット", "duration_minutes": 60}
        ])

    def test_does_not_dispatch_twice_for_same_store(self):
        self._call()
        second_push_client = InMemoryLinePushClient()
        result_again = self._call(push_client=second_push_client)
        self.assertFalse(result_again.onboarding_completion_message_dispatched)
        self.assertEqual(second_push_client.sent, [])


if __name__ == "__main__":
    unittest.main()
