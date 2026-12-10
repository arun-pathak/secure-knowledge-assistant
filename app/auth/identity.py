"""Trusted caller identity — never derived from user prompts."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class CallerIdentity:
    api_key_id: str
    team: str
    key_name: str

    def allowed_teams(self) -> tuple[str, ...]:
        return ("all", self.team)