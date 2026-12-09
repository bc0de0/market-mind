"""The contract the approval endpoint depends on."""

from typing import NamedTuple, Protocol

from sample_ui_api.dtos.approval import ApprovalRequestDto, ApprovalResponseDto


class DecisionResult(NamedTuple):
    """The decision as recorded, and whether it was recorded by an earlier request."""

    decision: ApprovalResponseDto
    replayed: bool


class ApprovalService(Protocol):
    """The approval gate (G-2): a named person approves or rejects a live draft."""

    def decide(
        self, recommendation_id: str, body: ApprovalRequestDto, actor_id: str
    ) -> DecisionResult:
        """Record one decision by the authenticated ``actor_id`` and return it.

        A retry of a decision already recorded, by the same actor and the same way, gets
        the original back with ``replayed`` set, and nothing is written.
        """
