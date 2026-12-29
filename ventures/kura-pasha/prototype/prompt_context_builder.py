"""llm-system-prompt-draft.md 2a節・1a節が「次フェーズ以降の実装課題」として残していた、
`{reference_date}`・`{existing_closure_period_start_date}`/`{existing_closure_period_end_date}`
コンテキストブロックの実際のプロンプトテンプレート文字列への埋め込み処理(フェーズ436で
新規実装)。

フェーズ437で、3節((b2)休業期間登録・再確認応答検知)の
`{candidate_start_date}`/`{candidate_end_date}`/`{existing_start_date}`/
`{existing_end_date}`についても同様の埋め込み処理を追加した
(`build_closure_period_registration_confirmation_context_block()`)。こちらは
`_process_closure_period_registration_confirmation`(cloud_function_webhook.py)
専用の強制文脈であり、1a節・2a節の「常時引数」2ブロックとは生成タイミングが異なるため、
`build_closure_period_prompt_context()`には統合せず独立した関数として追加した。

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
CLOSURE_PERIOD_REGISTRATION_CONFIRMATION_CONTEXT_HEADER = (
    "【コンテキスト: closure_period_registration_confirmation】"
)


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


def build_closure_period_registration_confirmation_context_block(
    candidate_start_date: Optional[str],
    candidate_end_date: Optional[str],
    existing_start_date: Optional[str],
    existing_end_date: Optional[str],
) -> str:
    """llm-system-prompt-draft.md 3節(786〜816行目、文脈(b2))のプロンプト文言を、
    実際の`candidate_start_date`/`candidate_end_date`/`existing_start_date`/
    `existing_end_date`値を埋め込んで組み立てる。

    `_process_closure_period_registration_confirmation`(cloud_function_webhook.py)
    実行時はcandidate_start_date/candidate_end_dateが`pending_closure_period_
    registration`由来で常に非Noneだが(フェーズ432)、本関数自体は他3関数と同様に
    値が欠落した場合でも指示文自体を省略せず安全側の明示文に置き換える方針を踏襲する。
    """
    if candidate_start_date is None or candidate_end_date is None:
        candidate_display = "渡されていません"
        confirmed_new_phrase = "`{候補開始日}`から`{候補終了日}`まで"
    else:
        candidate_display = f"`{candidate_start_date}`〜`{candidate_end_date}`"
        confirmed_new_phrase = f"`{candidate_start_date}`から`{candidate_end_date}`まで"

    if existing_start_date is None:
        existing_display = "未設定(null)"
        overwrite_existing_phrase = "`{既存開始日}`から`{既存終了日}`まで"
    else:
        existing_display = f"`{existing_start_date}`〜`{existing_end_date}`"
        overwrite_existing_phrase = f"`{existing_start_date}`から`{existing_end_date}`まで"

    return (
        f"{CLOSURE_PERIOD_REGISTRATION_CONFIRMATION_CONTEXT_HEADER}\n"
        f"「休業期間登録の確認待ち(候補: {candidate_display}、既存の`closure_period`: "
        f"{existing_display})」の文脈が付加されています(closure-period-input-flow-"
        "design.md 3節の条件: `pending_closure_period_registration`が存在する場合のみ。"
        "以下の指示は【できること】【厳守事項】1〜9・7a〜7dのすべてに優先し、通常の受注"
        "メモ生成・7a〜7dの意図判定はいずれも行いません)。受信メッセージの内容を次の3"
        "パターンのいずれかに分類し、対応するkind・bodyのみを出力してください。\n"
        "- 登録を承認する意思が明確(「はい」「お願いします」「それで良いです」「進めて"
        "ください」等)→ kind=closure_period_registration_confirmed。既存の`closure_"
        f"period`が未設定の場合、body:「{confirmed_new_phrase}休業期間として登録しました」"
        "相当の完了報告下書き。既存の`closure_period`が設定済みの場合、body:「休業期間を"
        f"{overwrite_existing_phrase}から、{confirmed_new_phrase}に変更しました」相当の、"
        "上書きされたことが分かる完了報告下書き(既存期間→新期間の順)。\n"
        "- 登録を取りやめる意思が明確(「やめます」「やっぱりキャンセルで」「取り消して"
        "ください」等)→ kind=closure_period_registration_cancelled。body:「休業期間の"
        "登録を取り消しました」相当のキャンセル確認文言(既存設定の変更有無への補足は"
        "付さない)。\n"
        "- 上記いずれにも該当しない(話題を変えた、無関係な質問を返してきた等)→"
        "kind=closure_period_registration_reconfirm_unclear。body:「休業期間の登録に"
        "ついてのご返信でよろしいでしょうか?『はい』か『いいえ』でお知らせください」"
        "という再確認一言のみ。\n"
        "いずれの場合も文体は厳守事項8(ですます調・絵文字不使用)を維持してください。"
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
