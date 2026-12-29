"""prompt_context_builder.pyのテスト(フェーズ436新規)。

文字列組み立てのみを検証し、実LLM API・実ネットワーク接続は一切行わない。
"""

import unittest

from prompt_context_builder import (
    build_closure_period_prompt_context,
    build_closure_period_registration_confirmation_context_block,
    build_existing_closure_period_context_block,
    build_reference_date_context_block,
)


class BuildReferenceDateContextBlockTest(unittest.TestCase):
    def test_includes_value_when_provided(self):
        block = build_reference_date_context_block("2026-12-29")
        self.assertIn("【コンテキスト: reference_date】", block)
        self.assertIn("`2026-12-29`(ISO 8601形式`YYYY-MM-DD`)", block)
        self.assertNotIn("渡されていません", block)

    def test_falls_back_to_explicit_not_provided_text_when_none(self):
        block = build_reference_date_context_block(None)
        self.assertIn("【コンテキスト: reference_date】", block)
        self.assertIn("本メッセージの受信日は渡されていません。", block)

    def test_item4_safe_fallback_instruction_always_present(self):
        with_value = build_reference_date_context_block("2026-12-29")
        without_value = build_reference_date_context_block(None)
        for block in (with_value, without_value):
            self.assertIn("安全側フォールバック", block)
            self.assertIn("closure_period_registration_unclear", block)


class BuildExistingClosurePeriodContextBlockTest(unittest.TestCase):
    def test_unset_case_states_no_existing_period(self):
        block = build_existing_closure_period_context_block(None, None)
        self.assertIn("【コンテキスト: existing_closure_period】", block)
        self.assertIn("本workshopに現在設定済みの休業期間はありません。", block)

    def test_set_case_embeds_actual_dates_in_both_prose_and_pattern2(self):
        block = build_existing_closure_period_context_block("2026-12-29", "2027-01-05")
        self.assertIn("`2026-12-29`〜`2027-01-05`です。", block)
        self.assertIn("現在、2026-12-29から2027-01-05まで休業期間として登録されています", block)

    def test_both_patterns_present_regardless_of_input(self):
        for start, end in [(None, None), ("2026-12-29", "2027-01-05")]:
            block = build_existing_closure_period_context_block(start, end)
            self.assertIn("休業期間として登録します。よろしいですか?", block)
            self.assertIn("休業期間として登録されています。新しい期間", block)


class BuildClosurePeriodRegistrationConfirmationContextBlockTest(unittest.TestCase):
    def test_no_existing_period_embeds_candidate_dates_in_confirmed_body_example(self):
        block = build_closure_period_registration_confirmation_context_block(
            "2026-12-29", "2027-01-05", None, None
        )
        self.assertIn("【コンテキスト: closure_period_registration_confirmation】", block)
        self.assertIn("候補: `2026-12-29`〜`2027-01-05`", block)
        self.assertIn("既存の`closure_period`: 未設定(null)", block)
        self.assertIn("「`2026-12-29`から`2027-01-05`まで休業期間として登録しました」", block)

    def test_existing_period_embeds_both_existing_and_candidate_in_overwrite_body_example(self):
        block = build_closure_period_registration_confirmation_context_block(
            "2026-12-29", "2027-01-05", "2026-08-01", "2026-08-10"
        )
        self.assertIn("既存の`closure_period`: `2026-08-01`〜`2026-08-10`", block)
        self.assertIn(
            "「休業期間を`2026-08-01`から`2026-08-10`まで"
            "から、`2026-12-29`から`2027-01-05`まで"
            "に変更しました」",
            block,
        )

    def test_candidate_none_falls_back_to_placeholder_without_crashing(self):
        block = build_closure_period_registration_confirmation_context_block(
            None, None, None, None
        )
        self.assertIn("候補: 渡されていません", block)
        self.assertIn("`{候補開始日}`から`{候補終了日}`まで休業期間として登録しました", block)

    def test_all_three_kinds_present_regardless_of_input(self):
        for args in [
            ("2026-12-29", "2027-01-05", None, None),
            ("2026-12-29", "2027-01-05", "2026-08-01", "2026-08-10"),
        ]:
            block = build_closure_period_registration_confirmation_context_block(*args)
            self.assertIn("kind=closure_period_registration_confirmed", block)
            self.assertIn("kind=closure_period_registration_cancelled", block)
            self.assertIn("kind=closure_period_registration_reconfirm_unclear", block)


class BuildClosurePeriodPromptContextTest(unittest.TestCase):
    def test_combines_both_blocks_in_fixed_order(self):
        combined = build_closure_period_prompt_context(
            reference_date="2026-12-29",
            existing_closure_period_start_date=None,
            existing_closure_period_end_date=None,
        )
        ref_index = combined.index("【コンテキスト: reference_date】")
        existing_index = combined.index("【コンテキスト: existing_closure_period】")
        self.assertLess(ref_index, existing_index)

    def test_all_none_still_produces_both_safe_fallback_blocks(self):
        combined = build_closure_period_prompt_context(None, None, None)
        self.assertIn("本メッセージの受信日は渡されていません。", combined)
        self.assertIn("本workshopに現在設定済みの休業期間はありません。", combined)


if __name__ == "__main__":
    unittest.main()
