#!/usr/bin/env python3
"""
inquiry-handling-design.md(フェーズ15・4節)の残課題「問い合わせWebフォーム1画面・
Firestore `inquiry`コレクションへの書き込み自体の実装」(フェーズ87次回候補(2))に対応する。

位置づけ:
- inquiry_intake.py(フェーズ85)はFirestoreから読み出した`InquiryRecord`を受け取って
  返信方針を判定する「判定ロジック」であり、Webフォーム送信の生ペイロードをどう受け取り
  どう検証するかは対象外のままだった(同モジュールdocstring参照)。本モジュールは
  form_submission_intake.py(フェーズ2)と同じ位置づけで、そのフォーム受信側(入力検証・
  `inquiry/{inquiry_id}`ドキュメント組み立て)のみを担う。
- inquiry-handling-design.md 2節のフィールド定義(`draft_id`・`customer_email`・
  `category`・`detail`・`status`・`created_at`)に対応するドキュメントを組み立てるが、
  実Firestoreへの書き込み(`inquiry`コレクションへの実際のadd())・実タイムスタンプ取得は
  実GCP/Firestore作成(pending-approval.md記載)後の結線課題として残し、本モジュールは
  実クラウド接続なしで検証可能な「ペイロード→ドキュメント」変換のみを行う
  (form_submission_intake.handle_form_submissionと同じ「骨格」の考え方)。
- `category`はinquiry-handling-design.md 2節の4区分(メール未着/再送希望/返金希望/その他)
  に限定し、未知の値はinquiry_intake.build_inquiry_responseと同様にエラーとして拒否する
  (安全側: 想定外の区分をそのまま保存してしまうと3-1節の固定文言判定が効かなくなるため)。
- `created_at`は呼び出し側(実装時はCloud Run functionsのHTTPSトリガー)が渡す現在時刻の
  注入を前提とし、本モジュール自体は時刻取得を行わない(テスト容易性のため、
  他venture共通の「時刻はDI」方針を踏襲)。

設計の参照元: inquiry-handling-design.md(フェーズ15・2節・4節)、
prototype/inquiry_intake.py(フェーズ85)、prototype/form_submission_intake.py(フェーズ2)、
inquiry-response-drafting-wiring-design.md(フェーズ189・2節・3節、フェーズ190で実コード化)

フェーズ190追記:
- `handle_inquiry_form_submission()`に`draft_store`・`base_url`を追加した(いずれも省略可、
  既定`None`)。`draft_store`を渡した場合のみ、受付と同じ処理内で`inquiry_intake.
  build_inquiry_response()`を呼び、その戻り値(`response_type`・`customer_reply`・
  `owner_summary`・`requires_owner_action`)を`inquiry`ドキュメントへ埋め込む
  (inquiry-response-drafting-wiring-design.md 2.1節の方針)。`draft_store`省略時(既定)は
  従来どおりドキュメントに下書き関連フィールドを含めない(既存呼び出し元・既存テストへの
  後方互換を優先し、他venture共通の「フラグ・依存未設定時は新しい経路を通らない」方針を
  本モジュールでも踏襲した。design.md自体は`draft_store`を必須引数として想定していたが、
  本フェーズでは`idempotency_store`・`now`と同じ「省略可・既定で旧動作」のDI方式に
  揃えた)。
- `draft_store`を渡したが重複検知(同一`idempotency_key`での再送)により`document`が
  `None`になる場合は、`draft_store.get()`自体を呼ばない(2.4節の既存方針どおり、
  重複時は下書き生成も実行しない)。

フェーズ192追記:
- フェーズ191で発見された型不一致(inquiry-response-drafting-wiring-design.md 7節)に
  対応するため、`inquiry_intake.summarize_generated_output()`(フェーズ192新規追加)を
  使って`draft.generated_output`(dict)を`generation_result_text`(str)へ変換してから
  `build_inquiry_response()`へ渡すようにした。`draft_exists`が`False`(下書き未発見・TTL
  失効後等)の場合は`summarize_generated_output(None)`が呼ばれ`None`を返すため、従来どおり
  `build_inquiry_response`側の「未取得」フォールバック文言が使われる。

フェーズ213追記:
- フェーズ212(landing-page/inquiry.html)でフロントエンドJSのみ実装していた
  「category=='返金希望'の場合はdetail必須」をバックエンド側(本モジュール)にも実装した
  (フロントJSのみに依存しない設計が必要、というフェーズ212次回候補(1)に対応)。
  `find_missing_required_fields()`がcategory=="返金希望"かつdetailが未入力の場合のみ
  `"detail"`を欠落項目へ追加する(他3区分ではdetailは従来どおり任意)。`REQUIRED_FORM_FIELDS`
  自体(固定3項目)は変更していない。
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable, Optional

from customer_email_matching import normalize_customer_email
from inquiry_intake import (
    INQUIRY_CATEGORIES,
    InquiryRecord,
    build_inquiry_response,
    summarize_generated_output,
)

# inquiry-handling-design.md 2節: draft_id・customer_email・categoryの3項目は常に必須
# (detailは自由記述のため原則未入力を許容するが、category=="返金希望"の場合のみ
# フェーズ213でバックエンド側も必須化する。フロントエンド側〈フェーズ212、
# landing-page/inquiry.htmlのupdateSubmitState〉と対称の最終防御)。
REQUIRED_FORM_FIELDS = ("draft_id", "customer_email", "category")

# category=="返金希望"のときのみdetailも必須とする(フェーズ213)。
CATEGORY_REQUIRING_DETAIL = "返金希望"

FIELD_LABELS = {
    "draft_id": "お申込み時の受付番号(draft_id)",
    "customer_email": "ご連絡先メールアドレス",
    "category": "お問い合わせ区分",
    "detail": "生成結果のどの点が期待と異なったかの詳細(返金希望の場合は必須)",
}


@dataclass(frozen=True)
class InquiryFormInput:
    """Webフォーム送信の生入力(inquiry-handling-design.md 2節)。
    いずれも未入力はNoneで表す(parse_inquiry_form_payloadが空文字を正規化する)。"""

    draft_id: Optional[str] = None
    customer_email: Optional[str] = None
    category: Optional[str] = None
    detail: Optional[str] = None


def parse_inquiry_form_payload(raw_payload: dict) -> InquiryFormInput:
    """Webフォーム送信の生ペイロード(dict)をInquiryFormInputへ変換する。
    form_submission_intake.parse_form_payloadと同様、空文字・空白のみは未入力として扱う。"""

    def _clean(value: object) -> Optional[str]:
        if not isinstance(value, str):
            return None
        stripped = value.strip()
        return stripped if stripped else None

    return InquiryFormInput(
        draft_id=_clean(raw_payload.get("draft_id")),
        customer_email=_clean(raw_payload.get("customer_email")),
        category=_clean(raw_payload.get("category")),
        detail=_clean(raw_payload.get("detail")),
    )


def find_missing_required_fields(form: InquiryFormInput) -> list[str]:
    """REQUIRED_FORM_FIELDSのうち欠落している項目名を入力順に返す。
    category=="返金希望"の場合は、detailが未入力なら末尾に"detail"も追加する
    (フェーズ213、フロントエンドのcategory依存必須化と対称のバックエンド側最終防御)。
    欠落なしなら空リスト。"""

    missing = []
    for field in REQUIRED_FORM_FIELDS:
        if getattr(form, field) is None:
            missing.append(field)
    if form.category == CATEGORY_REQUIRING_DETAIL and form.detail is None:
        missing.append("detail")
    return missing


def build_missing_fields_message(missing_fields: list[str]) -> str:
    """欠落項目がある場合に画面へ表示する案内文(固定文言、AIは介さない)。
    form_submission_intake.build_insufficient_input_responseと同様、欠落項目の列挙のみ
    行い、推測で埋めない。"""

    if not missing_fields:
        raise ValueError("build_missing_fields_message requires at least one missing field")
    labels = "・".join(FIELD_LABELS[field] for field in missing_fields)
    return f"{labels}が未入力です。入力のうえ再度送信してください。"


def build_inquiry_document(
    form: InquiryFormInput, created_at: str, *, response: Optional[dict] = None
) -> dict:
    """検証済みのInquiryFormInputから、inquiry-handling-design.md 2節の
    `inquiry/{inquiry_id}`ドキュメント相当のdictを組み立てる。

    引数:
    - created_at: 呼び出し側が注入する受付時刻(本モジュールは時刻取得を行わない)。
    - response: `inquiry_intake.build_inquiry_response()`の戻り値(フェーズ190、
      inquiry-response-drafting-wiring-design.md 2.1節)。省略時(既定)はドキュメントに
      下書き関連フィールドを含めない(後方互換)。渡した場合、`response_type`・
      `customer_reply`・`owner_summary`・`requires_owner_action`の4フィールドを
      そのままマージする。

    必須項目の欠落・categoryが4区分外の場合はValueErrorを送出する(呼び出し側は
    find_missing_required_fieldsで事前にチェックした上で呼ぶ想定)。
    実際のFirestore `inquiry`コレクションへのadd()は本モジュールの対象外。
    """

    missing = find_missing_required_fields(form)
    if missing:
        raise ValueError(f"missing required fields: {missing}")
    if form.category not in INQUIRY_CATEGORIES:
        raise ValueError(f"unknown inquiry category: {form.category}")

    # stripe_webhook.handle_checkout_session_completed(フェーズ198)と対称に、
    # customer-email-normalization-design.md(フェーズ56)の正規化をこの書き込み時点で
    # 適用する(両経路とも書き込み前に正規化しておくことで、draft-id-last4-collision-
    # design.md 4節のオーナー手動照合〈GCPコンソールの生の等価フィルタ〉がそのまま
    # 成立するようにする)。find_missing_required_fieldsで必須項目チェック済みのため
    # form.customer_emailはこの時点でNoneではない。
    normalized_customer_email = normalize_customer_email(form.customer_email)
    document = {
        "draft_id": form.draft_id,
        "customer_email": normalized_customer_email or form.customer_email,
        "category": form.category,
        "detail": form.detail,
        "status": "received",
        "created_at": created_at,
        "resolved_at": None,
    }
    if response is not None:
        document["response_type"] = response["response_type"]
        document["customer_reply"] = response["customer_reply"]
        document["owner_summary"] = response["owner_summary"]
        document["requires_owner_action"] = response["requires_owner_action"]
    return document


def _default_inquiry_id_factory() -> str:
    # checkout_session_creation._default_draft_id_factory(フェーズ53)と同じUUID4方式。
    # inquiry_idは`inquiry/{inquiry_id}`のドキュメントIDであり、ドキュメント内の
    # `draft_id`フィールド(問い合わせ対象の受付番号)とは別物。
    return str(uuid.uuid4())


def handle_inquiry_form_submission(
    raw_payload: dict,
    created_at: str,
    *,
    idempotency_store=None,
    now: Optional[datetime] = None,
    inquiry_id_factory: Callable[[], str] = _default_inquiry_id_factory,
    draft_store=None,
    base_url: Optional[str] = None,
) -> dict:
    """Webフォーム送信の受信処理エントリーポイント(骨格)。
    form_submission_intake.handle_form_submission・checkout_session_creation.
    create_checkout_session_for_event_memo(フェーズ107)と対になる、問い合わせフォーム側の入口。

    `draft_store`(`stripe_webhook.OneTimeDraftStoreProtocol`相当、省略可、フェーズ190・
    inquiry-response-drafting-wiring-design.md 2節)を渡した場合、`inquiry_intake.
    build_inquiry_response()`を呼んで下書き(`response_type`・`customer_reply`・
    `owner_summary`・`requires_owner_action`)を組み立て、`document`へ埋め込む。
    `draft_exists`は`draft_store.get(form.draft_id)`がNoneでないかで判定し、Noneでない
    場合のみ`result_page_url`(`{base_url}/result/{form.draft_id}`)を渡す(design 2.2節)。
    `generation_result_text`は`inquiry_intake.summarize_generated_output(draft.
    generated_output)`で組み立てる(フェーズ192、design 7節)。`draft_exists`が`False`の
    場合はNoneを渡す(summarize_generated_output(None)がNoneを返すため)。
    `draft_store`省略時(既定)はドキュメントに下書き関連フィールドを含めない(後方互換)。

    `idempotency_store`(idempotency_key_index_store.IdempotencyKeyIndexStoreProtocol相当、
    省略可)を渡した場合、`raw_payload["idempotency_key"]`をキーに`collection="inquiry"`で
    `reserve_or_get()`を呼ぶ(フェーズ107の`one_time_draft`側と同型の衝突検知)。同一
    `idempotency_key`での再送(二重クリック・ネットワーク再試行等)が検知された場合は
    既存の`inquiry_id`を返し、`document`はNoneとする(=呼び出し側はFirestoreへの
    add()を行わない。先行リクエストが既に同内容で書き込み済みのため)。`idempotency_store`
    省略時・`idempotency_key`未送信時は従来どおり常に新規`inquiry_id`を発行する(後方互換)。
    `now`はidempotency_key_index側の`created_at`(datetime型、design.md 3節)用の受付時刻で、
    ドキュメント本体の`created_at`(呼び出し側がフォーマット済みの文字列で渡す引数、既存どおり)
    とは別物(フェーズ107のcheckout_session_creation.resolved_nowと同じ役割分担)。
    `idempotency_store`利用時に省略した場合は`datetime.now(timezone.utc)`を用いる。

    戻り値は次のいずれか:
    - 欠落項目がある場合: {"status": "missing_fields", "message": <案内文>}
      (この場合、呼び出し側はFirestoreへの書き込みを行わない)
    - 欠落なしの場合: {"status": "accepted", "inquiry_id": <str>,
      "document": <build_inquiry_documentの戻り値> または None(重複検知時)}
      (呼び出し側はdocumentがNoneでない場合のみ、`inquiry/{inquiry_id}`へadd()する想定。
      本モジュール自体はFirestore接続を行わない)
    """

    form = parse_inquiry_form_payload(raw_payload)
    missing = find_missing_required_fields(form)
    if missing:
        return {"status": "missing_fields", "message": build_missing_fields_message(missing)}

    candidate_inquiry_id = inquiry_id_factory()
    idempotency_key = raw_payload.get("idempotency_key")
    inquiry_id = candidate_inquiry_id
    if idempotency_store is not None and idempotency_key:
        resolved_now = now if now is not None else datetime.now(timezone.utc)
        inquiry_id = idempotency_store.reserve_or_get(
            idempotency_key,
            collection="inquiry",
            document_id=candidate_inquiry_id,
            created_at=resolved_now,
        )

    if inquiry_id != candidate_inquiry_id:
        # 既存のidempotency_keyが既にinquiry_idを確保済み(フェーズ107の
        # draft_id != candidate_draft_idと同型)。先行リクエストが同内容で書き込み済み
        # のはずなので、今回はドキュメントを再構築せずdocument=Noneを返す
        # (draft_store.get()も呼ばない。重複時は下書き生成自体を実行しない)。
        return {"status": "accepted", "inquiry_id": inquiry_id, "document": None}

    response = None
    if draft_store is not None:
        draft = draft_store.get(form.draft_id)
        draft_exists = draft is not None
        result_page_url = f"{base_url}/result/{form.draft_id}" if draft_exists else None
        generation_result_text = summarize_generated_output(
            draft.generated_output if draft_exists else None
        )
        response = build_inquiry_response(
            InquiryRecord(draft_id=form.draft_id, category=form.category, detail=form.detail),
            draft_exists,
            result_page_url,
            generation_result_text,
        )

    document = build_inquiry_document(form, created_at, response=response)
    return {"status": "accepted", "inquiry_id": inquiry_id, "document": document}
