"""Client REST CoinGecko Onchain (GeckoTerminal) untuk jaringan Solana.

Base URL dan header mengikuti plan API key:
- Analyst/Pro: https://pro-api.coingecko.com/api/v3 + header x-cg-pro-api-key
- Demo:        https://api.coingecko.com/api/v3     + header x-cg-demo-api-key

API key dibaca dari environment variable COINGECKO_API_KEY atau file .env
di folder proyek. Key tidak pernah dicetak atau ditulis ke output mana pun.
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

PRO_BASE = "https://pro-api.coingecko.com/api/v3"
DEMO_BASE = "https://api.coingecko.com/api/v3"
NETWORK = "solana"
CACHE_TTL_SECONDS = 300


class CoinGeckoError(Exception):
    def __init__(self, status: int | None, message: str):
        super().__init__(message)
        self.status = status
        self.message = message


def load_api_key(project_root: Path) -> str | None:
    key = os.environ.get("COINGECKO_API_KEY", "").strip()
    if key:
        return key
    env_file = project_root / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.startswith("COINGECKO_API_KEY="):
                return line.split("=", 1)[1].strip().strip('"').strip("'") or None
    return None


class CoinGeckoClient:
    def __init__(self, api_key: str | None, project_root: Path, use_cache: bool = True):
        self.api_key = api_key
        self.project_root = project_root
        self.use_cache = use_cache
        # Key hasil klaim hackathon adalah Analyst -> pro-api + x-cg-pro-api-key.
        # Bila key kosong, panggilan tetap dicoba tanpa header (akan ditolak API,
        # dan kegagalannya dilaporkan apa adanya oleh agent — fail-closed).
        self.base = PRO_BASE
        self.header_name = "x-cg-pro-api-key"
        self.calls: list[dict] = []  # jejak endpoint untuk transparansi memo

    # -- transport ---------------------------------------------------------
    def _cache_path(self, path: str) -> Path:
        digest = hashlib.sha256(path.encode()).hexdigest()[:24]
        return self.project_root / ".cache" / f"{digest}.json"

    def get(self, path: str) -> dict:
        cache_file = self._cache_path(path)
        if self.use_cache and cache_file.exists():
            age = time.time() - cache_file.stat().st_mtime
            if age < CACHE_TTL_SECONDS:
                self.calls.append({"path": path, "status": "cache", "ok": True})
                return json.loads(cache_file.read_text(encoding="utf-8"))

        url = self.base + path
        headers = {"accept": "application/json", "user-agent": "cek-ca/0.1"}
        if self.api_key:
            headers[self.header_name] = self.api_key
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
                status = resp.status
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "ignore")[:300]
            self.calls.append({"path": path, "status": e.code, "ok": False})
            raise CoinGeckoError(e.code, f"HTTP {e.code} pada {path}: {body}") from e
        except (urllib.error.URLError, TimeoutError) as e:
            self.calls.append({"path": path, "status": None, "ok": False})
            raise CoinGeckoError(None, f"Gagal jaringan pada {path}: {e}") from e

        self.calls.append({"path": path, "status": status, "ok": True})
        if self.use_cache:
            cache_file.parent.mkdir(parents=True, exist_ok=True)
            cache_file.write_text(json.dumps(payload), encoding="utf-8")
        return payload

    # -- endpoint onchain Solana ------------------------------------------
    def token_data(self, address: str) -> dict:
        """Harga, FDV, market cap, volume, reserve total + top pools."""
        return self.get(f"/onchain/networks/{NETWORK}/tokens/{address}?include=top_pools")

    def token_info(self, address: str) -> dict:
        """GT Score, holder, mint/freeze authority, honeypot, developer holding."""
        return self.get(f"/onchain/networks/{NETWORK}/tokens/{address}/info")

    def token_pools(self, address: str, page: int = 1) -> dict:
        """Daftar pool token: reserve, umur pool, volume, transaksi."""
        return self.get(f"/onchain/networks/{NETWORK}/tokens/{address}/pools?page={page}")

    def top_holders(self, address: str, holders: int = 10) -> dict:
        """Holder terbesar (Analyst plan ke atas, data Beta)."""
        return self.get(
            f"/onchain/networks/{NETWORK}/tokens/{address}/top_holders?holders={holders}"
        )

    def search_pools(self, query: str) -> dict:
        """Pencarian pool untuk deteksi copycat simbol."""
        q = urllib.parse.quote(query)
        return self.get(f"/onchain/search/pools?query={q}&network={NETWORK}")
