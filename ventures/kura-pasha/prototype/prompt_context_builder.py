"""llm-system-prompt-draft.md 2a節・1a節が「次フェーズ以降の実装課題」として残していた、
`{reference_date}`・`{existing_closure_period_start_date}`/`{existing_closure_period_end_date}`
コンテキストブロックの実際のプロンプトテンプレート文字列への埋め込み処理(フェーズ436で
新規実装)。

本モジュールは純粋な文字列組み立てのみを行い、実LLM API・実ネットワーク接続は一切行わない
(pending-approval.md記載の通り、実LLM接続自体は引き続きオーナー承認待ち)。
`LlmCallClient`実装側(実LLM接続後)が、本モジュールの関数が返す文字列をシステム
プロンプトへ連結する想定。

値が渡されない(None)場合の扱いについて、2a節・1a節はいずれも「ブロック自体を省略するか
明示値に置き換えるか」を未確定のまま残していたが、本フェーズで以下の方針に確定する:
ブロックそのものは常に出力し(年補完ルール・確認文言の分岐手順という、値の有無によらず
LLMに常時伝えるべき指示文自体は変わらないため)、値が無いことを示す文のみを明示的な
日本語文("渡されていません"/"ありません")に置き換える。これは2a節項目4("reference_date
が渡されていない場合は年の補完を行わず...安全側フォールバック")がブロックの存在を前提に
書かれていること、およびdesign.md全体の「機械チェックより確認ステップを信頼する」方針
(過度な省略より明示を優先する)と整合させた判断である。
"""

from typing import Optional

REFERENCE_DATE_CONTEXT_HEADER = "【コンテキスト: reference_date】"
EXISTING_CLOSURE_PERIOD_CONTEXT_HEADER = "【コンテキスト: existing_closure_period】"


def build_reference_date_context_block(reference_date: Optional[str]) -> str:
    """llm-system-prompt-draft.md 2a節(748〜760行目)のプロンプト文言を、実際の
    `reference_date`値(ISO 8601形式`YYYY-MM-DD`、またはNone)を埋め込んで組み立てる。

    `reference_date`がNoneの場合(`_reference_date_from_event()`が`event["timestamp"]`
    欠落・不正時に返す安全側フォールバック値)でも、2a節項目4の指示文自体は常に含める
    (モジュールdocstring参照)。
    """
    if reference_date is None:
        received_line = "本メッセージの受信日は渡されていません。"
    else:
        received_line = f"本メッセージの受信日は`{reference_date}`(ISO 8601形式`YYYY-MM-DD`)です。"

    return (
        f"{REFERENCE_DATE_CONTEXT_HEADER}\n"
        f"{received_line}7d(i)で開始日・終了日を具体的な日付として抽出する際、自由文中に"
        "年の明示が無い場合は、次の手順で年を補完してください。\n"
        "1. 開始日・終了日の両方に、まず本メッセージの受信日の年をそのまま仮に当てはめる。\n"
        "2. その結果、終了日が開始日より前(暦日として逆転)になる場合に限り、終了日の年のみを"
        "1年繰り上げる(開始日の年は変更しない)。\n"
        "3. 繰り上げ後もなお終了日が開始日より前になる場合は、年補完では解消できない矛盾と"
        "判断し、7d(ii)のclosure_period_registration_unclearとして扱う。\n"
        "4. 本メッセージの受信日が渡されていない場合は年の補完を行わず、自由文中の年の明示の"
        "有無のみで判断し、年が不明なときは7d(ii)として扱う(安全側フォールバック)。"
    )


def build_existing_closure_period_context_block(
    existing_closure_period_start_date: Optional[str],
    existing_closure_period_end_date: Optional[str],
) -> str:
    """llm-system-prompt-draft.md 1a節(679〜694行目)のプロンプト文言を、実際の
    `existing_closure_period_start_date`/`existing_closure_period_end_date`値
    (いずれもISO 8601形式`YYYY-MM-DD`の組、または両方None)を埋め込んで組み立てる。

    closure-period-input-flow-design.md 4節確定済みの2パターン分岐
    (未設定時の新規登録確認文言/設定済み時の上書き確認文言、既存期間→新期間の語順)を
    そのままLLMへの指示として残す。
    """
    if existing_closure_period_start_date is None:
        existing_line = "本workshopに現在設定済みの休業期間はありません。"
    else:
        existing_line = (
            "本workshopに現在設定済みの休業期間は"
            f"`{existing_closure_period_start_date}`〜`{existing_closure_period_end_date}`です。"
        )

    return (
        f"{EXISTING_CLOSURE_PERIOD_CONTEXT_HEADER}\n"
        f"{existing_line}7d(i)でclosure_period_registration_selectionと判定した場合、"
        "closure_period_notice.bodyは以下のいずれかとしてください。\n"
        "1. 現在設定済みの休業期間が無い場合:「`{抽出した開始日}`から`{抽出した終了日}`まで"
        "休業期間として登録します。よろしいですか?」\n"
        "2. 現在設定済みの休業期間がある場合:「現在、"
        f"{existing_closure_period_start_date if existing_closure_period_start_date else '{既存開始日}'}"
        f"から{existing_closure_period_end_date if existing_closure_period_end_date else '{既存終了日}'}"
        "まで休業期間として登録されています。新しい期間(`{抽出した開始日}`から"
        "`{抽出した終了日}`まで)に置き換えます。よろしいですか?」(既存期間→新期間の"
        "語順で固定し、上書きされること自体を職人が見落とさないようにする)。"
    )


def build_closure_period_prompt_context(
    reference_date: Optional[str],
    existing_closure_period_start_date: Optional[str],
    existing_closure_period_end_date: Optional[str],
) -> str:
    """`LlmCallClient.generate()`が受け取る3引数(reference_date・
    existing_closure_period_start_date・existing_closure_period_end_date)から、
    システムプロンプトへそのまま連結可能な2ブロック(reference_date・
    existing_closure_period)を改行2つで結合して返す。

    両ブロックは「kind別の強制文脈ではない常時引数」(docstring参照)であり、常に
    この順序(reference_date→existing_closure_period)で連結する想定
    (2a節が1a節より先に設計された順序を踏襲)。
    """
    return "\n\n".join(
        [
            build_reference_date_context_block(reference_date),
            build_existing_closure_period_context_block(
                existing_closure_period_start_date, existing_closure_period_end_date
            ),
        ]
    )
