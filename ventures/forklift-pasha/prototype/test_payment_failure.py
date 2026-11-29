#!/usr/bin/env python3
"""payment_failure.pyの境界値テスト(フェーズ167)。pure stdlibのみで実行する
(trial_management.py等と同じ方針)。

実行方法: python3 prototype/test_payment_failure.py
"""

import sys
from datetime import datetime, timedelta, timezone

from payment_failure import (
    PAYMENT_FAILURE_DETECTED_EMAIL_NOTICE,
    PAYMENT_FAILURE_GRACE_PERIOD_DAYS,
    PAYMENT_RECOVERED_EMAIL_NOTICE,
    PAYMENT_RESOLVED_IN_GRACE_EMAIL_NOTICE,
    classify_payment_recovery,
    clear_payment_failure_on_success,
    is_payment_suspended,
    mark_payment_failure_detected,
    send_payment_failure_detected_notice,
    send_payment_recovery_notice,
)
from trial_end_email_scheduler import EmailDeliveryError, InMemoryEmailSenderClient
from trial_management import InMemoryFleetOperatorStore

NOW = datetime(2026, 10, 17, tzinfo=timezone.utc)


def _check(label, actual, expected):
    if actual == expected:
        print(f"[OK] {label}")
        return True
    print(f"[NG] {label}: 期待={expected!r} 実際={actual!r}")
    return False


def main() -> int:
    results = []

    # --- mark_payment_failure_detected() ---
    store1 = InMemoryFleetOperatorStore()
    returned = mark_payment_failure_detected(store1, "op-1", NOW)
    results.append(_check("検知時刻を書き込む", store1.get_payment_failure_detected_at("op-1"), NOW))
    results.append(_check("書き込んだ値を返す", returned, NOW))

    later = NOW + timedelta(days=1)
    mark_payment_failure_detected(store1, "op-1", later)
    results.append(_check(
        "複数回の失敗通知は最新の失敗日時で上書きする",
        store1.get_payment_failure_detected_at("op-1"),
        later,
    ))

    # --- is_payment_suspended() ---
    store2 = InMemoryFleetOperatorStore()
    store2.set_upgraded_at("op-2", NOW - timedelta(days=100))
    results.append(_check(
        "payment_failure_detected_at未設定なら制限モードではない",
        is_payment_suspended("op-2", NOW, store2),
        False,
    ))

    mark_payment_failure_detected(store2, "op-2", NOW)
    results.append(_check(
        "猶予期間中(7日未満)は制限モードではない",
        is_payment_suspended("op-2", NOW + timedelta(days=6), store2),
        False,
    ))
    results.append(_check(
        f"猶予期間終了({PAYMENT_FAILURE_GRACE_PERIOD_DAYS}日)で制限モードになる",
        is_payment_suspended("op-2", NOW + timedelta(days=PAYMENT_FAILURE_GRACE_PERIOD_DAYS), store2),
        True,
    ))

    store3 = InMemoryFleetOperatorStore()
    mark_payment_failure_detected(store3, "op-3", NOW)
    results.append(_check(
        "トライアル中(upgraded_at未設定)は決済失敗が設定済みでも制限モードにならない",
        is_payment_suspended("op-3", NOW + timedelta(days=30), store3),
        False,
    ))

    store4 = InMemoryFleetOperatorStore()
    store4.set_upgraded_at("op-4", NOW - timedelta(days=100))
    store4.set_canceled_at("op-4", NOW)
    mark_payment_failure_detected(store4, "op-4", NOW)
    results.append(_check(
        "解約済み(canceled_at設定済み)は決済失敗が設定済みでも制限モードにならない",
        is_payment_suspended("op-4", NOW + timedelta(days=30), store4),
        False,
    ))

    # --- clear_payment_failure_on_success() ---
    store5 = InMemoryFleetOperatorStore()
    results.append(_check(
        "未検知状態でのクリアはFalseを返し何もしない",
        clear_payment_failure_on_success(store5, "op-5"),
        False,
    ))

    mark_payment_failure_detected(store5, "op-5", NOW)
    store5.set_payment_failure_reminder_sent_at("op-5", NOW)
    store5.set_payment_suspension_owner_notified_at("op-5", NOW)
    results.append(_check("検知済み状態のクリアはTrueを返す", clear_payment_failure_on_success(store5, "op-5"), True))
    results.append(_check(
        "クリア後はpayment_failure_detected_atがNoneになる",
        store5.get_payment_failure_detected_at("op-5"),
        None,
    ))
    results.append(_check(
        "クリア後はpayment_failure_reminder_sent_atもNoneになる(フェーズ170)",
        store5.get_payment_failure_reminder_sent_at("op-5"),
        None,
    ))
    results.append(_check(
        "クリア後はpayment_suspension_owner_notified_atもNoneになる(フェーズ170)",
        store5.get_payment_suspension_owner_notified_at("op-5"),
        None,
    ))

    # --- classify_payment_recovery()(フェーズ274、2分岐→3分岐) ---
    results.append(_check(
        "猶予期間中・リマインド未送信の解消はresolved_within_grace_period_silent",
        classify_payment_recovery(NOW, NOW + timedelta(days=6)),
        "resolved_within_grace_period_silent",
    ))
    results.append(_check(
        "猶予期間中・リマインド送信済み後の解消はresolved_within_grace_period_notified",
        classify_payment_recovery(
            NOW, NOW + timedelta(days=6), reminder_sent_at=NOW + timedelta(days=3)
        ),
        "resolved_within_grace_period_notified",
    ))
    results.append(_check(
        "猶予期間終了後の復旧はrecovered_from_suspension(リマインド有無に関わらず)",
        classify_payment_recovery(
            NOW,
            NOW + timedelta(days=PAYMENT_FAILURE_GRACE_PERIOD_DAYS),
            reminder_sent_at=NOW + timedelta(days=3),
        ),
        "recovered_from_suspension",
    ))

    # --- send_payment_recovery_notice()(フェーズ275、design 6節「残課題」対応) ---
    store6 = InMemoryFleetOperatorStore()
    store6.set_email("op-6", "owner6@example.com")
    client6 = InMemoryEmailSenderClient()
    results.append(_check(
        "resolved_within_grace_period_silentは送信不要でTrueを返す",
        send_payment_recovery_notice(
            "op-6", "resolved_within_grace_period_silent", store6, client6
        ),
        True,
    ))
    results.append(_check("silent時は送信されない", len(client6.sent), 0))

    store7 = InMemoryFleetOperatorStore()
    store7.set_email("op-7", "owner7@example.com")
    client7 = InMemoryEmailSenderClient()
    results.append(_check(
        "recovered_from_suspensionは送信してTrueを返す",
        send_payment_recovery_notice("op-7", "recovered_from_suspension", store7, client7),
        True,
    ))
    results.append(_check("送信件数は1件", len(client7.sent), 1))
    results.append(_check(
        "recovered_from_suspensionはPAYMENT_RECOVERED_EMAIL_NOTICEを送る",
        client7.sent[0][2],
        PAYMENT_RECOVERED_EMAIL_NOTICE,
    ))

    store8 = InMemoryFleetOperatorStore()
    store8.set_email("op-8", "owner8@example.com")
    client8 = InMemoryEmailSenderClient()
    results.append(_check(
        "resolved_within_grace_period_notifiedは送信してTrueを返す",
        send_payment_recovery_notice(
            "op-8", "resolved_within_grace_period_notified", store8, client8
        ),
        True,
    ))
    results.append(_check(
        "resolved_within_grace_period_notifiedはPAYMENT_RESOLVED_IN_GRACE_EMAIL_NOTICEを送る",
        client8.sent[0][2],
        PAYMENT_RESOLVED_IN_GRACE_EMAIL_NOTICE,
    ))

    store9 = InMemoryFleetOperatorStore()  # emailを未設定のまま
    client9 = InMemoryEmailSenderClient()
    results.append(_check(
        "email未設定時は送信をスキップしTrueを返す",
        send_payment_recovery_notice("op-9", "recovered_from_suspension", store9, client9),
        True,
    ))
    results.append(_check("email未設定時は送信されない", len(client9.sent), 0))

    store10 = InMemoryFleetOperatorStore()
    store10.set_email("op-10", "owner10@example.com")
    results.append(_check(
        "email_client未指定(None)時は送信をスキップしTrueを返す(既存呼び出し元との後方互換)",
        send_payment_recovery_notice("op-10", "recovered_from_suspension", store10, None),
        True,
    ))

    class _FailingEmailClient:
        def send_email(self, to_email, subject, body):
            raise EmailDeliveryError("boom")

    store11 = InMemoryFleetOperatorStore()
    store11.set_email("op-11", "owner11@example.com")
    results.append(_check(
        "送信失敗(EmailDeliveryError)時はFalseを返す",
        send_payment_recovery_notice(
            "op-11", "recovered_from_suspension", store11, _FailingEmailClient()
        ),
        False,
    ))

    # --- send_payment_failure_detected_notice()(フェーズ277、design 6節「残課題」対応) ---
    store12 = InMemoryFleetOperatorStore()
    store12.set_email("op-12", "owner12@example.com")
    client12 = InMemoryEmailSenderClient()
    results.append(_check(
        "送信成功時はTrueを返す",
        send_payment_failure_detected_notice("op-12", store12, client12),
        True,
    ))
    results.append(_check("送信件数は1件", len(client12.sent), 1))
    results.append(_check(
        "PAYMENT_FAILURE_DETECTED_EMAIL_NOTICEを送る",
        client12.sent[0][2],
        PAYMENT_FAILURE_DETECTED_EMAIL_NOTICE,
    ))

    store13 = InMemoryFleetOperatorStore()  # emailを未設定のまま
    client13 = InMemoryEmailSenderClient()
    results.append(_check(
        "email未設定時は送信をスキップしTrueを返す",
        send_payment_failure_detected_notice("op-13", store13, client13),
        True,
    ))
    results.append(_check("email未設定時は送信されない", len(client13.sent), 0))

    store14 = InMemoryFleetOperatorStore()
    store14.set_email("op-14", "owner14@example.com")
    results.append(_check(
        "email_client未指定(None)時は送信をスキップしTrueを返す(既存呼び出し元との後方互換)",
        send_payment_failure_detected_notice("op-14", store14, None),
        True,
    ))

    store15 = InMemoryFleetOperatorStore()
    store15.set_email("op-15", "owner15@example.com")
    results.append(_check(
        "送信失敗(EmailDeliveryError)時はFalseを返す",
        send_payment_failure_detected_notice("op-15", store15, _FailingEmailClient()),
        False,
    ))

    passed = sum(1 for r in results if r)
    print(f"\n{len(results)}件中{passed}件成功")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
