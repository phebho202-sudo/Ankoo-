"""Polite, cached HTTP client that records provenance for every response.

Every fetch returns a :class:`FetchResult` carrying the URL, the source
name and the UTC retrieval timestamp so that every statistic derived from
it can be traced back ("Every important statistic must have a source and
retrieval timestamp").
"""
from __future__ import annotations

import hashlib
import json
import logging
import threading
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import requests

import config

log = logging.getLogger(__name__)


class SourceUnavailable(RuntimeError):
    """Raised when a data source cannot be reached. Never swallowed silently:
    callers record it as a data limitation."""


@dataclass
class FetchResult:
    url: str
    source: str
    retrieved_at: datetime
    content: bytes
    from_cache: bool
    status_code: int = 200

    def text(self) -> str:
        return self.content.decode("utf-8-sig", errors="replace")

    def json(self):
        return json.loads(self.content.decode("utf-8", errors="replace"))

    @property
    def provenance(self) -> dict:
        return {
            "source": self.source,
            "url": self.url,
            "retrieved_at": self.retrieved_at.isoformat(),
            "from_cache": self.from_cache,
        }


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class HttpClient:
    """requests wrapper with on-disk cache, per-host throttling and retries."""

    def __init__(self, cache_dir: Path | None = None, delay: float | None = None, offline: bool = False):
        self.cache_dir = Path(cache_dir or config.CACHE_DIR) / "http"
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.delay = config.REQUEST_DELAY_SECONDS if delay is None else delay
        self.offline = offline
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": config.USER_AGENT, "Accept-Encoding": "gzip, deflate"})
        self._last_call: dict[str, float] = {}
        self._lock = threading.Lock()

    # ------------------------------------------------------------------ cache
    def _key(self, url: str, headers: dict | None) -> str:
        # Secrets in headers/params must never end up in file names; hash only.
        raw = url + json.dumps(sorted((headers or {}).keys()))
        return hashlib.sha256(raw.encode()).hexdigest()

    def _cache_paths(self, key: str) -> tuple[Path, Path]:
        sub = self.cache_dir / key[:2]
        return sub / f"{key}.bin", sub / f"{key}.meta.json"

    def _read_cache(self, key: str, ttl_hours: float | None) -> FetchResult | None:
        body, meta = self._cache_paths(key)
        if not body.exists() or not meta.exists():
            return None
        m = json.loads(meta.read_text())
        retrieved = datetime.fromisoformat(m["retrieved_at"])
        if ttl_hours is not None and not self.offline:
            age_h = (utcnow() - retrieved).total_seconds() / 3600
            if age_h > ttl_hours:
                return None
        return FetchResult(m["url"], m["source"], retrieved, body.read_bytes(), True, m.get("status_code", 200))

    def _write_cache(self, key: str, res: FetchResult) -> None:
        body, meta = self._cache_paths(key)
        body.parent.mkdir(parents=True, exist_ok=True)
        body.write_bytes(res.content)
        meta.write_text(json.dumps({
            "url": res.url, "source": res.source, "retrieved_at": res.retrieved_at.isoformat(),
            "status_code": res.status_code,
        }))

    # ------------------------------------------------------------------ fetch
    def _throttle(self, host: str) -> None:
        with self._lock:
            last = self._last_call.get(host, 0.0)
            wait = self.delay - (time.monotonic() - last)
            if wait > 0:
                time.sleep(wait)
            self._last_call[host] = time.monotonic()

    def get(self, url: str, source: str, *, params: dict | None = None, headers: dict | None = None,
            ttl_hours: float | None = 24.0, retries: int = 3, redact_params: tuple[str, ...] = ()) -> FetchResult:
        """Fetch ``url``. ``ttl_hours=None`` caches forever (completed history).

        ``redact_params`` names query parameters (e.g. API keys) that are
        excluded from the cache key and from the recorded provenance URL.
        """
        req = requests.Request("GET", url, params=params).prepare()
        full_url = req.url
        public_params = {k: v for k, v in (params or {}).items() if k not in redact_params}
        public_url = requests.Request("GET", url, params=public_params).prepare().url
        key = self._key(public_url, headers)

        cached = self._read_cache(key, ttl_hours)
        if cached is not None:
            return cached
        if self.offline:
            stale = self._read_cache(key, None)
            if stale is not None:
                return stale
            raise SourceUnavailable(f"offline mode and no cached copy of {public_url}")

        host = urlparse(url).netloc
        last_err: Exception | None = None
        for attempt in range(retries):
            self._throttle(host)
            try:
                r = self.session.get(full_url, headers=headers, timeout=config.HTTP_TIMEOUT)
                if r.status_code == 429 or r.status_code >= 500:
                    last_err = SourceUnavailable(f"HTTP {r.status_code} from {host}")
                    time.sleep(2 ** attempt)
                    continue
                if r.status_code >= 400:
                    raise SourceUnavailable(f"HTTP {r.status_code} from {public_url}")
                res = FetchResult(public_url, source, utcnow(), r.content, False, r.status_code)
                self._write_cache(key, res)
                return res
            except SourceUnavailable:
                raise
            except requests.RequestException as exc:  # network errors
                last_err = exc
                time.sleep(2 ** attempt)
        # Fall back to a stale cached copy rather than failing outright, but
        # the provenance timestamp exposes how old it is.
        stale = self._read_cache(key, None)
        if stale is not None:
            log.warning("Using stale cache for %s (%s)", public_url, last_err)
            return stale
        reason = "network blocked or unreachable" if isinstance(last_err, requests.ConnectionError) else str(last_err)[:120]
        raise SourceUnavailable(f"Could not fetch {public_url}: {reason}")


_default_client: HttpClient | None = None


def get_client() -> HttpClient:
    global _default_client
    if _default_client is None:
        _default_client = HttpClient()
    return _default_client


def set_client(client: HttpClient) -> None:
    global _default_client
    _default_client = client
