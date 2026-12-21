#!/usr/bin/env python3
"""prototype/配下の全test_*.pyを個別プロセスで実行し、結果を集約表示する。

`python3 -m unittest discover`は、現在(フェーズ397時点)29ファイル中21ファイル
(unittest.TestCaseベースに移行済み)しか収集せず、残り8ファイル
(test_cloud_function_webhook.py・test_stripe_webhook.py・test_usage_counter_workshop.py・
test_checkout_session.py・test_payment_failure_notification.py・test_portal_session.py・
test_subscription_cancellation_notification.py・test_daily_scheduler.py。いずれも
モジュールレベル関数+`if __name__ == "__main__"`内でのPASS/FAILカウントによる
スクリプト形式)を見逃す非互換がある(README.mdフェーズ88で発見、フェーズ89で原因確定。
当初〈フェーズ88〜89時点〉はTestCaseベースが3ファイルのみだったが、その後の各フェーズで
順次TestCaseベースへの書き換えが進み21ファイルまで増えている。本docstringはフェーズ397で
現状に合わせて更新した)。
本スクリプトは各test_*.pyを`python3 <file>`として個別実行し、終了コードで合否判定する
ことで、discover非互換を回避しつつ全ファイルを一括実行できるようにする(ただし本スクリプト
自体はファイル単位のPASS/FAILしか集計せず、個々のテスト関数・メソッド件数は数えない)。

【注意・フェーズ397で判明】README.md各フェーズ記載の「既存テストN件」という個数は、
本スクリプトの実行結果ではなく`python3 -m unittest discover -s prototype -p "test_*.py"`
の`Ran N tests`出力を指している。この個数は上記の理由によりdiscover収集対象21ファイル分の
TestCase methodのみを数えたもの(本書き時点で379件)であり、残り8ファイル(script形式、
モジュールレベルtest_*関数が本書き時点で計452件)に含まれるテスト関数は一切含まれない
(全29ファイル合計では831件相当のテスト関数が存在する)。フェーズ393で8ファイルの1つ
(test_cloud_function_webhook.py、
script形式)にモジュールレベル関数を1件追加した際、discover収集対象外であるにも
かかわらず「既存379件+新規1件=380件」と誤って加算されたまま3フェーズ(393〜395)に
わたりREADME.mdに記載され続け、フェーズ396で再実行したdiscoverが379件(変更なし)を
返したことで差異として記録されたが、フェーズ396時点では原因未調査だった。実際には
テストが失われた regression ではなく、「discover収集対象外のファイルに追加したテストを
discover件数に加算してしまった」という記録上の計算ミスが原因である(コード・テストの
実体はフェーズ393時点から一貫して正しく動作しており、回帰は発生していない)。
今後は、script形式8ファイルのいずれかにテストを追加・削除した場合、discover経由の
「既存テストN件」は変化しない点に注意し、本スクリプト(ファイル単位の合否、29ファイル)と
discover件数(21ファイル分のmethod件数)を混同して加算しないこと。
"""

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent


def main() -> int:
    test_files = sorted(HERE.glob("test_*.py"))
    results = []
    for test_file in test_files:
        proc = subprocess.run(
            [sys.executable, str(test_file)],
            cwd=HERE,
            capture_output=True,
            text=True,
        )
        ok = proc.returncode == 0
        results.append((test_file.name, ok, proc))
        status = "OK" if ok else "FAIL"
        print(f"[{status}] {test_file.name}")
        if not ok:
            print(proc.stdout)
            print(proc.stderr, file=sys.stderr)

    failed = [name for name, ok, _ in results if not ok]
    print(f"\n{len(results)} files run, {len(results) - len(failed)} passed, {len(failed)} failed")
    if failed:
        print("failed files:", ", ".join(failed))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
