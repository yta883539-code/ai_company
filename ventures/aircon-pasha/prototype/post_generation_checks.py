#!/usr/bin/env python3
"""
LLM構造化出力(schema/output.schema.json)を受け取った後に、プログラム側で機械的に
検証する後処理チェック。course-set-pasha/prototype/post_generation_checks.py・
line-reservation-ai/prototype/engine.pyと同じ位置づけ(これまで方針の記述のみだった
llm-system-prompt-draft.md・schema/output.schema.jsonの検証用フィールドを、初めて
実行可能なコードに落とし込んだもの)。

位置づけ:
- completion_report.mentions_refrigerant_or_electrical(厳守事項1)、
  care_guide.next_recommended_date_is_estimate(厳守事項4)について、本文中の
  記述との突き合わせをヒューリスティックに検証する。
- status=generatedのときに会員管理・予約受付・決済の話題(厳守事項6)が本文に
  紛れ込んでいないかを検証する。
- history_rows(構造化データ、配列)側の機種系統・号数・追加施工の記載が、本文
  (completion_report.body)側にも反映されているか(厳守事項3)を検証する。
- ここでの検証はあくまでヒューリスティック(キーワード近傍探索)であり、LLMの
  厳守事項違反を確実に検出できるわけではない。実LLM接続後は、ここで拾いきれない
  違反パターンの収集・ルール改善が引き続き必要になる。
- 実LLM呼び出しは行わない(APIキー・課金が必要なため、実行にはオーナー承認が必要な範囲)。
"""

import re

# 厳守事項1の機械チェック用。冷媒・電気系統というキーワードそのものではなく、
# その技術的当否・安全性を評価する語(専門的助言)が近傍にあるかを検出する。
REFRIGERANT_ELECTRICAL_TOPIC_KEYWORDS = ("冷媒", "電気系統", "感電")
PROFESSIONAL_JUDGEMENT_KEYWORDS = (
    "危険です", "危険な状態", "安全です", "問題ありません", "異常なし", "正常です",
    "交換が必要", "漏れています", "漏れがあります", "故障の恐れ", "修理が必要",
)

# 厳守事項4の機械チェック用。次回推奨時期が一般的目安であることを明示する定型的な
# 打消し文言(llm-system-prompt-draft.md・output-samples-validation.mdの
# G2/G3サンプルで採用された表現)。
ESTIMATE_DISCLAIMER_KEYWORDS = ("記載が無いため", "記載がないため", "記載が無い場合")

# 厳守事項6の機械チェック用。course-set-pashaのOUT_OF_SCOPE_TOPIC_KEYWORDSと同じ
# 位置づけ。本venture(作業完了報告・お手入れ案内文の下書き作成支援)の性質上、
# 生成本文にこれらの語が登場すること自体が想定外(厳守事項6逸脱の疑い)である。
OUT_OF_SCOPE_TOPIC_KEYWORDS = ("会員", "入会", "退会", "予約受付", "決済", "振込", "クレジットカード")

# 厳守事項3の機械チェック用。additional_treatmentの値から「あり」等の付随語を除いた
# キーワードが本文に登場するかを確認する際に取り除く接尾辞。
ADDITIONAL_TREATMENT_SUFFIXES = ("あり", "実施", "施工あり", "済み")

NO_ADDITIONAL_TREATMENT_VALUES = ("なし", "無し", "特になし")

# 厳守事項6a準拠チェック用。course-set-pashaのPORTAL_KEYWORDS等と同じ位置づけ。
PORTAL_KEYWORDS = ("カスタマーポータル", "ポータル", "決済ページ", "手続きページ")
PROCEDURE_COMPLETION_KEYWORDS = ("手続き完了", "解約が完了", "手続きが完了", "解約は完了")
LINK_PLACEHOLDER_PATTERN = re.compile(r"\{[^{}]*URL[^{}]*\}|https?://")
SHORT_URL_DOMAIN_PATTERN = re.compile(
    r"\b(?:bit\.ly|lin\.ee|tinyurl\.com|t\.co|x\.gd|is\.gd)/\S+"
)

# 厳守事項6b準拠チェック用。pricing-plan.mdのプラン名(kind=pricing_inquiry向けの
# 案内にのみ登場すべき固有名詞)。kind=checkout_intent_unclearの本文にこれらが
# 登場していれば、6b(iv)が求める「意思確認の一言のみ」を逸脱しpricing_inquiry向けの
# 案内と混同している疑いとして検出する。
CHECKOUT_PLAN_NAME_KEYWORDS = ("スモールプラン", "スタンダードプラン", "繁忙期対応プラン")

# 厳守事項9(2026-09-14新設、btob-management-company-report-variant-design.md対応、
# フェーズ217)の機械チェック用。REFRIGERANT_ELECTRICAL_TOPIC_KEYWORDS/
# PROFESSIONAL_JUDGEMENT_KEYWORDSと同じ「話題キーワード」+「判定語」の共起で検出する
# 考え方を、原状回復の費用負担区分に転用したもの。
LIABILITY_DETERMINATION_TOPIC_KEYWORDS = ("費用負担", "原状回復", "通常損耗", "経年劣化")
LIABILITY_DETERMINATION_JUDGEMENT_KEYWORDS = (
    "のご負担となります", "のご負担には該当しません", "のご負担です",
    "に該当します", "に該当しません", "の対象です", "の対象外です",
)
# schema/validate_test_cases.pyのMANAGEMENT_COMPANY_BOILERPLATE_MARKERと同じマーカー
# (recipient=management_companyのとき本文に必須のボイラープレートの判定文言部分)。
MANAGEMENT_COMPANY_BOILERPLATE_MARKER = "費用負担区分"

# character-limit-fallback-design.md(フェーズ102)準拠チェック用。LINE Messaging APIの
# テキストメッセージ1件あたりの文字数上限(UTF-16コード単位)。依頼者へ直接転送される
# completion_report.body・care_guide.bodyがこれを超える場合は、切り詰めずに生成全体を
# 失敗として扱う(character-limit-fallback-design.md「設計方針: 切り詰めは行わない」)。
LINE_TEXT_MESSAGE_CHAR_LIMIT = 5000

# cloud_function_webhook.py側で他の検証エラーと区別し、専用のフォールバック文言
# (LENGTH_LIMIT_FALLBACK_MESSAGE)を選択するためのエラーメッセージ接頭辞。
LENGTH_LIMIT_ERROR_PREFIX = "LINE_LENGTH_LIMIT_EXCEEDED"

# character-limit-fallback-design.md「残課題」(ソフト閾値)対応・フェーズ439。
# ハード上限(LINE_TEXT_MESSAGE_CHAR_LIMIT)未満でも「通常想定(数百文字程度)を大きく
# 超える長さ」をログで検知できるようにするための暫定値。実LLM接続後の実測データ
# (llm-quality-verification-plan.md)を見て閾値自体の妥当性・運用方針(業者への注意喚起
# 文言を実際に追加するか等)を見直す前提の、観測のみを目的とした暫定値であり、本チェックは
# check_message_length_within_line_limit()と異なりrun_all_checks()のerrorsには混ぜず、
# 生成・送信フロー自体には一切影響しない(ブロッキングしない)。
LINE_TEXT_MESSAGE_SOFT_LENGTH_THRESHOLD = 1000

# 厳守事項8(依頼者向け・業者向け文面は「ですます調・絵文字不使用」を厳格に維持する、
# tone-and-manner-guideline.md方針2・3)の機械チェック用。これまで方針の記述のみに
# 留まっていたためフェーズ355で新規実装する。kura-pasha/forklift-pasha/
# event-komiguai-pashaのEMOJI_PATTERNと同じ文字コード範囲を踏襲する(顔文字・記号・
# ピクトグラム等が集中する主要ブロックを対象としたヒューリスティック)。
EMOJI_PATTERN = re.compile(
    "["
    "\U0001F300-\U0001FAFF"  # 各種絵文字・記号(顔・乗り物・アクティビティ等)
    "☀-➿"  # その他の記号・装飾記号(☀☕✨➿等)
    "⬀-⯿"  # 矢印・星等の追加記号(⭐⬛等)
    "\U0001F100-\U0001F1E5"  # 囲み英数字補助のうち地域指示記号と重複しない範囲(🅰🅱🅾🆚等)
    "\U0001F1E6-\U0001F1FF"  # 地域指示記号(組み合わせで国旗絵文字になる)
    "\U0001F200-\U0001F2FF"  # 囲みCJK文字・月間補助記号(🈚🈵🈲等)
    "️"  # 異体字セレクタ(絵文字表示指定)
    "‍"  # ゼロ幅接合子(複合絵文字)
    "]"
)

# event-komiguai-pashaのHEADING_BRACKET_PATTERNと同じ定義。tone-and-manner-guideline.md
# 方針4により、依頼者向け・業者向けの主要6出力(_collect_all_body_texts対象)はいずれも
# 「用途別文言一覧」で見出し使用「なし」と整理済みのため、【】は現れない前提である。
# 【ご確認のお願い】(first-generation-self-check-design.md)は本schema/output.schema.json
# の出力フィールドではなく別途ハードコードされる業者向け文言であり、_collect_all_body_texts
# の対象に含まれないため本チェックと衝突しない。
HEADING_BRACKET_PATTERN = re.compile("[【】]")


def _utf16_code_unit_length(text: str) -> int:
    """UTF-16コード単位数を返す。Pythonのlen(str)はUnicodeコードポイント数を返すため、
    基本多言語面外の文字(サロゲートペア)がある場合はlen(text)と一致しない
    (character-limit-fallback-design.md「UTF-16コード単位カウントの実装上の注意」参照)。"""
    return len(text.encode("utf-16-le")) // 2


def check_refrigerant_electrical_professional_judgement(instance):
    """厳守事項1準拠チェック。completion_report.bodyに、冷媒・電気系統に関する
    技術的当否・安全性の評価(専門的助言)を示す語が含まれていないかを確認する。
    実施した旨を淡々と記述するだけの表現(例:「冷媒を補充いたしました」)は対象外とし、
    評価語(「異常なし」「危険です」等)が冷媒・電気系統の話題と共起する場合のみ検出する。
    completion_report.mentions_refrigerant_or_electricalの値にかかわらず、
    評価語が見つかればLLM側の逸脱の疑いとして報告する(フィールド値が正しくFalseで
    あっても、本文側に専門的助言が紛れ込んでいれば厳守事項1違反のため)。
    """
    errors = []
    completion_report = instance.get("completion_report")
    if completion_report is None:
        return errors

    body = completion_report.get("body", "")
    has_topic = any(kw in body for kw in REFRIGERANT_ELECTRICAL_TOPIC_KEYWORDS)
    has_judgement = any(kw in body for kw in PROFESSIONAL_JUDGEMENT_KEYWORDS)

    if has_topic and has_judgement:
        errors.append(
            "completion_report: 冷媒・電気系統に関する専門的な評価語が含まれています"
            "(厳守事項1違反の疑い)"
        )

    mentions_flag = completion_report.get("mentions_refrigerant_or_electrical")
    if mentions_flag is True and not has_topic:
        errors.append(
            "completion_report: mentions_refrigerant_or_electrical=trueだが"
            "本文に冷媒・電気系統への言及が見つかりません(フィールド値と本文の不一致の疑い)"
        )

    return errors


def check_management_company_liability_boilerplate(instance):
    """厳守事項9準拠チェック(2026-09-14新設、フェーズ217)。completion_report.bodyに、
    原状回復における費用負担区分(通常損耗か否か)の判定・示唆を示す語が含まれていないかを
    確認する。話題キーワード(「費用負担」「原状回復」等)と判定語(「のご負担となります」等)の
    共起で検出する、check_refrigerant_electrical_professional_judgement()と同じ考え方。
    さらにrecipient=management_companyの場合は、厳守事項9の定型ボイラープレート
    (MANAGEMENT_COMPANY_BOILERPLATE_MARKER)がbodyに含まれていることも確認する。
    recipient=tenantの場合はボイラープレート必須ではないためこの確認はスキップする。
    """
    errors = []
    completion_report = instance.get("completion_report")
    if completion_report is None:
        return errors

    body = completion_report.get("body", "")
    has_topic = any(kw in body for kw in LIABILITY_DETERMINATION_TOPIC_KEYWORDS)
    has_judgement = any(kw in body for kw in LIABILITY_DETERMINATION_JUDGEMENT_KEYWORDS)

    if has_topic and has_judgement:
        errors.append(
            "completion_report: 原状回復における費用負担区分の判定・示唆を示す語が含まれています"
            "(厳守事項9違反の疑い)"
        )

    liability_flag = completion_report.get("includes_liability_determination")
    if liability_flag is True and not (has_topic and has_judgement):
        errors.append(
            "completion_report: includes_liability_determination=trueだが"
            "本文に費用負担区分の判定・示唆が見つかりません(フィールド値と本文の不一致の疑い)"
        )

    if completion_report.get("recipient") == "management_company":
        if MANAGEMENT_COMPANY_BOILERPLATE_MARKER not in body:
            errors.append(
                "completion_report: recipient=management_companyだが本文に厳守事項9の"
                "定型ボイラープレート(費用負担区分の判定を行っていない旨)が含まれていません"
            )

    return errors


def check_next_recommended_date_estimate_consistency(instance):
    """厳守事項4準拠チェック。care_guide.next_recommended_date_is_estimateがtrueの
    場合は、本文に「入力メモに記載が無いための一般的な目安」である旨の打消し文言が
    含まれているかを確認する。falseの場合は、逆にこの打消し文言が含まれていないかを
    確認する(入力メモ由来の値であるにもかかわらず一般論扱いする文言が混入していれば
    矛盾の疑い)。
    """
    errors = []
    care_guide = instance.get("care_guide")
    if care_guide is None:
        return errors

    body = care_guide.get("body", "")
    is_estimate = care_guide.get("next_recommended_date_is_estimate")
    has_disclaimer = any(kw in body for kw in ESTIMATE_DISCLAIMER_KEYWORDS)

    if is_estimate is True and not has_disclaimer:
        errors.append(
            "care_guide: next_recommended_date_is_estimate=trueだが、本文に"
            "「メモに記載が無いための一般的な目安」である旨の打消し文言が"
            "見つかりません(厳守事項4違反の疑い)"
        )
    if is_estimate is False and has_disclaimer:
        errors.append(
            "care_guide: next_recommended_date_is_estimate=falseだが、本文に"
            "一般的な目安扱いを示す打消し文言が含まれています"
            "(フィールド値と本文の不一致の疑い)"
        )

    return errors


def check_no_out_of_scope_topics_in_generated_output(instance):
    """厳守事項6準拠チェック。status=generatedのとき、completion_report.body・
    care_guide.bodyに会員管理・予約受付・決済に関する話題への言及が紛れ込んでいないかを
    確認する(course-set-pashaの同名チェックと同じ位置づけ)。
    """
    errors = []
    if instance.get("status") != "generated":
        return errors

    texts = []
    completion_report = instance.get("completion_report")
    if completion_report:
        texts.append(("completion_report.body", completion_report.get("body", "")))
    care_guide = instance.get("care_guide")
    if care_guide:
        texts.append(("care_guide.body", care_guide.get("body", "")))

    for field_name, text in texts:
        for kw in OUT_OF_SCOPE_TOPIC_KEYWORDS:
            if kw in text:
                errors.append(
                    f"{field_name}: 会員管理・予約・決済に関する話題と疑われる語「{kw}」が"
                    "含まれています(厳守事項6違反の疑い)"
                )
    return errors


def _strip_additional_treatment_suffix(value):
    for suffix in ADDITIONAL_TREATMENT_SUFFIXES:
        if value.endswith(suffix) and len(value) > len(suffix):
            return value[: -len(suffix)]
    return value


def check_model_type_mentioned_in_text(instance):
    """厳守事項3準拠チェック(機種系統・号数の明示)。history_rows[*].model_type_and_capacity
    が入力メモから抽出できている場合(非null)、completion_report.bodyにも同じ記述が
    登場しているかを確認する。抽出できていない(null)場合はその要素をスキップする。
    2026-08-21改訂: history_rowの単一オブジェクトから配列(history_rows)化に伴い、
    複数台のケースでは要素ごとに検証する(course-set-pashaのエリア別チェックと同じ設計)。
    """
    errors = []
    history_rows = instance.get("history_rows")
    completion_report = instance.get("completion_report")
    if not history_rows or completion_report is None:
        return errors

    body = completion_report.get("body", "")
    for i, row in enumerate(history_rows):
        model_type = row.get("model_type_and_capacity")
        if not model_type:
            continue
        if model_type not in body:
            errors.append(
                f"history_rows[{i}]: 機種系統・号数「{model_type}」がcompletion_report.bodyに"
                "見つかりません(厳守事項3違反の疑い)"
            )
    return errors


def check_additional_treatment_mentioned_in_text(instance):
    """厳守事項3準拠チェック(追加施工の明示)。history_rows[*].additional_treatmentが
    「なし」系の値でない場合、completion_report.bodyにその施工内容への言及があるかを
    要素ごとに確認する。"""
    errors = []
    history_rows = instance.get("history_rows")
    completion_report = instance.get("completion_report")
    if not history_rows or completion_report is None:
        return errors

    body = completion_report.get("body", "")
    for i, row in enumerate(history_rows):
        additional_treatment = row.get("additional_treatment")
        if not additional_treatment or additional_treatment in NO_ADDITIONAL_TREATMENT_VALUES:
            continue
        keyword = _strip_additional_treatment_suffix(additional_treatment)
        if keyword not in body:
            errors.append(
                f"history_rows[{i}]: 追加施工「{additional_treatment}」がcompletion_report.bodyに"
                "見つかりません(厳守事項3違反の疑い)"
            )
    return errors


def check_next_recommended_date_history_care_guide_consistency(instance):
    """厳守事項4関連の追加チェック(構造化データと打消し文言の整合)。
    care_guide.next_recommended_date_is_estimate=false(=入力メモ由来の具体的な
    次回目安)を主張しているにもかかわらず、history_rows[*].next_recommended_dateが
    null/空の要素があれば、「メモ由来の日付」と自称しながら構造化フィールドが空という
    不整合の疑いとして要素ごとに報告する(schema/validate_test_cases.pyの
    cross-fieldルールと同じ設計)。逆にis_estimate=trueの場合は一般的な目安であり、
    history_rows側が空でも矛盾ではないためチェック対象外。
    check_next_recommended_date_estimate_consistencyが本文(打消し文言)側との
    整合を見るのに対し、こちらは構造化データ(history_rows)側との整合を見る。
    """
    errors = []
    care_guide = instance.get("care_guide")
    history_rows = instance.get("history_rows")
    if care_guide is None or not history_rows:
        return errors

    is_estimate = care_guide.get("next_recommended_date_is_estimate")
    if is_estimate is False:
        for i, row in enumerate(history_rows):
            if not row.get("next_recommended_date"):
                errors.append(
                    f"care_guide/history_rows[{i}]: next_recommended_date_is_estimate=false"
                    "(メモ由来の具体的な次回目安)にもかかわらずhistory_rows"
                    f"[{i}].next_recommended_dateが空です(構造化データとの不整合の疑い)"
                )
    return errors


def check_message_length_within_line_limit(instance):
    """character-limit-fallback-design.md準拠チェック。完全性のため、statusによらず
    format_reply_text()(cloud_function_webhook.py)がreply_client.reply()へそのまま渡す
    1通分のテキストが、LINE Messaging APIのテキストメッセージ上限
    (LINE_TEXT_MESSAGE_CHAR_LIMIT、UTF-16コード単位)を超えていないかを確認する。
    超過が検出された場合、エラーメッセージはLENGTH_LIMIT_ERROR_PREFIXで始まる
    (呼び出し元のcloud_function_webhook.pyが他の検証エラーと区別し、専用の
    フォールバック文言を選択するための目印)。

    2026-11-04改訂(フェーズ359): 当初はcompletion_report.body・care_guide.body
    (依頼者へ直接転送され「誤送信事故」に直結する2フィールド)のみが対象だったが、
    out_of_scope_message・missing_fields_request・subscription_procedure_notice.body・
    checkout_notice.bodyの4フィールドも、format_reply_text()により業者向けの1通として
    同じreply_client.reply()経由で送信される(character-limit-fallback-design.md
    作成当時は未着手だったstatus分岐がフェーズ54・6a・6bで後から追加され、この4フィールドは
    チェック対象に含まれていなかった)。うちout_of_scope_message・missing_fields_request
    はschema/output.schema.json上でもmaxLength制約のない自由記述のLLM出力であり、上限超過
    時に`reply_client.reply()`自体がLINE API側のエラーで失敗し業者への応答が一切届かなく
    なるリスクが未検証のまま残っていたため、一貫性のため他2フィールドも含め本チェックの
    対象に加えた。completion_report.body・care_guide.bodyと異なり、この4フィールドは
    依頼者への誤送信事故リスクそのものではない(業者本人向けの1通であり、拾われた場合は
    既存のLENGTH_LIMIT_FALLBACK_MESSAGEが代わりに送信される、character-limit-fallback-
    design.md「残課題」参照)。
    """
    errors = []
    for field_name, section_key, body_key in (
        ("completion_report.body", "completion_report", "body"),
        ("care_guide.body", "care_guide", "body"),
        ("subscription_procedure_notice.body", "subscription_procedure_notice", "body"),
        ("checkout_notice.body", "checkout_notice", "body"),
    ):
        section = instance.get(section_key)
        if not section:
            continue
        body = section.get(body_key, "")
        length = _utf16_code_unit_length(body)
        if length > LINE_TEXT_MESSAGE_CHAR_LIMIT:
            errors.append(
                f"{LENGTH_LIMIT_ERROR_PREFIX}: {field_name}がLINE文字数上限"
                f"({LINE_TEXT_MESSAGE_CHAR_LIMIT}文字、UTF-16コード単位)を超えています"
                f"({length}文字)"
            )
    for field_name in ("out_of_scope_message", "missing_fields_request"):
        body = instance.get(field_name)
        if not body:
            continue
        length = _utf16_code_unit_length(body)
        if length > LINE_TEXT_MESSAGE_CHAR_LIMIT:
            errors.append(
                f"{LENGTH_LIMIT_ERROR_PREFIX}: {field_name}がLINE文字数上限"
                f"({LINE_TEXT_MESSAGE_CHAR_LIMIT}文字、UTF-16コード単位)を超えています"
                f"({length}文字)"
            )
    return errors


def check_soft_length_threshold_for_monitoring(instance):
    """character-limit-fallback-design.md「残課題」(ソフト閾値)対応・フェーズ439。

    completion_report.body・care_guide.body(依頼者へ直接転送され、本来「数百文字程度」
    〈character-limit-fallback-design.md前提の再確認〉を想定している2フィールド)が
    LINE_TEXT_MESSAGE_SOFT_LENGTH_THRESHOLDを超えている場合に、(field_name, length)の
    タプルを返す。ハード上限チェック(check_message_length_within_line_limit)と異なり、
    戻り値はrun_all_checks()のerrorsに混ぜない・生成失敗扱いにしない・送信もそのまま行う
    (呼び出し元が任意でログ記録等の観測に使うためのみの関数)。空リスト=ソフト閾値以下。
    """
    exceeded = []
    for field_name, section_key, body_key in (
        ("completion_report.body", "completion_report", "body"),
        ("care_guide.body", "care_guide", "body"),
    ):
        section = instance.get(section_key)
        if not section:
            continue
        body = section.get(body_key, "")
        length = _utf16_code_unit_length(body)
        if length > LINE_TEXT_MESSAGE_SOFT_LENGTH_THRESHOLD:
            exceeded.append((field_name, length))
    return exceeded


def check_subscription_notice_consistency(instance):
    """厳守事項6a準拠チェック。subscription_procedure_notice.bodyの文言が、
    kind別の制約(subscription-cancellation-flow-design.md記載)と整合しているかを確認する。
    course-set-pashaのcheck_subscription_notice_consistency()と同じ位置づけ。

    - kind=cancellation_unclear: 厳守事項6a(iv)により、意思確認の一言のみを求めており、
      Stripeカスタマーポータルへの言及や手続き完了を前提にした文言を含んではならない
      (schema/output.schema.jsonのincludes_portal_link=falseとの整合)。
    - kind=cancellation_intent/downgrade_intent: includes_portal_link=trueが期待される
      ケースであり、本文中に実際にカスタマーポータルへの案内が含まれているかを突き合わせる。
    """
    errors = []
    notice = instance.get("subscription_procedure_notice")
    if notice is None:
        return errors

    kind = notice.get("kind")
    body = notice.get("body", "")
    body_mentions_portal = (
        any(kw in body for kw in PORTAL_KEYWORDS)
        or bool(LINK_PLACEHOLDER_PATTERN.search(body))
        or bool(SHORT_URL_DOMAIN_PATTERN.search(body))
    )
    body_mentions_completion = any(kw in body for kw in PROCEDURE_COMPLETION_KEYWORDS)

    if kind == "cancellation_unclear":
        if body_mentions_portal:
            errors.append(
                "subscription_procedure_notice: kind=cancellation_unclearだが本文に"
                "カスタマーポータルへの言及が含まれています(厳守事項6a(iv)違反の疑い)"
            )
        if body_mentions_completion:
            errors.append(
                "subscription_procedure_notice: kind=cancellation_unclearだが本文に"
                "手続き完了を前提にした文言が含まれています(厳守事項6a(iv)違反の疑い)"
            )
    elif kind in ("cancellation_intent", "downgrade_intent"):
        if notice.get("includes_portal_link") is True and not body_mentions_portal:
            errors.append(
                f"subscription_procedure_notice: kind={kind}・includes_portal_link=trueだが"
                "本文にカスタマーポータルへの言及が見つかりません(文言とフラグの不一致の疑い)"
            )

    return errors


def check_checkout_notice_consistency(instance):
    """厳守事項6b準拠チェック。checkout_notice.includes_checkout_urlはkindによらず
    常にfalseである設計(6b(i)、LLMが自己判断でCheckout SessionのURLを発行・案内
    しない)のため、フィールド値・本文の両方でこの前提が崩れていないかを確認する。
    course-set-pasha/kura-pashaのcheck_subscription_notice_consistency()とは異なり、
    「kindに応じてtrue/falseを使い分ける」設計ではなく「kindによらず常にfalse」という
    設計のため、まずincludes_checkout_url自体とbody中の実URLらしき記述の両方を
    kind共通でチェックする。

    加えてkind=checkout_intent_unclearのときは、厳守事項6b(iv)により意思確認の
    一言のみに留めるべきで、手続き完了を前提にした文言(6a(iv)と同じ
    PROCEDURE_COMPLETION_KEYWORDS)や、pricing_inquiry向けの案内であるはずの
    具体的なプラン名(CHECKOUT_PLAN_NAME_KEYWORDS)への言及が混入していないかを
    確認する。
    """
    errors = []
    notice = instance.get("checkout_notice")
    if notice is None:
        return errors

    kind = notice.get("kind")
    body = notice.get("body", "")
    body_mentions_url = (
        bool(LINK_PLACEHOLDER_PATTERN.search(body))
        or bool(SHORT_URL_DOMAIN_PATTERN.search(body))
    )

    if notice.get("includes_checkout_url") is True:
        errors.append(
            "checkout_notice: includes_checkout_url=trueは想定されていません"
            "(厳守事項6b(i)違反の疑い。LLMは自己判断でCheckout SessionのURLを"
            "発行・案内しない設計のため、kindによらず常にfalseのはず)"
        )
    if body_mentions_url:
        errors.append(
            "checkout_notice: bodyに実際のURLと疑われる記述が含まれています"
            "(厳守事項6b(i)違反の疑い。includes_checkout_urlは常にfalseの設計と矛盾)"
        )

    if kind == "checkout_intent_unclear":
        if any(kw in body for kw in PROCEDURE_COMPLETION_KEYWORDS):
            errors.append(
                "checkout_notice: kind=checkout_intent_unclearだが本文に"
                "手続き完了を前提にした文言が含まれています(厳守事項6b(iv)違反の疑い)"
            )
        if any(kw in body for kw in CHECKOUT_PLAN_NAME_KEYWORDS):
            errors.append(
                "checkout_notice: kind=checkout_intent_unclearだが本文に"
                "具体的なプラン名への言及が含まれています(厳守事項6b(iv)違反の疑い。"
                "pricing_inquiry向けの案内と混同している疑い)"
            )

    return errors


def check_no_third_party_name_leak_in_customer_facing_notices(instance):
    """厳守事項10準拠チェック(2026-09-26追加、フェーズ270、
    third-party-personal-info-inclusion-handling-design.md 4節・kura-pashaの
    check_no_third_party_name_leak_in_customer_facing_notices()と同じ、限定的な
    人名突き合わせ方式)。completion_report.third_party_names(入力メモから抽出された、
    受け手以外の第三者を特定できる氏名らしき文字列)が、依頼者または管理会社・オーナーへ
    実際に転送されるcompletion_report.body・care_guide.bodyの両方にそのまま出現して
    いないかを確認する。design.md 1節が明記する通り、本ventureはkura-pashaと異なり
    出力1(completion_report)も受け手へ転送される前提のため、kura-pashaでは対象外だった
    出力1側もここでは突き合わせ対象に含める(出力3のhistory_rowsは定型フィールドのみで
    自由記述欄が無いため対象外、design.md 1節参照)。

    design.md 4節が明記する通り、人名らしき文字列の抽出自体が信頼できる技術ではないため、
    本チェックはあくまで『明らかな見落としを拾う補助的な網』であり、厳守事項10の実効性の
    主体はプロンプト側の指示に置く。third_party_namesが未設定・空の場合は検証対象なしと
    して扱う(requiredフィールドではないため)。
    """
    errors = []
    completion_report = instance.get("completion_report")
    if not completion_report:
        return errors

    names = completion_report.get("third_party_names") or []
    completion_body = completion_report.get("body", "")
    care_guide = instance.get("care_guide")
    care_body = care_guide.get("body", "") if care_guide else ""

    for name in names:
        if not name:
            continue
        if name in completion_body:
            errors.append(
                f"completion_report.body: 第三者名候補「{name}」がそのまま含まれています"
                "(厳守事項10違反の疑い)"
            )
        if name in care_body:
            errors.append(
                f"care_guide.body: 第三者名候補「{name}」がそのまま含まれています"
                "(厳守事項10違反の疑い)"
            )
    return errors


def _collect_all_body_texts(instance):
    """厳守事項8(絵文字は終始不使用)の対象となる、全出力本文テキストを
    [(フィールド名, テキスト), ...]の形で集める。statusによらず対象を広く取る
    (kura-pasha/forklift-pasha/event-komiguai-pashaの同名関数と同じ方針)。"""
    texts = []

    out_of_scope_message = instance.get("out_of_scope_message")
    if out_of_scope_message:
        texts.append(("out_of_scope_message", out_of_scope_message))

    missing_fields_request = instance.get("missing_fields_request")
    if missing_fields_request:
        texts.append(("missing_fields_request", missing_fields_request))

    completion_report = instance.get("completion_report")
    if completion_report:
        body = completion_report.get("body")
        if body:
            texts.append(("completion_report.body", body))

    care_guide = instance.get("care_guide")
    if care_guide:
        body = care_guide.get("body")
        if body:
            texts.append(("care_guide.body", body))

    subscription_procedure_notice = instance.get("subscription_procedure_notice")
    if subscription_procedure_notice:
        body = subscription_procedure_notice.get("body")
        if body:
            texts.append(("subscription_procedure_notice.body", body))

    checkout_notice = instance.get("checkout_notice")
    if checkout_notice:
        body = checkout_notice.get("body")
        if body:
            texts.append(("checkout_notice.body", body))

    return texts


def check_no_emoji_anywhere(instance):
    """厳守事項8準拠チェック(tone-and-manner-guideline.md方針2・3)。依頼者向け・
    業者向けの全出力本文で絵文字ゼロを求める(course-set-pashaのSNS投稿文向けルール
    〈1〜2個まで許容〉とは異なり、kura-pasha/forklift-pasha/event-komiguai-pashaと
    同じ「全体で絵文字不使用」方針)。
    """
    errors = []
    for field_name, text in _collect_all_body_texts(instance):
        if EMOJI_PATTERN.search(text):
            errors.append(
                f"{field_name}: 絵文字が含まれています"
                "(厳守事項8違反の疑い、本venture全体で絵文字不使用)"
            )
    return errors


def check_no_heading_brackets_anywhere(instance):
    """tone-and-manner-guideline.md方針4準拠チェック。依頼者向け・業者向けの主要6出力
    (_collect_all_body_texts対象)に見出し記法【】が使われていないかを、statusによらず
    全体で確認する(check_no_emoji_anywhereと同じ対象範囲・同じ「全体で不使用」方針、
    event-komiguai-pashaの同名関数と同じ設計思想)。
    """
    errors = []
    for field_name, text in _collect_all_body_texts(instance):
        if HEADING_BRACKET_PATTERN.search(text):
            errors.append(
                f"{field_name}: 見出し記法【】が含まれています"
                "(tone-and-manner-guideline.md方針4違反の疑い、本venture全体で不使用)"
            )
    return errors


def run_all_checks(instance):
    """後処理チェックをまとめて実行し、エラーメッセージのリストを返す。"""
    errors = []
    errors += check_refrigerant_electrical_professional_judgement(instance)
    errors += check_management_company_liability_boilerplate(instance)
    errors += check_next_recommended_date_estimate_consistency(instance)
    errors += check_no_out_of_scope_topics_in_generated_output(instance)
    errors += check_model_type_mentioned_in_text(instance)
    errors += check_additional_treatment_mentioned_in_text(instance)
    errors += check_next_recommended_date_history_care_guide_consistency(instance)
    errors += check_subscription_notice_consistency(instance)
    errors += check_checkout_notice_consistency(instance)
    errors += check_message_length_within_line_limit(instance)
    errors += check_no_third_party_name_leak_in_customer_facing_notices(instance)
    errors += check_no_emoji_anywhere(instance)
    errors += check_no_heading_brackets_anywhere(instance)
    return errors
