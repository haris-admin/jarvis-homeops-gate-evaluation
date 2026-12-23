# Source: backend/smart_home/core/models.py; commit 2e38c7a018343dedebbc892b6a4d053f2f94b096; code unchanged, internal planning references removed from comments.
"""Values shared by the core and its ports."""

from dataclasses import dataclass

DAY = 86400
INACTIVITY_SECONDS = {"5m": 300, "1h": 3600, "indefinite": None}


@dataclass(frozen=True)
class Config:
    """Configurable defaults (decisions D4 and AUTH-06)."""

    activation_lifetime: int = 3600
    setup_challenge_lifetime: int = 3600  # seconds, 300 to 86400
    max_response_bytes: int = 8192
    max_password_length: int = 1024
    throttle_threshold: int = 5
    throttle_first_wait: int = 30
    throttle_max_wait: int = 900
    throttle_quiet_period: int = 900  # failures stop counting after this long past a wait
    default_inactivity: str = "1h"
    max_secret_length: int = 4096  # provider key or token; an open value for the owner
    idle_warning: int = 60  # seconds of warning before an idle page signs out
    audit_export_max_rows: int = 10000  # newest events per CSV file
    audit_export_limit: int = 5  # exports per administrator per window (agent's default)
    audit_export_window: int = 600  # seconds (agent's default)
    service_token_days: int = 365  # a new service token's life in days
    service_throttle_threshold: int = 5
    service_throttle_first_wait: int = 30
    service_throttle_max_wait: int = 900
    service_throttle_quiet_period: int = 900
    service_throttle_delay_slots: int = 20
    service_throttle_summary_interval: int = 60
    conversation_max_concurrent: int = 4  # per-process default
    audit_retention_wait_days: int = 30  # a shorter keeping period starts after this wait
    low_disk_percent: int = 10  # free space alarm threshold, percent (agent's default)


@dataclass(frozen=True)
class ClockReading:
    time: float
    reliable: bool


@dataclass(frozen=True)
class ActivationClaims:
    purpose: str
    installation_id: str
    challenge: str
    issued_at: float


@dataclass(frozen=True)
class Terms:
    version: str
    text: str


@dataclass(frozen=True)
class CheckResult:
    """One connection check. category and detail are set when ok is False."""

    ok: bool
    category: str | None = None
    detail: str | None = None


@dataclass(frozen=True)
class SessionView:
    user_id: str
    requires: list[str]
    warnings: list[str]
