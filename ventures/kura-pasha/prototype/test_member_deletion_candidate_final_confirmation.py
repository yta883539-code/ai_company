#!/usr/bin/env python3
"""member_deletion_candidate_final_confirmation.pyのテスト。
member-user-profile-deletion-candidate-design.md 5節の経路判定・絞り込み・送信配線を
検証する(test_deletion_candidate_final_confirmation.pyのworkshop版と同じ構成だが、
本モジュールの削除候補はuser_id単位であり、contractor_user_id解決の手順が不要な点が
差分)。"""

from __future__ import annotations

import sys
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Optional

sys.path.insert(0, str(Path(__file__).parent))

from deletion_candidate_final_confirmation import (  # noqa: E402
    UNREACHABLE_REASON_NOT_FOLLOWING,
)
from member_deletion_candidate_final_confirmation import (  # noqa: E402
    MEMBER_DELETION_CANDIDATE_FINAL_CONFIRMATION_MESSAGE,
    MemberDeletionCandidateConfirmationState,
    build_member_deletion_candidate_confirmation_states,
    run_due_member_deletion_candidate_final_confirmations,
    select_due_member_deletion_candidate_final_confirmations,
    send_member_deletion_candidate_final_confirmations,
)
from subscription_cancellation_notification import (  # noqa: E402
    InMemoryLinePushClient,
    LinePushDeliveryError,
)
from usage_counter_workshop import InMemoryUserProfileStore  # noqa: E402


class _FakeUserProfileStore:
    """set_member_deletion_confirmation_sent_at()・
    set_member_deletion_confirmation_unreachable_at()呼び出しのみを記録するテスト用
    スタブ。"""

    def __init__(self) -> None:
        self.sent_at: Dict[str, Optional[datetime]] = {}
        self.unreachable_at: Dict[str, Optional[datetime]] = {}
        self.unreachable_reason: Dict[str, Optional[str]] = {}

    def set_member_deletion_confirmation_sent_at(
        self, user_id: str, sent_at: Optional[datetime]
    ) -> None:
        self.sent_at[user_id] = sent_at

    def set_member_deletion_confirmation_unreachable_at(
        self, user_id: str, unreachable_at: Optional[datetime]
    ) -> None:
        self.unreachable_at[user_id] = unreachable_at

    def set_member_deletion_confirmation_unreachable_reason(
        self, user_id: str, value: Optional[str]
    ) -> None:
        self.unreachable_reason[user_id] = value


class _FailingLinePushClient:
    def send_message(self, user_id: str, text: str) -> None:
        raise LinePushDeliveryError("simulated outage")


class SelectDueMemberDeletionCandidateFinalConfirmationsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.now = datetime(2026, 11, 28, 22, 0, 0)

    def test_unsent_following_candidate_is_selected(self) -> None:
        states = [MemberDeletionCandidateConfirmationState(user_id="u1", is_following=True)]
        self.assertEqual(
            [s.user_id for s in select_due_member_deletion_candidate_final_confirmations(states)],
            ["u1"],
        )

    def test_unsent_blocked_candidate_is_selected(self) -> None:
        states = [MemberDeletionCandidateConfirmationState(user_id="u1", is_following=False)]
        self.assertEqual(
            [s.user_id for s in select_due_member_deletion_candidate_final_confirmations(states)],
            ["u1"],
        )

    def test_already_sent_candidate_is_excluded(self) -> None:
        states = [
            MemberDeletionCandidateConfirmationState(
                user_id="u1",
                is_following=True,
                member_deletion_confirmation_sent_at=self.now,
            )
        ]
        self.assertEqual(select_due_member_deletion_candidate_final_confirmations(states), [])


class SendMemberDeletionCandidateFinalConfirmationsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.now = datetime(2026, 11, 28, 22, 0, 0)

    def test_following_candidate_gets_line_push_and_sent_at_recorded(self) -> None:
        states = [MemberDeletionCandidateConfirmationState(user_id="u1", is_following=True)]
        store = _FakeUserProfileStore()
        push = InMemoryLinePushClient()

        result = send_member_deletion_candidate_final_confirmations(
            states, self.now, store, push
        )

        self.assertEqual(result.sent, ["u1"])
        self.assertEqual(result.marked_unreachable, [])
        self.assertEqual(result.failed, [])
        self.assertEqual(store.sent_at["u1"], self.now)
        self.assertNotIn("u1", store.unreachable_at)
        self.assertEqual(len(push.sent), 1)
        sent_user_id, sent_text = push.sent[0]
        self.assertEqual(sent_user_id, "u1")
        self.assertEqual(sent_text, MEMBER_DELETION_CANDIDATE_FINAL_CONFIRMATION_MESSAGE)

    def test_blocked_candidate_is_marked_unreachable_without_push_attempt(self) -> None:
        states = [MemberDeletionCandidateConfirmationState(user_id="u2", is_following=False)]
        store = _FakeUserProfileStore()
        push = InMemoryLinePushClient()

        result = send_member_deletion_candidate_final_confirmations(
            states, self.now, store, push
        )

        self.assertEqual(result.sent, [])
        self.assertEqual(result.marked_unreachable, ["u2"])
        self.assertEqual(result.failed, [])
        self.assertEqual(store.unreachable_at["u2"], self.now)
        self.assertEqual(store.unreachable_reason["u2"], UNREACHABLE_REASON_NOT_FOLLOWING)
        self.assertNotIn("u2", store.sent_at)
        self.assertEqual(len(push.sent), 0)

    def test_push_delivery_failure_is_recorded_as_failed_and_not_marked_sent(self) -> None:
        states = [MemberDeletionCandidateConfirmationState(user_id="u3", is_following=True)]
        store = _FakeUserProfileStore()

        result = send_member_deletion_candidate_final_confirmations(
            states, self.now, store, _FailingLinePushClient()
        )

        self.assertEqual(result.sent, [])
        self.assertEqual(result.marked_unreachable, [])
        self.assertEqual(result.failed, ["u3"])
        self.assertNotIn("u3", store.sent_at)

    def test_already_sent_candidate_is_skipped_entirely(self) -> None:
        states = [
            MemberDeletionCandidateConfirmationState(
                user_id="u4",
                is_following=True,
                member_deletion_confirmation_sent_at=self.now,
            )
        ]
        store = _FakeUserProfileStore()
        push = InMemoryLinePushClient()

        result = send_member_deletion_candidate_final_confirmations(
            states, self.now, store, push
        )

        self.assertEqual(result.sent, [])
        self.assertEqual(result.marked_unreachable, [])
        self.assertEqual(result.failed, [])
        self.assertEqual(len(push.sent), 0)

    def test_reachable_and_blocked_candidates_are_handled_independently_in_one_batch(
        self,
    ) -> None:
        states = [
            MemberDeletionCandidateConfirmationState(user_id="u1", is_following=True),
            MemberDeletionCandidateConfirmationState(user_id="u2", is_following=False),
        ]
        store = _FakeUserProfileStore()
        push = InMemoryLinePushClient()

        result = send_member_deletion_candidate_final_confirmations(
            states, self.now, store, push
        )

        self.assertEqual(result.sent, ["u1"])
        self.assertEqual(result.marked_unreachable, ["u2"])
        self.assertEqual(len(push.sent), 1)


class BuildMemberDeletionCandidateConfirmationStatesTest(unittest.TestCase):
    def setUp(self) -> None:
        self.now = datetime(2026, 11, 28, 22, 0, 0)
        self.user_profile_store = InMemoryUserProfileStore()

    def test_reads_is_following_and_sent_at_for_each_candidate_in_order(self) -> None:
        self.user_profile_store.set_is_following("u1", True)
        self.user_profile_store.set_is_following("u2", False)
        self.user_profile_store.set_member_deletion_confirmation_sent_at("u2", self.now)

        states = build_member_deletion_candidate_confirmation_states(
            ["u1", "u2"], self.user_profile_store
        )

        self.assertEqual([s.user_id for s in states], ["u1", "u2"])
        self.assertTrue(states[0].is_following)
        self.assertIsNone(states[0].member_deletion_confirmation_sent_at)
        self.assertFalse(states[1].is_following)
        self.assertEqual(states[1].member_deletion_confirmation_sent_at, self.now)


class RunDueMemberDeletionCandidateFinalConfirmationsTest(unittest.TestCase):
    """run_due_member_deletion_candidate_final_confirmations()の結合テスト
    (InMemoryUserProfileStoreを実store代わりに使う、workshop版の結合テストと同じ構成)。"""

    def setUp(self) -> None:
        self.now = datetime(2026, 11, 28, 22, 0, 0)
        self.user_profile_store = InMemoryUserProfileStore()

    def _make_candidate(self, user_id: str, unlinked_days_ago: int) -> None:
        self.user_profile_store.link(user_id, "w0")
        self.user_profile_store.unlink(
            user_id, unlinked_at=self.now - timedelta(days=unlinked_days_ago)
        )

    def test_due_following_candidate_receives_push_and_is_marked_sent(self) -> None:
        self._make_candidate("u1", unlinked_days_ago=366)
        push = InMemoryLinePushClient()

        result = run_due_member_deletion_candidate_final_confirmations(
            self.user_profile_store, self.now, push
        )

        self.assertEqual(result.sent, ["u1"])
        self.assertEqual(
            self.user_profile_store.get_member_deletion_confirmation_sent_at("u1"), self.now
        )
        self.assertEqual(len(push.sent), 1)

    def test_due_blocked_candidate_is_marked_unreachable_without_push(self) -> None:
        self._make_candidate("u2", unlinked_days_ago=366)
        self.user_profile_store.set_is_following("u2", False)
        push = InMemoryLinePushClient()

        result = run_due_member_deletion_candidate_final_confirmations(
            self.user_profile_store, self.now, push
        )

        self.assertEqual(result.marked_unreachable, ["u2"])
        self.assertEqual(
            self.user_profile_store.get_member_deletion_confirmation_unreachable_at("u2"),
            self.now,
        )
        self.assertEqual(
            self.user_profile_store.get_member_deletion_confirmation_unreachable_reason("u2"),
            UNREACHABLE_REASON_NOT_FOLLOWING,
        )
        self.assertEqual(len(push.sent), 0)

    def test_candidate_not_yet_due_is_excluded(self) -> None:
        self._make_candidate("u3", unlinked_days_ago=1)
        push = InMemoryLinePushClient()

        result = run_due_member_deletion_candidate_final_confirmations(
            self.user_profile_store, self.now, push
        )

        self.assertEqual(result.sent, [])
        self.assertEqual(result.marked_unreachable, [])
        self.assertIsNone(
            self.user_profile_store.get_member_deletion_confirmation_sent_at("u3")
        )

    def test_second_run_does_not_resend_to_already_confirmed_candidate(self) -> None:
        self._make_candidate("u1", unlinked_days_ago=366)
        push = InMemoryLinePushClient()
        run_due_member_deletion_candidate_final_confirmations(
            self.user_profile_store, self.now, push
        )

        second_result = run_due_member_deletion_candidate_final_confirmations(
            self.user_profile_store, self.now, push
        )

        self.assertEqual(second_result.sent, [])
        self.assertEqual(len(push.sent), 1)


if __name__ == "__main__":
    unittest.main()
