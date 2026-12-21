"""Client HTTP comú: User-Agent genèric, límit de ritme per host, memòria cau en disc i
registre de peticions. Cap connector fa servir urllib directament.

Errors:
- `ProviderDown`: la font no respon o retorna 5xx/429. La resta del pipeline continua.
- `MissingCredentials`: falta una clau; el connector s'omet i es documenta.
- `NotFound`: 404 (p. ex. article inexistent en aquell període). No és un error de la font.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

# Wikimedia demana un contacte al User-Agent per passar de 10 a 200 peticions/minut.
# Sense contacte respectem 10/min. Per afegir-ne un: variable RADAR_CONTACT (URL o correu).
_CONTACT = os.environ.get("RADAR_CONTACT", "").strip()
USER_AGENT = ("crowdmatch-radar/0.1 (personal, non-commercial research"
              + (f"; {_CONTACT}" if _CONTACT else "") + ")")
CACHE_DIR = Path(os.environ.get("RADAR_CACHE", "data/cache"))


# Hosts les respostes dels quals no es poden desar al disc (termes de Deezer III.4: cap còpia local).
NO_CACHE_HOSTS = frozenset({"api.deezer.com",
                            "api.listenbrainz.org"})  # respostes amb noms d'usuari (dades personals)


class ProviderDown(RuntimeError):
    pass


class MissingCredentials(RuntimeError):
    pass


class NotFound(RuntimeError):
    pass


def _transient_error(body: str) -> bool:
    """Errors servits amb HTTP 200 (quota de Deezer, límit de GDELT): no es guarden a la cau."""
    head = body.lstrip()[:200]
    return head.startswith('{"error"') or head.startswith("Please limit requests")


class Client:
    """`min_interval` en segons per host. `offline=True` només serveix la memòria cau."""

    def __init__(self, min_interval: dict[str, float] | None = None,
                 cache_ttl: float = 6 * 3600, offline: bool = False,
                 cache_dir: Path | None = None, timeout: float = 30.0,
                 retries: int = 2):
        self.min_interval = {"musicbrainz.org": 1.1, "api.gdeltproject.org": 5.5,
                             "api.deezer.com": 0.2, "wikimedia.org": 6.1,
                             "es.wikipedia.org": 6.1, "ca.wikipedia.org": 6.1,
                             "nl.wikipedia.org": 6.1, "en.wikipedia.org": 6.1,
                             "www.wikidata.org": 2.5, "api.listenbrainz.org": 1.0, "moogbarcelona.com": 5.0,
                             "blackmusicfestival.com": 5.0, "lamirona.cat": 5.0, **(min_interval or {})}
        if _CONTACT:  # amb contacte, Wikimedia permet 200 peticions/minut
            for h in [h for h in self.min_interval if h.endswith("wikimedia.org")
                      or h.endswith("wikipedia.org")]:
                self.min_interval[h] = min(self.min_interval[h], 0.35)
        self.cache_ttl = cache_ttl
        self.offline = offline
        self.cache_dir = cache_dir or CACHE_DIR
        self.timeout = timeout
        self.retries = retries
        self._last: dict[str, float] = {}
        self.stats: dict[str, dict[str, int]] = {}

    def _stat(self, host: str, key: str) -> None:
        s = self.stats.setdefault(host, {"requests": 0, "ok": 0, "errors": 0, "cache": 0})
        s[key] += 1

    def get_json(self, url: str, params: dict[str, Any] | None = None) -> Any:
        return json.loads(self.get_text(url, params))

    def get_text(self, url: str, params: dict[str, Any] | None = None) -> str:
        if params:
            url = url + ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
        host = urllib.parse.urlparse(url).hostname or ""
        key = hashlib.sha256(url.encode()).hexdigest()[:32]
        path = self.cache_dir / host / f"{key}.json"
        if path.exists() and host not in NO_CACHE_HOSTS:
            age = time.time() - path.stat().st_mtime
            if self.offline or age < self.cache_ttl:
                self._stat(host, "cache")
                cached = json.loads(path.read_text(encoding="utf-8"))
                if cached["status"] == 404:
                    raise NotFound(url)
                return cached["body"]
        if self.offline:
            raise ProviderDown(f"offline i sense memòria cau: {host}")
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT,
                                                   "Accept": "application/json"})
        for attempt in range(self.retries + 1):
            wait = self.min_interval.get(host, 0.0) - (time.monotonic() - self._last.get(host, 0.0))
            if wait > 0:
                time.sleep(wait)
            self._last[host] = time.monotonic()
            self._stat(host, "requests")
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    body = r.read().decode("utf-8")
                    status = r.status
                break
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    self._stat(host, "ok")
                    if host not in NO_CACHE_HOSTS:
                        self._write(path, 404, "")
                    raise NotFound(url) from None
                self._stat(host, "errors")
                if e.code in (429, 503) and attempt < self.retries:
                    # Reintent espaiat, com demanen MusicBrainz i Wikimedia; respecta Retry-After.
                    retry_after = e.headers.get("Retry-After", "") if e.headers else ""
                    delay = float(retry_after) if retry_after.isdigit() else 5.0 * 2 ** attempt
                    time.sleep(min(delay, 60.0))
                    continue
                raise ProviderDown(f"{host}: HTTP {e.code}") from None
            except (urllib.error.URLError, TimeoutError, OSError) as e:
                self._stat(host, "errors")
                raise ProviderDown(f"{host}: {e}") from None
        self._stat(host, "ok")
        if not _transient_error(body) and host not in NO_CACHE_HOSTS:
            self._write(path, status, body)
        return body

    def _write(self, path: Path, status: int, body: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"status": status, "body": body}), encoding="utf-8")
