#!/usr/bin/env python3
"""
get-result-page-http-entry-point-design.md(フェーズ112)3節で設計した、結果ページ
`/result/{draft_id}`への実GETリクエストを受け取る薄いCloud Functionsエントリポイント
(`get_result_page`関数)。

位置づけ:
- `cloud_function_submit_event_form.py`等と同じ「本体は依存注入でテスト可能、main(request)
  だけが実functions_frameworkリクエストオブジェクトを扱う薄い配線」構成を踏襲する。
- 実Firestore接続(`one_time_draft`コレクション)はいずれも実GCPプロジェクト作成
  (pending-approval.md記載、オーナー承認待ち)後の課題のため、現時点では
  `get_get_result_page_runtime_dependencies()`が検証用のInMemory実装を返す。承認・実接続後は
  この関数の中身を実Firestoreクライアントを返すように差し替えるだけで`main()`・
  `receive_result_page_request()`双方を変更せずに接続できる。

設計の参照元: get-result-page-http-entry-point-design.md
"""

from __future__ import annotations

import logging
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from result_page_entry import receive_result_page_request  # noqa: E402
from stripe_webhook import InMemoryOneTimeDraftStore  # noqa: E402

_logger = logging.getLogger(__name__)

# runtime-dependency-switching-design.md 2節・3.3節・5節(フェーズ63・64で設計、本フェーズで
# `draft_store`(読み込みのみ)分を実コード化。cloud_function_submit_event_form.py・
# cloud_function_handle_stripe_webhook.pyと同じ命名規則)。
FIRESTORE_ENABLED_ENV_VAR = "EVENT_KOMIGUAI_PASHA_FIRESTORE_ENABLED"


def _firestore_enabled() -> bool:
    return os.environ.get(FIRESTORE_ENABLED_ENV_VAR) == "1"


def get_get_result_page_runtime_dependencies() -> dict:
    """main()が使う依存の既定値を組み立てる(他3関数の`get_submit_*_runtime_dependencies()`
    と対称の構成)。

    `draft_store`(design 3.3節、読み込みのみ): `EVENT_KOMIGUAI_PASHA_FIRESTORE_ENABLED`
    環境変数が`"1"`の場合のみ`FirestoreOneTimeDraftStore`に差し替える。未設定時は従来通り
    `InMemoryOneTimeDraftStore()`を返す。Firestoreクライアント構築が失敗した場合はInMemoryへ
    自動フォールバックせず、ログを出した上で例外を再raiseする(design 5.1節・5.2節の方針、
    cloud_function_submit_event_form.py・cloud_function_handle_stripe_webhook.pyと同じ)。
    """
    if not _firestore_enabled():
        draft_store = InMemoryOneTimeDraftStore()
    else:
        try:
            from google.cloud import firestore as firestore_sdk  # 実利用時のみimport

            from firestore_one_time_draft_adapter import FirestoreOneTimeDraftStore

            draft_store = FirestoreOneTimeDraftStore(firestore_sdk.Client())
        except Exception:
            _logger.exception(
                "%s=1 but Firestore client construction failed; re-raising "
                "instead of falling back to InMemory to avoid silently losing "
                "persistence.",
                FIRESTORE_ENABLED_ENV_VAR,
            )
            raise
    return {"draft_store": draft_store}


def main(request):
    """Cloud FunctionsのHTTPエントリポイント(`functions_framework`想定)。

    `request.path`(Flask Request互換オブジェクトの`.path`属性)を取り出し、
    `receive_result_page_request()`に委譲する。
    """
    deps = get_get_result_page_runtime_dependencies()
    result = receive_result_page_request(request.path, **deps)
    return result.to_json_body(), result.status_code


def _demo() -> None:
    class _StubRequest:
        def __init__(self, path: str) -> None:
            self.path = path

    body, status_code = main(_StubRequest("/result/draft_nonexistent"))
    print(f"body={body!r}, status_code={status_code}")


if __name__ == "__main__":
    _demo()
