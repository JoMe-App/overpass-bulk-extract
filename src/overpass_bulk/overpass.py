"""Overpass API client built for bulk runs.

Public Overpass instances rate-limit hard (HTTP 429) and time out (504) on
large cities. This client handles that with:

- mirror rotation (a retry never goes back to the mirror that just failed)
- linear backoff on 406 / 429 / 504 and on timeouts
- truncation detection through the ``remark`` field Overpass adds when a
  result hits ``maxsize`` or the runtime limit (otherwise you silently get
  partial data with a 200 status)
- an explicit request delay, which you set to 0 for a private instance

For anything beyond a handful of cities, run your own instance. See
docs/local-overpass.md.
"""

from __future__ import annotations

import logging
import os
import time
from typing import Callable, Dict, List, Optional, Sequence

import requests

logger = logging.getLogger(__name__)

# Public instances listed on the OSM wiki. Check their usage policies first.
DEFAULT_MIRRORS = (
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
)

# 128 MB. Set explicitly: when a query is killed mid-stream by the server's
# own cap you can get partial data without a non-200 status.
MAX_SIZE = 134_217_728
SERVER_TIMEOUT_S = 180
REQUEST_TIMEOUT_S = 220  # headroom over the server-side timeout

DEFAULT_USER_AGENT = "overpass-bulk-extract/0.1 (set --user-agent with your contact)"


class OverpassTruncated(Exception):
    """The result was cut off by Overpass (maxsize or runtime limit)."""


class OverpassClient:
    def __init__(
        self,
        mirrors: Optional[Sequence[str]] = None,
        query_delay: float = 10.0,
        max_retries: int = 5,
        backoff: float = 30.0,
        user_agent: str = DEFAULT_USER_AGENT,
        session: Optional[requests.Session] = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.mirrors = list(mirrors) if mirrors else list(DEFAULT_MIRRORS)
        self.query_delay = query_delay
        self.max_retries = max_retries
        self.backoff = backoff
        self.user_agent = user_agent
        self.session = session or requests.Session()
        self._sleep = sleep

    @classmethod
    def from_env(cls, **overrides) -> "OverpassClient":
        """Read OVERPASS_MIRRORS (comma separated) and OVERPASS_QUERY_DELAY."""
        raw = os.environ.get("OVERPASS_MIRRORS", "")
        mirrors = [u.strip() for u in raw.split(",") if u.strip()] or None
        kwargs: Dict = {"mirrors": mirrors}
        if "OVERPASS_QUERY_DELAY" in os.environ:
            kwargs["query_delay"] = float(os.environ["OVERPASS_QUERY_DELAY"])
        kwargs.update(overrides)
        return cls(**kwargs)

    def query(self, ql: str, label: str, raise_on_truncation: bool = False) -> List[Dict]:
        """Run an Overpass QL query and return its elements.

        Returns an empty list when every retry fails. Callers must treat an
        empty result for a real city as a failure, not as "no data" (see
        ``extract.ExtractionError``).

        Raises ``OverpassTruncated`` when ``raise_on_truncation`` is set and the
        server reports a cut-off result.
        """
        last_url: Optional[str] = None

        for attempt in range(1, self.max_retries + 1):
            # Rotate so a retry always moves to a different mirror (when there is one).
            idx = (attempt - 1) % len(self.mirrors)
            candidates = self.mirrors[idx:] + self.mirrors[:idx]
            url = next((m for m in candidates if m != last_url), candidates[0])
            last_url = url

            try:
                if self.query_delay:
                    self._sleep(self.query_delay)

                response = self.session.post(
                    url,
                    data={"data": ql},
                    headers={"User-Agent": self.user_agent},
                    timeout=REQUEST_TIMEOUT_S,
                )

                if response.status_code == 200:
                    data = response.json()
                    remark = data.get("remark", "")
                    if remark and ("maxsize" in remark or "runtime error" in remark):
                        logger.warning("Overpass [%s] truncated: %s", label, remark)
                        if raise_on_truncation:
                            raise OverpassTruncated(remark)
                    elements = data.get("elements", [])
                    logger.info("Overpass [%s]: %d elements", label, len(elements))
                    return elements

                if response.status_code in (406, 429, 504):
                    wait = self.backoff * attempt
                    logger.warning(
                        "Overpass [%s] HTTP %s from %s, retry %d/%d in %ss",
                        label, response.status_code, url, attempt, self.max_retries, wait,
                    )
                    self._sleep(wait)
                    continue

                logger.error("Overpass [%s] unexpected status %s from %s",
                             label, response.status_code, url)
                return []

            except OverpassTruncated:
                raise
            except requests.exceptions.Timeout:
                wait = self.backoff * attempt
                logger.warning("Overpass [%s] timeout from %s, retry %d/%d in %ss",
                               label, url, attempt, self.max_retries, wait)
                self._sleep(wait)
            except Exception as exc:  # network error, bad JSON, and so on
                logger.error("Overpass [%s] failed: %s", label, exc)
                return []

        logger.error("Overpass [%s] gave up after %d retries", label, self.max_retries)
        return []
