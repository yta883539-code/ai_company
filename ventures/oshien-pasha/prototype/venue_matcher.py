"""venue-name-normalization-design.md (フェーズ16/17/22/25) の段階的マッチング設計の実コード化。

手順: 1.正規化 -> 2.正式名称完全一致 -> 3.エイリアス完全一致 ->
      3.5.混同注意リスト(ambiguity-watchlist.json)照合 -> 4.部分一致フォールバック(留保付き) ->
      5.非該当。

schema/output.schema.json本体はmatch_confidence拡張・venue_operational_status_note追加を
実LLM安定生成未検証のため見送り中(venue-name-normalization-design.md「schemaへの反映について」・
venue-operational-status-output-reflection-design.md 3節)であり、本モジュールもその方針を
踏襲し、戻り値はoutput.schema.jsonの`venue_matched`/`nearest_station_note`に加えて、
将来のスキーマ拡張時に使う内部情報(`match_confidence`・`operational_status_note`)を
別フィールドとして保持するに留める(LLMへの直接結線・schema変更は行わない)。

一方、`info_caution_note`(output.schema.jsonの`venue_info_caution_note`に対応)は
venue-info-staleness-output-reflection-design.md(フェーズ169)で既にschema反映方針が
確定済みのため、上記の見送り方針の対象外とする。venue_masterの`naming_rights`・
`last_verified_date`という単一会場の生データから機械的に導出できる注記であり、
`_operational_status_note()`と同じ「venue_matcher.pyが単一会場の生データから注記文字列を
組み立てる」責務分担(venue-matcher-llm-postprocessing-integration-design.md参照)に
揃え、本モジュール側で組み立てる。
"""
import datetime
import unicodedata

STALE_THRESHOLD_DAYS = 180

NAMING_RIGHTS_CAUTION_NOTE = (
    "この会場の名称はネーミングライツ契約により変更される場合があります。"
    "最新の正式名称は主催者・会場公式サイトでご確認ください。"
)
STALE_INFO_CAUTION_NOTE = (
    "会場情報の確認から時間が経過しているため、"
    "最新情報は主催者・会場公式サイトでご確認ください。"
)


PREFECTURE_MISMATCH_CAUTION_NOTE_TEMPLATE = (
    "入力メモの地名表記(「{mentioned}」)と、会場マスタ上の実際の開催都道府県"
    "(「{matched}」)が異なる可能性があります。日程・交通手段の前提が入れ違っていないか、"
    "念のためご確認をお願いします。"
)


def _normalize(text):
    text = unicodedata.normalize("NFKC", text)
    text = text.replace("　", " ").strip()
    while "  " in text:
        text = text.replace("  ", " ")
    return text


def _operational_status_note(venue):
    status = venue.get("operational_status", "active")
    if status == "active":
        return None
    if status == "closed":
        note = venue.get("verification_note") or ""
        return (
            "この会場名は現在イベント会場として稼働していない可能性があります。"
            "最新の開催会場情報を主催者発表でご確認ください。"
            + (f"(補足: {note})" if note else "")
        )
    if status == "uncertain":
        return (
            "この会場の現在の稼働状況を確認できていません。"
            "最新の開催会場情報を主催者発表でご確認ください。"
        )
    return None


def _info_caution_note(venue, reference_date):
    """venue-info-staleness-output-reflection-design.md 案3の優先順位
    ((a)ネーミングライツ > (b)情報の経過期間)をそのまま実コード化したもの。
    reference_date: datetime.date(生成時点の日付。省略時は呼び出し元でtoday()を渡す)。
    """
    if venue.get("naming_rights"):
        return NAMING_RIGHTS_CAUTION_NOTE

    last_verified_date = venue.get("last_verified_date")
    if last_verified_date:
        verified = datetime.date.fromisoformat(last_verified_date)
        if (reference_date - verified).days >= STALE_THRESHOLD_DAYS:
            return STALE_INFO_CAUTION_NOTE

    return None


def _station_note(venue):
    if venue.get("access_mode") == "car_or_bus" and venue.get("access_note"):
        return f"{venue['nearest_station']}({venue['access_note']})"
    return f"{venue['nearest_station']}({venue.get('walk_minutes_note', '徒歩目安不明')})"


def _partial_match_note(venue_name_input, candidate_names):
    """venue-name-normalization-design.md フェーズ122「部分一致(フォールバック)時の
    案内文の具体例」の文例A(候補1件)・文例B(候補複数件)をそのまま実コード化したもの。
    tone-and-manner-guideline.mdの方針(ですます調・断定しない表現)に沿い、"断定はできません"
    "判別できません"のように言い切らない表現を保つ。
    """
    if len(candidate_names) == 1:
        return (
            f"入力いただいた会場名「{venue_name_input}」は、登録されている会場名と完全には"
            f"一致しませんでした。もしかすると「{candidate_names[0]}」のことかもしれませんが、"
            "断定はできません。お手数ですが、チケットや当選メールに記載の正式な会場名をご確認の"
            "うえ、再度ご入力いただけますと幸いです。"
        )
    joined = "」「".join(candidate_names)
    return (
        f"入力いただいた会場名「{venue_name_input}」は、登録されている会場名と完全には"
        f"一致しませんでした。「{joined}」のいずれかの可能性がありますが、本サービスでは"
        "判別できません。お手数ですが、チケットや当選メールに記載の正式な会場名をご確認の"
        "うえ、再度ご入力いただけますと幸いです。"
    )


def match_venue(venue_name_input, venue_master, ambiguity_watchlist=None, reference_date=None):
    """venue_name_input: 利用者入力の会場名文字列。
    venue_master: schema/venue-master.jsonをjson.loadした辞書(キー"venues"を持つ)。
    ambiguity_watchlist: schema/ambiguity-watchlist.jsonをjson.loadした辞書(キー"entries")。
                         Noneの場合は混同注意リスト照合をスキップする。
    reference_date: datetime.date(情報の鮮度チェックの基準日。省略時は呼び出し時点の
                     datetime.date.today()を用いる。テストから固定日付を注入できるように
                     引数化している)。

    戻り値(dict):
      venue_matched: bool (output.schema.json準拠)
      nearest_station_note: str (output.schema.json準拠)
      info_caution_note: str | None (output.schema.json `venue_info_caution_note`準拠)
      match_confidence: "exact" | "alias" | "partial" | "none" (内部用、スキーマ未反映)
      operational_status_note: str | None (内部用、スキーマ未反映)
      matched_canonical_name: str | None
      matched_prefecture: str | None (schema/venue-master.jsonの`prefecture`値。venue_matched
                          がtrueのときのみ非None。detect_prefecture_mismatch()へそのまま渡す
                          想定、フェーズ179)
    """
    if reference_date is None:
        reference_date = datetime.date.today()

    normalized = _normalize(venue_name_input)
    venues = venue_master.get("venues", [])

    for venue in venues:
        if _normalize(venue["canonical_name"]) == normalized:
            return {
                "venue_matched": True,
                "nearest_station_note": _station_note(venue),
                "info_caution_note": _info_caution_note(venue, reference_date),
                "match_confidence": "exact",
                "operational_status_note": _operational_status_note(venue),
                "matched_canonical_name": venue["canonical_name"],
                "matched_prefecture": venue.get("prefecture"),
            }

    for venue in venues:
        for alias in venue.get("aliases", []):
            if _normalize(alias) == normalized:
                return {
                    "venue_matched": True,
                    "nearest_station_note": _station_note(venue),
                    "info_caution_note": _info_caution_note(venue, reference_date),
                    "match_confidence": "alias",
                    "operational_status_note": _operational_status_note(venue),
                    "matched_canonical_name": venue["canonical_name"],
                    "matched_prefecture": venue.get("prefecture"),
                }

    if ambiguity_watchlist:
        for entry in ambiguity_watchlist.get("entries", []):
            if _normalize(entry["ambiguous_input_pattern"]) in normalized:
                return {
                    "venue_matched": False,
                    "nearest_station_note": entry["note"],
                    "info_caution_note": None,
                    "match_confidence": "none",
                    "operational_status_note": None,
                    "matched_canonical_name": None,
                    "matched_prefecture": None,
                }

    partial_candidate_names = []
    for venue in venues:
        candidates = [venue["canonical_name"]] + venue.get("aliases", [])
        for candidate in candidates:
            normalized_candidate = _normalize(candidate)
            if normalized_candidate and normalized_candidate in normalized:
                if venue["canonical_name"] not in partial_candidate_names:
                    partial_candidate_names.append(venue["canonical_name"])
                break

    if partial_candidate_names:
        return {
            "venue_matched": False,
            "nearest_station_note": _partial_match_note(
                venue_name_input, partial_candidate_names
            ),
            "info_caution_note": None,
            "match_confidence": "partial",
            "operational_status_note": None,
            "matched_canonical_name": None,
            "matched_prefecture": None,
        }

    return {
        "venue_matched": False,
        "nearest_station_note": "会場名を確認できなかったため、一般的な調べ方をご案内します。",
        "info_caution_note": None,
        "match_confidence": "none",
        "operational_status_note": None,
        "matched_canonical_name": None,
        "matched_prefecture": None,
    }


def detect_prefecture_mismatch(free_text, matched_prefecture, prefecture_aliases):
    """input-form-ui-ux-design.md 6節・llm-system-prompt-draft.md厳守事項2b(フェーズ177/178)
    で方針決定した「自由記述メモ中の地名表現と会場マスタの実際の所在都道府県の不一致」検知の
    本体ロジック(フェーズ179)。

    free_text: 利用者の自由記述メモ全文(イベント名・本文を含む。venue_name_inputだけでなく
               メモ全体を渡す想定。例:「INKIGAYO LIVE in Tokyo」というイベント名が本文中に
               含まれるケースを拾うため)。
    matched_prefecture: match_venue()が解決したcanonical_nameのレコードが持つ
               schema/venue-master.jsonの`prefecture`値。venue_matched=falseのときは
               呼び出し側でNoneを渡すこと(突き合わせ対象がないため、本関数もNoneなら
               何もしない)。
    prefecture_aliases: schema/prefecture-aliases.jsonをjson.loadした辞書(キー"entries"、
               各要素は{"pattern": 地名表現, "prefecture": 都道府県}の初期版の辞書。
               未収録の地名表現は検知対象外(false negativeのみで、収録範囲内では
               誤って不一致ではないものを不一致と判定しない設計、false positiveを避ける
               ことを優先する)。

    戻り値: str | None。不一致の可能性がある場合のみ注記文字列(tone-and-manner-guideline.md
    の方針に沿い断定しない表現)、該当しない場合はNone。

    判定方針(design doc踏襲):
    - free_text中で見つかった地名表現が指す都道府県の集合をmentioned_prefecturesとする。
    - matched_prefectureがNone(venue_matched=false、または未突き合わせ)の場合は判定しない
      (Noneを返す)。地名表現が1つも見つからない場合も判定しない。
    - mentioned_prefecturesにmatched_prefectureが含まれる場合は、複数公演「ハシゴ」時に
      メモ中へ開催地の異なる他会場名が併記されるケース等との誤検知を避けるため、
      判定しない(matched_prefecture自体が言及されていれば矛盾とはみなさない、
      README.mdの「断定しない」方針を踏襲した保守的な設計)。
    - 上記に該当せずmentioned_prefecturesが非空の場合のみ、不一致の可能性ありとして
      注記を返す(複数の異なる都道府県が見つかった場合は先頭の1件のみを例示する)。
    """
    if not matched_prefecture or not free_text:
        return None

    normalized_text = _normalize(free_text)
    mentioned_prefectures = []
    for entry in prefecture_aliases.get("entries", []):
        pattern = _normalize(entry["pattern"])
        if pattern and pattern in normalized_text:
            if entry["prefecture"] not in mentioned_prefectures:
                mentioned_prefectures.append(entry["prefecture"])

    if not mentioned_prefectures:
        return None
    if matched_prefecture in mentioned_prefectures:
        return None

    return PREFECTURE_MISMATCH_CAUTION_NOTE_TEMPLATE.format(
        mentioned=mentioned_prefectures[0], matched=matched_prefecture
    )
