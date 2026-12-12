#!/usr/bin/env python3
"""venue_matcher.pyのロジック検証(他prototypeテストと同じ素朴なassertベース形式)。

schema/venue-master.json・schema/ambiguity-watchlist.jsonの実データを読み込んで検証する
(フィクスチャを別途用意せず、実運用データとの整合をそのまま確認する方針)。
"""

from __future__ import annotations

import datetime
import json
from pathlib import Path

from venue_matcher import (
    _info_caution_note,
    _station_note,
    detect_prefecture_mismatch,
    match_venue,
)

PASS = 0
FAIL = 0

BASE_DIR = Path(__file__).parent.parent


def check(label: str, condition: bool) -> None:
    global PASS, FAIL
    if condition:
        PASS += 1
    else:
        FAIL += 1
        print(f"FAIL: {label}")


def _load_master():
    with open(BASE_DIR / "schema" / "venue-master.json", encoding="utf-8") as f:
        return json.load(f)


def _load_watchlist():
    with open(BASE_DIR / "schema" / "ambiguity-watchlist.json", encoding="utf-8") as f:
        return json.load(f)


def _load_prefecture_aliases():
    with open(BASE_DIR / "schema" / "prefecture-aliases.json", encoding="utf-8") as f:
        return json.load(f)


def test_exact_match() -> None:
    master = _load_master()
    result = match_venue("東京ドーム", master)
    check("exact match: venue_matched is True", result["venue_matched"] is True)
    check("exact match: confidence is exact", result["match_confidence"] == "exact")
    check(
        "exact match: matched_canonical_name is 東京ドーム",
        result["matched_canonical_name"] == "東京ドーム",
    )
    check(
        "exact match: nearest_station_note mentions 水道橋",
        "水道橋" in result["nearest_station_note"],
    )
    check(
        "exact match: matched_prefecture is 東京都",
        result["matched_prefecture"] == "東京都",
    )


def test_no_match_has_no_matched_prefecture() -> None:
    master = _load_master()
    result = match_venue("どこか知らない体育館", master)
    check(
        "no match: matched_prefecture is None",
        result["matched_prefecture"] is None,
    )


def test_prefecture_mismatch_detected_for_differing_prefecture() -> None:
    aliases = _load_prefecture_aliases()
    note = detect_prefecture_mismatch(
        "INKIGAYO LIVE in Tokyo 遠征予定、グッズも買いたい", "大阪府", aliases
    )
    check("prefecture mismatch: note is returned", note is not None)
    check("prefecture mismatch: mentions 東京都", "東京都" in note)
    check("prefecture mismatch: mentions matched 大阪府", "大阪府" in note)


def test_prefecture_mismatch_not_flagged_when_matched_prefecture_also_mentioned() -> None:
    aliases = _load_prefecture_aliases()
    # ハシゴ(複数会場)等でmatched_prefecture自体も言及されている場合は誤検知しない
    # (detect_prefecture_mismatch()のdocstring記載の保守的な設計方針)。
    note = detect_prefecture_mismatch(
        "Osaka公演とTokyo公演をハシゴ予定", "大阪府", aliases
    )
    check(
        "prefecture mismatch: no note when matched prefecture is also mentioned",
        note is None,
    )


def test_prefecture_mismatch_not_flagged_without_place_name_mention() -> None:
    aliases = _load_prefecture_aliases()
    note = detect_prefecture_mismatch("当選しました、楽しみです", "大阪府", aliases)
    check(
        "prefecture mismatch: no note when no place name is mentioned",
        note is None,
    )


def test_prefecture_mismatch_not_flagged_when_matched_prefecture_is_none() -> None:
    aliases = _load_prefecture_aliases()
    note = detect_prefecture_mismatch("Tokyo公演に行きます", None, aliases)
    check(
        "prefecture mismatch: no note when matched_prefecture is None (venue not matched)",
        note is None,
    )


def test_prefecture_mismatch_detects_makuhari_district_nickname() -> None:
    # フェーズ181で追加した地区ニックネーム(幕張→千葉県)の検知を確認する。
    aliases = _load_prefecture_aliases()
    note = detect_prefecture_mismatch(
        "幕張メッセ付近のホテルを予約しました、本番は大阪です", "大阪府", aliases
    )
    check(
        "prefecture mismatch: no note when matched prefecture (大阪府) is also mentioned",
        note is None,
    )
    note2 = detect_prefecture_mismatch("幕張で前乗りします", "東京都", aliases)
    check("prefecture mismatch: 幕張 note is returned", note2 is not None)
    check("prefecture mismatch: 幕張 mentions 千葉県", "千葉県" in note2)


def test_prefecture_mismatch_detects_minatomirai_and_shin_yokohama() -> None:
    # フェーズ181で追加した地区ニックネーム(みなとみらい・新横浜→神奈川県)の検知を確認する。
    aliases = _load_prefecture_aliases()
    note = detect_prefecture_mismatch("みなとみらいで前乗りします", "東京都", aliases)
    check("prefecture mismatch: みなとみらい note is returned", note is not None)
    check("prefecture mismatch: みなとみらい mentions 神奈川県", "神奈川県" in note)

    note2 = detect_prefecture_mismatch("新横浜から新幹線で向かいます", "大阪府", aliases)
    check("prefecture mismatch: 新横浜 note is returned", note2 is not None)
    check("prefecture mismatch: 新横浜 mentions 神奈川県", "神奈川県" in note2)


def test_prefecture_mismatch_detects_hakata_and_tenjin() -> None:
    # フェーズ181で追加した地区ニックネーム(博多・天神→福岡県)の検知を確認する。
    aliases = _load_prefecture_aliases()
    note = detect_prefecture_mismatch("博多でグッズ買います", "東京都", aliases)
    check("prefecture mismatch: 博多 note is returned", note is not None)
    check("prefecture mismatch: 博多 mentions 福岡県", "福岡県" in note)

    note2 = detect_prefecture_mismatch("天神のホテルを予約しました", "大阪府", aliases)
    check("prefecture mismatch: 天神 note is returned", note2 is not None)
    check("prefecture mismatch: 天神 mentions 福岡県", "福岡県" in note2)


def test_prefecture_mismatch_detects_umeda_and_namba() -> None:
    # フェーズ182で追加した地区ニックネーム(梅田・難波→大阪府)の検知を確認する。
    aliases = _load_prefecture_aliases()
    note = detect_prefecture_mismatch("梅田のホテルを予約しました", "東京都", aliases)
    check("prefecture mismatch: 梅田 note is returned", note is not None)
    check("prefecture mismatch: 梅田 mentions 大阪府", "大阪府" in note)

    note2 = detect_prefecture_mismatch("難波で前乗りします", "愛知県", aliases)
    check("prefecture mismatch: 難波 note is returned", note2 is not None)
    check("prefecture mismatch: 難波 mentions 大阪府", "大阪府" in note2)


def test_prefecture_mismatch_detects_kanayama() -> None:
    # フェーズ182で追加した地区ニックネーム(金山→愛知県)の検知を確認する。
    aliases = _load_prefecture_aliases()
    note = detect_prefecture_mismatch("金山駅から向かいます", "大阪府", aliases)
    check("prefecture mismatch: 金山 note is returned", note is not None)
    check("prefecture mismatch: 金山 mentions 愛知県", "愛知県" in note)


def test_prefecture_mismatch_detects_susukino_and_kamiyacho() -> None:
    # フェーズ206次回候補(1)で追加した地区ニックネーム(すすきの→北海道、紙屋町→広島県)の検知を確認する。
    aliases = _load_prefecture_aliases()
    note = detect_prefecture_mismatch("すすきのの会場を予約しました", "東京都", aliases)
    check("prefecture mismatch: すすきの note is returned", note is not None)
    check("prefecture mismatch: すすきの mentions 北海道", "北海道" in note)

    note2 = detect_prefecture_mismatch("紙屋町に前日入りします", "愛知県", aliases)
    check("prefecture mismatch: 紙屋町 note is returned", note2 is not None)
    check("prefecture mismatch: 紙屋町 mentions 広島県", "広島県" in note2)


def test_prefecture_mismatch_detects_kokubuncho_and_tenmonkan() -> None:
    # フェーズ207次回候補(1)で追加した地区ニックネーム(国分町→宮城県、天文館→鹿児島県)の検知を確認する。
    aliases = _load_prefecture_aliases()
    note = detect_prefecture_mismatch("国分町の会場を予約しました", "東京都", aliases)
    check("prefecture mismatch: 国分町 note is returned", note is not None)
    check("prefecture mismatch: 国分町 mentions 宮城県", "宮城県" in note)

    note2 = detect_prefecture_mismatch("天文館に前日入りします", "愛知県", aliases)
    check("prefecture mismatch: 天文館 note is returned", note2 is not None)
    check("prefecture mismatch: 天文館 mentions 鹿児島県", "鹿児島県" in note2)


def test_prefecture_mismatch_detects_shimotori_and_funaimachi() -> None:
    # フェーズ208次回候補(1)で追加した地区ニックネーム(下通→熊本県、府内町→大分県)の検知を確認する。
    aliases = _load_prefecture_aliases()
    note = detect_prefecture_mismatch("下通の会場を予約しました", "東京都", aliases)
    check("prefecture mismatch: 下通 note is returned", note is not None)
    check("prefecture mismatch: 下通 mentions 熊本県", "熊本県" in note)

    note2 = detect_prefecture_mismatch("府内町に前日入りします", "愛知県", aliases)
    check("prefecture mismatch: 府内町 note is returned", note2 is not None)
    check("prefecture mismatch: 府内町 mentions 大分県", "大分県" in note2)


def test_prefecture_mismatch_detects_shianbashi_and_tachibanadori() -> None:
    # フェーズ209次回候補(1)で追加した地区ニックネーム(思案橋→長崎県、橘通→宮崎県)の検知を確認する。
    aliases = _load_prefecture_aliases()
    note = detect_prefecture_mismatch("思案橋の会場を予約しました", "東京都", aliases)
    check("prefecture mismatch: 思案橋 note is returned", note is not None)
    check("prefecture mismatch: 思案橋 mentions 長崎県", "長崎県" in note)

    note2 = detect_prefecture_mismatch("橘通に前日入りします", "愛知県", aliases)
    check("prefecture mismatch: 橘通 note is returned", note2 is not None)
    check("prefecture mismatch: 橘通 mentions 宮崎県", "宮崎県" in note2)


def test_exact_match_normalizes_fullwidth_space() -> None:
    master = _load_master()
    # バンテリンドーム ナゴヤ(canonical_name自体が半角スペースを含む)に対して、
    # 全角スペース入力がNFKC正規化で半角に揺れても一致することを確認する。
    result = match_venue("バンテリンドーム　ナゴヤ", master)
    check(
        "fullwidth-space input normalizes to match a canonical name containing a space",
        result["venue_matched"] is True and result["match_confidence"] == "exact",
    )


def test_alias_match() -> None:
    master = _load_master()
    result = match_venue("ナゴヤドーム", master)
    check("alias match: venue_matched is True", result["venue_matched"] is True)
    check("alias match: confidence is alias", result["match_confidence"] == "alias")
    check(
        "alias match: resolves to canonical name バンテリンドーム ナゴヤ",
        result["matched_canonical_name"] == "バンテリンドーム ナゴヤ",
    )


def test_alias_match_bellunadome_old_name() -> None:
    master = _load_master()
    result = match_venue("西武ドーム", master)
    check("alias match (old name): venue_matched is True", result["venue_matched"] is True)
    check("alias match (old name): confidence is alias", result["match_confidence"] == "alias")
    check(
        "alias match (old name): resolves to canonical name ベルーナドーム",
        result["matched_canonical_name"] == "ベルーナドーム",
    )


def test_ambiguity_watchlist_takes_precedence_over_partial_match() -> None:
    master = _load_master()
    watchlist = _load_watchlist()
    # "日本ガイシ"単独は、どの会場のcanonical_name/aliasにも完全一致しない(登録済み
    # エイリアスは「日本ガイシホール」等、より長い文字列のため)。混同注意リスト照合が
    # なければ部分一致フォールバックに流れてしまう入力を使って、手順3.5が先に効くことを確認する。
    result = match_venue("日本ガイシ", master, watchlist)
    check(
        "ambiguous input stays venue_matched=False (no overconfident guess)",
        result["venue_matched"] is False,
    )
    check(
        "ambiguous input note warns about the two distinct facilities",
        "別施設" in result["nearest_station_note"],
    )
    check(
        "ambiguous input does not get a confident matched_canonical_name",
        result["matched_canonical_name"] is None,
    )


def test_ambiguity_watchlist_ariake() -> None:
    master = _load_master()
    watchlist = _load_watchlist()
    # "有明"単独は、どの会場のcanonical_name/aliasにも完全一致しない(有明アリーナの
    # canonical_nameは「有明アリーナ」でありaliasesも空のため)。有明コロシアムは
    # venue-master.json未登録のため、混同注意リスト照合(手順3.5)がなければ部分一致
    # フォールバックに流れてしまう入力を使って、本フェーズ追加分が機能することを確認する。
    result = match_venue("有明", master, watchlist)
    check(
        "ariake ambiguous input stays venue_matched=False (no overconfident guess)",
        result["venue_matched"] is False,
    )
    check(
        "ariake ambiguous input note warns about the two distinct facilities",
        "別施設" in result["nearest_station_note"],
    )
    check(
        "ariake ambiguous input does not get a confident matched_canonical_name",
        result["matched_canonical_name"] is None,
    )


def test_ambiguity_watchlist_osakajo() -> None:
    master = _load_master()
    watchlist = _load_watchlist()
    # "大阪城"単独は、どの会場のcanonical_name/aliasにも完全一致しない(大阪城ホールの
    # canonical_nameは「大阪城ホール」でありaliasesも空のため)。大阪城野外音楽堂は
    # venue-master.json未登録のため、混同注意リスト照合(手順3.5)がなければ部分一致
    # フォールバックに流れてしまう入力を使って、本フェーズ追加分が機能することを確認する。
    result = match_venue("大阪城", master, watchlist)
    check(
        "osakajo ambiguous input stays venue_matched=False (no overconfident guess)",
        result["venue_matched"] is False,
    )
    check(
        "osakajo ambiguous input note warns about the two distinct facilities",
        "別施設" in result["nearest_station_note"],
    )
    check(
        "osakajo ambiguous input does not get a confident matched_canonical_name",
        result["matched_canonical_name"] is None,
    )


def test_ambiguity_watchlist_yokohama_buntai() -> None:
    master = _load_master()
    watchlist = _load_watchlist()
    # 旧称「横浜文化体育館」は再整備で「横浜BUNTAI」「横浜武道館」の2施設に分かれ、いずれも
    # venue-master.json未登録(両方registered_in_venue_master=false)。混同注意リスト照合
    # (手順3.5)がなければ部分一致フォールバックに流れてしまう入力で、本フェーズ追加分が
    # 機能することを確認する。
    result = match_venue("横浜文化体育館", master, watchlist)
    check(
        "yokohama buntai ambiguous input stays venue_matched=False (no overconfident guess)",
        result["venue_matched"] is False,
    )
    check(
        "yokohama buntai ambiguous input note warns about the two distinct facilities",
        "横浜BUNTAI" in result["nearest_station_note"]
        and "横浜武道館" in result["nearest_station_note"],
    )
    check(
        "yokohama buntai ambiguous input does not get a confident matched_canonical_name",
        result["matched_canonical_name"] is None,
    )


def test_ambiguity_watchlist_aichi_taiikukan() -> None:
    master = _load_master()
    watchlist = _load_watchlist()
    # 「愛知」単独は、どの会場のcanonical_name/aliasにも完全一致しない(愛知県体育館の
    # canonical_nameは「愛知県体育館」、IGアリーナのaliasは「愛知国際アリーナ」であり、
    # いずれも「愛知」単体より長い)。venue-master.jsonのverification_note(フェーズ18・20)
    # では両施設を「将来の混同リスク候補」と記録していたが、ambiguity-watchlist.jsonへの
    # 反映自体は漏れていた(2026-11-28フェーズで追加)。混同注意リスト照合(手順3.5)がなければ
    # 部分一致フォールバックにも流れずに「会場名を確認できなかった」という無案内の結果に
    # なってしまう入力で、本フェーズ追加分が機能することを確認する。
    result = match_venue("愛知", master, watchlist)
    check(
        "aichi ambiguous input stays venue_matched=False (no overconfident guess)",
        result["venue_matched"] is False,
    )
    check(
        "aichi ambiguous input note warns about the predecessor/successor facilities",
        "IGアリーナ" in result["nearest_station_note"]
        and "愛知県体育館" in result["nearest_station_note"],
    )
    check(
        "aichi ambiguous input does not get a confident matched_canonical_name",
        result["matched_canonical_name"] is None,
    )


def test_partial_match_fallback_is_tentative() -> None:
    master = _load_master()
    result = match_venue("ナゴヤドーム前", master)
    check(
        "partial match fallback: venue_matched stays False (conservative)",
        result["venue_matched"] is False,
    )
    check(
        "partial match fallback: confidence is partial",
        result["match_confidence"] == "partial",
    )
    check(
        "partial match fallback: note uses 文例A (single candidate) wording",
        "断定はできません" in result["nearest_station_note"]
        and "バンテリンドーム ナゴヤ" in result["nearest_station_note"],
    )


def test_partial_match_fallback_with_multiple_candidates() -> None:
    master = _load_master()
    # 「ドルフィンズアリーナ」(愛知県体育館のalias)と「ビッグハット」(長野ビッグハットのalias)
    # を両方含む入力で、文例B(候補複数件)に分岐することを確認する。
    result = match_venue("ドルフィンズアリーナからビッグハットへ移動", master)
    check(
        "partial match (multiple): venue_matched stays False",
        result["venue_matched"] is False,
    )
    check(
        "partial match (multiple): confidence is partial",
        result["match_confidence"] == "partial",
    )
    check(
        "partial match (multiple): note uses 文例B (multiple candidates) wording",
        "本サービスでは判別できません" in result["nearest_station_note"],
    )
    check(
        "partial match (multiple): both candidate canonical names appear",
        "愛知県体育館" in result["nearest_station_note"]
        and "長野ビッグハット" in result["nearest_station_note"],
    )


def test_no_match() -> None:
    master = _load_master()
    result = match_venue("どこかの体育館", master)
    check("no match: venue_matched is False", result["venue_matched"] is False)
    check("no match: confidence is none", result["match_confidence"] == "none")
    check(
        "no match: generic guidance note returned",
        "一般的な調べ方" in result["nearest_station_note"],
    )


def test_operational_status_note_for_closed_venue() -> None:
    master = _load_master()
    closed_venues = [
        v for v in master["venues"] if v.get("operational_status") == "closed"
    ]
    check("fixture has at least one closed venue to exercise", len(closed_venues) >= 1)
    if not closed_venues:
        return
    venue = closed_venues[0]
    result = match_venue(venue["canonical_name"], master)
    check(
        "closed venue: operational_status_note is non-null",
        result["operational_status_note"] is not None,
    )
    check(
        "closed venue: operational_status_note advises checking organizer info",
        "主催者発表" in result["operational_status_note"],
    )


def test_operational_status_note_is_none_for_active_venue() -> None:
    master = _load_master()
    result = match_venue("東京ドーム", master)
    check(
        "active venue: operational_status_note is None",
        result["operational_status_note"] is None,
    )


def test_info_caution_note_for_naming_rights_venue() -> None:
    # venue-info-staleness-output-reflection-design.md 案3(a)。京セラドーム大阪は
    # venue-master.json上naming_rights=trueの56件中の1件(本フェーズ時点)。
    master = _load_master()
    result = match_venue("京セラドーム大阪", master)
    check(
        "naming rights venue: info_caution_note is non-null",
        result["info_caution_note"] is not None,
    )
    check(
        "naming rights venue: info_caution_note mentions ネーミングライツ",
        "ネーミングライツ" in result["info_caution_note"],
    )


def test_info_caution_note_is_none_for_fresh_non_naming_rights_venue() -> None:
    # 東京ドームはnaming_rights=falseかつlast_verified_dateが新しいため、(a)(b)いずれにも
    # 該当せずnull(本フェーズ時点で該当会場0件という設計docの前提の実コード確認)。
    master = _load_master()
    result = match_venue("東京ドーム", master)
    check(
        "fresh non-naming-rights venue: info_caution_note is None",
        result["info_caution_note"] is None,
    )


def test_info_caution_note_for_stale_info_venue() -> None:
    # 案3(b)。181日後を基準日として渡し、naming_rights=falseの東京ドーム
    # (last_verified_date=2026-10-28)でも閾値超過時はstale注記が立つことを確認する。
    master = _load_master()
    far_future = datetime.date(2027, 4, 28)  # 2026-10-28から182日後
    result = match_venue("東京ドーム", master, reference_date=far_future)
    check(
        "stale info venue: info_caution_note is non-null",
        result["info_caution_note"] is not None,
    )
    check(
        "stale info venue: info_caution_note mentions 時間が経過",
        result["info_caution_note"] is not None and "時間が経過" in result["info_caution_note"],
    )


def test_info_caution_note_naming_rights_takes_priority_over_staleness() -> None:
    # 案3「(a)(b)両方に該当する場合は(a)の文面を優先する」。naming_rights=trueかつ
    # last_verified_dateが古い想定のvenue dictを直接構築して_info_caution_noteを検証する。
    venue = {"naming_rights": True, "last_verified_date": "2020-01-01"}
    note = _info_caution_note(venue, datetime.date(2027, 1, 1))
    check(
        "naming rights takes priority: note is the naming-rights note, not the staleness note",
        note is not None and "ネーミングライツ" in note and "時間が経過" not in note,
    )


def test_info_caution_note_is_none_when_venue_matched_is_false() -> None:
    master = _load_master()
    result = match_venue("どこかの体育館", master)
    check(
        "unmatched venue: info_caution_note is None",
        result["info_caution_note"] is None,
    )


def test_station_note_uses_access_note_when_car_or_bus() -> None:
    # access-mode-alternative-to-walk-minutes-note-design.md(フェーズ157)の疑似コードの
    # 実コード化を検証する。venue-master.json側の既存51件はいずれもaccess_mode未設定
    # (="walk"扱い)のため、ここでは設計のみ先行していたcar_or_bus分岐を直接構築したdictで検証する。
    venue = {
        "nearest_station": "JR高知駅",
        "access_mode": "car_or_bus",
        "access_note": "車で7分(公式の徒歩分数情報は確認できていません)",
        "walk_minutes_note": "徒歩20〜30分程度",
    }
    check(
        "car_or_bus: access_note is used instead of walk_minutes_note",
        _station_note(venue)
        == "JR高知駅(車で7分(公式の徒歩分数情報は確認できていません))",
    )


def test_station_note_falls_back_to_walk_minutes_note_without_access_note() -> None:
    # access_mode="car_or_bus"でもaccess_note未設定の場合は、従来のwalk_minutes_note
    # (フォールバック文言含む)にフォールバックする設計〈同design.md〉を検証する。
    venue_with_walk_note = {
        "nearest_station": "JR高知駅",
        "access_mode": "car_or_bus",
        "walk_minutes_note": "徒歩20〜30分程度",
    }
    check(
        "car_or_bus without access_note: falls back to walk_minutes_note",
        _station_note(venue_with_walk_note) == "JR高知駅(徒歩20〜30分程度)",
    )
    venue_without_either = {"nearest_station": "JR高知駅", "access_mode": "car_or_bus"}
    check(
        "car_or_bus without access_note or walk_minutes_note: falls back to default label",
        _station_note(venue_without_either) == "JR高知駅(徒歩目安不明)",
    )


def test_station_note_default_access_mode_is_unaffected() -> None:
    # access_mode省略時(既存51件すべて)は後方互換のため挙動が変わらないことを確認する。
    venue = {"nearest_station": "JR水道橋駅", "walk_minutes_note": "徒歩5分前後"}
    check(
        "default access_mode (omitted): behavior unchanged",
        _station_note(venue) == "JR水道橋駅(徒歩5分前後)",
    )


if __name__ == "__main__":
    test_exact_match()
    test_no_match_has_no_matched_prefecture()
    test_prefecture_mismatch_detected_for_differing_prefecture()
    test_prefecture_mismatch_not_flagged_when_matched_prefecture_also_mentioned()
    test_prefecture_mismatch_not_flagged_without_place_name_mention()
    test_prefecture_mismatch_not_flagged_when_matched_prefecture_is_none()
    test_prefecture_mismatch_detects_makuhari_district_nickname()
    test_prefecture_mismatch_detects_minatomirai_and_shin_yokohama()
    test_prefecture_mismatch_detects_hakata_and_tenjin()
    test_prefecture_mismatch_detects_umeda_and_namba()
    test_prefecture_mismatch_detects_kanayama()
    test_prefecture_mismatch_detects_susukino_and_kamiyacho()
    test_prefecture_mismatch_detects_kokubuncho_and_tenmonkan()
    test_prefecture_mismatch_detects_shimotori_and_funaimachi()
    test_prefecture_mismatch_detects_shianbashi_and_tachibanadori()
    test_exact_match_normalizes_fullwidth_space()
    test_alias_match()
    test_alias_match_bellunadome_old_name()
    test_ambiguity_watchlist_takes_precedence_over_partial_match()
    test_ambiguity_watchlist_ariake()
    test_ambiguity_watchlist_osakajo()
    test_ambiguity_watchlist_yokohama_buntai()
    test_ambiguity_watchlist_aichi_taiikukan()
    test_partial_match_fallback_is_tentative()
    test_partial_match_fallback_with_multiple_candidates()
    test_no_match()
    test_operational_status_note_for_closed_venue()
    test_operational_status_note_is_none_for_active_venue()
    test_info_caution_note_for_naming_rights_venue()
    test_info_caution_note_is_none_for_fresh_non_naming_rights_venue()
    test_info_caution_note_for_stale_info_venue()
    test_info_caution_note_naming_rights_takes_priority_over_staleness()
    test_info_caution_note_is_none_when_venue_matched_is_false()
    test_station_note_uses_access_note_when_car_or_bus()
    test_station_note_falls_back_to_walk_minutes_note_without_access_note()
    test_station_note_default_access_mode_is_unaffected()
    print(f"PASS={PASS} FAIL={FAIL}")
    if FAIL:
        raise SystemExit(1)
