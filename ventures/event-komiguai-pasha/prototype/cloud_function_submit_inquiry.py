#!/usr/bin/env python3
"""
inquiry-form-http-entry-point-design.md(フェーズ109)4節で設計した、問い合わせフォームから
実際のPOSTリクエストを受け取る薄いCloud Functionsエントリポイント(`submit_inquiry`関数)。

位置づけ:
- `cloud_function_application_form_submission.py`(aircon-pasha)等と同じ「本体は依存注入で
  テスト可能、main(request)だけが実functions_frameworkリクエストオブジェクトを扱う薄い配線」
  構成を踏襲する。
- 実Firestore接続(`inquiry`コレクション・`idempotency_key_index`コレクション)は実GCPプロジェクト
  作成(pending-approval.md記載、オーナー承認待ち)後の課題のため、現時点では
  `get_submit_inquiry_runtime_dependencies()`が検証用のInMemory実装を返す。承認・実接続後は、
  この関数の中身を実Firestoreクライアントを返すように差し替えるだけで`main()`・
  `receive_inquiry_form_submission()`双方を変更せずに接続できる。
- 本venture(event-komiguai-pasha)の`submit_inquiry`はブラウザから直接呼ばれるHTTPSトリガー
  であり、aircon-pasha版のような共有シークレット検証は行わない(design 2節)。
- runtime-dependency-switching-design.md 3.4節・5節(フェーズ63・64で設計、本フェーズ(フェーズ
  188)で`collection`(`inquiry`書き込み、同節の「`inquiry_store`」に対応)分を実コード化。
  `cloud_function_submit_event_form.py`等他3関数と同じ命名規則・方針)。同節が合わせて言及する
  `draft_store`(`draft_id`参照時の存在確認読み込み)は、`receive_inquiry_form_submission()`
  (inquiry_form_http_entry.py)に`draft_store`引数自体が存在せず、類型1〜2の`one_time_draft`
  照会はinquiry-handling-design.mdフェーズ15・3節が示す通り受付後の返信下書き生成(オーナー
  確認後に実行する別フロー、未着手)側の処理であって`submit_inquiry`エントリポイント自体には
  組み込まれていないため、本フェーズの対象から除外する(3.4節の記載がこの点で先取りし過ぎていた
  ことの是正。次回候補に記載)。`idempotency_store`も同節で言及されておらず対象外のまま
  InMemory実装を維持する(3.2節が`event_id_store`を対象外と明記した整理と同様の扱い)。
- フェーズ190: inquiry-response-drafting-wiring-design.md 2節・3節を実コード化し、
  `draft_store`(`one_time_draft`、読み込みのみ)・`base_url`を依存に追加した。
  `cloud_function_get_result_page.py`の`draft_store`切り替えと同じ命名規則・方針
  (`EVENT_KOMIGUAI_PASHA_FIRESTORE_ENABLED`が"1"の場合のみ`FirestoreOneTimeDraftStore`、
  未設定時は`InMemoryOneTimeDraftStore`、クライアント構築失敗時は例外を再raise)。
  `base_url`は実ドメイン確定(実GCPプロジェクト作成、オーナー承認待ち)までの仮値として
  `cloud_function_submit_event_form.py`の`PLACEHOLDER_BASE_URL`と同じ値を用いる。

設計の参照元: inquiry-form-http-entry-point-design.md、
inquiry-response-drafting-wiring-design.md(フェーズ189)
"""

from __future__ import annotations

import logging
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from idempotency_key_index_store import InMemoryIdempotencyKeyIndexStore  # noqa: E402
from inquiry_collection_store import InMemoryInquiryCollection  # noqa: E402
from inquiry_form_http_entry import receive_inquiry_form_submission  # noqa: E402
from stripe_webhook import InMemoryOneTimeDraftStore  # noqa: E402

_logger = logging.getLogger(__name__)

FIRESTORE_ENABLED_ENV_VAR = "EVENT_KOMIGUAI_PASHA_FIRESTORE_ENABLED"

# cloud_function_submit_event_form.pyのPLACEHOLDER_BASE_URLと同じ仮値(フェーズ190)。
# 実ドメイン確定(実GCPプロジェクト作成、オーナー承認待ち)まではこの仮値を使う。
PLACEHOLDER_BASE_URL = "https://example.invalid"


def _firestore_enabled() -> bool:
    return os.environ.get(FIRESTORE_ENABLED_ENV_VAR) == "1"


def get_submit_inquiry_runtime_dependencies() -> dict:
    """main()が使う依存の既定値を組み立てる(他Cloud Functionの
    get_*_runtime_dependencies()と対称の構成)。

    `collection`(design 3.4節、`inquiry`書き込み): `EVENT_KOMIGUAI_PASHA_FIRESTORE_ENABLED`
    環境変数が`"1"`の場合のみ`FirestoreInquiryCollection`に差し替える。未設定時は従来通り
    `InMemoryInquiryCollection()`を返す。Firestoreクライアント構築が失敗した場合はInMemoryへ
    自動フォールバックせず、ログを出した上で例外を再raiseする(design 5.1節・5.2節の方針、
    他3関数と同じ)。`idempotency_store`は本フェーズの対象外のため常にInMemory実装を返す
    (呼び出しごとに新規生成されるため、実Cloud Functions環境でも呼び出しをまたいで状態
    (idempotency_key)が保持されない既知の限界が残る)。

    `draft_store`(design 2.2節、`one_time_draft`読み込みのみ、フェーズ190で追加):
    `EVENT_KOMIGUAI_PASHA_FIRESTORE_ENABLED`環境変数が`"1"`の場合のみ
    `FirestoreOneTimeDraftStore`に差し替える。未設定時は従来通り`InMemoryOneTimeDraftStore()`
    を返す(`cloud_function_get_result_page.py`の`draft_store`切り替えと同じ方針)。
    `base_url`(フェーズ190で追加)は実ドメイン確定までの仮値`PLACEHOLDER_BASE_URL`を返す。
    """
    if not _firestore_enabled():
        collection = InMemoryInquiryCollection()
        draft_store = InMemoryOneTimeDraftStore()
    else:
        try:
            from google.cloud import firestore as firestore_sdk  # 実利用時のみimport

            from firestore_inquiry_adapter import FirestoreInquiryCollection
            from firestore_one_time_draft_adapter import FirestoreOneTimeDraftStore

            firestore_client = firestore_sdk.Client()
            collection = FirestoreInquiryCollection(firestore_client)
            draft_store = FirestoreOneTimeDraftStore(firestore_client)
        except Exception:
            _logger.exception(
                "%s=1 but Firestore client construction failed; re-raising "
                "instead of falling back to InMemory to avoid silently losing "
                "persistence.",
                FIRESTORE_ENABLED_ENV_VAR,
            )
            raise
    return {
        "collection": collection,
        "idempotency_store": InMemoryIdempotencyKeyIndexStore(),
        "draft_store": draft_store,
        "base_url": PLACEHOLDER_BASE_URL,
    }


def main(request):
    """Cloud FunctionsのHTTPエントリポイント(`functions_framework`想定)。

    `request.get_data()`でbytesを取得し、`receive_inquiry_form_submission()`に委譲する。
    """
    body = request.get_data()
    deps = get_submit_inquiry_runtime_dependencies()
    result = receive_inquiry_form_submission(
        body, now=datetime.now(timezone.utc), **deps
    )
    return result.to_json_body(), result.status_code


def _demo() -> None:
    class _StubRequest:
        def __init__(self, body: bytes) -> None:
            self._body = body

        def get_data(self) -> bytes:
            return self._body

    demo_body = (
        '{"draft_id": "draft-1", "customer_email": "a@b.com", '
        '"category": "メール未着"}'
    ).encode("utf-8")
    body, status_code = main(_StubRequest(demo_body))
    print(f"body={body!r}, status_code={status_code}")


if __name__ == "__main__":
    _demo()
