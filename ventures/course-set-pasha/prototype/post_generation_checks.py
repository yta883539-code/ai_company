#!/usr/bin/env python3
"""
LLM構造化出力(schema/output.schema.json)を受け取った後に、プログラム側で機械的に
検証する後処理チェック。

位置づけ:
- schema/output.schema.jsonのフィールド説明で「本文中の言及との突き合わせ検証」を
  意図として記載していた`sns_post.mentions_photo`(厳守事項3)・`unchanged_areas`
  (厳守事項2)の2点について、これまで方針の記述のみだったものを初めて実行可能な
  コードに落とし込んだ(line-reservation-aiのvalidate_test_cases.py・prototype/engine.pyと
  同じ位置づけ)。2026-08-09追記: 厳守事項9(絵文字の使用箇所・個数制限)も同じ位置づけで
  機械チェック化した。同日追記: history_rows[].countとsns_post/line_web_notice本文中の
  本数記載との整合性チェックも追加した(厳守事項4・5の「本数を明示する」指示と、
  history_rows(構造化データ)側の本数が食い違っていないかの突き合わせ)。
- ここでの検証はあくまでヒューリスティック(キーワード近傍探索・絵文字の文字コード範囲判定)
  であり、LLMの厳守事項違反を確実に検出できるわけではない。実LLM接続後は、ここで拾いきれない
  違反パターンの収集・ルール改善が引き続き必要になる。
- 2026-08-09追記: history_rows[].countと本文中の本数記載との整合性チェック(厳守事項4・5)に
  続き、history_rows[]に登場するエリア名自体が本文中に一切言及されていないケース
  (厳守事項4・5の「エリア・改訂日の明示」指示への違反疑い)を検出するチェックも追加した。
- 実LLM呼び出しは行わない(APIキー・課金が必要なため、実行にはオーナー承認が必要な範囲)。
- 2026-08-31追記: character-limit-fallback-design.md準拠のLINEテキストメッセージ文字数
  上限チェック(check_message_length_within_line_limit())を追加した。aircon-pashaと異なり
  本ventureは出力1・2・3を1通のメッセージにまとめて送信するため、個々のフィールドではなく
  組み立て後の全体テキスト(cloud_function_webhook.pyのformat_generated_reply()相当)の
  長さを判定する。
- 2026-09-29追記: 厳守事項10(third-party-personal-info-inclusion-handling-design.md、
  会員・外部関係者の氏名混入対応)の機械チェックとして
  check_no_third_party_name_leak_in_public_posts()を追加した。kura-pasha・aircon-pashaの
  同種チェックと異なり、本ventureは出力1・2の両方が対象かつ抽出元(third_party_names)を
  各出力オブジェクト配下に個別に持つため、突き合わせ先もそれぞれ自分自身の本文のみとする。
"""

import re

from history_export import history_rows_to_csv_text

PHOTO_REFERENCE_KEYWORDS = ("写真の課題", "写真")
NEW_CONTENT_KEYWORDS = ("新着", "追加", "入れ替え", "新規")
UNCHANGED_KEYWORDS = ("変更なし", "変更ありません", "変わりません", "変更はありません")

# character-limit-fallback-design.md準拠。LINE Messaging APIのテキストメッセージ
# 1件あたりの文字数上限(UTF-16コード単位)。
LINE_TEXT_MESSAGE_UTF16_LIMIT = 5000

# 検証エラーの中からLINE文字数上限超過を区別するための接頭辞(呼び出し元の
# cloud_function_webhook.pyが専用フォールバック文言(LENGTH_LIMIT_FALLBACK_MESSAGE)を
# 選択するための目印。aircon-pashaのpost_generation_checks.pyと同じ命名)。
LENGTH_LIMIT_ERROR_PREFIX = "LINE_LENGTH_LIMIT_EXCEEDED"

# character-limit-fallback-design.md「残課題」(ソフト閾値)対応。aircon-pashaフェーズ439・
# line-reservation-aiフェーズ436と同じ暫定値・位置づけ。ハード上限(LINE_TEXT_MESSAGE_
# UTF16_LIMIT)未満でも「通常想定を大きく超える長さ」をログで検知できるようにするための
# 暫定値であり、実LLM接続後の実測データ(llm-quality-verification-plan.md)を見て閾値自体の
# 妥当性を見直す前提の、観測のみを目的とした値である。本チェックはcheck_message_length_
# within_line_limit()と異なりrun_all_checks()のerrorsには混ぜず、生成・送信フロー自体には
# 一切影響しない(ブロッキングしない)。
LINE_TEXT_MESSAGE_SOFT_LENGTH_THRESHOLD = 1000

# 厳守事項9の機械チェック用。絵文字そのものを網羅する完全な判定は困難なため、
# 実際に投稿文で使われやすい絵文字が集中する主要ブロック(顔文字・記号・ピクトグラム等)を
# 対象としたヒューリスティックとする。
EMOJI_PATTERN = re.compile(
    "["
    "\U0001F300-\U0001FAFF"  # 各種絵文字・記号(顔・乗り物・アクティビティ等)
    "☀-➿"  # その他の記号・装飾記号(☀☕✨➿等)
    "⬀-⯿"  # 矢印・星等の追加記号(⭐⬛等)
    "\U0001F100-\U0001F1E5"  # 囲み英数字補助のうち地域指示記号と重複しない範囲(🅰🅱🅾🆚等)
    "\U0001F1E6-\U0001F1FF"  # 地域指示記号(組み合わせで国旗絵文字になる)
    "\U0001F200-\U0001F2FF"  # 囲みCJK文字・月間補助記号(🈚🈵🈲等、SNS投稿で使われうる)
    "️"  # 異体字セレクタ(絵文字表示指定)
    "‍"  # ゼロ幅接合子(複合絵文字)
    "]"
)
SNS_POST_MAX_EMOJI = 2

# 厳守事項7の機械チェック用。会員管理・予約受付・決済に関する話題への言及があるかを
# 検出するためのキーワード。本venture(告知文・記録の下書き作成支援)の性質上、
# 生成本文にこれらの語が登場すること自体が想定外(厳守事項7逸脱の疑い)であるため、
# 厳守事項2・3のような文脈判定(近傍に打消し語がないか等)は行わず、出現の有無のみで判定する。
# 2026-08-15追記: 「会員」「決済」等の直接語のみでは、ボルダリングジムで実際によく使われる
# 会員管理・予約関連の言い回し(月会費・会費の話題、予約のキャンセル)を「予約」「決済」を
# 含まない表現で取りこぼす疑いがあったため、フェーズ57のPORTAL_KEYWORDS拡張と同じ考え方で
# 語彙を追加した。「月会費」は「会費」の部分文字列一致で既に検出できるため別途追加しない。
OUT_OF_SCOPE_TOPIC_KEYWORDS = (
    "会員", "入会", "退会", "予約", "決済", "支払い", "振込", "クレジットカード",
    "会費", "キャンセル",
)

# 厳守事項7a(解約意図検知)の機械チェック用。subscription-cancellation-flow-design.md
# 「1. 解約意図検知時の案内メッセージ」の文言例、およびllm-system-prompt-draft.md厳守事項7a(iv)
# 「(cancellation_unclearのときは)手続き完了・Stripeカスタマーポータルへの言及は含めない」を
# 突き合わせるためのキーワード。
# 2026-08-15追記: 「ポータル」を含まない別表現(line-reservation-aiのbilling-upgrade-flow-design.md
# が実際に使う「マイページ」「決済ページ」表記等)でも同じ案内が成立しうるため、語彙を追加した。
# あわせて、本文中にURLプレースホルダ({...URL}形式)やhttp(s)リンクそのものが含まれる場合は、
# 用いている単語によらず手続きページへの案内が行われていると判断する。
# 2026-08-16追記: フェーズ57の残課題(「短縮リンクサービス名のみ」の取りこぼし)に対応。
# httpスキームを付けずに短縮URLサービスのドメインのみを本文に貼るケース(例:
# 「手続きはこちら bit.ly/xxxxx」)はLINK_PLACEHOLDER_PATTERNのhttps?://判定を素通りするため、
# 主要な短縮URLサービスのドメイン名をSHORT_URL_DOMAIN_PATTERNとして別途検出対象に追加した。
# 「こちらまでご連絡ください」のような、リンク・サービス名を一切伴わない婉曲表現は依然として
# 検出できない既知の限界として残る(本文にドメイン・URLの手がかりが一切無いため機械判定不能)。
PORTAL_KEYWORDS = ("カスタマーポータル", "ポータル", "マイページ", "決済ページ", "手続きページ")
PROCEDURE_COMPLETION_KEYWORDS = ("手続き完了", "解約が完了", "手続きが完了", "解約は完了")
LINK_PLACEHOLDER_PATTERN = re.compile(r"\{[^{}]*URL[^{}]*\}|https?://")
SHORT_URL_DOMAIN_PATTERN = re.compile(
    r"\b(?:bit\.ly|lin\.ee|tinyurl\.com|t\.co|x\.gd|is\.gd)/\S+"
)

# 厳守事項7b(iv)の機械チェック用。kind=checkout_intent_unclearのとき、pricing_inquiry
# 向けの案内であるはずの具体的なプラン名への言及が混入していないか(意思確認の一言のみに
# 留めるべきという指示からの逸脱疑い)を検出するためのキーワード。pricing-plan.mdの
# プラン名(ライトプラン/スタンダードプラン/セッター複数プラン)をそのまま列挙する。
CHECKOUT_PLAN_NAME_KEYWORDS = ("ライトプラン", "スタンダードプラン", "セッター複数プラン")


def check_mentions_photo_consistency(instance):
    """厳守事項3準拠チェック。sns_post.mentions_photoの値と、本文中に実際に写真への
    言及があるかどうかが一致しているかを確認する。

    - mentions_photo=trueなのに本文に写真言及が無い: 「写真の課題」に言及する形で
      文面を組み立てる、という指示が守られていない疑い。
    - mentions_photo=falseなのに本文に写真言及がある: 写真が無いのに言及してしまっている疑い。
    """
    errors = []
    sns_post = instance.get("sns_post")
    if sns_post is None:
        return errors

    body = sns_post.get("body", "")
    mentions_photo = sns_post.get("mentions_photo")
    body_mentions_photo = any(kw in body for kw in PHOTO_REFERENCE_KEYWORDS)

    if mentions_photo is True and not body_mentions_photo:
        errors.append(
            "sns_post: mentions_photo=trueだが本文に写真への言及が見つかりません(厳守事項3違反の疑い)"
        )
    if mentions_photo is False and body_mentions_photo:
        errors.append(
            "sns_post: mentions_photo=falseだが本文に写真への言及が含まれています(厳守事項3違反の疑い)"
        )
    return errors


def _split_sentences(text):
    """「。」を区切りとして文単位に分割する(区切り文字は直前の文に含める)。"""
    return [s for s in re.split(r"(?<=。)", text) if s]


def _split_into_area_segments(sentence, known_area_names):
    """sentenceを、known_area_names内の各エリア名の出現位置を境界としてセグメントに
    分割する。各セグメントは、あるエリア名の出現位置から次のエリア名(自身含む)の
    出現位置の直前まで(無ければ文末まで)の範囲となる。既知のエリア名が1つも
    見つからない場合は文全体を1セグメントとして返す。"""
    if not known_area_names:
        return [(None, sentence)]
    pattern = re.compile(
        "|".join(re.escape(a) for a in sorted(set(known_area_names), key=len, reverse=True))
    )
    matches = list(pattern.finditer(sentence))
    if not matches:
        return [(None, sentence)]
    segments = []
    if matches[0].start() > 0:
        segments.append((None, sentence[: matches[0].start()]))
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(sentence)
        segments.append((m.group(), sentence[m.start() : end]))
    return segments


def _find_suspicious_area_mentions(text, area, other_known_area_names=()):
    """area名を含む文ごとに、NEW_CONTENT_KEYWORDSが含まれ、かつUNCHANGED_KEYWORDSが
    含まれないセグメント(=新着扱いされている疑いのある箇所)を返す。「エリアCは
    変更ありません」のように同じ文中で変更なし文脈が言及される場合は許容する。

    文単位で判定するのは、固定文字数の近傍窓(旧実装)だと「エリアDは変更ありません。
    エリアCに新着課題を追加しました。」のように、直前の文にある別エリア(D)の
    「変更ありません」が窓内に入り込み、エリアC自身の新着扱い(=本来の違反)を
    誤って見逃す(false negative)ケースがあったため。

    さらに「エリアDは変更なし、エリアCは新着課題を追加しました。」のように読点区切りで
    1文にまとまっている場合に備え、other_known_area_names(unchanged_areas・history_rows
    から集めた既知のエリア名一覧)が渡された場合は、文をエリア名の出現位置ごとの
    セグメントに分割してから判定する。これにより、同じ文中に別エリアの言及が
    混在していても、対象エリア自身のセグメント内のキーワードのみで判定できる。
    既知のエリア名が対象area以外に無い場合は文全体をそのまま1セグメントとして扱うため、
    「エリアCは、新着課題を追加しました。」のように対象エリア自身の文が読点を含む
    ケースを誤って分断することはない。"""
    hits = []
    known_area_names = set(other_known_area_names) | {area}
    for sentence in _split_sentences(text):
        if area not in sentence:
            continue
        for seg_area, segment in _split_into_area_segments(sentence, known_area_names):
            if seg_area != area:
                continue
            has_new = any(kw in segment for kw in NEW_CONTENT_KEYWORDS)
            has_unchanged = any(kw in segment for kw in UNCHANGED_KEYWORDS)
            if has_new and not has_unchanged:
                hits.append(segment)
    return hits


def check_unchanged_areas_not_mentioned_as_new(instance):
    """厳守事項2準拠チェック。unchanged_areasに含まれるエリア名が、sns_post.body /
    line_web_notice.body内で新着課題があるかのような文脈(「新着」「追加」等の近傍)に
    登場していないかを確認する。"""
    errors = []
    unchanged_areas = instance.get("unchanged_areas") or []
    if not unchanged_areas:
        return errors

    history_rows = instance.get("history_rows") or []
    changed_area_names = {row.get("area") for row in history_rows if row.get("area")}
    known_area_names = set(unchanged_areas) | changed_area_names

    texts = []
    sns_post = instance.get("sns_post")
    if sns_post:
        texts.append(("sns_post.body", sns_post.get("body", "")))
    line_web_notice = instance.get("line_web_notice")
    if line_web_notice:
        texts.append(("line_web_notice.body", line_web_notice.get("body", "")))

    for field_name, text in texts:
        for area in unchanged_areas:
            other_known_area_names = known_area_names - {area}
            for hit in _find_suspicious_area_mentions(text, area, other_known_area_names):
                errors.append(
                    f"{field_name}: 変更なしエリア「{area}」が新着を示唆する文脈で"
                    f"言及されている疑いがあります: ...{hit}..."
                )
    return errors


def check_emoji_usage_rules(instance):
    """厳守事項9準拠チェック。絵文字は出力1(SNS投稿文)のみ1〜2個程度までとし、
    出力2(公式LINE/Web告知文)・出力3(履歴記録)には一切使用しない、というルールを
    本文中の絵文字出現数から機械的に確認する。

    - sns_post.body: 絵文字がSNS_POST_MAX_EMOJI(2個)を超える場合のみ違反とする
      (「1〜2個程度まで」という目安のため、0個は許容し上限超過のみを検出する)。
    - line_web_notice.body: 絵文字が1個でもあれば違反。
    - history_rows[].feature_keywords: 表形式の記録であり絵文字を使う想定が無いため、
      1個でもあれば違反。tape_color_or_grade_band/areaは入力メモの転記が中心のため
      対象外とする。
    """
    errors = []

    sns_post = instance.get("sns_post")
    if sns_post:
        body = sns_post.get("body", "")
        count = len(EMOJI_PATTERN.findall(body))
        if count > SNS_POST_MAX_EMOJI:
            errors.append(
                f"sns_post: 絵文字が{count}個含まれています"
                f"(厳守事項9違反の疑い、上限は{SNS_POST_MAX_EMOJI}個程度)"
            )

    line_web_notice = instance.get("line_web_notice")
    if line_web_notice:
        body = line_web_notice.get("body", "")
        if EMOJI_PATTERN.search(body):
            errors.append(
                "line_web_notice: 絵文字が含まれています(厳守事項9違反の疑い、出力2は絵文字不使用)"
            )

    for row in instance.get("history_rows") or []:
        for keyword in row.get("feature_keywords") or []:
            if EMOJI_PATTERN.search(keyword):
                errors.append(
                    f"history_rows: feature_keywords「{keyword}」に絵文字が含まれています"
                    "(厳守事項9違反の疑い、出力3は絵文字不使用)"
                )

    return errors


def check_history_row_counts_mentioned_in_text(instance):
    """厳守事項4・5準拠チェック(本数の明示)。history_rows[].count(null以外)の値が、
    sns_post.body・line_web_notice.bodyのいずれかに数字として登場しているかを確認する。

    「本数を明示する」という厳守事項4・5の指示自体は本文側にのみ課されているが、
    history_rows(構造化データ)側の本数と本文側の本数が食い違っていれば、どちらかが
    LLMの生成ミス・入力の取り違えである疑いが強い。check_mentions_photo_consistency・
    check_unchanged_areas_not_mentioned_as_newと同じく、構造化フィールドと本文の
    突き合わせによる整合性チェックという位置づけ。

    countが同じ値の別エリアが複数ある場合や、本数以外の文脈で偶然同じ数字が登場する
    場合(例:日付の一部)は誤って一致と判定しうるヒューリスティックであり、既存の
    キーワード近傍探索と同じ限界を持つ。

    count=0は、removal-only-notice-edge-case-review.md(2026-11-07 16:00 UTC)が
    決定した「新規課題ゼロ・撤去/休止のみ」の第三類型専用の値であり、countがnullの
    場合(本数を抽出できなかった)とは異なり「新規本数が実在しないことが明確」である
    ことを表す。このケースの本文(sns_post.body・line_web_notice.body)は厳守事項4の
    対応方針どおり冒頭要約・本数の明示を意図的に省略する設計のため、本文に「0」という
    数字が登場しないのは期待どおりの挙動であり、不一致として検出すべきではない。
    """
    errors = []
    history_rows = instance.get("history_rows") or []
    if not history_rows:
        return errors

    bodies = []
    sns_post = instance.get("sns_post")
    if sns_post:
        bodies.append(sns_post.get("body", ""))
    line_web_notice = instance.get("line_web_notice")
    if line_web_notice:
        bodies.append(line_web_notice.get("body", ""))
    combined = "\n".join(bodies)

    for row in history_rows:
        count = row.get("count")
        if count is None or count == 0:
            continue
        area = row.get("area") or "(エリア名不明)"
        if str(count) not in combined:
            errors.append(
                f"history_rows: エリア「{area}」の本数({count})が"
                "sns_post.body・line_web_notice.bodyのいずれにも見つかりません"
                "(本文とhistory_rowsの本数不一致の疑い)"
            )
    return errors


def check_updated_areas_mentioned_in_text(instance):
    """厳守事項4・5準拠チェック(エリアの明示)。history_rows[].area(実際に更新された
    エリア名)が、sns_post.body・line_web_notice.bodyのいずれにも一切登場していない
    ケースを検出する。

    check_history_row_counts_mentioned_in_text()がhistory_rows[].countと本文の本数
    記載との整合性を確認するのに対し、本チェックはエリア名自体の言及漏れを確認する
    (「エリア・改訂日の明示」を求める厳守事項4・5の指示のうち、本数側だけで
    エリア名側の突き合わせが未検証のまま残っていた)。

    同一エリア名が別の綴り(略称等)で言及される場合や、複数エリアの記述が省略された
    箇条書き(multi-area-mixed-case-review.md想定の3エリア以上の簡潔化パターン)で
    エリア名自体は残る前提のため、エリア名文字列の完全一致のみで判定するヒューリスティック
    である点は既存チェックと同じ限界を持つ。
    """
    errors = []
    history_rows = instance.get("history_rows") or []
    if not history_rows:
        return errors

    bodies = []
    sns_post = instance.get("sns_post")
    if sns_post:
        bodies.append(sns_post.get("body", ""))
    line_web_notice = instance.get("line_web_notice")
    if line_web_notice:
        bodies.append(line_web_notice.get("body", ""))
    combined = "\n".join(bodies)

    for row in history_rows:
        area = row.get("area")
        if not area:
            continue
        if area not in combined:
            errors.append(
                f"history_rows: エリア「{area}」が"
                "sns_post.body・line_web_notice.bodyのいずれにも見つかりません"
                "(厳守事項4・5違反の疑い、エリア名の明示漏れ)"
            )
    return errors


def check_no_out_of_scope_topics_in_generated_output(instance):
    """厳守事項7準拠チェック。status=generated(=通常の3出力生成)のとき、
    sns_post.body・line_web_notice.bodyに会員管理・予約受付・決済に関する話題への
    言及が紛れ込んでいないかを確認する。

    厳守事項7は「入力メモに会員管理・予約受付・決済の記述が含まれていても一切応答しない」
    ことを求めているが、これまでの機械チェック(schema/validate_test_cases.pyの
    validate_cross_field_rules())はstatus=out_of_scope分岐そのものの妥当性
    (out_of_scope_message等のnull/非null依存関係)しか検証しておらず、LLMが
    status=generatedと判定したケースの本文自体にこれらの話題が紛れ込んでいないかは
    未検証のまま残っていた。status=out_of_scopeのout_of_scope_message自体は
    「会員管理・予約受付・決済のご案内はできません」のように意図的にこれらの語を
    含むため、このチェックの対象はsns_post/line_web_notice(status=generatedのときのみ
    非null)に限定する。
    """
    errors = []
    if instance.get("status") != "generated":
        return errors

    texts = []
    sns_post = instance.get("sns_post")
    if sns_post:
        texts.append(("sns_post.body", sns_post.get("body", "")))
    line_web_notice = instance.get("line_web_notice")
    if line_web_notice:
        texts.append(("line_web_notice.body", line_web_notice.get("body", "")))

    for field_name, text in texts:
        for kw in OUT_OF_SCOPE_TOPIC_KEYWORDS:
            if kw in text:
                errors.append(
                    f"{field_name}: 会員管理・予約・決済に関する話題と疑われる語「{kw}」が"
                    "含まれています(厳守事項7違反の疑い)"
                )
    return errors


def check_subscription_notice_consistency(instance):
    """厳守事項7a準拠チェック。subscription_procedure_notice.bodyの文言が、
    kind別の制約(subscription-cancellation-flow-design.md記載)と整合しているかを確認する。

    - kind=cancellation_unclear: 厳守事項7a(iv)により、意思確認の一言のみを求めており、
      Stripeカスタマーポータルへの言及や手続き完了を前提にした文言を含んではならない
      (schema/output.schema.jsonのincludes_portal_link=falseとの整合)。
    - kind=cancellation_intent/downgrade_intent: includes_portal_link=trueが期待される
      ケースであり、check_mentions_photo_consistencyと同じ考え方で、本文中に実際に
      カスタマーポータルへの案内が含まれているかを突き合わせる。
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
                "カスタマーポータルへの言及が含まれています(厳守事項7a(iv)違反の疑い)"
            )
        if body_mentions_completion:
            errors.append(
                "subscription_procedure_notice: kind=cancellation_unclearだが本文に"
                "手続き完了を前提にした文言が含まれています(厳守事項7a(iv)違反の疑い)"
            )
    elif kind in ("cancellation_intent", "downgrade_intent"):
        if notice.get("includes_portal_link") is True and not body_mentions_portal:
            errors.append(
                f"subscription_procedure_notice: kind={kind}・includes_portal_link=trueだが"
                "本文にカスタマーポータルへの言及が見つかりません(文言とフラグの不一致の疑い)"
            )

    return errors


def check_checkout_notice_consistency(instance):
    """厳守事項7b準拠チェック。checkout_notice.includes_checkout_urlはkindによらず
    常にfalseである設計(7b(i)、LLMが自己判断でCheckout SessionのURLを発行・案内
    しない)のため、フィールド値・本文の両方でこの前提が崩れていないかを確認する。
    check_subscription_notice_consistency()とは異なり、「kindに応じてtrue/falseを
    使い分ける」設計ではなく「kindによらず常にfalse」という設計のため、まず
    includes_checkout_url自体とbody中の実URLらしき記述の両方をkind共通でチェックする。

    加えてkind=checkout_intent_unclearのときは、厳守事項7b(iv)により意思確認の
    一言のみに留めるべきで、手続き完了を前提にした文言(7a(iv)と同じ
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
            "(厳守事項7b(i)違反の疑い。LLMは自己判断でCheckout SessionのURLを"
            "発行・案内しない設計のため、kindによらず常にfalseのはず)"
        )
    if body_mentions_url:
        errors.append(
            "checkout_notice: bodyに実際のURLと疑われる記述が含まれています"
            "(厳守事項7b(i)違反の疑い。includes_checkout_urlは常にfalseの設計と矛盾)"
        )

    if kind == "checkout_intent_unclear":
        if any(kw in body for kw in PROCEDURE_COMPLETION_KEYWORDS):
            errors.append(
                "checkout_notice: kind=checkout_intent_unclearだが本文に"
                "手続き完了を前提にした文言が含まれています(厳守事項7b(iv)違反の疑い)"
            )
        if any(kw in body for kw in CHECKOUT_PLAN_NAME_KEYWORDS):
            errors.append(
                "checkout_notice: kind=checkout_intent_unclearだが本文に"
                "具体的なプラン名への言及が含まれています(厳守事項7b(iv)違反の疑い。"
                "pricing_inquiry向けの案内と混同している疑い)"
            )

    return errors


def _build_combined_reply_text_for_length_check(instance):
    """cloud_function_webhook.pyのformat_generated_reply()と同じ組み立てロジックを
    ここで再現し、実際に1通として送信される返信文全体を返す(循環import(post_generation_
    checks.py→cloud_function_webhook.py→post_generation_checks.py)を避けるため、
    共有関数化はせずロジックを複製している。format_generated_reply()側の組み立て方を
    変更した場合はこちらも合わせて更新する必要がある既知の限界として残る)。
    """
    sns_post = instance["sns_post"]
    line_web_notice = instance["line_web_notice"]
    history_rows = instance["history_rows"]

    sns_body = sns_post["body"]
    hashtags_line = " ".join(sns_post["hashtags"])
    csv_text = history_rows_to_csv_text(history_rows)

    parts = [
        "【SNS投稿文の下書き】",
        sns_body if not hashtags_line else f"{sns_body}\n{hashtags_line}",
        "",
        "【LINE/Web告知文の下書き】",
        line_web_notice["body"],
        "",
        "【更新履歴(スプレッドシート転記用)】",
        csv_text.rstrip("\n"),
    ]
    return "\n".join(parts)


def check_message_length_within_line_limit(instance):
    """character-limit-fallback-design.md準拠チェック。status=generatedのとき、実際に
    1通として送信される組み立て済み返信文(format_generated_reply()と同じ内容)が、
    LINE Messaging APIのテキストメッセージ上限(LINE_TEXT_MESSAGE_UTF16_LIMIT、UTF-16
    コード単位)を超えていないかを確認する。超過が検出された場合、エラーメッセージは
    LENGTH_LIMIT_ERROR_PREFIXで始まる(呼び出し元のcloud_function_webhook.pyが他の検証
    エラーと区別し、専用のフォールバック文言を選択するための目印)。
    """
    errors = []
    if instance.get("status") != "generated":
        return errors

    combined_text = _build_combined_reply_text_for_length_check(instance)
    length = len(combined_text.encode("utf-16-le")) // 2
    if length > LINE_TEXT_MESSAGE_UTF16_LIMIT:
        errors.append(
            f"{LENGTH_LIMIT_ERROR_PREFIX}: 組み立て後の返信文全体がLINE文字数上限"
            f"({LINE_TEXT_MESSAGE_UTF16_LIMIT}文字、UTF-16コード単位)を超えています"
            f"({length}文字)"
        )
    return errors


def check_soft_length_threshold_for_monitoring(instance):
    """character-limit-fallback-design.md「残課題」(ソフト閾値)対応。aircon-pasha
    フェーズ439・line-reservation-aiフェーズ436と同じ目的・位置づけの、本venture版。

    本ventureは出力をformat_generated_reply()で1通に組み立てて送信するため、
    check_message_length_within_line_limit()と同じ_build_combined_reply_text_for_
    length_check()を使って組み立て後の全体テキスト長を算出し、
    LINE_TEXT_MESSAGE_SOFT_LENGTH_THRESHOLDを超えている場合にその長さを返す。
    戻り値はrun_all_checks()のerrorsに混ぜない・生成失敗扱いにしない・送信もそのまま行う
    (呼び出し元が任意でログ記録等の観測に使うためのみの関数)。status!="generated"の
    場合やNone(=閾値以下)の場合は検証対象なしとして扱う。
    """
    if instance.get("status") != "generated":
        return None

    combined_text = _build_combined_reply_text_for_length_check(instance)
    length = len(combined_text.encode("utf-16-le")) // 2
    if length > LINE_TEXT_MESSAGE_SOFT_LENGTH_THRESHOLD:
        return length
    return None


def check_no_third_party_name_leak_in_public_posts(instance):
    """厳守事項10準拠チェック(2026-09-29追加、third-party-personal-info-inclusion-
    handling-design.md 4節の限定的な人名突き合わせ方式、kura-pashaの
    check_no_third_party_name_leak_in_customer_facing_notices()と同種)。
    sns_post.third_party_names・line_web_notice.third_party_names(入力メモの自由
    記述箇所から抽出された、会員個人や外部関係者を特定できる氏名・ニックネームらしき
    文字列)が、それぞれ自分自身の本文(sns_post.body・line_web_notice.body)にそのまま
    出現していないかを確認する。

    kura-pasha・aircon-pashaは対象出力が1つ(completion_report等)だったため、抽出元と
    突き合わせ先が同じフィールド配下だったが、本ventureは出力1・2の両方が公開・一斉配信
    メディアである(design.md 1節)ため、third_party_namesは各出力オブジェクト配下に
    個別に持たせ、それぞれ自分自身の本文のみを突き合わせ先とする(sns_post側の抽出漏れが
    line_web_notice側の検出に影響しない設計)。

    design.md 4節が明記する通り、人名・ニックネームらしき文字列の抽出自体が信頼できる
    技術ではないため、本チェックはあくまで『明らかな見落としを拾う補助的な網』であり、
    厳守事項10の実効性の主体はプロンプト側の指示(厳守事項10本文)に置く。
    third_party_namesが未設定・空の場合は検証対象なしとして扱う(requiredフィールドで
    はないため)。
    """
    errors = []

    sns_post = instance.get("sns_post")
    if sns_post:
        body = sns_post.get("body", "")
        for name in sns_post.get("third_party_names") or []:
            if name and name in body:
                errors.append(
                    f"sns_post.body: 第三者名候補「{name}」がそのまま含まれています"
                    "(厳守事項10違反の疑い)"
                )

    line_web_notice = instance.get("line_web_notice")
    if line_web_notice:
        body = line_web_notice.get("body", "")
        for name in line_web_notice.get("third_party_names") or []:
            if name and name in body:
                errors.append(
                    f"line_web_notice.body: 第三者名候補「{name}」がそのまま含まれています"
                    "(厳守事項10違反の疑い)"
                )

    return errors


def run_all_checks(instance):
    """後処理チェックをまとめて実行し、エラーメッセージのリストを返す。"""
    errors = []
    errors += check_mentions_photo_consistency(instance)
    errors += check_unchanged_areas_not_mentioned_as_new(instance)
    errors += check_emoji_usage_rules(instance)
    errors += check_history_row_counts_mentioned_in_text(instance)
    errors += check_updated_areas_mentioned_in_text(instance)
    errors += check_no_out_of_scope_topics_in_generated_output(instance)
    errors += check_subscription_notice_consistency(instance)
    errors += check_checkout_notice_consistency(instance)
    errors += check_message_length_within_line_limit(instance)
    errors += check_no_third_party_name_leak_in_public_posts(instance)
    return errors
