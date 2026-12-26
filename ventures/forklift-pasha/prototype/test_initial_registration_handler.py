#!/usr/bin/env python3
"""initial_registration_handler.pyの境界値テスト(フェーズ318)。pure stdlibのみで実行する
(test_access_url_reissue_handler.py等と同じ方針)。

実行方法: python3 prototype/test_initial_registration_handler.py
"""

import sys
from datetime import datetime

from access_token_store import AccessTokenStoreUrlProvider, InMemoryAccessTokenStore
from initial_registration_handler import (
    InitialRegistrationResult,
    main as initial_registration_main,
    receive_initial_registration_request,
    render_initial_registration_email_body,
    render_initial_registration_error_message,
)
from trial_management import InMemoryFleetOperatorStore


class _StubRequest:
    """main(request)のテスト用、functions_frameworkが渡すFlask Requestのうち
    `request.form.get()`インターフェースのみを模した最小スタブ
    (test_access_url_reissue_handler.py `_StubRequest`と同系)。"""

    def __init__(self, form: "dict | None" = None):
        self.form = form or {}


def _check(label, actual, expected):
    if actual == expected:
        print(f"[OK] {label}")
        return True
    print(f"[NG] {label}: 期待={expected!r} 実際={actual!r}")
    return False


def _make_deps(base_url="https://example.com"):
    operator_store = InMemoryFleetOperatorStore()
    token_store = InMemoryAccessTokenStore()
    provider = AccessTokenStoreUrlProvider(token_store, base_url)
    return operator_store, token_store, provider


def main():
    results = []
    now = datetime(2026, 12, 15, 18, 0, 0)

    # --- 正常系: 有効なメールアドレス ---
    operator_store, token_store, provider = _make_deps()

    http_result = receive_initial_registration_request(
        operator_store, token_store, provider, "owner@example.com", now
    )

    results.append(_check(
        "正常系のstatus_codeは200",
        http_result.status_code,
        200,
    ))
    internal_id = http_result.result.internal_id if http_result.result else None
    results.append(_check(
        "正常系はinternal_idを発行する",
        bool(internal_id),
        True,
    ))
    results.append(_check(
        "正常系はerrorを持たない",
        http_result.error,
        None,
    ))
    results.append(_check(
        "メールアドレスがoperator_storeに保存される",
        operator_store.get_email(internal_id) if internal_id else None,
        "owner@example.com",
    ))
    results.append(_check(
        "アクセストークンが発行される",
        token_store.get_access_token(internal_id) is not None if internal_id else False,
        True,
    ))
    results.append(_check(
        "トライアル開始日時がnowと一致する",
        operator_store.get_trial_start_at(internal_id) if internal_id else None,
        now,
    ))
    results.append(_check(
        "result.destination_emailは入力値と一致",
        http_result.result.destination_email if http_result.result else None,
        "owner@example.com",
    ))
    results.append(_check(
        "result.access_urlは新トークンを含むURL",
        http_result.result.access_url if http_result.result else None,
        f"https://example.com/f/{token_store.get_access_token(internal_id)}",
    ))

    # --- メールアドレス欠落: None ---
    operator_store, token_store, provider = _make_deps()

    http_result = receive_initial_registration_request(
        operator_store, token_store, provider, None, now
    )

    results.append(_check(
        "メールアドレスNoneのstatus_codeは400",
        http_result.status_code,
        400,
    ))
    results.append(_check(
        "メールアドレスNoneのerrorはmissing_email",
        http_result.error,
        "missing_email",
    ))
    results.append(_check(
        "メールアドレスNoneの場合fleet_operatorは作成されない",
        operator_store.all_internal_ids(),
        [],
    ))

    # --- メールアドレス欠落: 空白のみ ---
    operator_store, token_store, provider = _make_deps()

    http_result = receive_initial_registration_request(
        operator_store, token_store, provider, "   ", now
    )

    results.append(_check(
        "メールアドレス空白のみのstatus_codeは400",
        http_result.status_code,
        400,
    ))
    results.append(_check(
        "メールアドレス空白のみのerrorはmissing_email",
        http_result.error,
        "missing_email",
    ))

    # --- 不正な形式のメールアドレス ---
    operator_store, token_store, provider = _make_deps()

    http_result = receive_initial_registration_request(
        operator_store, token_store, provider, "not-an-email", now
    )

    results.append(_check(
        "不正な形式のメールアドレスのstatus_codeは400",
        http_result.status_code,
        400,
    ))
    results.append(_check(
        "不正な形式のメールアドレスのerrorはinvalid_email",
        http_result.error,
        "invalid_email",
    ))
    results.append(_check(
        "不正な形式のメールアドレスの場合fleet_operatorは作成されない",
        operator_store.all_internal_ids(),
        [],
    ))

    # --- 複数回の登録: それぞれ異なるinternal_idが発行される ---
    operator_store, token_store, provider = _make_deps()

    result_a = receive_initial_registration_request(
        operator_store, token_store, provider, "a@example.com", now
    )
    result_b = receive_initial_registration_request(
        operator_store, token_store, provider, "b@example.com", now
    )

    results.append(_check(
        "複数回の登録でそれぞれ異なるinternal_idが発行される",
        result_a.result.internal_id != result_b.result.internal_id,
        True,
    ))
    results.append(_check(
        "2件登録後のall_internal_idsは2件",
        len(operator_store.all_internal_ids()),
        2,
    ))

    # --- render_initial_registration_email_body(): URL取得成功 ---
    body = render_initial_registration_email_body(
        InitialRegistrationResult(
            internal_id="op1",
            access_url="https://example.com/f/tok_new",
            destination_email="owner@example.com",
        )
    )
    results.append(_check(
        "メール本文にアクセスURLが含まれる",
        "https://example.com/f/tok_new" in body,
        True,
    ))

    # --- render_initial_registration_error_message(): register.html記載文言との一致 ---
    results.append(_check(
        "missing_emailの表示文言はregister.html記載のとおり",
        render_initial_registration_error_message("missing_email"),
        "メールアドレスを入力してください。",
    ))
    results.append(_check(
        "invalid_emailの表示文言はregister.html記載のとおり",
        render_initial_registration_error_message("invalid_email"),
        "メールアドレスの形式が正しくないようです。ご確認のうえ、もう一度入力してください。",
    ))
    try:
        render_initial_registration_error_message("unknown_error")
        results.append(_check("未対応のエラーコードはValueErrorを送出する", "送出されず", "ValueError"))
    except ValueError:
        results.append(_check("未対応のエラーコードはValueErrorを送出する", True, True))

    # --- main(): runtime_dependencies省略時もget_initial_registration_runtime_
    # dependencies()の既定値(検証用InMemory実装)が使われ、例外なく動作する ---
    body, status_code = initial_registration_main(
        _StubRequest({"email": "owner@example.com"})
    )
    results.append(_check(
        "main()はruntime_dependencies省略時も例外なく動作する(既定値はInMemory実装)",
        (body, status_code),
        ("OK", 200),
    ))

    body, status_code = initial_registration_main(_StubRequest({}))
    results.append(_check(
        "main()はメールアドレス欠落時に400を返す",
        status_code,
        400,
    ))

    ok = all(results)
    print(f"\n{sum(results)}/{len(results)} passed")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
