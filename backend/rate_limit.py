"""
Privacy-preserving daily download quota tracked via one-way salted IP hashes.
"""

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import secrets
from fastapi import Request


@dataclass(frozen=True)
class QuotaStatus:
    limit: int
    used: int
    remaining: int
    reset_in_seconds: int


def extract_client_ip(request: Request) -> str:
    """Resolve client IP from trusted proxy headers with safe fallback."""
    cf_ip = (request.headers.get("cf-connecting-ip") or "").strip()
    if cf_ip:
        return cf_ip

    real_ip = (request.headers.get("x-real-ip") or "").strip()
    if real_ip:
        return real_ip

    forwarded_for = request.headers.get("x-forwarded-for") or ""
    if forwarded_for:
        first_ip = forwarded_for.split(",")[0].strip()
        if first_ip:
            return first_ip

    if request.client and request.client.host:
        return request.client.host

    return "unknown"


def format_reset_window(reset_in_seconds: int) -> str:
    """Format seconds remaining until UTC midnight reset."""
    minutes = max(1, (reset_in_seconds + 59) // 60)
    hours, mins = divmod(minutes, 60)
    if hours > 0 and mins > 0:
        return f"{hours}h {mins}m"
    if hours > 0:
        return f"{hours}h"
    return f"{mins}m"


class DailyQuotaTracker:
    """
    In-memory per-IP daily quota using a salted SHA-256 hash per UTC day.
    Raw IP addresses are never stored.
    """

    def __init__(self, limit: int, salt: str = "") -> None:
        self.limit = max(0, limit)
        self._salt = salt or secrets.token_hex(32)
        self._current_day: str = ""
        self._counts: dict[str, int] = {}

    @staticmethod
    def _utc_day_and_reset() -> tuple[str, int]:
        now = datetime.now(timezone.utc)
        day_key = now.strftime("%Y-%m-%d")
        seconds_elapsed = now.hour * 3600 + now.minute * 60 + now.second
        reset_in_seconds = max(1, 86400 - seconds_elapsed)
        return day_key, reset_in_seconds

    def _rollover_if_needed(self, day_key: str) -> None:
        if day_key != self._current_day:
            self._counts.clear()
            self._current_day = day_key

    def _hash_ip(self, day_key: str, client_ip: str) -> str:
        payload = f"{self._salt}:{day_key}:{client_ip}".encode("utf-8")
        return hashlib.sha256(payload).hexdigest()

    def peek(self, client_ip: str) -> QuotaStatus:
        day_key, reset_in_seconds = self._utc_day_and_reset()
        self._rollover_if_needed(day_key)
        if self.limit <= 0:
            return QuotaStatus(limit=0, used=0, remaining=0, reset_in_seconds=reset_in_seconds)

        visitor_hash = self._hash_ip(day_key, client_ip)
        used = self._counts.get(visitor_hash, 0)
        return QuotaStatus(
            limit=self.limit,
            used=used,
            remaining=max(0, self.limit - used),
            reset_in_seconds=reset_in_seconds,
        )

    def consume(self, client_ip: str) -> tuple[bool, QuotaStatus]:
        day_key, reset_in_seconds = self._utc_day_and_reset()
        self._rollover_if_needed(day_key)
        if self.limit <= 0:
            return True, QuotaStatus(limit=0, used=0, remaining=0, reset_in_seconds=reset_in_seconds)

        visitor_hash = self._hash_ip(day_key, client_ip)
        used = self._counts.get(visitor_hash, 0)
        if used >= self.limit:
            return False, QuotaStatus(
                limit=self.limit,
                used=used,
                remaining=0,
                reset_in_seconds=reset_in_seconds,
            )

        new_used = used + 1
        self._counts[visitor_hash] = new_used
        return True, QuotaStatus(
            limit=self.limit,
            used=new_used,
            remaining=max(0, self.limit - new_used),
            reset_in_seconds=reset_in_seconds,
        )
