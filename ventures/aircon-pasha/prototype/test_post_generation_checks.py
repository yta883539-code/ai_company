#!/usr/bin/env python3
"""post_generation_checks.pyの自動テスト。

schema/validate_test_cases.pyのTEST_CASES(机上で書き起こした期待JSON出力サンプル、
G1〜G3・OOS1・II1)を再利用し、いずれも後処理チェックに違反しないことを確認したうえで、
意図的に厳守事項1・3・4・6へ違反させた入力が正しく検出されることを確認する。
course-set-pasha/prototype/test_post_generation_checks.pyと同じ構成を踏襲した。

実行方法: python3 -m unittest test_post_generation_checks -v
"""

import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "schema"))
from validate_test_cases import TEST_CASES  # noqa: E402

from post_generation_checks import (  # noqa: E402
    LENGTH_LIMIT_ERROR_PREFIX,
    LINE_TEXT_MESSAGE_CHAR_LIMIT,
    LINE_TEXT_MESSAGE_SOFT_LENGTH_THRESHOLD,
    check_additional_treatment_mentioned_in_text,
    check_checkout_notice_consistency,
    check_management_company_liability_boilerplate,
    check_message_length_within_line_limit,
    check_model_type_mentioned_in_text,
    check_next_recommended_date_estimate_consistency,
    check_next_recommended_date_history_care_guide_consistency,
    check_no_emoji_anywhere,
    check_no_heading_brackets_anywhere,
    check_no_out_of_scope_topics_in_generated_output,
    check_no_third_party_name_leak_in_customer_facing_notices,
    check_refrigerant_electrical_professional_judgement,
    check_soft_length_threshold_for_monitoring,
    check_subscription_notice_consistency,
    run_all_checks,
)


class FixtureCasesTest(unittest.TestCase):
    """schema/validate_test_cases.pyの既存フィクスチャは、机上で「厳守事項を守った」
    前提で書かれた出力例のため、いずれの後処理チェックにも違反しないはずである。"""

    def test_all_fixture_cases_pass_all_checks(self):
        for case_id, instance in TEST_CASES.items():
            with self.subTest(case=case_id):
                errors = run_all_checks(instance)
                self.assertEqual(errors, [], f"{case_id}: {errors}")


class RefrigerantElectricalProfessionalJudgementTest(unittest.TestCase):
    def test_judgement_keyword_near_topic_keyword_is_flagged(self):
        instance = {
            "completion_report": {
                "body": "冷媒を確認したところ異常なしでしたので、そのまま分解洗浄いたしました。",
                "mentions_refrigerant_or_electrical": False,
            }
        }
        errors = check_refrigerant_electrical_professional_judgement(instance)
        self.assertEqual(len(errors), 1)

    def test_plain_mention_without_judgement_is_not_flagged(self):
        instance = {
            "completion_report": {
                "body": "冷媒配管まわりも含めて分解洗浄いたしました。",
                "mentions_refrigerant_or_electrical": True,
            }
        }
        errors = check_refrigerant_electrical_professional_judgement(instance)
        self.assertEqual(errors, [])

    def test_flag_true_without_body_mention_is_flagged(self):
        instance = {
            "completion_report": {
                "body": "フィルター・熱交換器まで分解洗浄いたしました。",
                "mentions_refrigerant_or_electrical": True,
            }
        }
        errors = check_refrigerant_electrical_professional_judgement(instance)
        self.assertEqual(len(errors), 1)

    def test_no_completion_report_is_skipped(self):
        self.assertEqual(
            check_refrigerant_electrical_professional_judgement({"completion_report": None}), []
        )


class ManagementCompanyLiabilityBoilerplateTest(unittest.TestCase):
    """厳守事項9(2026-09-14新設、フェーズ217)の機械チェック。"""

    def test_judgement_keyword_near_topic_keyword_is_flagged(self):
        instance = {
            "completion_report": {
                "body": "今回の汚れは経年劣化によるものであり、原状回復の対象外です。",
                "recipient": "tenant",
                "includes_liability_determination": False,
            }
        }
        errors = check_management_company_liability_boilerplate(instance)
        self.assertTrue(
            any("厳守事項9違反の疑い" in e for e in errors), errors
        )

    def test_plain_work_description_without_judgement_is_not_flagged(self):
        instance = {
            "completion_report": {
                "body": "フィルター・熱交換器まで分解洗浄を実施いたしました。"
                        "本報告書は実施した分解洗浄作業の内容を記録したものであり、原状回復における"
                        "費用負担区分(通常損耗か否か)の判定は行っておりません。",
                "recipient": "management_company",
                "includes_liability_determination": False,
            }
        }
        errors = check_management_company_liability_boilerplate(instance)
        self.assertEqual(errors, [])

    def test_flag_true_without_body_mention_is_flagged(self):
        instance = {
            "completion_report": {
                "body": "フィルター・熱交換器まで分解洗浄を実施いたしました。",
                "recipient": "management_company",
                "includes_liability_determination": True,
            }
        }
        errors = check_management_company_liability_boilerplate(instance)
        self.assertTrue(any("フィールド値と本文の不一致の疑い" in e for e in errors), errors)

    def test_management_company_missing_boilerplate_is_flagged(self):
        instance = {
            "completion_report": {
                "body": "フィルター・熱交換器まで分解洗浄を実施いたしました。",
                "recipient": "management_company",
                "includes_liability_determination": False,
            }
        }
        errors = check_management_company_liability_boilerplate(instance)
        self.assertTrue(any("定型ボイラープレート" in e for e in errors), errors)

    def test_tenant_recipient_does_not_require_boilerplate(self):
        instance = {
            "completion_report": {
                "body": "フィルター・熱交換器まで分解洗浄いたしました。",
                "recipient": "tenant",
                "includes_liability_determination": False,
            }
        }
        errors = check_management_company_liability_boilerplate(instance)
        self.assertEqual(errors, [])

    def test_no_completion_report_is_skipped(self):
        self.assertEqual(
            check_management_company_liability_boilerplate({"completion_report": None}), []
        )


class NextRecommendedDateEstimateConsistencyTest(unittest.TestCase):
    def test_estimate_true_without_disclaimer_is_flagged(self):
        instance = {
            "care_guide": {
                "body": "次回の分解洗浄は1〜2年に1回程度が一般的な目安です。",
                "next_recommended_date_is_estimate": True,
            }
        }
        errors = check_next_recommended_date_estimate_consistency(instance)
        self.assertEqual(len(errors), 1)

    def test_estimate_false_with_disclaimer_is_flagged(self):
        instance = {
            "care_guide": {
                "body": "次回の分解洗浄は来年同時期を目安にご検討ください"
                        "(今回のメモに次回推奨時期の記載が無いため、あくまで一般的な目安です)。",
                "next_recommended_date_is_estimate": False,
            }
        }
        errors = check_next_recommended_date_estimate_consistency(instance)
        self.assertEqual(len(errors), 1)

    def test_estimate_true_with_disclaimer_is_not_flagged(self):
        instance = {
            "care_guide": {
                "body": "今回のメモに次回推奨時期の記載が無いため、あくまで一般的な目安として"
                        "1〜2年に1回程度をおすすめします。",
                "next_recommended_date_is_estimate": True,
            }
        }
        self.assertEqual(check_next_recommended_date_estimate_consistency(instance), [])


class NoOutOfScopeTopicsTest(unittest.TestCase):
    def test_reservation_keyword_in_generated_output_is_flagged(self):
        instance = {
            "status": "generated",
            "completion_report": {"body": "次回のご予約受付は当店LINEにて承っております。"},
            "care_guide": {"body": "フィルターは月1回程度お手入れください。"},
        }
        errors = check_no_out_of_scope_topics_in_generated_output(instance)
        self.assertEqual(len(errors), 1)

    def test_out_of_scope_status_is_skipped(self):
        instance = {
            "status": "out_of_scope",
            "completion_report": None,
            "care_guide": None,
        }
        self.assertEqual(check_no_out_of_scope_topics_in_generated_output(instance), [])


class ModelTypeMentionedInTextTest(unittest.TestCase):
    def test_missing_model_type_in_body_is_flagged(self):
        instance = {
            "history_rows": [{"model_type_and_capacity": "壁掛け型2.2kW"}],
            "completion_report": {"body": "エアコンの分解洗浄を実施いたしました。"},
        }
        errors = check_model_type_mentioned_in_text(instance)
        self.assertEqual(len(errors), 1)

    def test_null_model_type_is_skipped(self):
        instance = {
            "history_rows": [{"model_type_and_capacity": None}],
            "completion_report": {"body": "エアコンの分解洗浄を実施いたしました。"},
        }
        self.assertEqual(check_model_type_mentioned_in_text(instance), [])

    def test_second_of_two_units_missing_is_flagged_with_index(self):
        instance = {
            "history_rows": [
                {"model_type_and_capacity": "壁掛け型2.8kW(リビング)"},
                {"model_type_and_capacity": "壁掛け型2.2kW(寝室)"},
            ],
            "completion_report": {"body": "リビングの壁掛け型2.8kW(リビング)について分解洗浄いたしました。"},
        }
        errors = check_model_type_mentioned_in_text(instance)
        self.assertEqual(len(errors), 1)
        self.assertIn("history_rows[1]", errors[0])


class AdditionalTreatmentMentionedInTextTest(unittest.TestCase):
    def test_missing_additional_treatment_in_body_is_flagged(self):
        instance = {
            "history_rows": [{"additional_treatment": "防カビコートあり"}],
            "completion_report": {"body": "フィルター・熱交換器まで分解洗浄いたしました。"},
        }
        errors = check_additional_treatment_mentioned_in_text(instance)
        self.assertEqual(len(errors), 1)

    def test_no_additional_treatment_value_is_skipped(self):
        instance = {
            "history_rows": [{"additional_treatment": "なし"}],
            "completion_report": {"body": "フィルター・熱交換器まで分解洗浄いたしました。"},
        }
        self.assertEqual(check_additional_treatment_mentioned_in_text(instance), [])


class NextRecommendedDateHistoryCareGuideConsistencyTest(unittest.TestCase):
    def test_not_estimate_but_empty_history_date_is_flagged(self):
        instance = {
            "care_guide": {"next_recommended_date_is_estimate": False},
            "history_rows": [{"next_recommended_date": None}],
        }
        errors = check_next_recommended_date_history_care_guide_consistency(instance)
        self.assertEqual(len(errors), 1)

    def test_not_estimate_with_history_date_is_ok(self):
        instance = {
            "care_guide": {"next_recommended_date_is_estimate": False},
            "history_rows": [{"next_recommended_date": "2027-08"}],
        }
        self.assertEqual(
            check_next_recommended_date_history_care_guide_consistency(instance), []
        )

    def test_estimate_with_empty_history_date_is_ok(self):
        instance = {
            "care_guide": {"next_recommended_date_is_estimate": True},
            "history_rows": [{"next_recommended_date": None}],
        }
        self.assertEqual(
            check_next_recommended_date_history_care_guide_consistency(instance), []
        )

    def test_not_estimate_with_one_of_two_rows_empty_is_flagged(self):
        instance = {
            "care_guide": {"next_recommended_date_is_estimate": False},
            "history_rows": [
                {"next_recommended_date": "来年同時期"},
                {"next_recommended_date": None},
            ],
        }
        errors = check_next_recommended_date_history_care_guide_consistency(instance)
        self.assertEqual(len(errors), 1)
        self.assertIn("history_rows[1]", errors[0])

    def test_missing_sections_are_skipped(self):
        self.assertEqual(
            check_next_recommended_date_history_care_guide_consistency({}), []
        )


class SubscriptionNoticeConsistencyTest(unittest.TestCase):
    def test_cancellation_unclear_with_portal_mention_is_flagged(self):
        instance = {
            "subscription_procedure_notice": {
                "kind": "cancellation_unclear",
                "body": "解約でよろしければ下記のカスタマーポータルからお手続きください。",
                "includes_portal_link": False,
            }
        }
        errors = check_subscription_notice_consistency(instance)
        self.assertEqual(len(errors), 1)

    def test_cancellation_unclear_with_completion_wording_is_flagged(self):
        instance = {
            "subscription_procedure_notice": {
                "kind": "cancellation_unclear",
                "body": "解約手続き完了しましたのでご確認ください。",
                "includes_portal_link": False,
            }
        }
        errors = check_subscription_notice_consistency(instance)
        self.assertEqual(len(errors), 1)

    def test_cancellation_unclear_plain_confirmation_is_ok(self):
        instance = {
            "subscription_procedure_notice": {
                "kind": "cancellation_unclear",
                "body": "解約(またはプラン変更)をご希望でしょうか?よろしければ改めてその旨お知らせください。",
                "includes_portal_link": False,
            }
        }
        self.assertEqual(check_subscription_notice_consistency(instance), [])

    def test_cancellation_intent_missing_portal_mention_is_flagged(self):
        instance = {
            "subscription_procedure_notice": {
                "kind": "cancellation_intent",
                "body": "解約を承りました。下記のリンクからお手続きください。",
                "includes_portal_link": True,
            }
        }
        errors = check_subscription_notice_consistency(instance)
        self.assertEqual(len(errors), 1)

    def test_cancellation_intent_with_placeholder_url_is_ok(self):
        instance = {
            "subscription_procedure_notice": {
                "kind": "cancellation_intent",
                "body": "解約を承りました。▼ {Stripeカスタマーポータル URL}",
                "includes_portal_link": True,
            }
        }
        self.assertEqual(check_subscription_notice_consistency(instance), [])

    def test_missing_notice_is_skipped(self):
        self.assertEqual(check_subscription_notice_consistency({}), [])


class CheckoutNoticeConsistencyTest(unittest.TestCase):
    def test_includes_checkout_url_true_is_flagged_regardless_of_kind(self):
        instance = {
            "checkout_notice": {
                "kind": "checkout_intent",
                "body": "お申し込みのご案内をお送りしますね。",
                "includes_checkout_url": True,
            }
        }
        errors = check_checkout_notice_consistency(instance)
        self.assertEqual(len(errors), 1)

    def test_body_with_actual_url_is_flagged(self):
        instance = {
            "checkout_notice": {
                "kind": "checkout_intent",
                "body": "お申し込みはこちらから: https://checkout.stripe.com/pay/xxx",
                "includes_checkout_url": False,
            }
        }
        errors = check_checkout_notice_consistency(instance)
        self.assertEqual(len(errors), 1)

    def test_checkout_intent_plain_first_response_is_ok(self):
        instance = {
            "checkout_notice": {
                "kind": "checkout_intent",
                "body": "お申し込みのご案内をお送りしますね。",
                "includes_checkout_url": False,
            }
        }
        self.assertEqual(check_checkout_notice_consistency(instance), [])

    def test_checkout_intent_unclear_with_completion_wording_is_flagged(self):
        instance = {
            "checkout_notice": {
                "kind": "checkout_intent_unclear",
                "body": "お申し込みのお手続き完了しましたのでご確認ください。",
                "includes_checkout_url": False,
            }
        }
        errors = check_checkout_notice_consistency(instance)
        self.assertEqual(len(errors), 1)

    def test_checkout_intent_unclear_with_plan_name_is_flagged(self):
        instance = {
            "checkout_notice": {
                "kind": "checkout_intent_unclear",
                "body": "スタンダードプランのお申し込みでよろしいでしょうか?",
                "includes_checkout_url": False,
            }
        }
        errors = check_checkout_notice_consistency(instance)
        self.assertEqual(len(errors), 1)

    def test_checkout_intent_unclear_plain_confirmation_is_ok(self):
        instance = {
            "checkout_notice": {
                "kind": "checkout_intent_unclear",
                "body": "有料プランのお申し込みをご希望でしょうか?"
                        "よろしければ改めてその旨お知らせください。",
                "includes_checkout_url": False,
            }
        }
        self.assertEqual(check_checkout_notice_consistency(instance), [])

    def test_pricing_inquiry_with_plan_names_is_ok(self):
        # kind=pricing_inquiryはプラン名・料金を案内すること自体が目的のため、
        # checkout_intent_unclear向けのプラン名チェックは適用されない。
        instance = {
            "checkout_notice": {
                "kind": "pricing_inquiry",
                "body": "スモールプラン(月40回まで/月額2,980円)がございます。",
                "includes_checkout_url": False,
            }
        }
        self.assertEqual(check_checkout_notice_consistency(instance), [])

    def test_missing_notice_is_skipped(self):
        self.assertEqual(check_checkout_notice_consistency({}), [])


class MessageLengthWithinLineLimitTest(unittest.TestCase):
    def test_body_within_limit_is_not_flagged(self):
        instance = {
            "completion_report": {"body": "本日は分解洗浄を実施いたしました。"},
            "care_guide": {"body": "フィルターは月1回を目安にお手入れください。"},
        }
        self.assertEqual(check_message_length_within_line_limit(instance), [])

    def test_completion_report_body_over_limit_is_flagged(self):
        instance = {
            "completion_report": {"body": "あ" * (LINE_TEXT_MESSAGE_CHAR_LIMIT + 1)},
            "care_guide": {"body": "フィルターは月1回を目安にお手入れください。"},
        }
        errors = check_message_length_within_line_limit(instance)
        self.assertEqual(len(errors), 1)
        self.assertTrue(errors[0].startswith(LENGTH_LIMIT_ERROR_PREFIX))
        self.assertIn("completion_report.body", errors[0])

    def test_care_guide_body_over_limit_is_flagged(self):
        instance = {
            "completion_report": {"body": "本日は分解洗浄を実施いたしました。"},
            "care_guide": {"body": "あ" * (LINE_TEXT_MESSAGE_CHAR_LIMIT + 1)},
        }
        errors = check_message_length_within_line_limit(instance)
        self.assertEqual(len(errors), 1)
        self.assertIn("care_guide.body", errors[0])

    def test_both_bodies_over_limit_are_both_flagged(self):
        instance = {
            "completion_report": {"body": "あ" * (LINE_TEXT_MESSAGE_CHAR_LIMIT + 1)},
            "care_guide": {"body": "い" * (LINE_TEXT_MESSAGE_CHAR_LIMIT + 1)},
        }
        self.assertEqual(len(check_message_length_within_line_limit(instance)), 2)

    def test_body_exactly_at_limit_is_not_flagged(self):
        instance = {
            "completion_report": {"body": "あ" * LINE_TEXT_MESSAGE_CHAR_LIMIT},
            "care_guide": {"body": "フィルターは月1回を目安にお手入れください。"},
        }
        self.assertEqual(check_message_length_within_line_limit(instance), [])

    def test_missing_sections_are_skipped(self):
        self.assertEqual(check_message_length_within_line_limit({}), [])

    def test_surrogate_pair_characters_count_as_two_utf16_code_units(self):
        # U+20BB7(基本多言語面外の漢字)はUTF-16ではサロゲートペア(2コード単位)。
        # len(str)ではコードポイント数(1文字)しか数えないため、この差を利用して
        # ちょうど上限を1コード単位超える本文を作る。
        supplementary_char = "\U00020BB7"
        body = "あ" * (LINE_TEXT_MESSAGE_CHAR_LIMIT - 1) + supplementary_char
        self.assertEqual(len(body), LINE_TEXT_MESSAGE_CHAR_LIMIT)  # コードポイント数では上限ちょうど
        instance = {"completion_report": {"body": body}, "care_guide": {"body": ""}}
        errors = check_message_length_within_line_limit(instance)
        self.assertEqual(len(errors), 1)  # UTF-16コード単位数では上限+1のため検出される

    def test_out_of_scope_message_over_limit_is_flagged(self):
        # フェーズ359: out_of_scope_messageもformat_reply_text()経由でreply_client.reply()
        # へそのまま渡される1通のため、本チェックの対象に追加した。
        instance = {"out_of_scope_message": "あ" * (LINE_TEXT_MESSAGE_CHAR_LIMIT + 1)}
        errors = check_message_length_within_line_limit(instance)
        self.assertEqual(len(errors), 1)
        self.assertIn("out_of_scope_message", errors[0])

    def test_missing_fields_request_over_limit_is_flagged(self):
        instance = {"missing_fields_request": "あ" * (LINE_TEXT_MESSAGE_CHAR_LIMIT + 1)}
        errors = check_message_length_within_line_limit(instance)
        self.assertEqual(len(errors), 1)
        self.assertIn("missing_fields_request", errors[0])

    def test_subscription_procedure_notice_body_over_limit_is_flagged(self):
        instance = {
            "subscription_procedure_notice": {"body": "あ" * (LINE_TEXT_MESSAGE_CHAR_LIMIT + 1)}
        }
        errors = check_message_length_within_line_limit(instance)
        self.assertEqual(len(errors), 1)
        self.assertIn("subscription_procedure_notice.body", errors[0])

    def test_checkout_notice_body_over_limit_is_flagged(self):
        instance = {"checkout_notice": {"body": "あ" * (LINE_TEXT_MESSAGE_CHAR_LIMIT + 1)}}
        errors = check_message_length_within_line_limit(instance)
        self.assertEqual(len(errors), 1)
        self.assertIn("checkout_notice.body", errors[0])

    def test_four_new_fields_within_limit_are_not_flagged(self):
        instance = {
            "out_of_scope_message": "ご依頼内容からは判断できませんでした。",
            "missing_fields_request": "作業日が分かりませんでした。",
            "subscription_procedure_notice": {"body": "解約方法のご案内です。"},
            "checkout_notice": {"body": "プランのご案内です。"},
        }
        self.assertEqual(check_message_length_within_line_limit(instance), [])


class SoftLengthThresholdForMonitoringTest(unittest.TestCase):
    """character-limit-fallback-design.md「残課題」(ソフト閾値)対応・フェーズ439。
    check_soft_length_threshold_for_monitoring()はrun_all_checks()のerrorsには混ざらない
    観測専用の戻り値であることを確認する。
    """

    def test_bodies_within_soft_threshold_are_not_flagged(self):
        instance = {
            "completion_report": {"body": "あ" * LINE_TEXT_MESSAGE_SOFT_LENGTH_THRESHOLD},
            "care_guide": {"body": "フィルターは月1回を目安にお手入れください。"},
        }
        self.assertEqual(check_soft_length_threshold_for_monitoring(instance), [])

    def test_completion_report_body_over_soft_threshold_is_flagged(self):
        length = LINE_TEXT_MESSAGE_SOFT_LENGTH_THRESHOLD + 1
        instance = {
            "completion_report": {"body": "あ" * length},
            "care_guide": {"body": ""},
        }
        exceeded = check_soft_length_threshold_for_monitoring(instance)
        self.assertEqual(exceeded, [("completion_report.body", length)])

    def test_care_guide_body_over_soft_threshold_is_flagged(self):
        length = LINE_TEXT_MESSAGE_SOFT_LENGTH_THRESHOLD + 1
        instance = {
            "completion_report": {"body": ""},
            "care_guide": {"body": "い" * length},
        }
        exceeded = check_soft_length_threshold_for_monitoring(instance)
        self.assertEqual(exceeded, [("care_guide.body", length)])

    def test_over_soft_threshold_but_under_hard_limit_is_not_a_blocking_error(self):
        # ハード上限未満・ソフト閾値超過の本文は、check_message_length_within_line_limit()
        # (errorsに混ざりブロッキングする側)では検出されない(送信は通常通り行われる)。
        length = LINE_TEXT_MESSAGE_SOFT_LENGTH_THRESHOLD + 1
        self.assertLess(length, LINE_TEXT_MESSAGE_CHAR_LIMIT)
        instance = {
            "completion_report": {"body": "あ" * length},
            "care_guide": {"body": ""},
        }
        self.assertEqual(check_message_length_within_line_limit(instance), [])
        self.assertEqual(len(check_soft_length_threshold_for_monitoring(instance)), 1)

    def test_missing_sections_are_skipped(self):
        self.assertEqual(check_soft_length_threshold_for_monitoring({}), [])

    def test_out_of_scope_message_is_not_in_scope(self):
        # out_of_scope_message等の4フィールドはcheck_message_length_within_line_limit()
        # (ハード上限)の対象だが、ソフト閾値監視は依頼者へ直接転送される2フィールド
        # (completion_report.body・care_guide.body)のみを対象とする(本ファイル冒頭docstring
        # 参照、「通常想定を超える長さ」という課題自体がこの2フィールドの誤送信事故リスクに
        # 由来するため)。
        instance = {
            "out_of_scope_message": "あ" * (LINE_TEXT_MESSAGE_SOFT_LENGTH_THRESHOLD + 1)
        }
        self.assertEqual(check_soft_length_threshold_for_monitoring(instance), [])


class ThirdPartyNameLeakTest(unittest.TestCase):
    """厳守事項10(third-party-personal-info-inclusion-handling-design.md 4節、
    フェーズ270)準拠チェック。kura-pashaのThirdPartyNameLeakTestと同じ構成だが、
    本ventureはcompletion_report(出力1)自体が受け手へ転送される前提のため、
    completion_report.bodyへの漏れも検出対象とする点が異なる。"""

    def test_name_leak_in_completion_report_is_flagged(self):
        instance = {
            "completion_report": {
                "third_party_names": ["田中花子"],
                "body": "田中花子様立会いのもと分解洗浄を実施しました。",
            },
            "care_guide": {"body": "フィルターは月1回を目安にお手入れください。"},
        }
        errors = check_no_third_party_name_leak_in_customer_facing_notices(instance)
        self.assertEqual(len(errors), 1)
        self.assertIn("completion_report.body", errors[0])

    def test_name_leak_in_care_guide_is_flagged(self):
        instance = {
            "completion_report": {
                "third_party_names": ["田中花子"],
                "body": "分解洗浄を実施しました。",
            },
            "care_guide": {"body": "田中花子様にもお伝えください。"},
        }
        errors = check_no_third_party_name_leak_in_customer_facing_notices(instance)
        self.assertEqual(len(errors), 1)
        self.assertIn("care_guide.body", errors[0])

    def test_generalized_wording_is_not_flagged(self):
        instance = {
            "completion_report": {
                "third_party_names": ["田中花子"],
                "body": "ご家族の方立会いのもと分解洗浄を実施しました。",
            },
            "care_guide": {"body": "フィルターは月1回を目安にお手入れください。"},
        }
        self.assertEqual(check_no_third_party_name_leak_in_customer_facing_notices(instance), [])

    def test_empty_names_list_is_not_flagged(self):
        instance = {
            "completion_report": {"third_party_names": [], "body": "分解洗浄を実施しました。"},
            "care_guide": {"body": "お手入れ案内です。"},
        }
        self.assertEqual(check_no_third_party_name_leak_in_customer_facing_notices(instance), [])

    def test_missing_field_is_treated_as_empty(self):
        instance = {
            "completion_report": {"body": "分解洗浄を実施しました。"},
            "care_guide": {"body": "お手入れ案内です。"},
        }
        self.assertEqual(check_no_third_party_name_leak_in_customer_facing_notices(instance), [])

    def test_no_completion_report_is_skipped(self):
        instance = {"completion_report": None, "care_guide": {"body": "田中花子様"}}
        self.assertEqual(check_no_third_party_name_leak_in_customer_facing_notices(instance), [])


class NoEmojiAnywhereTest(unittest.TestCase):
    def test_emoji_in_completion_report_body_is_flagged(self):
        instance = {
            "completion_report": {"body": "分解洗浄が完了しました😊ありがとうございました。"},
            "care_guide": {"body": "フィルターは月1回程度お手入れください。"},
        }
        errors = check_no_emoji_anywhere(instance)
        self.assertEqual(len(errors), 1)
        self.assertIn("completion_report.body", errors[0])

    def test_emoji_in_care_guide_body_is_flagged(self):
        instance = {
            "completion_report": {"body": "分解洗浄が完了しました。"},
            "care_guide": {"body": "フィルターは月1回程度お手入れください✨。"},
        }
        errors = check_no_emoji_anywhere(instance)
        self.assertEqual(len(errors), 1)
        self.assertIn("care_guide.body", errors[0])

    def test_emoji_in_out_of_scope_message_is_flagged(self):
        instance = {"out_of_scope_message": "恐れ入りますが、そのご質問にはお答えできません🙏。"}
        errors = check_no_emoji_anywhere(instance)
        self.assertEqual(len(errors), 1)
        self.assertIn("out_of_scope_message", errors[0])

    def test_no_emoji_passes(self):
        instance = {
            "completion_report": {"body": "分解洗浄が完了しました。"},
            "care_guide": {"body": "フィルターは月1回程度お手入れください。"},
        }
        self.assertEqual(check_no_emoji_anywhere(instance), [])


class NoHeadingBracketsAnywhereTest(unittest.TestCase):
    def test_heading_brackets_in_completion_report_body_is_flagged(self):
        instance = {
            "completion_report": {"body": "【作業報告】分解洗浄が完了しました。"},
            "care_guide": {"body": "フィルターは月1回程度お手入れください。"},
        }
        errors = check_no_heading_brackets_anywhere(instance)
        self.assertEqual(len(errors), 1)
        self.assertIn("completion_report.body", errors[0])

    def test_heading_brackets_in_care_guide_body_is_flagged(self):
        instance = {
            "completion_report": {"body": "分解洗浄が完了しました。"},
            "care_guide": {"body": "【お手入れ案内】フィルターは月1回程度お手入れください。"},
        }
        errors = check_no_heading_brackets_anywhere(instance)
        self.assertEqual(len(errors), 1)
        self.assertIn("care_guide.body", errors[0])

    def test_heading_brackets_in_out_of_scope_message_is_flagged(self):
        instance = {"out_of_scope_message": "【ご案内】そのご質問にはお答えできません。"}
        errors = check_no_heading_brackets_anywhere(instance)
        self.assertEqual(len(errors), 1)
        self.assertIn("out_of_scope_message", errors[0])

    def test_no_heading_brackets_passes(self):
        instance = {
            "completion_report": {"body": "分解洗浄が完了しました。"},
            "care_guide": {"body": "フィルターは月1回程度お手入れください。"},
        }
        self.assertEqual(check_no_heading_brackets_anywhere(instance), [])


class RunAllChecksTest(unittest.TestCase):
    def test_multiple_violations_are_all_collected(self):
        instance = copy.deepcopy(TEST_CASES["G1_basic"])
        instance["completion_report"]["body"] = "冷媒を点検したところ異常なしでした。"
        instance["care_guide"]["next_recommended_date_is_estimate"] = True
        errors = run_all_checks(instance)
        self.assertGreaterEqual(len(errors), 2)


if __name__ == "__main__":
    unittest.main()
