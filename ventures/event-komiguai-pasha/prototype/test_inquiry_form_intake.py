#!/usr/bin/env python3
"""inquiry_form_intake.pyの机上テスト(実Firestore接続なし)。
python3 -m unittest discover -s ventures/event-komiguai-pasha/prototype -p "test_*.py"
から実行される想定(他venture/prototypeディレクトリと同じ発見方式)。
"""

import unittest
from datetime import datetime, timezone

from idempotency_key_index_store import InMemoryIdempotencyKeyIndexStore
from inquiry_form_intake import (
    InquiryFormInput,
    build_inquiry_document,
    build_missing_fields_message,
    find_missing_required_fields,
    handle_inquiry_form_submission,
    parse_inquiry_form_payload,
)
from stripe_webhook import InMemoryOneTimeDraftStore


class ParseInquiryFormPayloadTest(unittest.TestCase):
    def test_strips_and_treats_blank_as_missing(self):
        form = parse_inquiry_form_payload(
            {
                "draft_id": "  abc123  ",
                "customer_email": "",
                "category": "   ",
                "detail": None,
            }
        )
        self.assertEqual(form.draft_id, "abc123")
        self.assertIsNone(form.customer_email)
        self.assertIsNone(form.category)
        self.assertIsNone(form.detail)

    def test_non_string_values_are_treated_as_missing(self):
        form = parse_inquiry_form_payload({"draft_id": 12345})
        self.assertIsNone(form.draft_id)


class FindMissingRequiredFieldsTest(unittest.TestCase):
    def test_all_present_returns_empty(self):
        form = InquiryFormInput(
            draft_id="abc123", customer_email="a@example.com", category="再送希望"
        )
        self.assertEqual(find_missing_required_fields(form), [])

    def test_missing_multiple_fields_keeps_required_order(self):
        form = InquiryFormInput(category="再送希望")
        self.assertEqual(
            find_missing_required_fields(form), ["draft_id", "customer_email"]
        )

    def test_refund_request_without_detail_is_missing(self):
        # フェーズ213: category=="返金希望"の場合のみdetailも必須(バックエンド側最終防御)。
        form = InquiryFormInput(
            draft_id="abc123", customer_email="a@example.com", category="返金希望"
        )
        self.assertEqual(find_missing_required_fields(form), ["detail"])

    def test_refund_request_with_detail_returns_empty(self):
        form = InquiryFormInput(
            draft_id="abc123",
            customer_email="a@example.com",
            category="返金希望",
            detail="生成結果が期待と異なっていた",
        )
        self.assertEqual(find_missing_required_fields(form), [])

    def test_non_refund_categories_do_not_require_detail(self):
        # 他3区分(メール未着/再送希望/その他)はdetail未入力でも欠落扱いにしない(従来どおり)。
        for category in ("メール未着", "再送希望", "その他"):
            with self.subTest(category=category):
                form = InquiryFormInput(
                    draft_id="abc123", customer_email="a@example.com", category=category
                )
                self.assertEqual(find_missing_required_fields(form), [])


class BuildMissingFieldsMessageTest(unittest.TestCase):
    def test_raises_when_nothing_missing(self):
        with self.assertRaises(ValueError):
            build_missing_fields_message([])

    def test_lists_labels_for_missing_fields(self):
        message = build_missing_fields_message(["draft_id", "category"])
        self.assertIn("受付番号", message)
        self.assertIn("お問い合わせ区分", message)

    def test_lists_label_for_missing_detail(self):
        # フェーズ213: detailが欠落項目に含まれる場合も案内文に反映される。
        message = build_missing_fields_message(["detail"])
        self.assertIn("返金希望の場合は必須", message)


class BuildInquiryDocumentTest(unittest.TestCase):
    def test_builds_document_with_received_status(self):
        form = InquiryFormInput(
            draft_id="abc123",
            customer_email="a@example.com",
            category="メール未着",
            detail="迷惑メールフォルダにも見当たりません",
        )
        document = build_inquiry_document(form, created_at="2026-11-02T20:00:00Z")
        self.assertEqual(
            document,
            {
                "draft_id": "abc123",
                "customer_email": "a@example.com",
                "category": "メール未着",
                "detail": "迷惑メールフォルダにも見当たりません",
                "status": "received",
                "created_at": "2026-11-02T20:00:00Z",
                "resolved_at": None,
            },
        )

    def test_customer_email_is_normalized_before_storage(self):
        """フェーズ198: customer-email-normalization-design.md(フェーズ56)の正規化を
        書き込み前に適用したことで、問い合わせフォームの`customer_email`に大文字・前後
        空白・全角文字が混在していても、Firestoreへは正規化後の値のみが保存され、
        stripe_webhook.handle_checkout_session_completed側の正規化と対称になり、
        draft-id-last4-collision-design.md 4節のオーナー手動照合が機能することを確認する。"""
        form = InquiryFormInput(
            draft_id="abc123",
            customer_email="  Organizer@Example.com　",
            category="その他",
        )
        document = build_inquiry_document(form, created_at="2026-11-02T20:00:00Z")
        self.assertEqual(document["customer_email"], "organizer@example.com")

    def test_detail_may_be_none(self):
        form = InquiryFormInput(
            draft_id="abc123", customer_email="a@example.com", category="その他"
        )
        document = build_inquiry_document(form, created_at="2026-11-02T20:00:00Z")
        self.assertIsNone(document["detail"])

    def test_raises_on_missing_required_field(self):
        form = InquiryFormInput(draft_id="abc123", category="再送希望")
        with self.assertRaises(ValueError):
            build_inquiry_document(form, created_at="2026-11-02T20:00:00Z")

    def test_raises_on_unknown_category(self):
        form = InquiryFormInput(
            draft_id="abc123", customer_email="a@example.com", category="未定義区分"
        )
        with self.assertRaises(ValueError):
            build_inquiry_document(form, created_at="2026-11-02T20:00:00Z")

    def test_response_none_by_default_omits_draft_fields(self):
        # フェーズ190: draft_store省略時(既定)は後方互換のためresponse関連フィールドを
        # ドキュメントに含めない。
        form = InquiryFormInput(
            draft_id="abc123", customer_email="a@example.com", category="再送希望"
        )
        document = build_inquiry_document(form, created_at="2026-11-02T20:00:00Z")
        self.assertNotIn("response_type", document)
        self.assertNotIn("customer_reply", document)
        self.assertNotIn("owner_summary", document)
        self.assertNotIn("requires_owner_action", document)

    def test_response_fields_are_merged_when_given(self):
        # フェーズ190: inquiry-response-drafting-wiring-design.md 2.1節のとおり、
        # build_inquiry_response()の戻り値4フィールドをそのままマージする。
        form = InquiryFormInput(
            draft_id="abc123", customer_email="a@example.com", category="メール未着"
        )
        response = {
            "response_type": "resend_before_ttl",
            "customer_reply": "再送のご案内です。",
            "owner_summary": None,
            "requires_owner_action": "send_after_confirmation",
        }
        document = build_inquiry_document(
            form, created_at="2026-11-02T20:00:00Z", response=response
        )
        self.assertEqual(document["response_type"], "resend_before_ttl")
        self.assertEqual(document["customer_reply"], "再送のご案内です。")
        self.assertIsNone(document["owner_summary"])
        self.assertEqual(document["requires_owner_action"], "send_after_confirmation")


class HandleInquiryFormSubmissionTest(unittest.TestCase):
    def test_missing_fields_does_not_build_document(self):
        result = handle_inquiry_form_submission(
            {"category": "再送希望"}, created_at="2026-11-02T20:00:00Z"
        )
        self.assertEqual(result["status"], "missing_fields")
        self.assertNotIn("document", result)

    def test_refund_request_without_detail_is_rejected_as_missing_fields(self):
        # フェーズ213: category=="返金希望"でdetail未入力の場合、他3項目が揃っていても
        # missing_fieldsとして拒否されドキュメントは作られない(バックエンド側最終防御)。
        result = handle_inquiry_form_submission(
            {
                "draft_id": "abc123",
                "customer_email": "a@example.com",
                "category": "返金希望",
            },
            created_at="2026-11-02T20:00:00Z",
        )
        self.assertEqual(result["status"], "missing_fields")
        self.assertIn("返金希望の場合は必須", result["message"])
        self.assertNotIn("document", result)

    def test_accepted_returns_document(self):
        result = handle_inquiry_form_submission(
            {
                "draft_id": "abc123",
                "customer_email": "a@example.com",
                "category": "返金希望",
                "detail": "出力内容が期待と違いました",
            },
            created_at="2026-11-02T20:00:00Z",
        )
        self.assertEqual(result["status"], "accepted")
        self.assertEqual(result["document"]["status"], "received")
        self.assertEqual(result["document"]["category"], "返金希望")
        self.assertTrue(result["inquiry_id"])

    def test_accepted_without_idempotency_store_always_issues_new_inquiry_id(self):
        # idempotency_store省略時は後方互換動作(フェーズ107のone_time_draft側と同型)。
        ids = iter(["inquiry-id-1", "inquiry-id-2"])
        payload = {
            "draft_id": "abc123",
            "customer_email": "a@example.com",
            "category": "再送希望",
        }
        first = handle_inquiry_form_submission(
            payload, created_at="2026-11-02T20:00:00Z", inquiry_id_factory=lambda: next(ids)
        )
        second = handle_inquiry_form_submission(
            payload, created_at="2026-11-02T20:00:00Z", inquiry_id_factory=lambda: next(ids)
        )
        self.assertEqual(first["inquiry_id"], "inquiry-id-1")
        self.assertEqual(second["inquiry_id"], "inquiry-id-2")
        self.assertIsNotNone(first["document"])
        self.assertIsNotNone(second["document"])


class HandleInquiryFormSubmissionDraftStoreWiringTest(unittest.TestCase):
    """フェーズ190: inquiry-response-drafting-wiring-design.md 2節・3節の実コード化
    (draft_store・base_urlを渡した場合の下書き生成の配線)の確認。4類型を1件ずつ検証する。"""

    BASE_URL = "https://example.invalid"

    def test_type1_resend_before_ttl_embeds_customer_reply_with_result_page_url(self):
        draft_store = InMemoryOneTimeDraftStore()
        draft_store.create_draft("draft-1", event_memo={"capacity": "100人"})
        result = handle_inquiry_form_submission(
            {
                "draft_id": "draft-1",
                "customer_email": "a@example.com",
                "category": "メール未着",
            },
            created_at="2026-12-13T07:00:00Z",
            draft_store=draft_store,
            base_url=self.BASE_URL,
        )
        document = result["document"]
        self.assertEqual(document["response_type"], "resend_before_ttl")
        self.assertIn(f"{self.BASE_URL}/result/draft-1", document["customer_reply"])
        self.assertIsNone(document["owner_summary"])
        self.assertEqual(document["requires_owner_action"], "send_after_confirmation")

    def test_type2_resend_after_ttl_when_draft_not_found(self):
        draft_store = InMemoryOneTimeDraftStore()
        result = handle_inquiry_form_submission(
            {
                "draft_id": "draft-expired",
                "customer_email": "a@example.com",
                "category": "再送希望",
            },
            created_at="2026-12-13T07:00:00Z",
            draft_store=draft_store,
            base_url=self.BASE_URL,
        )
        document = result["document"]
        self.assertEqual(document["response_type"], "resend_after_ttl")
        self.assertIsNotNone(document["customer_reply"])
        self.assertEqual(document["requires_owner_action"], "send_after_confirmation")

    def test_type3_quality_refund_request_builds_owner_summary(self):
        draft_store = InMemoryOneTimeDraftStore()
        draft_store.create_draft("draft-2", event_memo={"capacity": "50人"})
        result = handle_inquiry_form_submission(
            {
                "draft_id": "draft-2",
                "customer_email": "a@example.com",
                "category": "返金希望",
                "detail": "出力内容が期待と違いました",
            },
            created_at="2026-12-13T07:00:00Z",
            draft_store=draft_store,
            base_url=self.BASE_URL,
        )
        document = result["document"]
        self.assertEqual(document["response_type"], "quality_refund_request")
        self.assertIsNone(document["customer_reply"])
        self.assertIn("draft-2", document["owner_summary"])
        self.assertEqual(document["requires_owner_action"], "owner_judgment_required")

    def test_type4_uncategorized_requires_manual_review(self):
        draft_store = InMemoryOneTimeDraftStore()
        result = handle_inquiry_form_submission(
            {
                "draft_id": "draft-3",
                "customer_email": "a@example.com",
                "category": "その他",
                "detail": "その他のお問い合わせです",
            },
            created_at="2026-12-13T07:00:00Z",
            draft_store=draft_store,
            base_url=self.BASE_URL,
        )
        document = result["document"]
        self.assertEqual(document["response_type"], "uncategorized")
        self.assertIsNone(document["customer_reply"])
        self.assertEqual(document["requires_owner_action"], "manual_review_required")

    def test_duplicate_idempotency_key_does_not_call_draft_store(self):
        # 2.4節: 重複検知時(document=None)はdraft_store.get()自体を呼ばない。
        class _ExplodingDraftStore:
            def get(self, draft_id):
                raise AssertionError("draft_store.get() must not be called on duplicate")

        idempotency_store = InMemoryIdempotencyKeyIndexStore()
        payload = {
            "draft_id": "draft-4",
            "customer_email": "a@example.com",
            "category": "再送希望",
            "idempotency_key": "idem-draft-wiring-1",
        }
        fixed_now = datetime(2026, 12, 13, 7, 0, 0, tzinfo=timezone.utc)
        # 1回目は重複ではないのでdraft_store.get()が呼ばれる想定(素のInMemory実装を使う)。
        handle_inquiry_form_submission(
            payload,
            created_at="2026-12-13T07:00:00Z",
            idempotency_store=idempotency_store,
            now=fixed_now,
            draft_store=InMemoryOneTimeDraftStore(),
            base_url=self.BASE_URL,
        )
        # 2回目(同一idempotency_key)は重複検知によりdocument=Noneとなるため、
        # draft_store.get()が呼ばれたら即座に失敗する_ExplodingDraftStoreを渡して確認する。
        second = handle_inquiry_form_submission(
            payload,
            created_at="2026-12-13T07:05:00Z",
            idempotency_store=idempotency_store,
            now=fixed_now,
            draft_store=_ExplodingDraftStore(),
            base_url=self.BASE_URL,
        )
        self.assertIsNone(second["document"])

    def test_type3_quality_refund_owner_summary_includes_generated_output_summary(self):
        # フェーズ192: generated_outputがあればsummarize_generated_output経由で
        # owner_summaryに要約が埋め込まれる(design 7節)。
        draft_store = InMemoryOneTimeDraftStore()
        draft_store.create_draft("draft-5", event_memo={"capacity": "200人"})
        draft_store.mark_generation_result(
            "draft-5",
            status="generated",
            output={
                "status": "generated",
                "checklist": [{"item": "入口確認", "highlighted": False}],
                "staffing_plan": {
                    "focus": "both",
                    "body": "入退場双方に配置する。",
                    "announcement_text": "分散入場にご協力ください。",
                },
                "notice_board_text": {
                    "body": "案内文案。",
                    "includes_road_use_permit_note": False,
                },
                "near_miss_record_template": {"fields": []},
                "fee_inquiry_note": None,
            },
        )
        result = handle_inquiry_form_submission(
            {
                "draft_id": "draft-5",
                "customer_email": "a@example.com",
                "category": "返金希望",
                "detail": "出力内容が期待と違いました",
            },
            created_at="2026-12-13T07:00:00Z",
            draft_store=draft_store,
            base_url=self.BASE_URL,
        )
        owner_summary = result["document"]["owner_summary"]
        self.assertIn("チェックリスト1件", owner_summary)
        self.assertIn("focus)=both", owner_summary)

    def test_type3_quality_refund_owner_summary_falls_back_when_draft_not_found(self):
        # draft_exists=Falseのときはsummarize_generated_output(None)によりNoneが渡され、
        # 既存の「未取得」フォールバック文言が使われる(後方互換、7節の留意点どおり)。
        draft_store = InMemoryOneTimeDraftStore()
        result = handle_inquiry_form_submission(
            {
                "draft_id": "draft-missing",
                "customer_email": "a@example.com",
                "category": "返金希望",
                "detail": "出力内容が期待と違いました",
            },
            created_at="2026-12-13T07:00:00Z",
            draft_store=draft_store,
            base_url=self.BASE_URL,
        )
        self.assertIn("未取得", result["document"]["owner_summary"])


class HandleInquiryFormSubmissionIdempotencyTest(unittest.TestCase):
    """フェーズ107(checkout_session_creation)と同型の衝突検知をinquiry側に結線したことの確認。"""

    def setUp(self):
        self.idempotency_store = InMemoryIdempotencyKeyIndexStore()
        self.fixed_now = datetime(2026, 11, 9, 23, 0, 0, tzinfo=timezone.utc)
        self.payload = {
            "draft_id": "abc123",
            "customer_email": "a@example.com",
            "category": "再送希望",
            "idempotency_key": "idem-inquiry-1",
        }

    def test_reserves_new_inquiry_id_when_first_seen(self):
        result = handle_inquiry_form_submission(
            self.payload,
            created_at="2026-11-09T23:00:00Z",
            idempotency_store=self.idempotency_store,
            now=self.fixed_now,
            inquiry_id_factory=lambda: "inquiry-id-1",
        )
        self.assertEqual(result["status"], "accepted")
        self.assertEqual(result["inquiry_id"], "inquiry-id-1")
        self.assertIsNotNone(result["document"])

    def test_reuses_existing_inquiry_id_without_document_on_resubmission(self):
        first = handle_inquiry_form_submission(
            self.payload,
            created_at="2026-11-09T23:00:00Z",
            idempotency_store=self.idempotency_store,
            now=self.fixed_now,
            inquiry_id_factory=lambda: "inquiry-id-1",
        )

        # 2回目の送信(同一idempotency_key、二重クリック・再試行を想定)。
        # inquiry_id_factory()が別の値を返しても、既存のinquiry_idが優先されること。
        second = handle_inquiry_form_submission(
            self.payload,
            created_at="2026-11-09T23:05:00Z",
            idempotency_store=self.idempotency_store,
            now=self.fixed_now,
            inquiry_id_factory=lambda: "inquiry-id-2",
        )

        self.assertEqual(second["status"], "accepted")
        self.assertEqual(second["inquiry_id"], first["inquiry_id"])
        # document=Noneとなり、呼び出し側は2回目のadd()を行わないこと
        # (先行リクエストが既に同内容で書き込み済みのため)。
        self.assertIsNone(second["document"])

    def test_missing_idempotency_key_always_issues_new_inquiry_id(self):
        payload_without_key = {
            "draft_id": "abc123",
            "customer_email": "a@example.com",
            "category": "再送希望",
        }
        ids = iter(["inquiry-id-1", "inquiry-id-2"])
        first = handle_inquiry_form_submission(
            payload_without_key,
            created_at="2026-11-09T23:00:00Z",
            idempotency_store=self.idempotency_store,
            now=self.fixed_now,
            inquiry_id_factory=lambda: next(ids),
        )
        second = handle_inquiry_form_submission(
            payload_without_key,
            created_at="2026-11-09T23:05:00Z",
            idempotency_store=self.idempotency_store,
            now=self.fixed_now,
            inquiry_id_factory=lambda: next(ids),
        )
        self.assertEqual(first["inquiry_id"], "inquiry-id-1")
        self.assertEqual(second["inquiry_id"], "inquiry-id-2")


if __name__ == "__main__":
    unittest.main()
