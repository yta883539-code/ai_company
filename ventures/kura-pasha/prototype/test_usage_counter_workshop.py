#!/usr/bin/env python3
"""usage_counter_workshop.pyの検証用テスト。`python3 test_usage_counter_workshop.py`で実行する。"""

from datetime import date, datetime, timedelta

from usage_counter_workshop import (
    MESSAGE_CONTEXT_CLOSURE_PERIOD_REGISTRATION_CONFIRMATION,
    MESSAGE_CONTEXT_CONTRACTOR_TRANSFER_CONFIRMATION,
    MESSAGE_CONTEXT_CONTRACTOR_TRANSFER_EXPIRED_NOTICE,
    MESSAGE_CONTEXT_GENERATION_REQUEST,
    MESSAGE_CONTEXT_MEMBER_RETENTION_NOTICE,
    ClosurePeriod,
    ContractorTransferTargetNotFoundError,
    InMemoryUsageCounterStore,
    InMemoryUserProfileStore,
    InMemoryWorkshopStore,
    InvalidSubscriptionStatusError,
    MemberRemovedError,
    PaymentSuspendedError,
    PendingClosurePeriodRegistration,
    SubscriptionCanceledError,
    TrialPeriodOverError,
    UnknownPlanError,
    WorkshopNotLinkedError,
    apply_closure_period_registration,
    apply_contractor_transfer,
    cancel_pending_closure_period_registration,
    cancel_pending_contractor_transfer,
    check_and_apply_pending_member_reduction,
    check_and_expire_pending_contractor_transfer,
    check_and_increment_usage,
    ensure_member_is_active,
    get_contractor_transfer_expired_notice_context,
    is_closure_period_registration_confirmation_context,
    is_contractor_transfer_confirmation_context,
    is_payment_suspended,
    is_trial_period_over,
    is_within_closure_period,
    process_generation_request,
    resolve_contractor_transfer_target,
    select_message_context,
    start_pending_contractor_transfer,
)

FEB = datetime(2026, 2, 1, 9, 0, 0)
MAR = datetime(2026, 3, 1, 9, 0, 0)

PASS = 0
FAIL = 0


def check(label: str, condition: bool) -> None:
    global PASS, FAIL
    if condition:
        PASS += 1
    else:
        FAIL += 1
        print(f"FAIL: {label}")


def make_stores():
    return InMemoryUserProfileStore(), InMemoryWorkshopStore(), InMemoryUsageCounterStore()


def test_single_craftsman_light_within_limit():
    profiles, workshops, counters = make_stores()
    profiles.link("U1", "W1")
    workshops.set_plan("W1", "light")

    r = check_and_increment_usage("U1", FEB, profiles, workshops, counters)
    check("1回目はlight上限3回以内", r.within_limit is True)
    check("count_after_increment=1", r.count_after_increment == 1)
    check("plan_id=light", r.plan_id == "light")


def test_multi_craftsman_shared_counter():
    """複数職人プランで異なるuser_idが同一workshopを共有する場合、カウンタが
    workshop単位で合算されることを確認する(usage-counter-workshop-key-design.md
    1節が指摘した「抜け穴」が塞がれていることの検証)。
    """
    profiles, workshops, counters = make_stores()
    profiles.link("CONTRACTOR", "W2")
    profiles.link("MEMBER2", "W2")
    workshops.set_plan("W2", "multi_craftsman")

    for _ in range(19):
        check_and_increment_usage("CONTRACTOR", FEB, profiles, workshops, counters)
    r19 = check_and_increment_usage("MEMBER2", FEB, profiles, workshops, counters)
    check("契約者・メンバー分を合算して20回目でも上限内", r19.count_after_increment == 20)
    check("20回目はmulti_craftsman上限20回以内", r19.within_limit is True)

    r21 = check_and_increment_usage("CONTRACTOR", FEB, profiles, workshops, counters)
    check("21回目は上限超過", r21.within_limit is False)
    check("超過単価は150円", r21.overage_price_jpy == 150)


def test_increment_or_reset_accumulates_within_same_month():
    """フェーズ212: increment_or_reset()単体で、同月内は呼び出すたびに+1されることを
    検証する(check_and_increment_usage経由のtest_multi_craftsman_shared_counterとは
    独立に、Protocol直接呼び出しレベルで原子的メソッドの素朴な積み上げ挙動を確認する)。
    """
    _, _, counters = make_stores()
    r1 = counters.increment_or_reset("W_INC1", "2026-02")
    r2 = counters.increment_or_reset("W_INC1", "2026-02")
    r3 = counters.increment_or_reset("W_INC1", "2026-02")
    check("1回目はcount=1", r1 == 1)
    check("2回目はcount=2", r2 == 2)
    check("3回目はcount=3", r3 == 3)
    check("get()でも同じ値が読める", counters.get("W_INC1") == ("2026-02", 3))


def test_increment_or_reset_resets_on_month_change():
    """月替わりでcurrent_monthが変わった場合はcount=0からリセットして+1することを
    検証する。
    """
    _, _, counters = make_stores()
    counters.increment_or_reset("W_INC2", "2026-02")
    counters.increment_or_reset("W_INC2", "2026-02")
    r_mar = counters.increment_or_reset("W_INC2", "2026-03")
    check("月替わりでcount=1にリセットされる", r_mar == 1)
    check("get()もリセット後の月・countを返す", counters.get("W_INC2") == ("2026-03", 1))


def test_month_rollover_resets_count():
    profiles, workshops, counters = make_stores()
    profiles.link("U3", "W3")
    workshops.set_plan("W3", "standard")

    for _ in range(8):
        check_and_increment_usage("U3", FEB, profiles, workshops, counters)
    r_feb_9 = check_and_increment_usage("U3", FEB, profiles, workshops, counters)
    check("2月9回目は上限超過", r_feb_9.within_limit is False)

    r_mar_1 = check_and_increment_usage("U3", MAR, profiles, workshops, counters)
    check("月替わりでcountが1にリセットされる", r_mar_1.count_after_increment == 1)
    check("3月1回目は上限内に戻る", r_mar_1.within_limit is True)


def test_workshop_not_linked_raises():
    profiles, workshops, counters = make_stores()
    try:
        check_and_increment_usage("UNKNOWN", FEB, profiles, workshops, counters)
        check("workshop未設定でWorkshopNotLinkedErrorが送出される", False)
    except WorkshopNotLinkedError:
        check("workshop未設定でWorkshopNotLinkedErrorが送出される", True)


def test_unknown_plan_raises():
    profiles, workshops, counters = make_stores()
    profiles.link("U4", "W4")
    workshops.set_plan("W4", "unknown_plan")
    try:
        check_and_increment_usage("U4", FEB, profiles, workshops, counters)
        check("不明なplan_idでUnknownPlanErrorが送出される", False)
    except UnknownPlanError:
        check("不明なplan_idでUnknownPlanErrorが送出される", True)


def test_is_trial_period_over_false_when_trial_start_at_unset():
    _, workshops, _ = make_stores()
    check(
        "trial_start_at未設定はFalse(安全側)",
        is_trial_period_over("W1", FEB, workshops) is False,
    )


def test_is_trial_period_over_false_within_30_days_and_unused():
    _, workshops, _ = make_stores()
    workshops.set_trial_start_at("W1", FEB)
    check(
        "30日未経過かつ未使用はFalse",
        is_trial_period_over("W1", FEB + timedelta(days=29), workshops) is False,
    )


def test_is_trial_period_over_true_at_exactly_30_days():
    _, workshops, _ = make_stores()
    workshops.set_trial_start_at("W1", FEB)
    check(
        "ちょうど30日経過でTrue",
        is_trial_period_over("W1", FEB + timedelta(days=30), workshops) is True,
    )


def test_is_trial_period_over_true_when_generation_used_even_within_30_days():
    _, workshops, _ = make_stores()
    workshops.set_trial_start_at("W1", FEB)
    workshops.set_trial_generation_used("W1")
    check(
        "30日未経過でも生成済みならTrue(1回無料の使い切り)",
        is_trial_period_over("W1", FEB + timedelta(days=1), workshops) is True,
    )


def test_first_generation_notice_sent_defaults_to_false_then_true_after_set():
    """first-generation-self-check-notification-design.md(フェーズ178設計・
    フェーズ179実装): WorkshopStoreProtocolへ追加した
    get_first_generation_notice_sent/set_first_generation_notice_sentの単純な
    読み書き往復を確認する(process_memo_event()側の配線検証はtest_cloud_function_
    webhook.py側で行う)。
    """
    _, workshops, _ = make_stores()
    check("未設定のworkshopはFalse", workshops.get_first_generation_notice_sent("W_FGN1") is False)
    workshops.set_first_generation_notice_sent("W_FGN1")
    check("set後はTrue", workshops.get_first_generation_notice_sent("W_FGN1") is True)
    check(
        "別workshopには影響しない",
        workshops.get_first_generation_notice_sent("W_FGN2") is False,
    )


def test_pending_reduction_not_yet_effective_does_nothing():
    _, workshops, _ = make_stores()
    workshops.set_members("W5", "CONTRACTOR", ["CONTRACTOR", "MEMBER2"])
    workshops.set_pending_reduction_effective_at("W5", MAR)

    r = check_and_apply_pending_member_reduction("W5", FEB, workshops)
    check("猶予期間中はNoneを返し何もしない", r is None)
    check("member_user_idsは変更されない", workshops.get_member_user_ids("W5") == ["CONTRACTOR", "MEMBER2"])


def test_pending_reduction_default_rule_keeps_contractor_only():
    _, workshops, _ = make_stores()
    workshops.set_members("W6", "CONTRACTOR", ["CONTRACTOR", "MEMBER2"])
    workshops.set_pending_reduction_effective_at("W6", FEB)

    r = check_and_apply_pending_member_reduction("W6", MAR, workshops)
    check("到達後は縮小が適用される", r.applied is True)
    check("契約者のみが残る", r.retained_user_id == "CONTRACTOR")
    check("MEMBER2が除外される", r.removed_user_ids == ["MEMBER2"])
    check("指定なしの場合specified_member_matchedはFalse", r.specified_member_matched is False)
    check("member_user_idsが契約者のみに更新される", workshops.get_member_user_ids("W6") == ["CONTRACTOR"])
    check(
        "pending_member_reduction_effective_atがクリアされる",
        workshops.get_pending_reduction_effective_at("W6") is None,
    )


def test_pending_reduction_specified_name_matches_contractor():
    _, workshops, _ = make_stores()
    workshops.set_members(
        "W7",
        "CONTRACTOR",
        ["CONTRACTOR", "MEMBER2"],
        display_names={"CONTRACTOR": "山田太郎"},
    )
    workshops.set_pending_reduction_effective_at("W7", FEB)
    workshops.set_specified_retention_member_name("W7", "山田太郎")

    r = check_and_apply_pending_member_reduction("W7", MAR, workshops)
    check("契約者本人を指定した場合はspecified_member_matched=True", r.specified_member_matched is True)
    check("noteは記録されない", r.note is None)
    check("結果は契約者のみ残る", r.retained_user_id == "CONTRACTOR")
    check(
        "縮小実行後はspecified_retention_member_nameがクリアされる",
        workshops.get_specified_retention_member_name("W7") is None,
    )


def test_pending_reduction_specified_name_mismatch_notes_and_keeps_default():
    _, workshops, _ = make_stores()
    workshops.set_members(
        "W8",
        "CONTRACTOR",
        ["CONTRACTOR", "MEMBER2"],
        display_names={"CONTRACTOR": "山田太郎", "MEMBER2": "鈴木花子"},
    )
    workshops.set_pending_reduction_effective_at("W8", FEB)
    workshops.set_specified_retention_member_name("W8", "鈴木花子")

    r = check_and_apply_pending_member_reduction("W8", MAR, workshops)
    check("契約者以外を指定した場合はspecified_member_matched=False", r.specified_member_matched is False)
    check("noteに理由が記録される", r.note is not None and "鈴木花子" in r.note)
    check("それでも契約者のみが残る(デフォルトルール適用)", r.retained_user_id == "CONTRACTOR")


def test_pending_reduction_already_single_member_clears_flag_only():
    _, workshops, _ = make_stores()
    workshops.set_members("W9", "CONTRACTOR", ["CONTRACTOR"])
    workshops.set_pending_reduction_effective_at("W9", FEB)

    r = check_and_apply_pending_member_reduction("W9", MAR, workshops)
    check("既に1名の場合はapplied=False", r.applied is False)
    check(
        "pending_member_reduction_effective_atはクリアされる",
        workshops.get_pending_reduction_effective_at("W9") is None,
    )


def test_pending_reduction_does_not_reuse_stale_specified_name_across_cycles():
    """workshop-store-firestore-adapter-design.md 6節1点目(フェーズ223で解消)の検証。

    1回目の縮小サイクルで指定された継続希望メンバー名が、2回目の縮小サイクルで
    再指定されなかった場合に誤って持ち越されないことを確認する。
    """
    _, workshops, _ = make_stores()
    workshops.set_members(
        "W11",
        "CONTRACTOR",
        ["CONTRACTOR", "MEMBER2"],
        display_names={"CONTRACTOR": "山田太郎"},
    )
    workshops.set_pending_reduction_effective_at("W11", FEB)
    workshops.set_specified_retention_member_name("W11", "山田太郎")
    r1 = check_and_apply_pending_member_reduction("W11", MAR, workshops)
    check("1回目は指定名が契約者と一致しspecified_member_matched=True", r1.specified_member_matched is True)

    workshops.add_member_user_id("W11", "MEMBER3")
    may = datetime(2026, 5, 1, 9, 0, 0)
    jun = datetime(2026, 6, 1, 9, 0, 0)
    workshops.set_pending_reduction_effective_at("W11", may)
    r2 = check_and_apply_pending_member_reduction("W11", jun, workshops)
    check(
        "2回目は指定名が再設定されていないためspecified_member_matchedはFalseに戻る",
        r2.specified_member_matched is False,
    )
    check("2回目もnoteは記録されない(指定自体が無いため)", r2.note is None)


def test_pending_reduction_unlinks_removed_members_workshop_id():
    """フェーズ続き340: downgrade-excess-member-handling-design.md「4. 未検証・残課題」
    (フェーズ続き339追記)で確定した、縮小によって除外されたメンバーの
    `user_profile.workshop_id`null化の検証。
    """
    profiles, workshops, _ = make_stores()
    workshops.set_members("W_UNLINK", "CONTRACTOR", ["CONTRACTOR", "MEMBER2"])
    workshops.set_pending_reduction_effective_at("W_UNLINK", FEB)
    profiles.link("CONTRACTOR", "W_UNLINK")
    profiles.link("MEMBER2", "W_UNLINK")

    r = check_and_apply_pending_member_reduction("W_UNLINK", MAR, workshops, profiles)
    check("縮小が適用される", r.applied is True)
    check(
        "除外されたMEMBER2のworkshop_idはNoneになる",
        profiles.get_workshop_id("MEMBER2") is None,
    )
    check(
        "契約者のworkshop_idは変更されない",
        profiles.get_workshop_id("CONTRACTOR") == "W_UNLINK",
    )


def test_pending_reduction_records_unlinked_at_for_removed_members():
    """フェーズ続き341: member-user-profile-deletion-candidate-design.md 2節。
    check_and_apply_pending_member_reductionが渡す`now`が除外メンバーの
    `unlinked_at`として記録され、削除候補化(1年後)の基準時刻に使えることを確認する。
    """
    profiles, workshops, _ = make_stores()
    workshops.set_members("W_UNLINKED_AT", "CONTRACTOR", ["CONTRACTOR", "MEMBER2"])
    workshops.set_pending_reduction_effective_at("W_UNLINKED_AT", FEB)
    profiles.link("CONTRACTOR", "W_UNLINKED_AT")
    profiles.link("MEMBER2", "W_UNLINKED_AT")

    check_and_apply_pending_member_reduction("W_UNLINKED_AT", MAR, workshops, profiles)
    check(
        "除外されたMEMBER2のunlinked_atはnowの値になる",
        profiles.get_unlinked_at("MEMBER2") == MAR,
    )
    check(
        "契約者のunlinked_atは記録されない(除外されていないため)",
        profiles.get_unlinked_at("CONTRACTOR") is None,
    )
    check(
        "all_unlinked_user_idsにMEMBER2が含まれる",
        "MEMBER2" in list(profiles.all_unlinked_user_ids()),
    )


def test_relink_after_unlink_clears_unlinked_at():
    """フェーズ続き341: 招待コード再参加等でworkshopへ再リンクされた場合、
    以前の除外時点の記録(unlinked_at)は無関係になるためクリアされる
    (deletion_candidate.pyのclear_deletion_candidate_on_subscription_reactivated
    と同じ「再アクティブ化時はクリア」方針)。
    """
    profiles, _, _ = make_stores()
    profiles.link("MEMBER2", "W1")
    profiles.unlink("MEMBER2", unlinked_at=MAR)
    check("unlinkedAt記録済み", profiles.get_unlinked_at("MEMBER2") == MAR)

    profiles.link("MEMBER2", "W2")
    check("再リンク後はunlinked_atがクリアされる", profiles.get_unlinked_at("MEMBER2") is None)


def test_member_deletion_confirmation_sent_at_defaults_to_none_and_can_be_set():
    """フェーズ続き342: member_deletion_candidate_final_confirmation.pyが使う
    member_deletion_confirmation_sent_atの読み書きを確認する(deletion_candidate_
    final_confirmation.pyのworkshop版get/set_deletion_confirmation_sent_atと対称)。"""
    profiles, _, _ = make_stores()
    check(
        "未設定時はNone",
        profiles.get_member_deletion_confirmation_sent_at("MEMBER2") is None,
    )
    profiles.set_member_deletion_confirmation_sent_at("MEMBER2", MAR)
    check(
        "設定後はその値が読める",
        profiles.get_member_deletion_confirmation_sent_at("MEMBER2") == MAR,
    )
    profiles.set_member_deletion_confirmation_sent_at("MEMBER2", None)
    check(
        "Noneを渡すとクリアされる",
        profiles.get_member_deletion_confirmation_sent_at("MEMBER2") is None,
    )


def test_member_deletion_confirmation_unreachable_fields_default_to_none_and_can_be_set():
    """フェーズ続き342: member_deletion_confirmation_unreachable_at/_reasonの読み書きを
    確認する(deletion_candidate_final_confirmation.pyのworkshop版と対称)。"""
    profiles, _, _ = make_stores()
    check(
        "未設定時はいずれもNone",
        profiles.get_member_deletion_confirmation_unreachable_at("MEMBER2") is None
        and profiles.get_member_deletion_confirmation_unreachable_reason("MEMBER2") is None,
    )
    profiles.set_member_deletion_confirmation_unreachable_at("MEMBER2", MAR)
    profiles.set_member_deletion_confirmation_unreachable_reason("MEMBER2", "not_following")
    check(
        "設定後はその値が読める",
        profiles.get_member_deletion_confirmation_unreachable_at("MEMBER2") == MAR
        and profiles.get_member_deletion_confirmation_unreachable_reason("MEMBER2")
        == "not_following",
    )
    profiles.set_member_deletion_confirmation_unreachable_at("MEMBER2", None)
    profiles.set_member_deletion_confirmation_unreachable_reason("MEMBER2", None)
    check(
        "Noneを渡すといずれもクリアされる",
        profiles.get_member_deletion_confirmation_unreachable_at("MEMBER2") is None
        and profiles.get_member_deletion_confirmation_unreachable_reason("MEMBER2") is None,
    )


def test_pending_reduction_without_user_profile_store_skips_unlink():
    """user_profile_storeを省略した既存呼び出し(フェーズ30〜339までのテスト)との
    後方互換を確認する。省略時は例外にならずworkshop_id側の更新も行わない。
    """
    _, workshops, _ = make_stores()
    workshops.set_members("W_NOPROFILE", "CONTRACTOR", ["CONTRACTOR", "MEMBER2"])
    workshops.set_pending_reduction_effective_at("W_NOPROFILE", FEB)

    r = check_and_apply_pending_member_reduction("W_NOPROFILE", MAR, workshops)
    check("user_profile_store省略時も例外にならず縮小は適用される", r.applied is True)


def test_ensure_member_is_active_allows_contractor_and_current_members():
    _, workshops, _ = make_stores()
    workshops.set_members("W10", "CONTRACTOR", ["CONTRACTOR", "MEMBER2"])

    ensure_member_is_active("CONTRACTOR", "W10", workshops)
    ensure_member_is_active("MEMBER2", "W10", workshops)
    check("契約者・現メンバーは例外を送出しない", True)


def test_ensure_member_is_active_raises_for_removed_member():
    _, workshops, _ = make_stores()
    workshops.set_members("W11", "CONTRACTOR", ["CONTRACTOR", "MEMBER2"])
    workshops.set_pending_reduction_effective_at("W11", FEB)
    check_and_apply_pending_member_reduction("W11", MAR, workshops)

    try:
        ensure_member_is_active("MEMBER2", "W11", workshops)
        check("縮小で除外されたメンバーはMemberRemovedErrorが送出される", False)
    except MemberRemovedError:
        check("縮小で除外されたメンバーはMemberRemovedErrorが送出される", True)


def test_process_generation_request_normal_case_no_pending_reduction():
    profiles, workshops, counters = make_stores()
    profiles.link("U12", "W12")
    workshops.set_plan("W12", "standard")
    workshops.set_members("W12", "U12", ["U12"])

    result = process_generation_request("U12", FEB, profiles, workshops, counters)
    check("縮小待ちなしの通常時はmember_reductionがNone", result.member_reduction is None)
    check("usageは1回目としてカウントされる", result.usage.count_after_increment == 1)


def test_process_generation_request_marks_trial_generation_used_on_first_success():
    """フェーズ48: 生成成功時にtrial_generation_usedが未設定(False)からTrueへ
    1回だけ更新されることを検証する。
    """
    profiles, workshops, counters = make_stores()
    profiles.link("U12B", "W12B")
    workshops.set_plan("W12B", "standard")
    workshops.set_members("W12B", "U12B", ["U12B"])

    check(
        "生成前はtrial_generation_used未設定(False)",
        workshops.get_trial_generation_used("W12B") is False,
    )
    process_generation_request("U12B", FEB, profiles, workshops, counters)
    check(
        "1回目の生成成功後にtrial_generation_usedがTrueへ更新される",
        workshops.get_trial_generation_used("W12B") is True,
    )


def test_process_generation_request_keeps_trial_generation_used_true_on_later_success():
    """2回目以降の生成成功時もtrial_generation_usedはTrueのまま(再書き込みしても
    崩れない)ことを検証する。
    """
    profiles, workshops, counters = make_stores()
    profiles.link("U12C", "W12C")
    workshops.set_plan("W12C", "standard")
    workshops.set_members("W12C", "U12C", ["U12C"])

    process_generation_request("U12C", FEB, profiles, workshops, counters)
    process_generation_request("U12C", FEB, profiles, workshops, counters)
    check(
        "2回目の生成成功後もtrial_generation_usedはTrueのまま",
        workshops.get_trial_generation_used("W12C") is True,
    )


def test_process_generation_request_does_not_mark_trial_generation_used_when_member_removed():
    """除外済みメンバーからのリクエストでMemberRemovedErrorが送出される場合
    (=usage_counterへの加算に到達しない場合)は、trial_generation_usedも
    更新されないことを検証する(課金対象化しないリクエストをトライアル消費
    扱いにもしない)。
    """
    profiles, workshops, counters = make_stores()
    profiles.link("CONTRACTOR12D", "W12D")
    profiles.link("MEMBER12D", "W12D")
    workshops.set_plan("W12D", "multi_craftsman")
    workshops.set_members("W12D", "CONTRACTOR12D", ["CONTRACTOR12D", "MEMBER12D"])
    workshops.set_pending_reduction_effective_at("W12D", FEB)

    try:
        process_generation_request("MEMBER12D", MAR, profiles, workshops, counters)
        check("除外対象メンバーはMemberRemovedErrorが送出される(trial副作用確認用)", False)
    except MemberRemovedError:
        check("除外対象メンバーはMemberRemovedErrorが送出される(trial副作用確認用)", True)
    check(
        "除外された場合trial_generation_usedは更新されない",
        workshops.get_trial_generation_used("W12D") is False,
    )


def test_process_generation_request_trial_end_notification_due_on_first_success():
    """フェーズ60・trial-end-notification-design.md 2節(A)経路: 生涯最初の生成成功時
    (trial_generation_usedがFalse→Trueになった、まさにその呼び出し)に限り
    trial_end_notification_dueがTrueになり、trial_end_notified_atが書き込まれることを
    検証する。
    """
    profiles, workshops, counters = make_stores()
    profiles.link("U12E", "W12E")
    workshops.set_plan("W12E", "standard")
    workshops.set_members("W12E", "U12E", ["U12E"])

    check(
        "生成前はtrial_end_notified_at未設定",
        workshops.get_trial_end_notified_at("W12E") is None,
    )
    result = process_generation_request("U12E", FEB, profiles, workshops, counters)
    check(
        "1回目の生成成功でtrial_end_notification_dueがTrue",
        result.trial_end_notification_due is True,
    )
    check(
        "1回目の生成成功でtrial_end_notified_atがnowで書き込まれる",
        workshops.get_trial_end_notified_at("W12E") == FEB,
    )


def test_process_generation_request_trial_end_notification_not_due_on_later_success():
    """2回目以降の生成成功時はtrial_generation_usedが既にTrueのため
    trial_end_notification_dueはFalseのまま(再通知しない)ことを検証する。
    """
    profiles, workshops, counters = make_stores()
    profiles.link("U12F", "W12F")
    workshops.set_plan("W12F", "standard")
    workshops.set_members("W12F", "U12F", ["U12F"])

    first = process_generation_request("U12F", FEB, profiles, workshops, counters)
    check("1回目はtrial_end_notification_dueがTrue", first.trial_end_notification_due is True)
    second = process_generation_request("U12F", MAR, profiles, workshops, counters)
    check(
        "2回目はtrial_end_notification_dueがFalse(二重送信防止)",
        second.trial_end_notification_due is False,
    )
    check(
        "trial_end_notified_atは1回目のnow(FEB)のまま上書きされない",
        workshops.get_trial_end_notified_at("W12F") == FEB,
    )


def test_process_generation_request_trial_end_notification_not_due_when_already_notified():
    """(B)経路(本テストでは未実装のため直接set_trial_end_notified_atで模擬)で
    既に通知済みのworkshopは、(A)経路の条件(trial_generation_used未使用→使用)を
    満たしていても再通知しないことを検証する(design 2節「一度いずれかの経路で送信した
    場合は、他方の経路では二重送信しない」)。
    """
    profiles, workshops, counters = make_stores()
    profiles.link("U12G", "W12G")
    workshops.set_plan("W12G", "standard")
    workshops.set_members("W12G", "U12G", ["U12G"])
    workshops.set_trial_end_notified_at("W12G", FEB)

    result = process_generation_request("U12G", MAR, profiles, workshops, counters)
    check(
        "(B)経路相当で既に通知済みの場合、(A)経路条件を満たしてもtrial_end_notification_dueはFalse",
        result.trial_end_notification_due is False,
    )
    check(
        "trial_generation_usedは通常通りTrueへ更新される(通知判定とは独立)",
        workshops.get_trial_generation_used("W12G") is True,
    )


def test_stripe_customer_id_defaults_to_none_and_can_be_set():
    """subscription-billing-data-model-design.md 1節: stripe_customer_idは
    未契約workshopではNone、Checkout Session完了時に書き込まれることを検証する。
    """
    _, workshops, _ = make_stores()
    check(
        "未契約workshopのstripe_customer_idはNone",
        workshops.get_stripe_customer_id("W13A") is None,
    )
    workshops.set_stripe_customer_id("W13A", "cus_ABC123")
    check(
        "set_stripe_customer_id後は書き込んだ値を返す",
        workshops.get_stripe_customer_id("W13A") == "cus_ABC123",
    )


def test_get_workshop_id_by_stripe_customer_id_resolves_after_set():
    """subscription-canceled-webhook-design.md 1節: `customer.subscription.deleted`等の
    client_reference_idを持たないイベントがworkshop_idを逆引きできることを検証する。
    """
    _, workshops, _ = make_stores()
    check(
        "紐付け前はNoneを返す",
        workshops.get_workshop_id_by_stripe_customer_id("cus_XYZ789") is None,
    )
    workshops.set_stripe_customer_id("W13C", "cus_XYZ789")
    check(
        "set_stripe_customer_id後は逆引きでworkshop_idを返す",
        workshops.get_workshop_id_by_stripe_customer_id("cus_XYZ789") == "W13C",
    )
    check(
        "未知のstripe_customer_idはNoneのまま",
        workshops.get_workshop_id_by_stripe_customer_id("cus_never_set") is None,
    )


def test_set_stripe_customer_id_removes_stale_reverse_index_entry_on_relink():
    """workshop-store-firestore-adapter-design.md 21節: 同一workshop_idに別の
    stripe_customer_idが再紐付けされた場合、古いstripe_customer_id宛のイベントが
    別workshopに誤って解決されないよう、古い逆引きエントリが除去されることを検証する。
    """
    _, workshops, _ = make_stores()
    workshops.set_stripe_customer_id("W13D", "cus_OLD111")
    check(
        "旧customer_idは紐付け直後は逆引きできる",
        workshops.get_workshop_id_by_stripe_customer_id("cus_OLD111") == "W13D",
    )
    workshops.set_stripe_customer_id("W13D", "cus_NEW222")
    check(
        "再紐付け後、旧customer_idの逆引きエントリは除去されNoneを返す",
        workshops.get_workshop_id_by_stripe_customer_id("cus_OLD111") is None,
    )
    check(
        "再紐付け後、新customer_idは正しくworkshop_idを逆引きできる",
        workshops.get_workshop_id_by_stripe_customer_id("cus_NEW222") == "W13D",
    )
    check(
        "順引きも新しいstripe_customer_idに更新されている",
        workshops.get_stripe_customer_id("W13D") == "cus_NEW222",
    )


def test_subscription_status_defaults_to_trialing():
    """subscription-billing-data-model-design.md 1節: 未設定のworkshopは
    "trialing"を返す(trial-end-condition-design.mdの前提と一致させる)。
    """
    _, workshops, _ = make_stores()
    check(
        "未設定workshopのsubscription_statusはtrialing",
        workshops.get_subscription_status("W13B") == "trialing",
    )


def test_set_subscription_status_accepts_all_declared_values():
    """SUBSCRIPTION_STATUSES(trialing/active/past_due/canceled)いずれも
    正常に書き込み・読み取りできることを検証する。
    """
    _, workshops, _ = make_stores()
    for status in ("trialing", "active", "past_due", "canceled"):
        workshops.set_subscription_status("W13C", status)
        check(
            f"subscription_statusを{status!r}へ更新できる",
            workshops.get_subscription_status("W13C") == status,
        )


def test_set_subscription_status_rejects_unknown_value():
    """未知のstatus文字列を渡した場合はInvalidSubscriptionStatusErrorを送出し、
    既存の値を書き換えないことを検証する。
    """
    _, workshops, _ = make_stores()
    workshops.set_subscription_status("W13D", "active")
    try:
        workshops.set_subscription_status("W13D", "unpaid")
        check("未知のsubscription_statusはInvalidSubscriptionStatusErrorが送出される", False)
    except InvalidSubscriptionStatusError:
        check("未知のsubscription_statusはInvalidSubscriptionStatusErrorが送出される", True)
    check(
        "送出後も既存のsubscription_statusは書き換わらない",
        workshops.get_subscription_status("W13D") == "active",
    )


def test_current_period_end_defaults_to_none():
    """subscription-billing-data-model-design.md「4. 未検証・残課題」(フェーズ92対応):
    未設定(未契約・イベント未受信)のworkshopはNoneを返す。
    """
    _, workshops, _ = make_stores()
    check(
        "未設定workshopのcurrent_period_endはNone",
        workshops.get_current_period_end("W13E") is None,
    )


def test_set_current_period_end_round_trips():
    """`customer.subscription.updated`等から渡されるdatetimeをそのまま読み書きできる
    ことを検証する(フェーズ92)。
    """
    _, workshops, _ = make_stores()
    period_end = datetime(2026, 10, 1, 9, 0, 0)
    workshops.set_current_period_end("W13F", period_end)
    check(
        "set_current_period_endで書き込んだ値をそのまま読み取れる",
        workshops.get_current_period_end("W13F") == period_end,
    )
    later = period_end + timedelta(days=30)
    workshops.set_current_period_end("W13F", later)
    check(
        "再設定すると新しい値に上書きされる",
        workshops.get_current_period_end("W13F") == later,
    )


def test_process_generation_request_applies_reduction_before_usage_check():
    """猶予期間到達後の最初の生成リクエストで、縮小(1)→除外チェック(2)→
    カウント加算(3)が同一呼び出し内で正しい順序で行われることを検証する。
    契約者本人からのリクエストなので、縮小が適用されてもensure_member_is_activeは
    例外を送出せずusageまで到達する。
    """
    profiles, workshops, counters = make_stores()
    profiles.link("CONTRACTOR13", "W13")
    profiles.link("MEMBER13", "W13")
    workshops.set_plan("W13", "multi_craftsman")
    workshops.set_members("W13", "CONTRACTOR13", ["CONTRACTOR13", "MEMBER13"])
    workshops.set_pending_reduction_effective_at("W13", FEB)

    result = process_generation_request("CONTRACTOR13", MAR, profiles, workshops, counters)
    check("縮小が適用されmember_reduction.appliedはTrue", result.member_reduction.applied is True)
    check("除外されたのはMEMBER13", result.member_reduction.removed_user_ids == ["MEMBER13"])
    check("縮小適用後もcheck_and_increment_usageまで到達しカウントされる", result.usage.count_after_increment == 1)
    check("縮小後のmember_user_idsは契約者のみ", workshops.get_member_user_ids("W13") == ["CONTRACTOR13"])


def test_process_generation_request_raises_for_member_removed_in_same_call():
    """猶予期間到達後、除外される側のメンバーが生成リクエストを送ってきた場合、
    (1)の縮小適用で除外が確定した直後に(2)でMemberRemovedErrorが送出され、
    (3)のusageカウントには到達しない(=課金対象にならない)ことを検証する。
    """
    profiles, workshops, counters = make_stores()
    profiles.link("CONTRACTOR14", "W14")
    profiles.link("MEMBER14", "W14")
    workshops.set_plan("W14", "multi_craftsman")
    workshops.set_members("W14", "CONTRACTOR14", ["CONTRACTOR14", "MEMBER14"])
    workshops.set_pending_reduction_effective_at("W14", FEB)

    try:
        process_generation_request("MEMBER14", MAR, profiles, workshops, counters)
        check("除外対象メンバーはMemberRemovedErrorが送出される", False)
    except MemberRemovedError:
        check("除外対象メンバーはMemberRemovedErrorが送出される", True)
    check("除外された場合usage_counter_storeには何も書き込まれない", counters.get("W14") is None)
    check(
        "フェーズ続き340: 除外と同一呼び出し内でworkshop_idもNoneへ更新される",
        profiles.get_workshop_id("MEMBER14") is None,
    )


def test_process_generation_request_workshop_not_linked_raises():
    profiles, workshops, counters = make_stores()
    try:
        process_generation_request("UNKNOWN15", FEB, profiles, workshops, counters)
        check("workshop未設定でWorkshopNotLinkedErrorが送出される(統合版)", False)
    except WorkshopNotLinkedError:
        check("workshop未設定でWorkshopNotLinkedErrorが送出される(統合版)", True)


def test_process_generation_request_raises_trial_period_over_when_not_active():
    """フェーズ52: トライアル終了(生成1回使用済み)かつsubscription_statusが
    デフォルトの"trialing"のまま(有償契約未確認)のworkshopは、生成リクエストで
    TrialPeriodOverErrorが送出され、usage_counterへの加算に到達しないことを検証する。
    """
    profiles, workshops, counters = make_stores()
    profiles.link("U16", "W16")
    workshops.set_plan("W16", "standard")
    workshops.set_members("W16", "U16", ["U16"])
    workshops.set_trial_start_at("W16", FEB)
    workshops.set_trial_generation_used("W16", True)

    try:
        process_generation_request("U16", MAR, profiles, workshops, counters)
        check("トライアル終了かつ未契約でTrialPeriodOverErrorが送出される", False)
    except TrialPeriodOverError:
        check("トライアル終了かつ未契約でTrialPeriodOverErrorが送出される", True)
    check("ブロック時usage_counter_storeには何も書き込まれない", counters.get("W16") is None)


def test_process_generation_request_raises_subscription_canceled_within_trial_window():
    """フェーズ188: subscription-canceled-immediate-block-design.mdが指摘した欠落の
    再現・解消確認。ローカルトライアル(30日・初回生成1回)がまだ終わっていない
    (trial_start_atから30日未経過かつtrial_generation_used=False)workshopが解約
    (subscription_status="canceled")された場合、フェーズ52時点の実装ではis_trial_
    period_overがFalseのため生成がブロックされずに通ってしまっていた。SubscriptionCanceled
    Errorが送出され、usage_counterへの加算に到達しないことを検証する。"""
    profiles, workshops, counters = make_stores()
    profiles.link("U19", "W19")
    workshops.set_plan("W19", "standard")
    workshops.set_members("W19", "U19", ["U19"])
    workshops.set_trial_start_at("W19", FEB)
    workshops.set_subscription_status("W19", "canceled")

    try:
        process_generation_request("U19", FEB + timedelta(days=1), profiles, workshops, counters)
        check(
            "トライアル未終了でも解約済み(canceled)ならSubscriptionCanceledErrorが送出される",
            False,
        )
    except SubscriptionCanceledError:
        check(
            "トライアル未終了でも解約済み(canceled)ならSubscriptionCanceledErrorが送出される",
            True,
        )
    check(
        "ブロック時usage_counter_storeには何も書き込まれない(canceled版)",
        counters.get("W19") is None,
    )


def test_process_generation_request_raises_subscription_canceled_after_trial_period_over():
    """解約済み(canceled)は、ローカルトライアルが既に終了している場合も引き続き
    ブロックされることを確認する(フェーズ52時点の分岐でもTrialPeriodOverErrorとして
    ブロックされていたケースの回帰確認。フェーズ188以降はSubscriptionCanceledErrorに
    差し替わる)。"""
    profiles, workshops, counters = make_stores()
    profiles.link("U19B", "W19B")
    workshops.set_plan("W19B", "standard")
    workshops.set_members("W19B", "U19B", ["U19B"])
    workshops.set_trial_start_at("W19B", FEB)
    workshops.set_trial_generation_used("W19B", True)
    workshops.set_subscription_status("W19B", "canceled")

    try:
        process_generation_request("U19B", MAR, profiles, workshops, counters)
        check("トライアル終了後の解約済み(canceled)もSubscriptionCanceledErrorが送出される", False)
    except SubscriptionCanceledError:
        check("トライアル終了後の解約済み(canceled)もSubscriptionCanceledErrorが送出される", True)


def test_process_generation_request_allows_generation_when_subscription_active():
    """トライアルが終了していても、subscription_statusが"active"
    (Stripe Webhook経由で更新済み)であれば生成が継続できることを検証する。"""
    profiles, workshops, counters = make_stores()
    profiles.link("U17", "W17")
    workshops.set_plan("W17", "standard")
    workshops.set_members("W17", "U17", ["U17"])
    workshops.set_trial_start_at("W17", FEB)
    workshops.set_trial_generation_used("W17", True)
    workshops.set_subscription_status("W17", "active")

    result = process_generation_request("U17", MAR, profiles, workshops, counters)
    check(
        "有償契約中(active)であればトライアル終了後も生成できる",
        result.usage.count_after_increment == 1,
    )


def test_process_generation_request_allows_generation_within_payment_failure_grace_period():
    """フェーズ56: "past_due"(決済失敗)でも、検知時刻から猶予期間(7日)以内であれば
    生成が継続できることを検証する(payment-failure-dunning-design.md 3節、フェーズ52で
    見送っていた「猶予期間なしの即時ブロック」という既知の制約を解消したことの確認)。"""
    profiles, workshops, counters = make_stores()
    profiles.link("U18", "W18")
    workshops.set_plan("W18", "standard")
    workshops.set_members("W18", "U18", ["U18"])
    workshops.set_trial_start_at("W18", FEB)
    workshops.set_trial_generation_used("W18", True)
    workshops.set_subscription_status("W18", "past_due")
    workshops.set_payment_failure_detected_at("W18", MAR)

    result = process_generation_request(
        "U18", MAR + timedelta(days=3), profiles, workshops, counters
    )
    check(
        "past_dueでも猶予期間(7日)以内であれば生成できる",
        result.usage.count_after_increment == 1,
    )


def test_process_generation_request_raises_payment_suspended_after_grace_period():
    """フェーズ56: "past_due"かつ検知時刻から猶予期間(7日)を超えた場合は
    PaymentSuspendedErrorが送出され、usage_counterへの加算に到達しないことを検証する。"""
    profiles, workshops, counters = make_stores()
    profiles.link("U18B", "W18B")
    workshops.set_plan("W18B", "standard")
    workshops.set_members("W18B", "U18B", ["U18B"])
    workshops.set_trial_start_at("W18B", FEB)
    workshops.set_trial_generation_used("W18B", True)
    workshops.set_subscription_status("W18B", "past_due")
    workshops.set_payment_failure_detected_at("W18B", MAR)

    try:
        process_generation_request(
            "U18B", MAR + timedelta(days=8), profiles, workshops, counters
        )
        check("猶予期間超過でPaymentSuspendedErrorが送出される", False)
    except PaymentSuspendedError:
        check("猶予期間超過でPaymentSuspendedErrorが送出される", True)
    check(
        "ブロック時usage_counter_storeには何も書き込まれない(past_due版)",
        counters.get("W18B") is None,
    )


def test_is_payment_suspended_false_when_never_detected():
    _, workshops, _ = make_stores()
    workshops.set_members("W18C", "U18C", ["U18C"])
    check(
        "payment_failure_detected_at未設定であればis_payment_suspendedはFalse",
        is_payment_suspended("W18C", MAR, workshops) is False,
    )


def test_process_generation_request_allows_generation_within_trial_period():
    """トライアル期間内(is_trial_period_over=False)であれば、
    subscription_statusがデフォルトの"trialing"のままでも生成できる
    (既存フェーズ1〜51の挙動を壊していないことの回帰確認)。"""
    profiles, workshops, counters = make_stores()
    profiles.link("U19", "W19")
    workshops.set_plan("W19", "standard")
    workshops.set_members("W19", "U19", ["U19"])
    workshops.set_trial_start_at("W19", FEB)

    result = process_generation_request("U19", FEB, profiles, workshops, counters)
    check(
        "トライアル期間内はtrialingのままでも生成できる",
        result.usage.count_after_increment == 1,
    )


def test_resolve_contractor_transfer_target_matches_existing_member():
    """contractor-transfer-design.md 3節: 名指しされた相手が既存メンバーの表示名と
    一致する場合、そのuser_idが返る(status=contractor_transfer_selectionに対応)。
    """
    _, workshops, _ = make_stores()
    workshops.set_members(
        "W16",
        "CONTRACTOR16",
        ["MEMBER16A", "MEMBER16B"],
        display_names={"CONTRACTOR16": "親方", "MEMBER16A": "弟子太郎", "MEMBER16B": "弟子次郎"},
    )

    target = resolve_contractor_transfer_target("W16", "弟子太郎", workshops)
    check("名指しされた既存メンバーのuser_idが返る", target == "MEMBER16A")


def test_resolve_contractor_transfer_target_ignores_contractor_self():
    """契約者自身の表示名を指定した場合は譲渡先として一致させない(自分自身への
    譲渡は意味を持たないため、既存メンバー〈契約者以外〉からのみ探す)。
    """
    _, workshops, _ = make_stores()
    workshops.set_members(
        "W17",
        "CONTRACTOR17",
        ["MEMBER17"],
        display_names={"CONTRACTOR17": "親方", "MEMBER17": "弟子"},
    )

    target = resolve_contractor_transfer_target("W17", "親方", workshops)
    check("契約者自身の表示名は譲渡先として一致しない", target is None)


def test_resolve_contractor_transfer_target_returns_none_for_unknown_name():
    """workshopに参加していない第三者を指定した場合はNoneが返る
    (status=contractor_transfer_unclearに対応する呼び出し側の分岐条件)。
    """
    _, workshops, _ = make_stores()
    workshops.set_members(
        "W18",
        "CONTRACTOR18",
        ["MEMBER18"],
        display_names={"CONTRACTOR18": "親方", "MEMBER18": "弟子"},
    )

    target = resolve_contractor_transfer_target("W18", "未加入の三郎", workshops)
    check("未加入の第三者はNoneが返る", target is None)


def test_apply_contractor_transfer_updates_contractor_and_keeps_previous_as_member():
    """契約者からの再確認応答後に確定処理を呼ぶと、contractor_user_idが更新され、
    旧契約者はmember_user_idsから自動的には外されない(3節の方針)。
    """
    _, workshops, _ = make_stores()
    workshops.set_members(
        "W19",
        "CONTRACTOR19",
        ["MEMBER19"],
        display_names={"CONTRACTOR19": "親方", "MEMBER19": "弟子太郎"},
    )

    result = apply_contractor_transfer("W19", "MEMBER19", workshops)
    check("previous_contractor_user_idは旧契約者", result.previous_contractor_user_id == "CONTRACTOR19")
    check("new_contractor_user_idは新契約者", result.new_contractor_user_id == "MEMBER19")
    check("matched_display_nameは新契約者の表示名", result.matched_display_name == "弟子太郎")
    check("workshop_store側のcontractor_user_idも更新される", workshops.get_contractor_user_id("W19") == "MEMBER19")
    check("旧契約者はmember_user_idsに残る", "CONTRACTOR19" in workshops.get_member_user_ids("W19"))


def test_apply_contractor_transfer_raises_for_non_member():
    """workshop外(member_user_idsに含まれない)user_idを渡した場合は
    ContractorTransferTargetNotFoundErrorが送出される(2節のスコープ限定違反への防御)。
    """
    _, workshops, _ = make_stores()
    workshops.set_members(
        "W20",
        "CONTRACTOR20",
        ["MEMBER20"],
        display_names={"CONTRACTOR20": "親方", "MEMBER20": "弟子"},
    )

    try:
        apply_contractor_transfer("W20", "OUTSIDER20", workshops)
        check("既存メンバー外への譲渡はContractorTransferTargetNotFoundError", False)
    except ContractorTransferTargetNotFoundError:
        check("既存メンバー外への譲渡はContractorTransferTargetNotFoundError", True)
    check("例外発生時はcontractor_user_idが変更されない", workshops.get_contractor_user_id("W20") == "CONTRACTOR20")


def test_start_pending_contractor_transfer_writes_expected_state():
    """contractor-transfer-confirmation-detection-design.md 1節: status=
    contractor_transfer_selection生成と同時にpending_contractor_transferを書き込み、
    expires_atはrequested_at(=now)+24時間になることを検証する。
    """
    _, workshops, _ = make_stores()
    workshops.set_members("W21", "CONTRACTOR21", ["MEMBER21"])

    pending = start_pending_contractor_transfer(
        "W21", "MEMBER21", "弟子太郎", FEB, workshops
    )
    check("candidate_user_idが記録される", pending.candidate_user_id == "MEMBER21")
    check("candidate_member_nameが記録される", pending.candidate_member_name == "弟子太郎")
    check("expires_atはrequested_at+24時間", pending.expires_at == FEB + timedelta(hours=24))
    stored = workshops.get_pending_contractor_transfer("W21")
    check("workshop_store側にも同じ内容が保存される", stored == pending)


def test_is_contractor_transfer_confirmation_context_true_for_contractor_within_expiry():
    _, workshops, _ = make_stores()
    workshops.set_members("W22", "CONTRACTOR22", ["MEMBER22"])
    start_pending_contractor_transfer("W22", "MEMBER22", "弟子", FEB, workshops)

    within_expiry = FEB + timedelta(hours=1)
    check(
        "契約者本人・期限内はTrue",
        is_contractor_transfer_confirmation_context("CONTRACTOR22", "W22", within_expiry, workshops) is True,
    )


def test_is_contractor_transfer_confirmation_context_false_for_non_contractor():
    _, workshops, _ = make_stores()
    workshops.set_members("W23", "CONTRACTOR23", ["MEMBER23"])
    start_pending_contractor_transfer("W23", "MEMBER23", "弟子", FEB, workshops)

    check(
        "契約者以外はFalse(6節・7a等の既存判定ルールをそのまま適用)",
        is_contractor_transfer_confirmation_context("MEMBER23", "W23", FEB, workshops) is False,
    )


def test_is_contractor_transfer_confirmation_context_false_when_no_pending():
    _, workshops, _ = make_stores()
    workshops.set_members("W24", "CONTRACTOR24", ["MEMBER24"])

    check(
        "pending_contractor_transfer未設定ならFalse",
        is_contractor_transfer_confirmation_context("CONTRACTOR24", "W24", FEB, workshops) is False,
    )


def test_is_contractor_transfer_confirmation_context_false_after_expiry():
    _, workshops, _ = make_stores()
    workshops.set_members("W25", "CONTRACTOR25", ["MEMBER25"])
    start_pending_contractor_transfer("W25", "MEMBER25", "弟子", FEB, workshops)

    after_expiry = FEB + timedelta(hours=24, minutes=1)
    check(
        "expires_atを過ぎるとFalse(4節: 通常メッセージとして扱う)",
        is_contractor_transfer_confirmation_context("CONTRACTOR25", "W25", after_expiry, workshops) is False,
    )


def test_apply_contractor_transfer_clears_pending_state():
    """1節: 確定処理(apply_contractor_transfer)実行時にpending_contractor_transferを
    削除することを検証する。
    """
    _, workshops, _ = make_stores()
    workshops.set_members(
        "W26", "CONTRACTOR26", ["MEMBER26"], display_names={"MEMBER26": "弟子太郎"}
    )
    start_pending_contractor_transfer("W26", "MEMBER26", "弟子太郎", FEB, workshops)

    apply_contractor_transfer("W26", "MEMBER26", workshops)
    check(
        "確定処理後はpending_contractor_transferが削除される",
        workshops.get_pending_contractor_transfer("W26") is None,
    )


def test_cancel_pending_contractor_transfer_clears_without_updating_contractor():
    """3節: kind=contractor_transfer_cancelledのとき、pending_contractor_transferを
    削除するのみでcontractor_user_idは更新しないことを検証する。
    """
    _, workshops, _ = make_stores()
    workshops.set_members("W27", "CONTRACTOR27", ["MEMBER27"])
    start_pending_contractor_transfer("W27", "MEMBER27", "弟子", FEB, workshops)

    cancel_pending_contractor_transfer("W27", workshops)
    check(
        "キャンセル後はpending_contractor_transferが削除される",
        workshops.get_pending_contractor_transfer("W27") is None,
    )
    check(
        "contractor_user_idは変更されない",
        workshops.get_contractor_user_id("W27") == "CONTRACTOR27",
    )


def test_check_and_expire_pending_contractor_transfer_clears_and_returns_when_expired():
    """4節: expires_atを過ぎたpending_contractor_transferを削除し、削除前の値を
    返すことを検証する(能動プッシュ通知は行わない方針のため戻り値は呼び出し側の
    受動案内判定にのみ使う想定)。
    """
    _, workshops, _ = make_stores()
    workshops.set_members("W28", "CONTRACTOR28", ["MEMBER28"])
    start_pending_contractor_transfer("W28", "MEMBER28", "弟子", FEB, workshops)

    after_expiry = FEB + timedelta(hours=25)
    expired = check_and_expire_pending_contractor_transfer("W28", after_expiry, workshops)
    check("期限切れ分が返る", expired is not None and expired.candidate_user_id == "MEMBER28")
    check(
        "期限切れ後はpending_contractor_transferが削除される",
        workshops.get_pending_contractor_transfer("W28") is None,
    )


def test_check_and_expire_pending_contractor_transfer_noop_within_expiry():
    _, workshops, _ = make_stores()
    workshops.set_members("W29", "CONTRACTOR29", ["MEMBER29"])
    start_pending_contractor_transfer("W29", "MEMBER29", "弟子", FEB, workshops)

    within_expiry = FEB + timedelta(hours=1)
    result = check_and_expire_pending_contractor_transfer("W29", within_expiry, workshops)
    check("期限内はNoneを返し何もしない", result is None)
    check(
        "期限内はpending_contractor_transferが維持される",
        workshops.get_pending_contractor_transfer("W29") is not None,
    )


def test_get_contractor_transfer_expired_notice_context_returns_pending_after_expiry():
    """contractor-transfer-expired-notice-design.md 1節: 契約者本人からのメッセージで、
    かつ期限切れが検出された場合に(削除前の)PendingContractorTransferを返すことを
    検証する。
    """
    _, workshops, _ = make_stores()
    workshops.set_members("W30", "CONTRACTOR30", ["MEMBER30"])
    start_pending_contractor_transfer("W30", "MEMBER30", "弟子花子", FEB, workshops)

    after_expiry = FEB + timedelta(hours=25)
    result = get_contractor_transfer_expired_notice_context("CONTRACTOR30", "W30", after_expiry, workshops)
    check(
        "契約者本人・期限切れ後はPendingContractorTransferが返る",
        result is not None and result.candidate_member_name == "弟子花子",
    )
    check(
        "期限切れ検出によりpending_contractor_transferが削除される",
        workshops.get_pending_contractor_transfer("W30") is None,
    )


def test_get_contractor_transfer_expired_notice_context_none_for_non_contractor():
    """契約者以外からのメッセージの場合はcheck_and_expire自体を呼び出さずNoneを返す
    (2節「受信メッセージの本来の用件は今回処理しない」の前提となる契約者限定の
    スコープ)ことを検証する。期限切れ後もpending状態自体は変更されない。
    """
    _, workshops, _ = make_stores()
    workshops.set_members("W31", "CONTRACTOR31", ["MEMBER31"])
    start_pending_contractor_transfer("W31", "MEMBER31", "弟子", FEB, workshops)

    after_expiry = FEB + timedelta(hours=25)
    result = get_contractor_transfer_expired_notice_context("MEMBER31", "W31", after_expiry, workshops)
    check("契約者以外はNoneを返す", result is None)
    check(
        "契約者以外からの場合はpending_contractor_transferが削除されない",
        workshops.get_pending_contractor_transfer("W31") is not None,
    )


def test_get_contractor_transfer_expired_notice_context_none_within_expiry():
    _, workshops, _ = make_stores()
    workshops.set_members("W32", "CONTRACTOR32", ["MEMBER32"])
    start_pending_contractor_transfer("W32", "MEMBER32", "弟子", FEB, workshops)

    within_expiry = FEB + timedelta(hours=1)
    result = get_contractor_transfer_expired_notice_context("CONTRACTOR32", "W32", within_expiry, workshops)
    check("期限内はNoneを返す(is_contractor_transfer_confirmation_context側の経路)", result is None)
    check(
        "期限内はpending_contractor_transferが維持される",
        workshops.get_pending_contractor_transfer("W32") is not None,
    )


def test_select_message_context_a_wins_over_b_and_c_for_contractor():
    """message-context-selection-design.md 1節(a): 期限切れ検出・契約者譲渡再確認
    待ち・残すメンバー連絡待ちが同時に成立しうる状態を人為的に作り、契約者本人からの
    メッセージでも(a)が最優先されることを検証する(design.mdが明示的に求めるケース)。
    """
    profiles, workshops, counters = make_stores()
    profiles.link("CONTRACTOR40", "W40")
    workshops.set_plan("W40", "multi_craftsman")
    workshops.set_members("W40", "CONTRACTOR40", ["MEMBER40"])
    start_pending_contractor_transfer("W40", "MEMBER40", "弟子", FEB, workshops)
    workshops.set_pending_reduction_effective_at("W40", FEB + timedelta(hours=1))

    after_expiry = FEB + timedelta(hours=25)
    ctx = select_message_context("CONTRACTOR40", after_expiry, profiles, workshops, counters)
    check(
        "(a)期限切れ案内が最優先される",
        ctx.kind == MESSAGE_CONTEXT_CONTRACTOR_TRANSFER_EXPIRED_NOTICE,
    )
    check(
        "expired_transferに削除前の値が入る",
        ctx.expired_transfer is not None and ctx.expired_transfer.candidate_user_id == "MEMBER40",
    )
    check(
        "(a)処理後もpending_reduction_effective_atは(c)を後回しにしただけで維持される",
        workshops.get_pending_reduction_effective_at("W40") is not None,
    )


def test_select_message_context_a_triggers_regardless_of_sender():
    """design.md 1節(a)の「送信者が契約者本人かどうかを問わない」を、契約者以外からの
    メッセージでも検証する。
    """
    profiles, workshops, counters = make_stores()
    profiles.link("MEMBER41", "W41")
    workshops.set_plan("W41", "multi_craftsman")
    workshops.set_members("W41", "CONTRACTOR41", ["MEMBER41"])
    start_pending_contractor_transfer("W41", "MEMBER41", "弟子", FEB, workshops)

    after_expiry = FEB + timedelta(hours=25)
    ctx = select_message_context("MEMBER41", after_expiry, profiles, workshops, counters)
    check(
        "契約者以外からでも(a)が発動する",
        ctx.kind == MESSAGE_CONTEXT_CONTRACTOR_TRANSFER_EXPIRED_NOTICE,
    )


def test_select_message_context_b_confirmation_for_contractor_within_expiry():
    profiles, workshops, counters = make_stores()
    profiles.link("CONTRACTOR42", "W42")
    workshops.set_plan("W42", "multi_craftsman")
    workshops.set_members("W42", "CONTRACTOR42", ["MEMBER42"])
    start_pending_contractor_transfer("W42", "MEMBER42", "弟子", FEB, workshops)

    within_expiry = FEB + timedelta(hours=1)
    ctx = select_message_context("CONTRACTOR42", within_expiry, profiles, workshops, counters)
    check(
        "(b)契約者譲渡の再確認応答文脈が選ばれる",
        ctx.kind == MESSAGE_CONTEXT_CONTRACTOR_TRANSFER_CONFIRMATION,
    )


def test_select_message_context_b_not_triggered_for_non_contractor_falls_through_to_d():
    """(b)は契約者本人限定であり、譲渡候補本人からのメッセージは(d)通常の生成
    リクエスト処理にフォールスルーする(contractor-transfer-non-contractor-message-
    design.mdの既存結論と整合)ことを検証する。
    """
    profiles, workshops, counters = make_stores()
    profiles.link("MEMBER43", "W43")
    workshops.set_plan("W43", "multi_craftsman")
    workshops.set_members("W43", "CONTRACTOR43", ["MEMBER43"])
    start_pending_contractor_transfer("W43", "MEMBER43", "弟子", FEB, workshops)

    within_expiry = FEB + timedelta(hours=1)
    ctx = select_message_context("MEMBER43", within_expiry, profiles, workshops, counters)
    check("契約者以外は(d)通常の生成リクエストへフォールスルーする", ctx.kind == MESSAGE_CONTEXT_GENERATION_REQUEST)
    check(
        "(d)側でusage_counterが加算されている",
        ctx.generation_result is not None and ctx.generation_result.usage.count_after_increment == 1,
    )


def test_select_message_context_c_member_retention_for_contractor_with_pending_reduction():
    profiles, workshops, counters = make_stores()
    profiles.link("CONTRACTOR44", "W44")
    workshops.set_plan("W44", "multi_craftsman")
    workshops.set_members("W44", "CONTRACTOR44", ["MEMBER44"])
    workshops.set_pending_reduction_effective_at("W44", FEB + timedelta(days=10))

    ctx = select_message_context("CONTRACTOR44", FEB, profiles, workshops, counters)
    check(
        "(c)残すメンバー連絡文脈が選ばれる",
        ctx.kind == MESSAGE_CONTEXT_MEMBER_RETENTION_NOTICE,
    )


def test_select_message_context_c_not_triggered_for_non_contractor_falls_through_to_d():
    profiles, workshops, counters = make_stores()
    profiles.link("MEMBER45", "W45")
    workshops.set_plan("W45", "multi_craftsman")
    workshops.set_members("W45", "CONTRACTOR45", ["MEMBER45"])
    workshops.set_pending_reduction_effective_at("W45", FEB + timedelta(days=10))

    ctx = select_message_context("MEMBER45", FEB, profiles, workshops, counters)
    check(
        "契約者以外は(c)を経由せず(d)通常の生成リクエストへフォールスルーする",
        ctx.kind == MESSAGE_CONTEXT_GENERATION_REQUEST,
    )
    check(
        "猶予期間未到達のため縮小は適用されない(member_reductionはNone)",
        ctx.generation_result is not None and ctx.generation_result.member_reduction is None,
    )


def test_select_message_context_d_default_generation_request():
    profiles, workshops, counters = make_stores()
    profiles.link("U46", "W46")
    workshops.set_plan("W46", "light")
    workshops.set_members("W46", "U46", [])

    ctx = select_message_context("U46", FEB, profiles, workshops, counters)
    check("いずれの一時状態も無ければ(d)が選ばれる", ctx.kind == MESSAGE_CONTEXT_GENERATION_REQUEST)
    check(
        "process_generation_requestと同じ結果がgeneration_resultに入る",
        ctx.generation_result is not None
        and ctx.generation_result.usage.plan_id == "light"
        and ctx.generation_result.usage.count_after_increment == 1,
    )


def test_select_message_context_workshop_not_linked_raises():
    profiles, workshops, counters = make_stores()
    try:
        select_message_context("UNLINKED", FEB, profiles, workshops, counters)
        check("workshop未連携はWorkshopNotLinkedErrorを送出する", False)
    except WorkshopNotLinkedError:
        check("workshop未連携はWorkshopNotLinkedErrorを送出する", True)


def test_closure_period_set_get_clear_round_trips():
    """new-year-closure-notice-design.md残課題(フェーズ413時点)のworkshop単位の
    休業期間永続化(フェーズ415で実コード化)。set/get/clearの往復が期待通りであることを
    確認する(pending_contractor_transferと同型のmap型フィールドの往復確認)。"""
    _, workshops, _ = make_stores()
    check("未設定時はNone", workshops.get_closure_period("W50") is None)

    closure = ClosurePeriod(start_date=date(2026, 12, 29), end_date=date(2027, 1, 5))
    workshops.set_closure_period("W50", closure)
    stored = workshops.get_closure_period("W50")
    check("set後はstart_dateが一致する", stored is not None and stored.start_date == date(2026, 12, 29))
    check("set後はend_dateが一致する", stored is not None and stored.end_date == date(2027, 1, 5))

    workshops.clear_closure_period("W50")
    check("clear後はNoneに戻る", workshops.get_closure_period("W50") is None)


def test_closure_period_independent_per_workshop():
    """複数workshop間でclosure_periodが混線しないことを確認する。"""
    _, workshops, _ = make_stores()
    workshops.set_closure_period("W51", ClosurePeriod(date(2026, 12, 29), date(2027, 1, 5)))
    check("別workshopは影響を受けずNoneのまま", workshops.get_closure_period("W52") is None)
    workshops.clear_closure_period("W52")
    check("未設定workshopへのclearはエラーにならず無害", workshops.get_closure_period("W51") is not None)


def test_is_within_closure_period_none_closure_is_false():
    check("休業期間未設定(None)は常にFalse", is_within_closure_period(None, date(2026, 12, 31)) is False)


def test_is_within_closure_period_boundaries_inclusive():
    closure = ClosurePeriod(start_date=date(2026, 12, 29), end_date=date(2027, 1, 5))
    check("開始日前日はFalse", is_within_closure_period(closure, date(2026, 12, 28)) is False)
    check("開始日当日はTrue(境界含む)", is_within_closure_period(closure, date(2026, 12, 29)) is True)
    check("期間内はTrue", is_within_closure_period(closure, date(2027, 1, 1)) is True)
    check("終了日当日はTrue(境界含む)", is_within_closure_period(closure, date(2027, 1, 5)) is True)
    check("終了日翌日はFalse", is_within_closure_period(closure, date(2027, 1, 6)) is False)


def test_pending_closure_period_registration_set_get_clear_round_trips():
    """closure-period-input-flow-design.md 3節: 休業期間登録の2段階確認の間に
    保持する`pending_closure_period_registration`のset/get/clear往復確認
    (pending_contractor_transferと同型のmap型フィールド)。"""
    _, workshops, _ = make_stores()
    check(
        "未設定時はNone",
        workshops.get_pending_closure_period_registration("W60") is None,
    )

    pending = PendingClosurePeriodRegistration(
        start_date=date(2026, 12, 29), end_date=date(2027, 1, 5)
    )
    workshops.set_pending_closure_period_registration("W60", pending)
    stored = workshops.get_pending_closure_period_registration("W60")
    check(
        "set後はstart_dateが一致する",
        stored is not None and stored.start_date == date(2026, 12, 29),
    )
    check(
        "set後はend_dateが一致する",
        stored is not None and stored.end_date == date(2027, 1, 5),
    )

    workshops.clear_pending_closure_period_registration("W60")
    check(
        "clear後はNoneに戻る",
        workshops.get_pending_closure_period_registration("W60") is None,
    )


def test_pending_closure_period_registration_independent_per_workshop():
    """複数workshop間でpending_closure_period_registrationが混線しないことを確認する。"""
    _, workshops, _ = make_stores()
    workshops.set_pending_closure_period_registration(
        "W61",
        PendingClosurePeriodRegistration(
            start_date=date(2026, 12, 29), end_date=date(2027, 1, 5)
        ),
    )
    check(
        "別workshopは影響を受けずNoneのまま",
        workshops.get_pending_closure_period_registration("W62") is None,
    )
    workshops.clear_pending_closure_period_registration("W62")
    check(
        "未設定workshopへのclearはエラーにならず無害",
        workshops.get_pending_closure_period_registration("W61") is not None,
    )


def test_apply_closure_period_registration_sets_closure_and_clears_pending():
    """closure-period-input-flow-design.md 3節・4節: status=
    closure_period_registration_confirmed(「はい」等の肯定応答)を受けた後の確定処理が、
    pending_closure_period_registrationの内容をclosure_periodへ反映し(既存closure_period
    の有無によらず常に上書き)、同時にpendingを削除することを検証する
    (apply_contractor_transferと同型)。
    """
    _, workshops, _ = make_stores()
    workshops.set_closure_period("W70", ClosurePeriod(date(2026, 8, 10), date(2026, 8, 13)))
    workshops.set_pending_closure_period_registration(
        "W70",
        PendingClosurePeriodRegistration(start_date=date(2026, 12, 29), end_date=date(2027, 1, 5)),
    )

    result = apply_closure_period_registration("W70", workshops)
    check("戻り値のstart_dateは新しい期間", result.start_date == date(2026, 12, 29))
    check("戻り値のend_dateは新しい期間", result.end_date == date(2027, 1, 5))

    stored = workshops.get_closure_period("W70")
    check("workshop_store側のclosure_periodが新しい期間で上書きされる", stored == ClosurePeriod(date(2026, 12, 29), date(2027, 1, 5)))
    check(
        "確定処理後はpending_closure_period_registrationが削除される",
        workshops.get_pending_closure_period_registration("W70") is None,
    )


def test_cancel_pending_closure_period_registration_clears_without_updating_closure():
    """closure-period-input-flow-design.md 3節: kind=closure_period_registration_
    cancelledのとき、pending_closure_period_registrationを削除するのみでclosure_period
    自体は更新しないことを検証する(cancel_pending_contractor_transferと同型)。
    """
    _, workshops, _ = make_stores()
    workshops.set_closure_period("W71", ClosurePeriod(date(2026, 8, 10), date(2026, 8, 13)))
    workshops.set_pending_closure_period_registration(
        "W71",
        PendingClosurePeriodRegistration(start_date=date(2026, 12, 29), end_date=date(2027, 1, 5)),
    )

    cancel_pending_closure_period_registration("W71", workshops)
    check(
        "キャンセル後はpending_closure_period_registrationが削除される",
        workshops.get_pending_closure_period_registration("W71") is None,
    )
    check(
        "closure_periodは変更されない",
        workshops.get_closure_period("W71") == ClosurePeriod(date(2026, 8, 10), date(2026, 8, 13)),
    )


def test_is_closure_period_registration_confirmation_context_true_for_contractor_with_pending():
    """closure-period-input-flow-design.md 3節・5節: 契約者本人かつ
    pending_closure_period_registrationが存在する場合にTrueを返す
    (is_contractor_transfer_confirmation_contextと同型だが、expires_atを
    持たない設計のため期限内判定は行わない)。
    """
    _, workshops, _ = make_stores()
    workshops.set_members("W80", "CONTRACTOR80", ["MEMBER80"])
    workshops.set_pending_closure_period_registration(
        "W80",
        PendingClosurePeriodRegistration(start_date=date(2026, 12, 29), end_date=date(2027, 1, 5)),
    )

    check(
        "契約者本人・pending存在時はTrue",
        is_closure_period_registration_confirmation_context("CONTRACTOR80", "W80", workshops) is True,
    )


def test_is_closure_period_registration_confirmation_context_false_for_non_contractor():
    _, workshops, _ = make_stores()
    workshops.set_members("W81", "CONTRACTOR81", ["MEMBER81"])
    workshops.set_pending_closure_period_registration(
        "W81",
        PendingClosurePeriodRegistration(start_date=date(2026, 12, 29), end_date=date(2027, 1, 5)),
    )

    check(
        "契約者以外はFalse",
        is_closure_period_registration_confirmation_context("MEMBER81", "W81", workshops) is False,
    )


def test_is_closure_period_registration_confirmation_context_false_when_no_pending():
    _, workshops, _ = make_stores()
    workshops.set_members("W82", "CONTRACTOR82", ["MEMBER82"])

    check(
        "pending_closure_period_registration未設定ならFalse",
        is_closure_period_registration_confirmation_context("CONTRACTOR82", "W82", workshops) is False,
    )


def test_select_message_context_b2_closure_period_registration_confirmation_for_contractor():
    """message-context-selection-design.md 1節に対応するフェーズ423追記の(b2)が、
    契約者本人かつpending_closure_period_registration存在時に選ばれることを検証する。
    """
    profiles, workshops, counters = make_stores()
    profiles.link("CONTRACTOR90", "W90")
    workshops.set_plan("W90", "multi_craftsman")
    workshops.set_members("W90", "CONTRACTOR90", ["MEMBER90"])
    workshops.set_pending_closure_period_registration(
        "W90",
        PendingClosurePeriodRegistration(start_date=date(2026, 12, 29), end_date=date(2027, 1, 5)),
    )

    ctx = select_message_context("CONTRACTOR90", FEB, profiles, workshops, counters)
    check(
        "(b2)休業期間登録の確認待ち文脈が選ばれる",
        ctx.kind == MESSAGE_CONTEXT_CLOSURE_PERIOD_REGISTRATION_CONFIRMATION,
    )


def test_select_message_context_b2_not_triggered_for_non_contractor_falls_through_to_d():
    """(b2)は契約者本人限定であり、契約者以外からのメッセージは(d)通常の生成
    リクエスト処理にフォールスルーする((b)契約者譲渡確認と同じ方針)ことを検証する。
    """
    profiles, workshops, counters = make_stores()
    profiles.link("MEMBER91", "W91")
    workshops.set_plan("W91", "multi_craftsman")
    workshops.set_members("W91", "CONTRACTOR91", ["MEMBER91"])
    workshops.set_pending_closure_period_registration(
        "W91",
        PendingClosurePeriodRegistration(start_date=date(2026, 12, 29), end_date=date(2027, 1, 5)),
    )

    ctx = select_message_context("MEMBER91", FEB, profiles, workshops, counters)
    check("契約者以外は(d)通常の生成リクエストへフォールスルーする", ctx.kind == MESSAGE_CONTEXT_GENERATION_REQUEST)


def test_select_message_context_b_wins_over_b2_when_both_pending():
    """(b)契約者譲渡確認と(b2)休業期間登録確認が同時に成立しうる状態を人為的に作り、
    実装順(select_message_context()内の判定順)に倣い(b)が優先されることを検証する
    (いずれも契約者本人限定・先勝ちの排他分岐のため)。
    """
    profiles, workshops, counters = make_stores()
    profiles.link("CONTRACTOR92", "W92")
    workshops.set_plan("W92", "multi_craftsman")
    workshops.set_members("W92", "CONTRACTOR92", ["MEMBER92"])
    start_pending_contractor_transfer("W92", "MEMBER92", "弟子", FEB, workshops)
    workshops.set_pending_closure_period_registration(
        "W92",
        PendingClosurePeriodRegistration(start_date=date(2026, 12, 29), end_date=date(2027, 1, 5)),
    )

    within_expiry = FEB + timedelta(hours=1)
    ctx = select_message_context("CONTRACTOR92", within_expiry, profiles, workshops, counters)
    check(
        "両方成立時は(b)契約者譲渡確認が優先される",
        ctx.kind == MESSAGE_CONTEXT_CONTRACTOR_TRANSFER_CONFIRMATION,
    )


if __name__ == "__main__":
    test_single_craftsman_light_within_limit()
    test_multi_craftsman_shared_counter()
    test_increment_or_reset_accumulates_within_same_month()
    test_increment_or_reset_resets_on_month_change()
    test_month_rollover_resets_count()
    test_workshop_not_linked_raises()
    test_unknown_plan_raises()
    test_is_trial_period_over_false_when_trial_start_at_unset()
    test_is_trial_period_over_false_within_30_days_and_unused()
    test_is_trial_period_over_true_at_exactly_30_days()
    test_is_trial_period_over_true_when_generation_used_even_within_30_days()
    test_first_generation_notice_sent_defaults_to_false_then_true_after_set()
    test_pending_reduction_not_yet_effective_does_nothing()
    test_pending_reduction_default_rule_keeps_contractor_only()
    test_pending_reduction_specified_name_matches_contractor()
    test_pending_reduction_specified_name_mismatch_notes_and_keeps_default()
    test_pending_reduction_already_single_member_clears_flag_only()
    test_pending_reduction_does_not_reuse_stale_specified_name_across_cycles()
    test_pending_reduction_unlinks_removed_members_workshop_id()
    test_pending_reduction_records_unlinked_at_for_removed_members()
    test_relink_after_unlink_clears_unlinked_at()
    test_member_deletion_confirmation_sent_at_defaults_to_none_and_can_be_set()
    test_member_deletion_confirmation_unreachable_fields_default_to_none_and_can_be_set()
    test_pending_reduction_without_user_profile_store_skips_unlink()
    test_ensure_member_is_active_allows_contractor_and_current_members()
    test_ensure_member_is_active_raises_for_removed_member()
    test_process_generation_request_normal_case_no_pending_reduction()
    test_process_generation_request_marks_trial_generation_used_on_first_success()
    test_process_generation_request_keeps_trial_generation_used_true_on_later_success()
    test_process_generation_request_does_not_mark_trial_generation_used_when_member_removed()
    test_process_generation_request_trial_end_notification_due_on_first_success()
    test_process_generation_request_trial_end_notification_not_due_on_later_success()
    test_process_generation_request_trial_end_notification_not_due_when_already_notified()
    test_stripe_customer_id_defaults_to_none_and_can_be_set()
    test_get_workshop_id_by_stripe_customer_id_resolves_after_set()
    test_set_stripe_customer_id_removes_stale_reverse_index_entry_on_relink()
    test_subscription_status_defaults_to_trialing()
    test_set_subscription_status_accepts_all_declared_values()
    test_set_subscription_status_rejects_unknown_value()
    test_current_period_end_defaults_to_none()
    test_set_current_period_end_round_trips()
    test_process_generation_request_applies_reduction_before_usage_check()
    test_process_generation_request_raises_for_member_removed_in_same_call()
    test_process_generation_request_workshop_not_linked_raises()
    test_process_generation_request_raises_trial_period_over_when_not_active()
    test_process_generation_request_raises_subscription_canceled_within_trial_window()
    test_process_generation_request_raises_subscription_canceled_after_trial_period_over()
    test_process_generation_request_allows_generation_when_subscription_active()
    test_process_generation_request_allows_generation_within_payment_failure_grace_period()
    test_process_generation_request_raises_payment_suspended_after_grace_period()
    test_is_payment_suspended_false_when_never_detected()
    test_process_generation_request_allows_generation_within_trial_period()
    test_resolve_contractor_transfer_target_matches_existing_member()
    test_resolve_contractor_transfer_target_ignores_contractor_self()
    test_resolve_contractor_transfer_target_returns_none_for_unknown_name()
    test_apply_contractor_transfer_updates_contractor_and_keeps_previous_as_member()
    test_apply_contractor_transfer_raises_for_non_member()
    test_start_pending_contractor_transfer_writes_expected_state()
    test_is_contractor_transfer_confirmation_context_true_for_contractor_within_expiry()
    test_is_contractor_transfer_confirmation_context_false_for_non_contractor()
    test_is_contractor_transfer_confirmation_context_false_when_no_pending()
    test_is_contractor_transfer_confirmation_context_false_after_expiry()
    test_apply_contractor_transfer_clears_pending_state()
    test_cancel_pending_contractor_transfer_clears_without_updating_contractor()
    test_check_and_expire_pending_contractor_transfer_clears_and_returns_when_expired()
    test_check_and_expire_pending_contractor_transfer_noop_within_expiry()
    test_get_contractor_transfer_expired_notice_context_returns_pending_after_expiry()
    test_get_contractor_transfer_expired_notice_context_none_for_non_contractor()
    test_get_contractor_transfer_expired_notice_context_none_within_expiry()
    test_select_message_context_a_wins_over_b_and_c_for_contractor()
    test_select_message_context_a_triggers_regardless_of_sender()
    test_select_message_context_b_confirmation_for_contractor_within_expiry()
    test_select_message_context_b_not_triggered_for_non_contractor_falls_through_to_d()
    test_select_message_context_c_member_retention_for_contractor_with_pending_reduction()
    test_select_message_context_c_not_triggered_for_non_contractor_falls_through_to_d()
    test_select_message_context_d_default_generation_request()
    test_select_message_context_workshop_not_linked_raises()
    test_closure_period_set_get_clear_round_trips()
    test_closure_period_independent_per_workshop()
    test_is_within_closure_period_none_closure_is_false()
    test_is_within_closure_period_boundaries_inclusive()
    test_pending_closure_period_registration_set_get_clear_round_trips()
    test_pending_closure_period_registration_independent_per_workshop()
    test_apply_closure_period_registration_sets_closure_and_clears_pending()
    test_cancel_pending_closure_period_registration_clears_without_updating_closure()
    test_is_closure_period_registration_confirmation_context_true_for_contractor_with_pending()
    test_is_closure_period_registration_confirmation_context_false_for_non_contractor()
    test_is_closure_period_registration_confirmation_context_false_when_no_pending()
    test_select_message_context_b2_closure_period_registration_confirmation_for_contractor()
    test_select_message_context_b2_not_triggered_for_non_contractor_falls_through_to_d()
    test_select_message_context_b_wins_over_b2_when_both_pending()
    print(f"PASS={PASS} FAIL={FAIL}")
    if FAIL:
        raise SystemExit(1)
