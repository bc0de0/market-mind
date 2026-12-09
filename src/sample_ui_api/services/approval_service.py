"""The contract the approval endpoint depends on."""

from typing import Protocol

from sample_ui_api.dtos.approval import ApprovalRequestDto, ApprovalResponseDto


class ApprovalService(Protocol):
    """The approval gate (G-2): a named person approves or rejects a live draft."""

    def decide(self, recommendation_id: str, body: ApprovalRequestDto) -> ApprovalResponseDto:
        """Record one decision on a draft and return it."""
