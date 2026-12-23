# Source: backend/smart_home/core/ports.py; commit 2e38c7a018343dedebbc892b6a4d053f2f94b096; code unchanged, internal planning references removed from comments.
"""Interfaces the core needs. Adapters implement them."""

from collections.abc import Iterator
from datetime import datetime
from typing import Protocol
from uuid import UUID

from .conversation import Capabilities, Event, Turn
from .models import ActivationClaims, CheckResult, ClockReading, Terms


class Clock(Protocol):
    def read(self) -> ClockReading: ...


class PasswordHasher(Protocol):
    def hash(self, password: str) -> str: ...
    def verify(self, hashed: str, password: str) -> bool: ...


class ActivationVerifier(Protocol):
    def verify(self, response: str) -> ActivationClaims:
        """Return authenticated claims or raise InvalidResponse."""
        ...


class TermsSource(Protocol):
    def current(self) -> Terms | None: ...


# Integrations


class SecretCipher(Protocol):
    """Seals credentials for storage. Raises SecretUnavailable when the key cannot be used."""

    def seal(self, context: str, secret: str) -> str: ...
    def open(self, context: str, sealed: str) -> str: ...


class IntelligenceProvider(Protocol):
    def verify(self, api_key: str) -> CheckResult:
        """One small call that proves the key works. Never sends household data."""
        ...


class HomeAutomationGateway(Protocol):
    def check(self, address: str, token: str) -> CheckResult:
        """One read-only call that proves the address and token work. Changes nothing."""
        ...


class SchemaValidator(Protocol):
    def problems(self, schema: dict, instance: object) -> list[str]:
        """The names of the fields that do not fit the JSON Schema (empty when it fits). Never a value."""
        ...


# The conversation port


class ConversationProvider(Protocol):
    name: str

    def capabilities(self) -> Capabilities: ...

    def respond(self, turn: Turn) -> Iterator[Event]:
        """Events as they arrive; ends after one Completed or Failed. Never raises for provider faults."""
        ...


# The local data store


class ItemStore(Protocol):
    """Where store items live. The local-disk adapter encrypts; remote ones come later."""

    def put(self, name: str, data: bytes) -> None: ...
    def get(self, name: str) -> bytes: ...
    def raw(self, name: str) -> bytes:
        """The stored bytes as kept (encrypted by the local adapter), for backups."""
        ...

    def delete(self, name: str) -> None: ...
    def list(self, prefix: str = "") -> list[str]:
        """Names of the stored items that start with the prefix, sorted."""
        ...

    def size(self) -> int:
        """Bytes held, as kept."""
        ...


class BackupTarget(Protocol):
    """Where backup copies of store items go: a local folder first; remote targets plug in later."""

    def put(self, name: str, data: bytes) -> None: ...
    def list(self) -> list[str]: ...
    def delete(self, name: str) -> None: ...


class PackageWriter(Protocol):
    """Builds the "Download all data" package from payload files: BagIt in a zip first."""

    def add(self, name: str, data: bytes) -> None: ...
    def finish(self):
        """A readable, seekable file object holding the finished package."""
        ...


class DiskSpace(Protocol):
    def free_bytes(self) -> int: ...
    def backup_on_same_disk(self) -> bool: ...


class AudioShrinker(Protocol):
    def shrink(self, data: bytes) -> bytes: ...


# content-free background job status records


class JobStatusLog(Protocol):
    def append(self, record: dict) -> bool:
        """Save one `status_record`. False when it could not be saved; never raises for a storage fault."""
        ...

    def read(self, run_id: UUID) -> list[dict] | None:
        """One run's records in the order written; None when the log cannot be read."""
        ...

    def remove_expired(self, now: datetime, days: int = 7) -> bool:
        """Remove records older than the retention period. False when it could not be completed."""
        ...


class SpokenQuestion(Protocol):
    """Speak a question on the device that asked and listen for its reply."""

    def ask(self, device_id: str, voice_token: str, text: str) -> None: ...


class SpeechToText(Protocol):
    """A local speech recogniser. One channel, 16-bit, 16 kHz PCM in; the words out.
    Any failure is an error for the caller; an adapter never falls back to another service."""

    async def recognise(self, pcm: bytes) -> str: ...


class TextToSpeech(Protocol):
    """A local voice. Text in, a WAV file out. Replaceable separately from SpeechToText."""

    async def speak(self, text: str) -> bytes: ...

