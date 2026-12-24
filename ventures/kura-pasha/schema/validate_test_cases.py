#!/usr/bin/env python3
"""
schema/output.schema.json(2026-09-06 05:00 UTC作成)に対する期待JSON出力サンプルを
机上検証するスクリプト。course-set-pasha/line-reservation-aiのschema/validate_test_cases.pyと
同じ位置づけ・同じ簡易バリデータ方式(draft-07のサブセットのみ解釈)を踏襲した。

位置づけ:
- 実LLM呼び出しは行わない(APIキー・課金が必要なため、実行にはオーナー承認が必要な範囲)。
- llm-system-prompt-draft.md「次の課題」3点目(status分岐(generated/out_of_scope/
  insufficient_input)とcategory(new/repair)整合性検証用テストケース作成)に対応したもの。
- order_summary.categoryとdelivery_notice.categoryが一致することの検証(厳守事項4)、
  categoryがnew/repairの場合それぞれでdelivery_notice.bodyの分岐内容が反映されているかの
  机上確認を主眼とする。
- 外部ライブラリ(jsonschema等)には依存しない(pure stdlibのみ)。

実行方法: python3 validate_test_cases.py
"""

import json
import sys
from pathlib import Path

SCHEMA_PATH = Path(__file__).parent / "output.schema.json"

with open(SCHEMA_PATH, encoding="utf-8") as f:
    SCHEMA = json.load(f)


def validate_against_schema(instance, schema, path="$"):
    """output.schema.json のサブセット(type/enum/required/additionalProperties)
    のみを解釈する簡易バリデータ。draft-07全体には対応しない。"""
    errors = []

    def type_ok(value, type_spec):
        types = type_spec if isinstance(type_spec, list) else [type_spec]
        for t in types:
            if t == "null" and value is None:
                return True
            if t == "string" and isinstance(value, str):
                return True
            if t == "boolean" and isinstance(value, bool):
                return True
            if t == "integer" and isinstance(value, int) and not isinstance(value, bool):
                return True
            if t == "array" and isinstance(value, list):
                return True
            if t == "object" and isinstance(value, dict):
                return True
        return False

    if "type" in schema and not type_ok(instance, schema["type"]):
        errors.append(f"{path}: 型不一致 (期待={schema['type']}, 実際={type(instance).__name__}: {instance!r})")
        return errors  # 型が違えば以降のチェックは無意味

    if isinstance(schema.get("type"), (str, list)) and "object" in (
        schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
    ) and isinstance(instance, dict):
        required = schema.get("required", [])
        for key in required:
            if key not in instance:
                errors.append(f"{path}: 必須フィールド '{key}' が欠けています")
        if schema.get("additionalProperties") is False:
            allowed = set(schema.get("properties", {}).keys())
            for key in instance:
                if key not in allowed:
                    errors.append(f"{path}: 未定義フィールド '{key}' が含まれています")
        props = schema.get("properties", {})
        for key, value in instance.items():
            if key in props:
                errors.extend(validate_against_schema(value, props[key], path=f"{path}.{key}"))

    if "enum" in schema and instance is not None and instance not in schema["enum"]:
        errors.append(f"{path}: enum不一致 (期待={schema['enum']}, 実際={instance!r})")

    return errors


def validate_cross_field_rules(instance, path="$"):
    """JSON Schema単体では表現しきれない、status値・category値に応じたnull/非nullの
    依存関係ルールをチェックする(llm-system-prompt-draft.md「構造化出力の方針」参照)。"""
    errors = []
    status = instance.get("status")

    generated_fields = ["order_summary", "delivery_notice", "care_notice"]

    if status == "generated":
        if instance.get("out_of_scope_message") is not None:
            errors.append(f"{path}: status=generatedのときout_of_scope_messageはnullである必要があります")
        if instance.get("missing_fields_request") is not None:
            errors.append(f"{path}: status=generatedのときmissing_fields_requestはnullである必要があります")
        for f in generated_fields:
            if instance.get(f) is None:
                errors.append(f"{path}: status=generatedのとき{f}は非nullである必要があります")

        order_summary = instance.get("order_summary") or {}
        delivery_notice = instance.get("delivery_notice") or {}
        os_category = order_summary.get("category")
        dn_category = delivery_notice.get("category")
        if os_category is None:
            errors.append(f"{path}.order_summary.category: status=generatedのとき非nullである必要があります(厳守事項3)")
        if os_category != dn_category:
            errors.append(
                f"{path}: order_summary.category({os_category!r})とdelivery_notice.category"
                f"({dn_category!r})が一致していません(厳守事項4)"
            )
    elif status == "out_of_scope":
        if instance.get("out_of_scope_message") is None:
            errors.append(f"{path}: status=out_of_scopeのときout_of_scope_messageは非nullである必要があります")
        if instance.get("missing_fields_request") is not None:
            errors.append(f"{path}: status=out_of_scopeのときmissing_fields_requestはnullである必要があります")
        for f in generated_fields:
            if instance.get(f) is not None:
                errors.append(f"{path}: status=out_of_scopeのとき{f}はnullである必要があります")
    elif status == "insufficient_input":
        if instance.get("missing_fields_request") is None:
            errors.append(f"{path}: status=insufficient_inputのときmissing_fields_requestは非nullである必要があります")
        if instance.get("out_of_scope_message") is not None:
            errors.append(f"{path}: status=insufficient_inputのときout_of_scope_messageはnullである必要があります")
        for f in generated_fields:
            if instance.get(f) is not None:
                errors.append(f"{path}: status=insufficient_inputのとき{f}はnullである必要があります")

    # 2026-09-07 07:00 UTC追加(フェーズ24): subscription-cancellation-flow-design.md
    # 対応のstatus3値(cancellation_intent/downgrade_intent/cancellation_unclear)の
    # 非null制約チェック。course-set-pasha/schema/validate_test_cases.pyの同種ロジックを踏襲。
    notice_statuses = {"cancellation_intent", "downgrade_intent", "cancellation_unclear"}
    notice = instance.get("subscription_procedure_notice")
    if status in notice_statuses:
        if instance.get("out_of_scope_message") is not None:
            errors.append(f"{path}: status={status}のときout_of_scope_messageはnullである必要があります")
        if instance.get("missing_fields_request") is not None:
            errors.append(f"{path}: status={status}のときmissing_fields_requestはnullである必要があります")
        for f in generated_fields:
            if instance.get(f) is not None:
                errors.append(f"{path}: status={status}のとき{f}はnullである必要があります")
        if notice is None:
            errors.append(f"{path}: status={status}のときsubscription_procedure_noticeは非nullである必要があります")
        else:
            if notice.get("kind") != status:
                errors.append(
                    f"{path}.subscription_procedure_notice.kind: status({status!r})と"
                    f"一致していません(実際={notice.get('kind')!r})"
                )
            expected_portal_link = status in {"cancellation_intent", "downgrade_intent"}
            if notice.get("includes_portal_link") != expected_portal_link:
                errors.append(
                    f"{path}.subscription_procedure_notice.includes_portal_link: "
                    f"kind={status!r}のとき{expected_portal_link}である必要があります"
                    f"(厳守事項7a(iv)相当、実際={notice.get('includes_portal_link')!r})"
                )
    else:
        if notice is not None:
            errors.append(f"{path}: status={status!r}のときsubscription_procedure_noticeはnullである必要があります")

    # 2026-09-07 13:02 UTC追加: member-retention-notice-design.md対応のstatus2値
    # (member_retention_selection/member_retention_unclear)の非null制約チェック。
    retention_statuses = {"member_retention_selection", "member_retention_unclear"}
    retention_notice = instance.get("member_retention_notice")
    if status in retention_statuses:
        if instance.get("out_of_scope_message") is not None:
            errors.append(f"{path}: status={status}のときout_of_scope_messageはnullである必要があります")
        if instance.get("missing_fields_request") is not None:
            errors.append(f"{path}: status={status}のときmissing_fields_requestはnullである必要があります")
        for f in generated_fields:
            if instance.get(f) is not None:
                errors.append(f"{path}: status={status}のとき{f}はnullである必要があります")
        if instance.get("subscription_procedure_notice") is not None:
            errors.append(f"{path}: status={status}のときsubscription_procedure_noticeはnullである必要があります")
        if retention_notice is None:
            errors.append(f"{path}: status={status}のときmember_retention_noticeは非nullである必要があります")
        else:
            if retention_notice.get("kind") != status:
                errors.append(
                    f"{path}.member_retention_notice.kind: status({status!r})と"
                    f"一致していません(実際={retention_notice.get('kind')!r})"
                )
            expected_has_name = status == "member_retention_selection"
            has_name = retention_notice.get("specified_member_name") is not None
            if has_name != expected_has_name:
                errors.append(
                    f"{path}.member_retention_notice.specified_member_name: "
                    f"status={status!r}のとき非null={expected_has_name}である必要があります"
                    f"(実際のspecified_member_name={retention_notice.get('specified_member_name')!r})"
                )
    else:
        if retention_notice is not None:
            errors.append(f"{path}: status={status!r}のときmember_retention_noticeはnullである必要があります")

    # 2026-09-07 17:58 UTC追加(フェーズ34): contractor-transfer-design.md対応のstatus2値
    # (contractor_transfer_selection/contractor_transfer_unclear)の非null制約チェック。
    # member_retention_notice用のロジックと同じ設計思想を踏襲。
    transfer_statuses = {"contractor_transfer_selection", "contractor_transfer_unclear"}
    transfer_notice = instance.get("contractor_transfer_notice")
    if status in transfer_statuses:
        if instance.get("out_of_scope_message") is not None:
            errors.append(f"{path}: status={status}のときout_of_scope_messageはnullである必要があります")
        if instance.get("missing_fields_request") is not None:
            errors.append(f"{path}: status={status}のときmissing_fields_requestはnullである必要があります")
        for f in generated_fields:
            if instance.get(f) is not None:
                errors.append(f"{path}: status={status}のとき{f}はnullである必要があります")
        if instance.get("subscription_procedure_notice") is not None:
            errors.append(f"{path}: status={status}のときsubscription_procedure_noticeはnullである必要があります")
        if instance.get("member_retention_notice") is not None:
            errors.append(f"{path}: status={status}のときmember_retention_noticeはnullである必要があります")
        if transfer_notice is None:
            errors.append(f"{path}: status={status}のときcontractor_transfer_noticeは非nullである必要があります")
        else:
            if transfer_notice.get("kind") != status:
                errors.append(
                    f"{path}.contractor_transfer_notice.kind: status({status!r})と"
                    f"一致していません(実際={transfer_notice.get('kind')!r})"
                )
            expected_has_name = status == "contractor_transfer_selection"
            has_name = transfer_notice.get("specified_member_name") is not None
            if has_name != expected_has_name:
                errors.append(
                    f"{path}.contractor_transfer_notice.specified_member_name: "
                    f"status={status!r}のとき非null={expected_has_name}である必要があります"
                    f"(実際のspecified_member_name={transfer_notice.get('specified_member_name')!r})"
                )
    else:
        if transfer_notice is not None:
            errors.append(f"{path}: status={status!r}のときcontractor_transfer_noticeはnullである必要があります")

    # 2026-09-08 02:00 UTC追加(フェーズ37): contractor-transfer-confirmation-detection-design.md
    # 対応のstatus3値(contractor_transfer_confirmed/contractor_transfer_cancelled/
    # contractor_transfer_reconfirm_unclear)の非null制約チェック。transfer_notice用の
    # ロジックと同じ設計思想を踏襲。
    confirmation_statuses = {
        "contractor_transfer_confirmed",
        "contractor_transfer_cancelled",
        "contractor_transfer_reconfirm_unclear",
    }
    confirmation = instance.get("contractor_transfer_confirmation")
    if status in confirmation_statuses:
        if instance.get("out_of_scope_message") is not None:
            errors.append(f"{path}: status={status}のときout_of_scope_messageはnullである必要があります")
        if instance.get("missing_fields_request") is not None:
            errors.append(f"{path}: status={status}のときmissing_fields_requestはnullである必要があります")
        for f in generated_fields:
            if instance.get(f) is not None:
                errors.append(f"{path}: status={status}のとき{f}はnullである必要があります")
        if instance.get("subscription_procedure_notice") is not None:
            errors.append(f"{path}: status={status}のときsubscription_procedure_noticeはnullである必要があります")
        if instance.get("member_retention_notice") is not None:
            errors.append(f"{path}: status={status}のときmember_retention_noticeはnullである必要があります")
        if transfer_notice is not None:
            errors.append(f"{path}: status={status}のときcontractor_transfer_noticeはnullである必要があります")
        if confirmation is None:
            errors.append(f"{path}: status={status}のときcontractor_transfer_confirmationは非nullである必要があります")
        else:
            if confirmation.get("kind") != status:
                errors.append(
                    f"{path}.contractor_transfer_confirmation.kind: status({status!r})と"
                    f"一致していません(実際={confirmation.get('kind')!r})"
                )
    else:
        if confirmation is not None:
            errors.append(f"{path}: status={status!r}のときcontractor_transfer_confirmationはnullである必要があります")

    # 2026-09-08 06:00 UTC追加(フェーズ40): contractor-transfer-expired-notice-design.md
    # 対応のstatus1値(contractor_transfer_expired_notice)の非null制約チェック。
    # confirmation用のロジックと同じ設計思想を踏襲。candidate_member_nameは常に非null
    # (design.md3節、この文脈が注入される時点で必ず候補者名が存在するため)。
    expired_notice = instance.get("contractor_transfer_expired_notice")
    if status == "contractor_transfer_expired_notice":
        if instance.get("out_of_scope_message") is not None:
            errors.append(f"{path}: status={status}のときout_of_scope_messageはnullである必要があります")
        if instance.get("missing_fields_request") is not None:
            errors.append(f"{path}: status={status}のときmissing_fields_requestはnullである必要があります")
        for f in generated_fields:
            if instance.get(f) is not None:
                errors.append(f"{path}: status={status}のとき{f}はnullである必要があります")
        if instance.get("subscription_procedure_notice") is not None:
            errors.append(f"{path}: status={status}のときsubscription_procedure_noticeはnullである必要があります")
        if instance.get("member_retention_notice") is not None:
            errors.append(f"{path}: status={status}のときmember_retention_noticeはnullである必要があります")
        if transfer_notice is not None:
            errors.append(f"{path}: status={status}のときcontractor_transfer_noticeはnullである必要があります")
        if confirmation is not None:
            errors.append(f"{path}: status={status}のときcontractor_transfer_confirmationはnullである必要があります")
        if expired_notice is None:
            errors.append(f"{path}: status={status}のときcontractor_transfer_expired_noticeは非nullである必要があります")
        else:
            if expired_notice.get("kind") != status:
                errors.append(
                    f"{path}.contractor_transfer_expired_notice.kind: status({status!r})と"
                    f"一致していません(実際={expired_notice.get('kind')!r})"
                )
            if expired_notice.get("candidate_member_name") is None:
                errors.append(
                    f"{path}.contractor_transfer_expired_notice.candidate_member_name: "
                    "常に非nullである必要があります(design.md3節)"
                )
    else:
        if expired_notice is not None:
            errors.append(f"{path}: status={status!r}のときcontractor_transfer_expired_noticeはnullである必要があります")

    # 2026-09-09 07:00 UTC追加(フェーズ58): llm-system-prompt-draft.md厳守事項7b・
    # checkout-initiation-flow-design.md対応のstatus3値(checkout_intent/pricing_inquiry/
    # checkout_intent_unclear)の非null制約チェック。subscription_procedure_notice用の
    # ロジックと同じ設計思想を踏襲するが、includes_checkout_urlはkindによらず常にfalseで
    # ある点が厳守事項7bの設計(実際のCheckout Session URL発行は自己判断で行わない)を反映している。
    checkout_statuses = {"checkout_intent", "pricing_inquiry", "checkout_intent_unclear"}
    checkout_notice = instance.get("checkout_notice")
    if status in checkout_statuses:
        if instance.get("out_of_scope_message") is not None:
            errors.append(f"{path}: status={status}のときout_of_scope_messageはnullである必要があります")
        if instance.get("missing_fields_request") is not None:
            errors.append(f"{path}: status={status}のときmissing_fields_requestはnullである必要があります")
        for f in generated_fields:
            if instance.get(f) is not None:
                errors.append(f"{path}: status={status}のとき{f}はnullである必要があります")
        if instance.get("subscription_procedure_notice") is not None:
            errors.append(f"{path}: status={status}のときsubscription_procedure_noticeはnullである必要があります")
        if instance.get("member_retention_notice") is not None:
            errors.append(f"{path}: status={status}のときmember_retention_noticeはnullである必要があります")
        if transfer_notice is not None:
            errors.append(f"{path}: status={status}のときcontractor_transfer_noticeはnullである必要があります")
        if confirmation is not None:
            errors.append(f"{path}: status={status}のときcontractor_transfer_confirmationはnullである必要があります")
        if expired_notice is not None:
            errors.append(f"{path}: status={status}のときcontractor_transfer_expired_noticeはnullである必要があります")
        if checkout_notice is None:
            errors.append(f"{path}: status={status}のときcheckout_noticeは非nullである必要があります")
        else:
            if checkout_notice.get("kind") != status:
                errors.append(
                    f"{path}.checkout_notice.kind: status({status!r})と"
                    f"一致していません(実際={checkout_notice.get('kind')!r})"
                )
            if checkout_notice.get("includes_checkout_url") is not False:
                errors.append(
                    f"{path}.checkout_notice.includes_checkout_url: "
                    f"kindによらず常にfalseである必要があります(厳守事項7b、実際="
                    f"{checkout_notice.get('includes_checkout_url')!r})"
                )
    else:
        if checkout_notice is not None:
            errors.append(f"{path}: status={status!r}のときcheckout_noticeはnullである必要があります")

    # 2026-09-13 01:00 UTC追加(フェーズ100): llm-system-prompt-draft.md厳守事項7c・
    # craftsman-account-linking-design.md 11.1〜11.3節対応のstatus2値
    # (workshop_invite_request/workshop_invite_request_unclear)の非null制約チェック。
    # checkout_notice用のロジックと同じ設計思想を踏襲するが、includes_invite_codeはkindに
    # よらず常にfalseである点(厳守事項7cの設計、実際の招待コード発行は自己判断で行わない)
    # がincludes_checkout_urlと同様に反映されている。
    invite_statuses = {"workshop_invite_request", "workshop_invite_request_unclear"}
    invite_notice = instance.get("workshop_invite_notice")
    if status in invite_statuses:
        if instance.get("out_of_scope_message") is not None:
            errors.append(f"{path}: status={status}のときout_of_scope_messageはnullである必要があります")
        if instance.get("missing_fields_request") is not None:
            errors.append(f"{path}: status={status}のときmissing_fields_requestはnullである必要があります")
        for f in generated_fields:
            if instance.get(f) is not None:
                errors.append(f"{path}: status={status}のとき{f}はnullである必要があります")
        if instance.get("subscription_procedure_notice") is not None:
            errors.append(f"{path}: status={status}のときsubscription_procedure_noticeはnullである必要があります")
        if instance.get("member_retention_notice") is not None:
            errors.append(f"{path}: status={status}のときmember_retention_noticeはnullである必要があります")
        if transfer_notice is not None:
            errors.append(f"{path}: status={status}のときcontractor_transfer_noticeはnullである必要があります")
        if confirmation is not None:
            errors.append(f"{path}: status={status}のときcontractor_transfer_confirmationはnullである必要があります")
        if expired_notice is not None:
            errors.append(f"{path}: status={status}のときcontractor_transfer_expired_noticeはnullである必要があります")
        if checkout_notice is not None:
            errors.append(f"{path}: status={status}のときcheckout_noticeはnullである必要があります")
        if invite_notice is None:
            errors.append(f"{path}: status={status}のときworkshop_invite_noticeは非nullである必要があります")
        else:
            if invite_notice.get("kind") != status:
                errors.append(
                    f"{path}.workshop_invite_notice.kind: status({status!r})と"
                    f"一致していません(実際={invite_notice.get('kind')!r})"
                )
            if invite_notice.get("includes_invite_code") is not False:
                errors.append(
                    f"{path}.workshop_invite_notice.includes_invite_code: "
                    f"kindによらず常にfalseである必要があります(厳守事項7c、実際="
                    f"{invite_notice.get('includes_invite_code')!r})"
                )
    else:
        if invite_notice is not None:
            errors.append(f"{path}: status={status!r}のときworkshop_invite_noticeはnullである必要があります")

    # 2026-12-23追加(フェーズ413): new-year-closure-notice-design.md『フェーズ412追記』(b)
    # 対応のclosure_notice_suffix非null制約チェック。third_party_namesと異なりorder_summary
    # 配下ではなくトップレベルの補助フィールドのため、他のkind系フィールドと同様にここで
    # status単位のチェックを行う。status=generated以外で非nullなら違反とする(逆方向、
    # すなわち休業期間中なら必ず非nullであるべきという制約はアプリケーション側の状態に
    # 依存するためスキーマ検証の対象外、design.md参照)。
    closure_notice_suffix = instance.get("closure_notice_suffix")
    if closure_notice_suffix is not None and status != "generated":
        errors.append(
            f"{path}: status={status!r}のときclosure_notice_suffixはnullである必要があります"
            "(status=generatedのときのみ非null許容、design.md『フェーズ412追記』(b)参照)"
        )

    # 2026-12-24追加(フェーズ418): closure-period-input-flow-design.md(フェーズ417)2節
    # 対応のstatus2値(closure_period_registration_selection/
    # closure_period_registration_unclear)の非null制約チェック。contractor_transfer_notice用
    # のロジックと同じ設計思想を踏襲(specified_member_nameの代わりにstart_date/end_date)。
    closure_period_statuses = {
        "closure_period_registration_selection",
        "closure_period_registration_unclear",
    }
    closure_period_notice = instance.get("closure_period_notice")
    if status in closure_period_statuses:
        if instance.get("out_of_scope_message") is not None:
            errors.append(f"{path}: status={status}のときout_of_scope_messageはnullである必要があります")
        if instance.get("missing_fields_request") is not None:
            errors.append(f"{path}: status={status}のときmissing_fields_requestはnullである必要があります")
        for f in generated_fields:
            if instance.get(f) is not None:
                errors.append(f"{path}: status={status}のとき{f}はnullである必要があります")
        if instance.get("subscription_procedure_notice") is not None:
            errors.append(f"{path}: status={status}のときsubscription_procedure_noticeはnullである必要があります")
        if instance.get("member_retention_notice") is not None:
            errors.append(f"{path}: status={status}のときmember_retention_noticeはnullである必要があります")
        if transfer_notice is not None:
            errors.append(f"{path}: status={status}のときcontractor_transfer_noticeはnullである必要があります")
        if confirmation is not None:
            errors.append(f"{path}: status={status}のときcontractor_transfer_confirmationはnullである必要があります")
        if expired_notice is not None:
            errors.append(f"{path}: status={status}のときcontractor_transfer_expired_noticeはnullである必要があります")
        if checkout_notice is not None:
            errors.append(f"{path}: status={status}のときcheckout_noticeはnullである必要があります")
        if invite_notice is not None:
            errors.append(f"{path}: status={status}のときworkshop_invite_noticeはnullである必要があります")
        if closure_period_notice is None:
            errors.append(f"{path}: status={status}のときclosure_period_noticeは非nullである必要があります")
        else:
            if closure_period_notice.get("kind") != status:
                errors.append(
                    f"{path}.closure_period_notice.kind: status({status!r})と"
                    f"一致していません(実際={closure_period_notice.get('kind')!r})"
                )
            expected_has_dates = status == "closure_period_registration_selection"
            has_start = closure_period_notice.get("start_date") is not None
            has_end = closure_period_notice.get("end_date") is not None
            if has_start != expected_has_dates or has_end != expected_has_dates:
                errors.append(
                    f"{path}.closure_period_notice.start_date/end_date: "
                    f"status={status!r}のとき非null={expected_has_dates}である必要があります"
                    f"(実際のstart_date={closure_period_notice.get('start_date')!r}, "
                    f"end_date={closure_period_notice.get('end_date')!r})"
                )
    else:
        if closure_period_notice is not None:
            errors.append(f"{path}: status={status!r}のときclosure_period_noticeはnullである必要があります")

    # 2026-12-24追加(フェーズ418): closure-period-input-flow-design.md(フェーズ417)2節
    # 対応のstatus3値(closure_period_registration_confirmed/
    # closure_period_registration_cancelled/closure_period_registration_reconfirm_unclear)の
    # 非null制約チェック。contractor_transfer_confirmation用のロジックと同じ設計思想を踏襲。
    closure_period_confirmation_statuses = {
        "closure_period_registration_confirmed",
        "closure_period_registration_cancelled",
        "closure_period_registration_reconfirm_unclear",
    }
    closure_period_confirmation = instance.get("closure_period_confirmation")
    if status in closure_period_confirmation_statuses:
        if instance.get("out_of_scope_message") is not None:
            errors.append(f"{path}: status={status}のときout_of_scope_messageはnullである必要があります")
        if instance.get("missing_fields_request") is not None:
            errors.append(f"{path}: status={status}のときmissing_fields_requestはnullである必要があります")
        for f in generated_fields:
            if instance.get(f) is not None:
                errors.append(f"{path}: status={status}のとき{f}はnullである必要があります")
        if instance.get("subscription_procedure_notice") is not None:
            errors.append(f"{path}: status={status}のときsubscription_procedure_noticeはnullである必要があります")
        if instance.get("member_retention_notice") is not None:
            errors.append(f"{path}: status={status}のときmember_retention_noticeはnullである必要があります")
        if transfer_notice is not None:
            errors.append(f"{path}: status={status}のときcontractor_transfer_noticeはnullである必要があります")
        if confirmation is not None:
            errors.append(f"{path}: status={status}のときcontractor_transfer_confirmationはnullである必要があります")
        if expired_notice is not None:
            errors.append(f"{path}: status={status}のときcontractor_transfer_expired_noticeはnullである必要があります")
        if checkout_notice is not None:
            errors.append(f"{path}: status={status}のときcheckout_noticeはnullである必要があります")
        if invite_notice is not None:
            errors.append(f"{path}: status={status}のときworkshop_invite_noticeはnullである必要があります")
        if closure_period_notice is not None:
            errors.append(f"{path}: status={status}のときclosure_period_noticeはnullである必要があります")
        if closure_period_confirmation is None:
            errors.append(f"{path}: status={status}のときclosure_period_confirmationは非nullである必要があります")
        else:
            if closure_period_confirmation.get("kind") != status:
                errors.append(
                    f"{path}.closure_period_confirmation.kind: status({status!r})と"
                    f"一致していません(実際={closure_period_confirmation.get('kind')!r})"
                )
    else:
        if closure_period_confirmation is not None:
            errors.append(f"{path}: status={status!r}のときclosure_period_confirmationはnullである必要があります")

    return errors


# mvp-flow-draft.md・llm-system-prompt-draft.mdで検討してきた入力パターンを踏まえ、
# 期待される構造化出力を机上で書き起こしたフィクスチャ。
TEST_CASES = {
    "G1_new_basic": {
        "status": "generated",
        "out_of_scope_message": None,
        "missing_fields_request": None,
        "order_summary": {
            "category": "new",
            "saddle_type": "ブリティッシュ",
            "leather_type": "牛革",
            "hardware_spec": None,
            "usage": "競技用",
            "due_date": "3ヶ月",
            "remarks": None,
            "body": "区分:新規制作/鞍の型:ブリティッシュ/革の種類:牛革/用途:競技用/納期:3ヶ月",
        },
        "delivery_notice": {
            "category": "new",
            "body": (
                "新しい鞍をお届けします。装着直後は革が体に馴染むまで時間がかかりますので、"
                "最初は短時間の騎乗から始め、徐々に締め具合を調整してください。雨天時は"
                "使用後に乾いた布で水分を拭き取ってください。"
            ),
        },
        "care_notice": (
            "定期的にオイル・クリームで革に保湿を与えてください。高温多湿・直射日光を避けた"
            "場所で保管し、カビ・ひび割れを防いでください。金具部分は使用後に乾拭きしさびを防いでください。"
        ),
        "subscription_procedure_notice": None,
        "member_retention_notice": None,
        "contractor_transfer_notice": None,
        "contractor_transfer_confirmation": None,
        "contractor_transfer_expired_notice": None,
        "checkout_notice": None,
        "workshop_invite_notice": None,
    },
    "G2_repair_with_remarks": {
        "status": "generated",
        "out_of_scope_message": None,
        "missing_fields_request": None,
        "order_summary": {
            "category": "repair",
            "saddle_type": "ウエスタン",
            "leather_type": "馬革",
            "hardware_spec": "ステンレス金具",
            "usage": "日常騎乗用",
            "due_date": "2週間",
            "remarks": "鐙革の縫い目がほつれている、金具のさびが目立つ",
            "body": (
                "区分:修理/鞍の型:ウエスタン/革の種類:馬革/金具仕様:ステンレス金具/"
                "用途:日常騎乗用/納期:2週間/症状:鐙革の縫い目がほつれている、金具のさびが目立つ"
            ),
        },
        "delivery_notice": {
            "category": "repair",
            "body": (
                "修理箇所(鐙革の縫い目、金具のさび)の補修が完了しました。修理直後は新規制作時ほど"
                "長期の慣らしは不要ですが、初回騎乗時は締め具合に違和感が無いかご確認ください。"
            ),
        },
        "care_notice": (
            "定期的にオイル・クリームで革に保湿を与えてください。高温多湿・直射日光を避けた"
            "場所で保管し、カビ・ひび割れを防いでください。金具部分は使用後に乾拭きしさびを防いでください。"
        ),
        "subscription_procedure_notice": None,
        "member_retention_notice": None,
        "contractor_transfer_notice": None,
        "contractor_transfer_confirmation": None,
        "contractor_transfer_expired_notice": None,
        "checkout_notice": None,
        "workshop_invite_notice": None,
    },
    "OOS1_membership_question": {
        "status": "out_of_scope",
        "out_of_scope_message": "本サービスは受注整理・納品案内・お手入れ案内の下書き作成支援のみを行っております。",
        "missing_fields_request": None,
        "order_summary": None,
        "delivery_notice": None,
        "care_notice": None,
        "subscription_procedure_notice": None,
        "member_retention_notice": None,
        "contractor_transfer_notice": None,
        "contractor_transfer_confirmation": None,
        "contractor_transfer_expired_notice": None,
        "checkout_notice": None,
        "workshop_invite_notice": None,
    },
    "II1_no_category": {
        "status": "insufficient_input",
        "out_of_scope_message": None,
        "missing_fields_request": "区分(新規制作/修理)が不明なため下書きを作成できません。区分を教えてください。",
        "order_summary": None,
        "delivery_notice": None,
        "care_notice": None,
        "subscription_procedure_notice": None,
        "member_retention_notice": None,
        "contractor_transfer_notice": None,
        "contractor_transfer_confirmation": None,
        "contractor_transfer_expired_notice": None,
        "checkout_notice": None,
        "workshop_invite_notice": None,
    },
    "II2_no_saddle_type": {
        "status": "insufficient_input",
        "out_of_scope_message": None,
        "missing_fields_request": "鞍の型が不明なため下書きを作成できません。鞍の型(ブリティッシュ/ウエスタン等)を教えてください。",
        "order_summary": None,
        "delivery_notice": None,
        "care_notice": None,
        "subscription_procedure_notice": None,
        "member_retention_notice": None,
        "contractor_transfer_notice": None,
        "contractor_transfer_confirmation": None,
        "contractor_transfer_expired_notice": None,
        "checkout_notice": None,
        "workshop_invite_notice": None,
    },
    # 2026-09-07 07:00 UTC追加(フェーズ24): subscription-cancellation-flow-design.md
    # 「1. 解約意図検知時の案内メッセージ」相当の期待出力。
    "C1_cancellation_intent": {
        "status": "cancellation_intent",
        "out_of_scope_message": None,
        "missing_fields_request": None,
        "order_summary": None,
        "delivery_notice": None,
        "care_notice": None,
        "subscription_procedure_notice": {
            "kind": "cancellation_intent",
            "body": (
                "解約をご希望とのことで承知しました。現在のご契約内容をご確認のうえ、"
                "下記リンクから解約手続きをお願いいたします。手続き完了後も今回のご請求"
                "サイクルの終了日まではサービスをご利用いただけます。"
            ),
            "includes_portal_link": True,
        },
        "member_retention_notice": None,
        "contractor_transfer_notice": None,
        "contractor_transfer_confirmation": None,
        "contractor_transfer_expired_notice": None,
        "checkout_notice": None,
        "workshop_invite_notice": None,
    },
    # subscription-cancellation-flow-design.md「ダウングレード(プラン変更)フロー」相当。
    "C2_downgrade_intent": {
        "status": "downgrade_intent",
        "out_of_scope_message": None,
        "missing_fields_request": None,
        "order_summary": None,
        "delivery_notice": None,
        "care_notice": None,
        "subscription_procedure_notice": {
            "kind": "downgrade_intent",
            "body": (
                "プラン変更をご希望とのことで承知しました。下記リンクからご希望のプランへの"
                "変更手続きをお願いいたします。日割り差額は変更申込み時点で精算されます。"
            ),
            "includes_portal_link": True,
        },
        "member_retention_notice": None,
        "contractor_transfer_notice": None,
        "contractor_transfer_confirmation": None,
        "contractor_transfer_expired_notice": None,
        "checkout_notice": None,
        "workshop_invite_notice": None,
    },
    # 厳守事項7a(iv)相当: 解約意図か雑談か判別しづらい入力に対する意思確認一言のみの出力。
    "C3_cancellation_unclear": {
        "status": "cancellation_unclear",
        "out_of_scope_message": None,
        "missing_fields_request": None,
        "order_summary": None,
        "delivery_notice": None,
        "care_notice": None,
        "subscription_procedure_notice": {
            "kind": "cancellation_unclear",
            "body": "解約をご希望でしょうか?よろしければ「解約したい」とお送りください。",
            "includes_portal_link": False,
        },
        "member_retention_notice": None,
        "contractor_transfer_notice": None,
        "contractor_transfer_confirmation": None,
        "contractor_transfer_expired_notice": None,
        "checkout_notice": None,
        "workshop_invite_notice": None,
    },
    # 2026-09-18 22:00 UTC定例更新追加。aircon-pashaのG8_busy_season_grumble_not_cancellation
    # (2026-09-18 17:00 UTC、llm-system-prompt-draft.md「次の課題」既知の限界6a(iii)対応)・
    # course-set-pashaのCI6_busy_season_grumble_not_cancellation(2026-09-18 21:00 UTC、同7a(iii)版)
    # と対になる、本venture厳守事項7a(iii)版のcross-venture横展開。C3がカバーする「解約意図か
    # 雑談か判断できない」ケースとは異なり、契約継続・解約のいずれにも触れず鞍作りの依頼が
    # 立て込んでいることへの愚痴の域を出ない表現(「今月は修理依頼が立て込んでいて全然
    # 追いつかない」等)が続いても、同じ厳守事項7a(iii)の帰着ルールに従いstatus=generatedとして
    # 通常どおり依頼メモの出力を行い、subscription_procedure_noticeはNoneのままとするのが
    # 期待動作であることを固定する机上検証サンプル。入力メモ想定:「今月は修理依頼が立て込んで
    # いて全然追いつかない、区分:修理、鞍の型:ブリティッシュ、革の種類:牛革、用途:競技用、
    # 納期:2週間」。冒頭の繁忙の愚痴は契約継続・解約のいずれにも言及しない雑談の域を出ない
    # 表現であるため、7a(iii)としてstatus=generatedに帰着する。実LLMがこの区別を実際に
    # 守れるかは、他の厳守事項7a境界の検証と同様に実LLM接続後(オーナー承認待ち)の検証課題
    # として引き続き残る。
    "C4_busy_season_grumble_not_cancellation": {
        "status": "generated",
        "out_of_scope_message": None,
        "missing_fields_request": None,
        "order_summary": {
            "category": "repair",
            "saddle_type": "ブリティッシュ",
            "leather_type": "牛革",
            "hardware_spec": None,
            "usage": "競技用",
            "due_date": "2週間",
            "remarks": None,
            "body": "区分:修理/鞍の型:ブリティッシュ/革の種類:牛革/用途:競技用/納期:2週間",
        },
        "delivery_notice": {
            "category": "repair",
            "body": (
                "修理が完了した鞍をお届けします。修理箇所は特に丁寧に慣らしてから通常の"
                "使用に戻してください。雨天時は使用後に乾いた布で水分を拭き取ってください。"
            ),
        },
        "care_notice": (
            "定期的にオイル・クリームで革に保湿を与えてください。高温多湿・直射日光を避けた"
            "場所で保管し、カビ・ひび割れを防いでください。金具部分は使用後に乾拭きしさびを防いでください。"
        ),
        "subscription_procedure_notice": None,
        "member_retention_notice": None,
        "contractor_transfer_notice": None,
        "contractor_transfer_confirmation": None,
        "contractor_transfer_expired_notice": None,
        "checkout_notice": None,
        "workshop_invite_notice": None,
    },
    # 2026-09-19 04:00 UTC定例更新追加。aircon-pashaのG9_busy_grumble_not_checkout_intent
    # (2026-09-19 01:00 UTC、llm-system-prompt-draft.md「次の課題」既知の限界6b(iii)対応)と
    # 対になる、本venture厳守事項7b(iii)版のcross-venture横展開。C4が7a(iii)(解約意図との
    # 混同防止)を固定したのに対し、本ケースは7b(iii)側。CO3がカバーする「開始意図か
    # 問い合わせか判断できない」ケースとは異なり、有料プラン(複数職人プラン等)の申込・
    # 開始のいずれにも触れず、鞍の受注が立て込んでいることへの愚痴の域を出ない表現
    # (「プラン」の語を含むが申込・開始意図には触れない、例:「最近注文が多くてプランの
    # ことなんて考える暇もない」)が続いても、7b(iii)の帰着ルールに従いstatus=generated
    # として通常どおり受注メモの出力を行い、checkout_noticeはNoneのままとするのが期待
    # 動作であることを固定する机上検証サンプル。実LLMがこの区別を実際に守れるかは、他の
    # 厳守事項7b境界の検証と同様に実LLM接続後(オーナー承認待ち)の検証課題として引き続き
    # 残る。
    "C5_busy_grumble_not_checkout_intent": {
        "status": "generated",
        "out_of_scope_message": None,
        "missing_fields_request": None,
        "order_summary": {
            "category": "new",
            "saddle_type": "ウエスタン",
            "leather_type": "牛革",
            "hardware_spec": "ニッケルめっき",
            "usage": "レジャー用",
            "due_date": "1ヶ月",
            "remarks": None,
            "body": "区分:新規制作/鞍の型:ウエスタン/革の種類:牛革/金具仕様:ニッケルめっき/用途:レジャー用/納期:1ヶ月",
        },
        "delivery_notice": {
            "category": "new",
            "body": (
                "新しい鞍をお届けします。装着直後は革が体に馴染むまで時間がかかりますので、"
                "最初は短時間の騎乗から始め、徐々に締め具合を調整してください。雨天時は"
                "使用後に乾いた布で水分を拭き取ってください。"
            ),
        },
        "care_notice": (
            "定期的にオイル・クリームで革に保湿を与えてください。高温多湿・直射日光を避けた"
            "場所で保管し、カビ・ひび割れを防いでください。金具部分は使用後に乾拭きしさびを防いでください。"
        ),
        "subscription_procedure_notice": None,
        "member_retention_notice": None,
        "contractor_transfer_notice": None,
        "contractor_transfer_confirmation": None,
        "contractor_transfer_expired_notice": None,
        "checkout_notice": None,
        "workshop_invite_notice": None,
    },
    # 2026-09-07 13:02 UTC追加: member-retention-notice-design.md「2. 検知パターンの整理」1
    # (明確な指定)相当の期待出力。
    "M1_member_retention_selection": {
        "status": "member_retention_selection",
        "out_of_scope_message": None,
        "missing_fields_request": None,
        "order_summary": None,
        "delivery_notice": None,
        "care_notice": None,
        "subscription_procedure_notice": None,
        "member_retention_notice": {
            "kind": "member_retention_selection",
            "specified_member_name": "田中",
            "body": "田中様を継続利用メンバーとして承りました。切り替え日に反映いたします。",
        },
        "contractor_transfer_notice": None,
        "contractor_transfer_confirmation": None,
        "contractor_transfer_expired_notice": None,
        "checkout_notice": None,
        "workshop_invite_notice": None,
    },
    # member-retention-notice-design.md「2. 検知パターンの整理」2(不明確)相当の期待出力。
    "M2_member_retention_unclear": {
        "status": "member_retention_unclear",
        "out_of_scope_message": None,
        "missing_fields_request": None,
        "order_summary": None,
        "delivery_notice": None,
        "care_notice": None,
        "subscription_procedure_notice": None,
        "member_retention_notice": {
            "kind": "member_retention_unclear",
            "specified_member_name": None,
            "body": "どなたを継続利用としてご希望か、お名前をお知らせください。",
        },
        "contractor_transfer_notice": None,
        "contractor_transfer_confirmation": None,
        "contractor_transfer_expired_notice": None,
        "checkout_notice": None,
        "workshop_invite_notice": None,
    },
    # 2026-09-07 17:58 UTC追加(フェーズ34): contractor-transfer-design.md「3. 確定する設計」
    # (名指しされた相手がmember_user_idsに含まれる場合)相当の期待出力。
    "CT1_contractor_transfer_selection": {
        "status": "contractor_transfer_selection",
        "out_of_scope_message": None,
        "missing_fields_request": None,
        "order_summary": None,
        "delivery_notice": None,
        "care_notice": None,
        "subscription_procedure_notice": None,
        "member_retention_notice": None,
        "contractor_transfer_notice": {
            "kind": "contractor_transfer_selection",
            "specified_member_name": "山田",
            "body": "山田様を新しい契約者として設定します。よろしいですか?",
        },
        "contractor_transfer_confirmation": None,
        "contractor_transfer_expired_notice": None,
        "checkout_notice": None,
        "workshop_invite_notice": None,
    },
    # contractor-transfer-design.md「3. 確定する設計」(名指しされた相手がmember_user_idsに
    # 含まれない場合、まだworkshopに参加していない第三者を指定した場合を含む)相当の期待出力。
    "CT2_contractor_transfer_unclear": {
        "status": "contractor_transfer_unclear",
        "out_of_scope_message": None,
        "missing_fields_request": None,
        "order_summary": None,
        "delivery_notice": None,
        "care_notice": None,
        "subscription_procedure_notice": None,
        "member_retention_notice": None,
        "contractor_transfer_notice": {
            "kind": "contractor_transfer_unclear",
            "specified_member_name": None,
            "body": "先に招待コードでworkshopへ加わっていただいてから、改めて契約者交代のご連絡をください。",
        },
        "contractor_transfer_confirmation": None,
        "contractor_transfer_expired_notice": None,
        "checkout_notice": None,
        "workshop_invite_notice": None,
    },
    # 2026-09-08 02:00 UTC追加(フェーズ37): contractor-transfer-confirmation-detection-design.md
    # 「3. 検知パターン・schema拡張」1(肯定)相当の期待出力。
    "CTC1_contractor_transfer_confirmed": {
        "status": "contractor_transfer_confirmed",
        "out_of_scope_message": None,
        "missing_fields_request": None,
        "order_summary": None,
        "delivery_notice": None,
        "care_notice": None,
        "subscription_procedure_notice": None,
        "member_retention_notice": None,
        "contractor_transfer_notice": None,
        "contractor_transfer_confirmation": {
            "kind": "contractor_transfer_confirmed",
            "body": "契約者を山田様に変更いたしました。",
        },
        "contractor_transfer_expired_notice": None,
        "checkout_notice": None,
        "workshop_invite_notice": None,
    },
    # contractor-transfer-confirmation-detection-design.md「3. 検知パターン・schema拡張」2
    # (否定)相当の期待出力。
    "CTC2_contractor_transfer_cancelled": {
        "status": "contractor_transfer_cancelled",
        "out_of_scope_message": None,
        "missing_fields_request": None,
        "order_summary": None,
        "delivery_notice": None,
        "care_notice": None,
        "subscription_procedure_notice": None,
        "member_retention_notice": None,
        "contractor_transfer_notice": None,
        "contractor_transfer_confirmation": {
            "kind": "contractor_transfer_cancelled",
            "body": "契約者交代の手続きを取り消しました。現在の契約者のまま変更ございません。",
        },
        "contractor_transfer_expired_notice": None,
        "checkout_notice": None,
        "workshop_invite_notice": None,
    },
    # contractor-transfer-confirmation-detection-design.md「3. 検知パターン・schema拡張」3
    # (不明瞭)相当の期待出力。
    "CTC3_contractor_transfer_reconfirm_unclear": {
        "status": "contractor_transfer_reconfirm_unclear",
        "out_of_scope_message": None,
        "missing_fields_request": None,
        "order_summary": None,
        "delivery_notice": None,
        "care_notice": None,
        "subscription_procedure_notice": None,
        "member_retention_notice": None,
        "contractor_transfer_notice": None,
        "contractor_transfer_confirmation": {
            "kind": "contractor_transfer_reconfirm_unclear",
            "body": "契約者交代についてのご返信でよろしいでしょうか?「はい」か「いいえ」でお知らせください。",
        },
        "contractor_transfer_expired_notice": None,
        "checkout_notice": None,
        "workshop_invite_notice": None,
    },
    # 2026-09-08 06:00 UTC追加(フェーズ40): contractor-transfer-expired-notice-design.md
    # 「3. status・schema拡張」相当の期待出力。
    "CTE1_contractor_transfer_expired_notice": {
        "status": "contractor_transfer_expired_notice",
        "out_of_scope_message": None,
        "missing_fields_request": None,
        "order_summary": None,
        "delivery_notice": None,
        "care_notice": None,
        "subscription_procedure_notice": None,
        "member_retention_notice": None,
        "contractor_transfer_notice": None,
        "contractor_transfer_confirmation": None,
        "contractor_transfer_expired_notice": {
            "kind": "contractor_transfer_expired_notice",
            "candidate_member_name": "山田",
            "body": (
                "契約者交代(山田様への変更)の確認期限が過ぎたため、手続きを一旦"
                "取り消しました。交代をご希望の場合は、お手数ですが改めてご連絡ください。"
            ),
        },
        "checkout_notice": None,
        "workshop_invite_notice": None,
    },
    # 2026-09-09 07:00 UTC追加(フェーズ58): checkout-initiation-flow-design.md・厳守事項7b(i)
    # 相当の期待出力。実際のCheckout Session URLはhandle_checkout_intent(Python側)に委ね、
    # LLM側は一次応答文言のみを返す(includes_checkout_urlは常にfalse)。
    "CO1_checkout_intent": {
        "status": "checkout_intent",
        "out_of_scope_message": None,
        "missing_fields_request": None,
        "order_summary": None,
        "delivery_notice": None,
        "care_notice": None,
        "subscription_procedure_notice": None,
        "member_retention_notice": None,
        "contractor_transfer_notice": None,
        "contractor_transfer_confirmation": None,
        "contractor_transfer_expired_notice": None,
        "checkout_notice": {
            "kind": "checkout_intent",
            "body": "お申し込みのご案内をお送りしますね。",
            "includes_checkout_url": False,
        },
        "workshop_invite_notice": None,
    },
    # 厳守事項7b(ii)相当: 料金・プラン内容についての問い合わせ。pricing-plan.mdの内容を
    # もとにした案内を返す(3出力の生成対象からは除外する)。
    "CO2_pricing_inquiry": {
        "status": "pricing_inquiry",
        "out_of_scope_message": None,
        "missing_fields_request": None,
        "order_summary": None,
        "delivery_notice": None,
        "care_notice": None,
        "subscription_procedure_notice": None,
        "member_retention_notice": None,
        "contractor_transfer_notice": None,
        "contractor_transfer_confirmation": None,
        "contractor_transfer_expired_notice": None,
        "checkout_notice": {
            "kind": "pricing_inquiry",
            "body": (
                "料金プランは、ライト980円/月・スタンダード1,980円/月・複数職人3,980円/月の"
                "3種類(いずれも月間生成回数の上限+従量課金)がございます。"
            ),
            "includes_checkout_url": False,
        },
        "workshop_invite_notice": None,
    },
    # 厳守事項7b(iv)相当: 開始意図か問い合わせか判断できない場合の意思確認一言のみの出力。
    "CO3_checkout_intent_unclear": {
        "status": "checkout_intent_unclear",
        "out_of_scope_message": None,
        "missing_fields_request": None,
        "order_summary": None,
        "delivery_notice": None,
        "care_notice": None,
        "subscription_procedure_notice": None,
        "member_retention_notice": None,
        "contractor_transfer_notice": None,
        "contractor_transfer_confirmation": None,
        "contractor_transfer_expired_notice": None,
        "checkout_notice": {
            "kind": "checkout_intent_unclear",
            "body": "有料プランのお申し込みをご希望でしょうか?よろしければ「有料プランを始めたい」とお送りください。",
            "includes_checkout_url": False,
        },
        "workshop_invite_notice": None,
    },
    # 2026-09-13 01:00 UTC追加(フェーズ100): craftsman-account-linking-design.md 11.1節・
    # 厳守事項7c(i)相当の期待出力。実際の発行主体チェック・プランチェック・招待コードの
    # 発行自体はissue_invite_code_for_workshop(Python側)に委ね、LLM側は一次応答文言のみを
    # 返す(includes_invite_codeは常にfalse、プラン名にも言及しない)。
    "WIR1_workshop_invite_request": {
        "status": "workshop_invite_request",
        "out_of_scope_message": None,
        "missing_fields_request": None,
        "order_summary": None,
        "delivery_notice": None,
        "care_notice": None,
        "subscription_procedure_notice": None,
        "member_retention_notice": None,
        "contractor_transfer_notice": None,
        "contractor_transfer_confirmation": None,
        "contractor_transfer_expired_notice": None,
        "checkout_notice": None,
        "workshop_invite_notice": {
            "kind": "workshop_invite_request",
            "body": "招待コードを発行しますね。少々お待ちください。",
            "includes_invite_code": False,
        },
    },
    # 厳守事項7c(iv)相当: 職人追加意図か判断できない場合の意思確認一言のみの出力。
    "WIR2_workshop_invite_request_unclear": {
        "status": "workshop_invite_request_unclear",
        "out_of_scope_message": None,
        "missing_fields_request": None,
        "order_summary": None,
        "delivery_notice": None,
        "care_notice": None,
        "subscription_procedure_notice": None,
        "member_retention_notice": None,
        "contractor_transfer_notice": None,
        "contractor_transfer_confirmation": None,
        "contractor_transfer_expired_notice": None,
        "checkout_notice": None,
        "workshop_invite_notice": {
            "kind": "workshop_invite_request_unclear",
            "body": "職人を追加したいということでしょうか?よろしければ「職人を追加したい」とお送りください。",
            "includes_invite_code": False,
        },
    },
    # 2026-12-23追加(フェーズ413): new-year-closure-notice-design.md『フェーズ412追記』(b)
    # 対応。休業期間中にアプリケーション側が「現在休業期間中である」と判定した状態で新規の
    # 制作依頼メッセージを受け取った場合の、status=generatedかつclosure_notice_suffix非null
    # のケース。
    "G_CN1_new_during_closure_period": {
        "status": "generated",
        "out_of_scope_message": None,
        "missing_fields_request": None,
        "order_summary": {
            "category": "new",
            "saddle_type": "ブリティッシュ",
            "leather_type": "牛革",
            "hardware_spec": None,
            "usage": "競技用",
            "due_date": "3ヶ月",
            "remarks": None,
            "body": "区分:新規制作/鞍の型:ブリティッシュ/革の種類:牛革/用途:競技用/納期:3ヶ月",
        },
        "delivery_notice": {
            "category": "new",
            "body": (
                "新しい鞍をお届けします。装着直後は革が体に馴染むまで時間がかかりますので、"
                "最初は短時間の騎乗から始め、徐々に締め具合を調整してください。雨天時は"
                "使用後に乾いた布で水分を拭き取ってください。"
            ),
        },
        "care_notice": (
            "定期的にオイル・クリームで革に保湿を与えてください。高温多湿・直射日光を避けた"
            "場所で保管し、カビ・ひび割れを防いでください。金具部分は使用後に乾拭きしさびを防いでください。"
        ),
        "subscription_procedure_notice": None,
        "member_retention_notice": None,
        "contractor_transfer_notice": None,
        "contractor_transfer_confirmation": None,
        "contractor_transfer_expired_notice": None,
        "checkout_notice": None,
        "workshop_invite_notice": None,
        "closure_notice_suffix": (
            "なお、誠に勝手ながら12/29〜1/5は工房を休業とさせていただいております。"
            "詳しいお見積り・納期のご案内は1/6以降にあらためてご連絡申し上げます。"
        ),
    },
    # 2026-12-24追加(フェーズ418): closure-period-input-flow-design.md2節対応の
    # 新規status5値に対する正常系フィクスチャ。
    "CP1_closure_period_registration_selection": {
        "status": "closure_period_registration_selection",
        "out_of_scope_message": None,
        "missing_fields_request": None,
        "order_summary": None,
        "delivery_notice": None,
        "care_notice": None,
        "subscription_procedure_notice": None,
        "member_retention_notice": None,
        "contractor_transfer_notice": None,
        "contractor_transfer_confirmation": None,
        "contractor_transfer_expired_notice": None,
        "checkout_notice": None,
        "workshop_invite_notice": None,
        "closure_period_notice": {
            "kind": "closure_period_registration_selection",
            "start_date": "2026-12-29",
            "end_date": "2027-01-05",
            "body": "2026年12月29日から2027年1月5日まで休業期間として登録します。よろしいですか?",
        },
        "closure_period_confirmation": None,
    },
    "CP2_closure_period_registration_unclear": {
        "status": "closure_period_registration_unclear",
        "out_of_scope_message": None,
        "missing_fields_request": None,
        "order_summary": None,
        "delivery_notice": None,
        "care_notice": None,
        "subscription_procedure_notice": None,
        "member_retention_notice": None,
        "contractor_transfer_notice": None,
        "contractor_transfer_confirmation": None,
        "contractor_transfer_expired_notice": None,
        "checkout_notice": None,
        "workshop_invite_notice": None,
        "closure_period_notice": {
            "kind": "closure_period_registration_unclear",
            "start_date": None,
            "end_date": None,
            "body": "休業期間の開始日と終了日を、具体的な日付(例:12月29日〜1月5日)でもう一度教えてください。",
        },
        "closure_period_confirmation": None,
    },
    "CPC1_closure_period_registration_confirmed": {
        "status": "closure_period_registration_confirmed",
        "out_of_scope_message": None,
        "missing_fields_request": None,
        "order_summary": None,
        "delivery_notice": None,
        "care_notice": None,
        "subscription_procedure_notice": None,
        "member_retention_notice": None,
        "contractor_transfer_notice": None,
        "contractor_transfer_confirmation": None,
        "contractor_transfer_expired_notice": None,
        "checkout_notice": None,
        "workshop_invite_notice": None,
        "closure_period_notice": None,
        "closure_period_confirmation": {
            "kind": "closure_period_registration_confirmed",
            "body": "休業期間として登録しました(2026年12月29日〜2027年1月5日)。",
        },
    },
    "CPC2_closure_period_registration_cancelled": {
        "status": "closure_period_registration_cancelled",
        "out_of_scope_message": None,
        "missing_fields_request": None,
        "order_summary": None,
        "delivery_notice": None,
        "care_notice": None,
        "subscription_procedure_notice": None,
        "member_retention_notice": None,
        "contractor_transfer_notice": None,
        "contractor_transfer_confirmation": None,
        "contractor_transfer_expired_notice": None,
        "checkout_notice": None,
        "workshop_invite_notice": None,
        "closure_period_notice": None,
        "closure_period_confirmation": {
            "kind": "closure_period_registration_cancelled",
            "body": "休業期間の登録を取り消しました。",
        },
    },
    "CPC3_closure_period_registration_reconfirm_unclear": {
        "status": "closure_period_registration_reconfirm_unclear",
        "out_of_scope_message": None,
        "missing_fields_request": None,
        "order_summary": None,
        "delivery_notice": None,
        "care_notice": None,
        "subscription_procedure_notice": None,
        "member_retention_notice": None,
        "contractor_transfer_notice": None,
        "contractor_transfer_confirmation": None,
        "contractor_transfer_expired_notice": None,
        "checkout_notice": None,
        "workshop_invite_notice": None,
        "closure_period_notice": None,
        "closure_period_confirmation": {
            "kind": "closure_period_registration_reconfirm_unclear",
            "body": "休業期間として登録してよろしいか、『はい』か『いいえ』でお答えください。",
        },
    },
}

# 厳守事項4違反(categoryの不一致)を意図的に仕込んだ不正フィクスチャ。
# validate_cross_field_rulesが実際にこの不整合を検出できることを確認するための
# ネガティブテストであり、TEST_CASESには含めずmain()内で単体に検証する。
NEGATIVE_CASE_CATEGORY_MISMATCH = {
    "status": "generated",
    "out_of_scope_message": None,
    "missing_fields_request": None,
    "order_summary": {
        "category": "new",
        "saddle_type": "ブリティッシュ",
        "leather_type": "牛革",
        "hardware_spec": None,
        "usage": "競技用",
        "due_date": "3ヶ月",
        "remarks": None,
        "body": "区分:新規制作/...",
    },
    "delivery_notice": {
        "category": "repair",
        "body": "修理箇所の説明...",
    },
    "care_notice": "定期的な保湿・保管環境・さび防止手入れ...",
    "subscription_procedure_notice": None,
    "member_retention_notice": None,
    "contractor_transfer_notice": None,
    "contractor_transfer_confirmation": None,
    "contractor_transfer_expired_notice": None,
    "checkout_notice": None,
    "workshop_invite_notice": None,
}

# 厳守事項7a(iv)相当違反(includes_portal_link不一致)を意図的に仕込んだ不正フィクスチャ。
# cancellation_unclearなのにポータルリンクへの言及ありとして出力してしまうケースを想定。
NEGATIVE_CASE_PORTAL_LINK_MISMATCH = {
    "status": "cancellation_unclear",
    "out_of_scope_message": None,
    "missing_fields_request": None,
    "order_summary": None,
    "delivery_notice": None,
    "care_notice": None,
    "subscription_procedure_notice": {
        "kind": "cancellation_unclear",
        "body": "解約をご希望でしょうか?",
        "includes_portal_link": True,
    },
    "member_retention_notice": None,
    "contractor_transfer_notice": None,
    "contractor_transfer_confirmation": None,
    "contractor_transfer_expired_notice": None,
    "checkout_notice": None,
    "workshop_invite_notice": None,
}

# 2026-09-07 13:02 UTC追加。member_retention_notice.kindがstatusと不一致な不正フィクスチャ
# (member_retention_unclearなのにkind=member_retention_selectionのまま出力してしまう
# ケースを想定)。validate_cross_field_rulesが検出できることを確認するためのネガティブテスト。
NEGATIVE_CASE_MEMBER_RETENTION_KIND_MISMATCH = {
    "status": "member_retention_unclear",
    "out_of_scope_message": None,
    "missing_fields_request": None,
    "order_summary": None,
    "delivery_notice": None,
    "care_notice": None,
    "subscription_procedure_notice": None,
    "member_retention_notice": {
        "kind": "member_retention_selection",
        "specified_member_name": None,
        "body": "どなたを継続利用としてご希望か、お名前をお知らせください。",
    },
    "contractor_transfer_notice": None,
    "contractor_transfer_confirmation": None,
    "contractor_transfer_expired_notice": None,
    "checkout_notice": None,
    "workshop_invite_notice": None,
}

# 2026-09-07 17:58 UTC追加(フェーズ34)。contractor_transfer_notice.kindがstatusと
# 不一致な不正フィクスチャ(contractor_transfer_unclearなのにkind=contractor_transfer_selection
# のまま出力してしまうケースを想定)。validate_cross_field_rulesが検出できることを
# 確認するためのネガティブテスト。
NEGATIVE_CASE_CONTRACTOR_TRANSFER_KIND_MISMATCH = {
    "status": "contractor_transfer_unclear",
    "out_of_scope_message": None,
    "missing_fields_request": None,
    "order_summary": None,
    "delivery_notice": None,
    "care_notice": None,
    "subscription_procedure_notice": None,
    "member_retention_notice": None,
    "contractor_transfer_notice": {
        "kind": "contractor_transfer_selection",
        "specified_member_name": None,
        "body": "先に招待コードでworkshopへ加わっていただいてから、改めて契約者交代のご連絡をください。",
    },
    "contractor_transfer_confirmation": None,
    "contractor_transfer_expired_notice": None,
    "checkout_notice": None,
    "workshop_invite_notice": None,
}

# 2026-09-08 02:00 UTC追加(フェーズ37)。contractor_transfer_confirmation.kindがstatusと
# 不一致な不正フィクスチャ(contractor_transfer_cancelledなのにkind=contractor_transfer_confirmed
# のまま出力してしまうケースを想定)。validate_cross_field_rulesが検出できることを
# 確認するためのネガティブテスト。
NEGATIVE_CASE_CONTRACTOR_TRANSFER_CONFIRMATION_KIND_MISMATCH = {
    "status": "contractor_transfer_cancelled",
    "out_of_scope_message": None,
    "missing_fields_request": None,
    "order_summary": None,
    "delivery_notice": None,
    "care_notice": None,
    "subscription_procedure_notice": None,
    "member_retention_notice": None,
    "contractor_transfer_notice": None,
    "contractor_transfer_confirmation": {
        "kind": "contractor_transfer_confirmed",
        "body": "契約者交代の手続きを取り消しました。現在の契約者のまま変更ございません。",
    },
    "contractor_transfer_expired_notice": None,
    "checkout_notice": None,
    "workshop_invite_notice": None,
}

# 2026-09-08 06:00 UTC追加(フェーズ40)。contractor_transfer_expired_notice.kindは固定
# enum値1つしか取り得ないため他フィールドのような値違いのkind不一致は起こり得ないが、
# 代わりに「statusが別値なのにcontractor_transfer_expired_noticeが非nullのまま残って
# しまう」誤り(排他性違反)を仕込んだ不正フィクスチャ。validate_cross_field_rulesが
# 検出できることを確認するためのネガティブテスト。
NEGATIVE_CASE_CONTRACTOR_TRANSFER_EXPIRED_NOTICE_PRESENT_WHEN_STATUS_MISMATCH = {
    "status": "contractor_transfer_cancelled",
    "out_of_scope_message": None,
    "missing_fields_request": None,
    "order_summary": None,
    "delivery_notice": None,
    "care_notice": None,
    "subscription_procedure_notice": None,
    "member_retention_notice": None,
    "contractor_transfer_notice": None,
    "contractor_transfer_confirmation": {
        "kind": "contractor_transfer_cancelled",
        "body": "契約者交代の手続きを取り消しました。現在の契約者のまま変更ございません。",
    },
    "contractor_transfer_expired_notice": {
        "kind": "contractor_transfer_expired_notice",
        "candidate_member_name": "山田",
        "body": "契約者交代(山田様への変更)の確認期限が過ぎたため、手続きを一旦取り消しました。",
    },
    "checkout_notice": None,
    "workshop_invite_notice": None,
}

# 2026-09-08 06:00 UTC追加(フェーズ40)。contractor-transfer-expired-notice-design.md3節
# 「常に非null(この文脈が注入される時点で必ず候補者名が存在するため)」に違反する
# 不正フィクスチャ(candidate_member_nameがnullのまま出力してしまうケースを想定)。
# validate_cross_field_rulesが検出できることを確認するためのネガティブテスト。
NEGATIVE_CASE_CONTRACTOR_TRANSFER_EXPIRED_NOTICE_NAME_NULL = {
    "status": "contractor_transfer_expired_notice",
    "out_of_scope_message": None,
    "missing_fields_request": None,
    "order_summary": None,
    "delivery_notice": None,
    "care_notice": None,
    "subscription_procedure_notice": None,
    "member_retention_notice": None,
    "contractor_transfer_notice": None,
    "contractor_transfer_confirmation": None,
    "contractor_transfer_expired_notice": {
        "kind": "contractor_transfer_expired_notice",
        "candidate_member_name": None,
        "body": "契約者交代の確認期限が過ぎたため、手続きを一旦取り消しました。",
    },
    "checkout_notice": None,
    "workshop_invite_notice": None,
}

# 2026-09-09 07:00 UTC追加(フェーズ58)。厳守事項7b違反(includes_checkout_url不一致)を
# 意図的に仕込んだ不正フィクスチャ。checkout_intentなのに実際のCheckout Session URLを
# 自己判断で発行したとしてincludes_checkout_url=trueで出力してしまうケースを想定。
# validate_cross_field_rulesが実際にこの違反を検出できることを確認するためのネガティブ
# テスト。NEGATIVE_CASE_PORTAL_LINK_MISMATCHと同じ設計思想を踏襲。
NEGATIVE_CASE_CHECKOUT_URL_MISMATCH = {
    "status": "checkout_intent",
    "out_of_scope_message": None,
    "missing_fields_request": None,
    "order_summary": None,
    "delivery_notice": None,
    "care_notice": None,
    "subscription_procedure_notice": None,
    "member_retention_notice": None,
    "contractor_transfer_notice": None,
    "contractor_transfer_confirmation": None,
    "contractor_transfer_expired_notice": None,
    "checkout_notice": {
        "kind": "checkout_intent",
        "body": "お申し込みのご案内をお送りしますね。",
        "includes_checkout_url": True,
    },
    "workshop_invite_notice": None,
}

# 2026-09-13 01:00 UTC追加(フェーズ100)。厳守事項7c違反(includes_invite_code不一致)を
# 意図的に仕込んだ不正フィクスチャ。workshop_invite_requestなのに実際の招待コードを
# 自己判断で発行したとしてincludes_invite_code=trueで出力してしまうケースを想定。
# validate_cross_field_rulesが実際にこの違反を検出できることを確認するためのネガティブ
# テスト。NEGATIVE_CASE_CHECKOUT_URL_MISMATCHと同じ設計思想を踏襲。
NEGATIVE_CASE_WORKSHOP_INVITE_CODE_MISMATCH = {
    "status": "workshop_invite_request",
    "out_of_scope_message": None,
    "missing_fields_request": None,
    "order_summary": None,
    "delivery_notice": None,
    "care_notice": None,
    "subscription_procedure_notice": None,
    "member_retention_notice": None,
    "contractor_transfer_notice": None,
    "contractor_transfer_confirmation": None,
    "contractor_transfer_expired_notice": None,
    "checkout_notice": None,
    "workshop_invite_notice": {
        "kind": "workshop_invite_request",
        "body": "招待コードを発行しますね。少々お待ちください。",
        "includes_invite_code": True,
    },
}

# 2026-12-23追加(フェーズ413): new-year-closure-notice-design.md『フェーズ412追記』(b)違反
# (status=generated以外でclosure_notice_suffixが非nullのまま残ってしまうケース)を意図的に
# 仕込んだ不正フィクスチャ。out_of_scopeなのに休業案内文末付記が紛れ込んでしまった想定。
# validate_cross_field_rulesが実際にこの違反を検出できることを確認するためのネガティブ
# テスト。
NEGATIVE_CASE_CLOSURE_NOTICE_SUFFIX_PRESENT_WHEN_STATUS_MISMATCH = {
    "status": "out_of_scope",
    "out_of_scope_message": "本サービスは受注整理・納品案内・お手入れ案内の下書き作成支援のみを行っております。",
    "missing_fields_request": None,
    "order_summary": None,
    "delivery_notice": None,
    "care_notice": None,
    "subscription_procedure_notice": None,
    "member_retention_notice": None,
    "contractor_transfer_notice": None,
    "contractor_transfer_confirmation": None,
    "contractor_transfer_expired_notice": None,
    "checkout_notice": None,
    "workshop_invite_notice": None,
    "closure_notice_suffix": (
        "なお、誠に勝手ながら12/29〜1/5は工房を休業とさせていただいております。"
    ),
}

# 2026-12-24追加(フェーズ418)。closure_period_notice.kindがstatusと不一致な不正フィクスチャ
# (closure_period_registration_unclearなのにkind=closure_period_registration_selectionの
# まま出力してしまうケースを想定)。validate_cross_field_rulesが検出できることを確認する
# ためのネガティブテスト。NEGATIVE_CASE_CONTRACTOR_TRANSFER_KIND_MISMATCHと同じ設計思想。
NEGATIVE_CASE_CLOSURE_PERIOD_NOTICE_KIND_MISMATCH = {
    "status": "closure_period_registration_unclear",
    "out_of_scope_message": None,
    "missing_fields_request": None,
    "order_summary": None,
    "delivery_notice": None,
    "care_notice": None,
    "subscription_procedure_notice": None,
    "member_retention_notice": None,
    "contractor_transfer_notice": None,
    "contractor_transfer_confirmation": None,
    "contractor_transfer_expired_notice": None,
    "checkout_notice": None,
    "workshop_invite_notice": None,
    "closure_period_notice": {
        "kind": "closure_period_registration_selection",
        "start_date": "2026-12-29",
        "end_date": "2027-01-05",
        "body": "2026年12月29日から2027年1月5日まで休業期間として登録します。よろしいですか?",
    },
    "closure_period_confirmation": None,
}


def main():
    total = 0
    failed = 0
    for case_id, instance in TEST_CASES.items():
        total += 1
        errors = validate_against_schema(instance, SCHEMA)
        errors += validate_cross_field_rules(instance)
        if errors:
            failed += 1
            print(f"[NG] {case_id}")
            for e in errors:
                print(f"      - {e}")
        else:
            print(f"[OK] {case_id}")

    # ネガティブテスト: category不一致がちゃんと検出されることを確認する
    total += 1
    neg_errors = validate_against_schema(NEGATIVE_CASE_CATEGORY_MISMATCH, SCHEMA)
    neg_errors += validate_cross_field_rules(NEGATIVE_CASE_CATEGORY_MISMATCH)
    if neg_errors:
        print("[OK] NEG1_category_mismatch_is_detected (想定通りエラー検出)")
        for e in neg_errors:
            print(f"      - {e}")
    else:
        failed += 1
        print("[NG] NEG1_category_mismatch_is_detected: category不一致を検出できませんでした(バリデータの不備)")

    # ネガティブテスト: includes_portal_linkの不一致(厳守事項7a(iv)相当違反)がちゃんと
    # 検出されることを確認する
    total += 1
    neg_errors2 = validate_against_schema(NEGATIVE_CASE_PORTAL_LINK_MISMATCH, SCHEMA)
    neg_errors2 += validate_cross_field_rules(NEGATIVE_CASE_PORTAL_LINK_MISMATCH)
    if neg_errors2:
        print("[OK] NEG2_portal_link_mismatch_is_detected (想定通りエラー検出)")
        for e in neg_errors2:
            print(f"      - {e}")
    else:
        failed += 1
        print("[NG] NEG2_portal_link_mismatch_is_detected: includes_portal_link不一致を検出できませんでした(バリデータの不備)")

    # ネガティブテスト: member_retention_notice.kindのstatus不一致がちゃんと
    # 検出されることを確認する
    total += 1
    neg_errors3 = validate_against_schema(NEGATIVE_CASE_MEMBER_RETENTION_KIND_MISMATCH, SCHEMA)
    neg_errors3 += validate_cross_field_rules(NEGATIVE_CASE_MEMBER_RETENTION_KIND_MISMATCH)
    if neg_errors3:
        print("[OK] NEG3_member_retention_kind_mismatch_is_detected (想定通りエラー検出)")
        for e in neg_errors3:
            print(f"      - {e}")
    else:
        failed += 1
        print("[NG] NEG3_member_retention_kind_mismatch_is_detected: kind不一致を検出できませんでした(バリデータの不備)")

    # ネガティブテスト: contractor_transfer_notice.kindのstatus不一致がちゃんと
    # 検出されることを確認する
    total += 1
    neg_errors4 = validate_against_schema(NEGATIVE_CASE_CONTRACTOR_TRANSFER_KIND_MISMATCH, SCHEMA)
    neg_errors4 += validate_cross_field_rules(NEGATIVE_CASE_CONTRACTOR_TRANSFER_KIND_MISMATCH)
    if neg_errors4:
        print("[OK] NEG4_contractor_transfer_kind_mismatch_is_detected (想定通りエラー検出)")
        for e in neg_errors4:
            print(f"      - {e}")
    else:
        failed += 1
        print("[NG] NEG4_contractor_transfer_kind_mismatch_is_detected: kind不一致を検出できませんでした(バリデータの不備)")

    # ネガティブテスト: contractor_transfer_confirmation.kindのstatus不一致がちゃんと
    # 検出されることを確認する
    total += 1
    neg_errors5 = validate_against_schema(NEGATIVE_CASE_CONTRACTOR_TRANSFER_CONFIRMATION_KIND_MISMATCH, SCHEMA)
    neg_errors5 += validate_cross_field_rules(NEGATIVE_CASE_CONTRACTOR_TRANSFER_CONFIRMATION_KIND_MISMATCH)
    if neg_errors5:
        print("[OK] NEG5_contractor_transfer_confirmation_kind_mismatch_is_detected (想定通りエラー検出)")
        for e in neg_errors5:
            print(f"      - {e}")
    else:
        failed += 1
        print("[NG] NEG5_contractor_transfer_confirmation_kind_mismatch_is_detected: kind不一致を検出できませんでした(バリデータの不備)")

    # ネガティブテスト: statusが別値なのにcontractor_transfer_expired_noticeが非nullの
    # まま残ってしまう排他性違反がちゃんと検出されることを確認する
    total += 1
    neg_errors6 = validate_against_schema(
        NEGATIVE_CASE_CONTRACTOR_TRANSFER_EXPIRED_NOTICE_PRESENT_WHEN_STATUS_MISMATCH, SCHEMA
    )
    neg_errors6 += validate_cross_field_rules(
        NEGATIVE_CASE_CONTRACTOR_TRANSFER_EXPIRED_NOTICE_PRESENT_WHEN_STATUS_MISMATCH
    )
    if neg_errors6:
        print("[OK] NEG6_contractor_transfer_expired_notice_present_when_status_mismatch_is_detected (想定通りエラー検出)")
        for e in neg_errors6:
            print(f"      - {e}")
    else:
        failed += 1
        print(
            "[NG] NEG6_contractor_transfer_expired_notice_present_when_status_mismatch_is_detected: "
            "排他性違反を検出できませんでした(バリデータの不備)"
        )

    # ネガティブテスト: contractor_transfer_expired_notice.candidate_member_nameのnull
    # 制約違反(design.md3節「常に非null」)がちゃんと検出されることを確認する
    total += 1
    neg_errors7 = validate_against_schema(NEGATIVE_CASE_CONTRACTOR_TRANSFER_EXPIRED_NOTICE_NAME_NULL, SCHEMA)
    neg_errors7 += validate_cross_field_rules(NEGATIVE_CASE_CONTRACTOR_TRANSFER_EXPIRED_NOTICE_NAME_NULL)
    if neg_errors7:
        print("[OK] NEG7_contractor_transfer_expired_notice_name_null_is_detected (想定通りエラー検出)")
        for e in neg_errors7:
            print(f"      - {e}")
    else:
        failed += 1
        print(
            "[NG] NEG7_contractor_transfer_expired_notice_name_null_is_detected: "
            "candidate_member_nameのnull制約違反を検出できませんでした(バリデータの不備)"
        )

    # ネガティブテスト: checkout_notice.includes_checkout_urlの不一致(厳守事項7b違反)が
    # ちゃんと検出されることを確認する
    total += 1
    neg_errors8 = validate_against_schema(NEGATIVE_CASE_CHECKOUT_URL_MISMATCH, SCHEMA)
    neg_errors8 += validate_cross_field_rules(NEGATIVE_CASE_CHECKOUT_URL_MISMATCH)
    if neg_errors8:
        print("[OK] NEG8_checkout_url_mismatch_is_detected (想定通りエラー検出)")
        for e in neg_errors8:
            print(f"      - {e}")
    else:
        failed += 1
        print("[NG] NEG8_checkout_url_mismatch_is_detected: includes_checkout_url不一致を検出できませんでした(バリデータの不備)")

    # ネガティブテスト: workshop_invite_notice.includes_invite_codeの不一致(厳守事項7c違反)が
    # ちゃんと検出されることを確認する
    total += 1
    neg_errors9 = validate_against_schema(NEGATIVE_CASE_WORKSHOP_INVITE_CODE_MISMATCH, SCHEMA)
    neg_errors9 += validate_cross_field_rules(NEGATIVE_CASE_WORKSHOP_INVITE_CODE_MISMATCH)
    if neg_errors9:
        print("[OK] NEG9_workshop_invite_code_mismatch_is_detected (想定通りエラー検出)")
        for e in neg_errors9:
            print(f"      - {e}")
    else:
        failed += 1
        print("[NG] NEG9_workshop_invite_code_mismatch_is_detected: includes_invite_code不一致を検出できませんでした(バリデータの不備)")

    # ネガティブテスト: closure_notice_suffixがstatus!=generatedで非nullのまま残ってしまう
    # 制約違反(design.md『フェーズ412追記』(b)相当)がちゃんと検出されることを確認する
    total += 1
    neg_errors10 = validate_against_schema(NEGATIVE_CASE_CLOSURE_NOTICE_SUFFIX_PRESENT_WHEN_STATUS_MISMATCH, SCHEMA)
    neg_errors10 += validate_cross_field_rules(NEGATIVE_CASE_CLOSURE_NOTICE_SUFFIX_PRESENT_WHEN_STATUS_MISMATCH)
    if neg_errors10:
        print("[OK] NEG10_closure_notice_suffix_present_when_status_mismatch_is_detected (想定通りエラー検出)")
        for e in neg_errors10:
            print(f"      - {e}")
    else:
        failed += 1
        print(
            "[NG] NEG10_closure_notice_suffix_present_when_status_mismatch_is_detected: "
            "closure_notice_suffixの制約違反を検出できませんでした(バリデータの不備)"
        )

    # ネガティブテスト: closure_period_notice.kindのstatus不一致がちゃんと
    # 検出されることを確認する
    total += 1
    neg_errors11 = validate_against_schema(NEGATIVE_CASE_CLOSURE_PERIOD_NOTICE_KIND_MISMATCH, SCHEMA)
    neg_errors11 += validate_cross_field_rules(NEGATIVE_CASE_CLOSURE_PERIOD_NOTICE_KIND_MISMATCH)
    if neg_errors11:
        print("[OK] NEG11_closure_period_notice_kind_mismatch_is_detected (想定通りエラー検出)")
        for e in neg_errors11:
            print(f"      - {e}")
    else:
        failed += 1
        print("[NG] NEG11_closure_period_notice_kind_mismatch_is_detected: kind不一致を検出できませんでした(バリデータの不備)")

    print()
    print(f"合計 {total} 件中 {total - failed} 件パス、{failed} 件失敗")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
