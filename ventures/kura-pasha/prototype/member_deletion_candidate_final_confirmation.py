#!/usr/bin/env python3
"""
member-user-profile-deletion-candidate-design.md 5節(フェーズ続き342)で設計した、
除外メンバーuser_profile向け削除候補(`member_user_profile_deletion_candidate.
list_member_deletion_candidates()`が返すuser_id一覧)に対する最終確認の判定・送信
ロジックを実行可能なコードに落とし込んだもの。

deletion_candidate_final_confirmation.py(workshop単位、送信先はworkshopの
contractor_user_idを解決して求める)と対になるuser_profile単位の版だが、本モジュールの
削除候補は最初からuser_id単位であり、送信先user_idを解決する手順自体が不要になる点が
差分である(workshop_store側のメソッドを一切要求しない)。

経路判定(`is_following`に基づくLINE_PUSH / MARK_UNREACHABLE)・「連絡不能」理由コード・
「安全側に倒し、ブロック解除で自動的に再送対象へ戻す」方針は、deletion_candidate_final_
confirmation.pyとまったく同じであるため、`route_deletion_candidate_confirmation()`と
`UNREACHABLE_REASON_NOT_FOLLOWING`をそのまま再importして使い、独自の定義は持たない
(判定ロジックの単一のソースを保つ)。

設計の参照元: member-user-profile-deletion-candidate-design.md,
member_user_profile_deletion_candidate.py, deletion_candidate_final_confirmation.py
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Protocol, Sequence

from deletion_candidate_final_confirmation import (
    UNREACHABLE_REASON_NOT_FOLLOWING,
    DeletionCandidateConfirmationRoute,
    route_deletion_candidate_confirmation,
)
from member_user_profile_deletion_candidate import list_member_deletion_candidates
from subscription_cancellation_notification import LinePushClient, LinePushDeliveryError

# design 5節: workshopの最終確認文言(deletion_candidate_final_confirmation.py)と同じ
# 文面・方針で、宛先が除外済みメンバー本人である旨を明示する(本人が既にworkshopの
# メンバーでなくなっている状態について保有継続・再開を確認する)。
MEMBER_DELETION_CANDIDATE_FINAL_CONFIRMATION_MESSAGE = (
    "【鞍パシャッと】データ保有についてのご案内\n"
    "\n"
    "工房のメンバーからの除外(プラン変更等)から一定期間が経過したため、プライバシー\n"
    "ポリシーに基づき、お預かりしている情報の保有継続について確認のご連絡です。\n"
    "\n"
    "引き続き保有をご希望の場合や、工房への再参加をご希望の場合は、このメッセージへの\n"
    "ご返信、または改めてのお申し込みにてご連絡ください。\n"
    "特にご連絡がない場合、当社の定めるデータ保存期間ポリシーに従って取り扱います。"
)


def render_member_deletion_candidate_final_confirmation_message() -> str:
    """文言をそのまま返す(日付・URL等の差し込みが無いため引数なし)。"""
    return MEMBER_DELETION_CANDIDATE_FINAL_CONFIRMATION_MESSAGE


@dataclass(frozen=True)
class MemberDeletionCandidateConfirmationState:
    """本モジュールが参照する、削除候補user_id 1件分の状態。

    `deletion_candidate_final_confirmation.DeletionCandidateConfirmationWorkshopState`と
    同じ役割だが、送信先が`user_id`そのものであり`workshop_id`・`contractor_user_id`の
    区別が不要な点が差分。"""

    user_id: str
    is_following: bool
    member_deletion_confirmation_sent_at: Optional[datetime] = None


def select_due_member_deletion_candidate_final_confirmations(
    states: Sequence[MemberDeletionCandidateConfirmationState],
) -> list[MemberDeletionCandidateConfirmationState]:
    """`member_deletion_confirmation_sent_at`が未設定の候補のみを返す(入力順を維持)。

    deletion_candidate_final_confirmation.select_due_deletion_candidate_final_
    confirmations()と同じ方針: MARK_UNREACHABLEに倒れた候補は送達済みとならないため
    毎回の実行で対象に残り続け、フォロー再開後に自動的にLINE push経路へ切り替わる。
    """
    return [
        s for s in states if s.member_deletion_confirmation_sent_at is None
    ]


class MemberDeletionConfirmationUserProfileStoreProtocol(Protocol):
    """本モジュールが要求する最小限のProtocol。
    `usage_counter_workshop.UserProfileStoreProtocol`/`InMemoryUserProfileStore`は
    構造的にこれを満たす。"""

    def get_is_following(self, user_id: str) -> bool:
        ...

    def get_member_deletion_confirmation_sent_at(self, user_id: str) -> Optional[datetime]:
        ...

    def set_member_deletion_confirmation_sent_at(
        self, user_id: str, sent_at: Optional[datetime]
    ) -> None:
        ...

    def set_member_deletion_confirmation_unreachable_at(
        self, user_id: str, unreachable_at: Optional[datetime]
    ) -> None:
        ...

    def set_member_deletion_confirmation_unreachable_reason(
        self, user_id: str, value: Optional[str]
    ) -> None:
        ...


def build_member_deletion_candidate_confirmation_states(
    candidate_user_ids: Sequence[str],
    user_profile_store: MemberDeletionConfirmationUserProfileStoreProtocol,
) -> list[MemberDeletionCandidateConfirmationState]:
    """`member_user_profile_deletion_candidate.list_member_deletion_candidates()`が
    返すuser_id一覧から、user_profile_storeを読み取って状態一覧を組み立てる
    (呼び出し順=入力順を維持)。"""
    return [
        MemberDeletionCandidateConfirmationState(
            user_id=user_id,
            is_following=user_profile_store.get_is_following(user_id),
            member_deletion_confirmation_sent_at=(
                user_profile_store.get_member_deletion_confirmation_sent_at(user_id)
            ),
        )
        for user_id in candidate_user_ids
    ]


@dataclass
class SendMemberDeletionCandidateFinalConfirmationsResult:
    """1回の処理での結果(呼び出し側のログ・監視用、
    deletion_candidate_final_confirmation.SendDeletionCandidateFinalConfirmationsResultと
    対称)。"""

    sent: list[str] = field(default_factory=list)  # user_id、LINE push送達成功
    marked_unreachable: list[str] = field(default_factory=list)  # ブロック中、連絡不能扱い
    failed: list[str] = field(default_factory=list)  # push送達失敗(次回起動時に再試行)


def send_member_deletion_candidate_final_confirmations(
    states: Sequence[MemberDeletionCandidateConfirmationState],
    now: datetime,
    user_profile_store: MemberDeletionConfirmationUserProfileStoreProtocol,
    push_client: LinePushClient,
) -> SendMemberDeletionCandidateFinalConfirmationsResult:
    """deletion_candidate_final_confirmation.send_deletion_candidate_final_
    confirmations()のuser_profile版。候補ごとにroute_deletion_candidate_
    confirmation()で経路を判定し、LINE_PUSHならメッセージ送信を試みて成功時のみ
    `member_deletion_confirmation_sent_at`を書き込み、MARK_UNREACHABLEなら送信を試みず
    `member_deletion_confirmation_unreachable_at`のみ更新する。
    """
    result = SendMemberDeletionCandidateFinalConfirmationsResult()

    for state in select_due_member_deletion_candidate_final_confirmations(states):
        route = route_deletion_candidate_confirmation(state.is_following)
        if route is DeletionCandidateConfirmationRoute.MARK_UNREACHABLE:
            user_profile_store.set_member_deletion_confirmation_unreachable_at(
                state.user_id, now
            )
            user_profile_store.set_member_deletion_confirmation_unreachable_reason(
                state.user_id, UNREACHABLE_REASON_NOT_FOLLOWING
            )
            result.marked_unreachable.append(state.user_id)
            continue

        try:
            push_client.send_message(
                state.user_id,
                render_member_deletion_candidate_final_confirmation_message(),
            )
        except LinePushDeliveryError:
            result.failed.append(state.user_id)
            continue
        user_profile_store.set_member_deletion_confirmation_sent_at(state.user_id, now)
        result.sent.append(state.user_id)

    return result


def run_due_member_deletion_candidate_final_confirmations(
    user_profile_store: MemberDeletionConfirmationUserProfileStoreProtocol,
    now: datetime,
    push_client: LinePushClient,
) -> SendMemberDeletionCandidateFinalConfirmationsResult:
    """`list_member_deletion_candidates()`で削除候補user_id一覧を取得し、
    `build_member_deletion_candidate_confirmation_states()`で状態を組み立てた上で
    `send_member_deletion_candidate_final_confirmations()`に委譲する、store wiring込みの
    1本の関数(deletion_candidate_final_confirmation.run_due_deletion_candidate_final_
    confirmations()と対称。`user_profile_store`は`list_member_deletion_candidates()`が
    要求する`all_unlinked_user_ids`/`get_unlinked_at`も構造的に満たす前提)。
    """
    candidate_user_ids = list_member_deletion_candidates(user_profile_store, now)
    states = build_member_deletion_candidate_confirmation_states(
        candidate_user_ids, user_profile_store
    )
    return send_member_deletion_candidate_final_confirmations(
        states, now, user_profile_store, push_client
    )


def _demo() -> None:
    from subscription_cancellation_notification import InMemoryLinePushClient
    from usage_counter_workshop import InMemoryUserProfileStore

    now = datetime(2026, 11, 28, 22, 0, 0)
    store = InMemoryUserProfileStore()
    store.link("u1", "w1")
    store.unlink("u1", unlinked_at=datetime(2026, 1, 1))  # 削除候補・フォロー中
    store.link("u2", "w2")
    store.unlink("u2", unlinked_at=datetime(2026, 1, 1))
    store.set_is_following("u2", False)  # 削除候補・ブロック中

    push = InMemoryLinePushClient()
    result = run_due_member_deletion_candidate_final_confirmations(store, now, push)
    print(
        f"sent={result.sent}, marked_unreachable={result.marked_unreachable}, "
        f"failed={result.failed}"
    )
    print(f"push count: {len(push.sent)}")


if __name__ == "__main__":
    _demo()
