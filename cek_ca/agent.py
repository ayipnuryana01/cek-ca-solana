"""Orkestrasi agent: validasi CA -> ambil data -> putuskan panggilan tambahan
berdasarkan temuan -> skor -> memo. Setiap keputusan agent dicatat dan
dicetak di memo (transparansi).

Sumber data ada dua: LiveSource (CoinGecko API + Solana RPC) dan
FixtureSource (respons rekaman di folder fixtures/, untuk demo offline
tanpa API key dan tanpa jaringan). LiveSource juga merekam respons mentah
supaya fixture bisa dibuat ulang dengan --record-fixture.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path

from .coingecko import CoinGeckoClient, CoinGeckoError, load_api_key
from .score import evaluate
from .solana_rpc import SolanaRPC

BASE58_RE = re.compile(r"^[1-9A-HJ-NP-Za-km-z]{32,44}$")


def _f(value) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _attrs(payload) -> dict:
    """attributes dari payload JSON:API; data bisa dict, list kosong, None.

    Terverifikasi 14 Des 2026: top_holders yang kosong mengembalikan
    {"data": []} (list), bukan dict — parsing harus defensif.
    """
    data = (payload or {}).get("data") if isinstance(payload, dict) else None
    if isinstance(data, dict):
        return data.get("attributes") or {}
    return {}


def _data_list(payload) -> list:
    data = (payload or {}).get("data") if isinstance(payload, dict) else None
    return data if isinstance(data, list) else []


def _norm_symbol(symbol) -> str:
    return str(symbol or "").strip().lstrip("$").upper()


def validate_ca(ca: str) -> str:
    ca = ca.strip()
    if not BASE58_RE.match(ca):
        raise ValueError(
            f"CA tidak valid: '{ca}' bukan alamat Solana base58 (32-44 karakter)."
        )
    return ca


class LiveSource:
    """CoinGecko API + Solana RPC publik; merekam respons untuk fixture."""

    def __init__(self, project_root: Path, use_cache: bool = True):
        self.cg = CoinGeckoClient(load_api_key(project_root), project_root,
                                  use_cache)
        self.rpc = SolanaRPC()
        self.recorded: dict = {"responses": {}, "rpc": {}}

    def _cg(self, name, fn):
        payload = fn()
        self.recorded["responses"][name] = payload
        return payload

    def token_data(self, ca):
        return self._cg("token_data", lambda: self.cg.token_data(ca))

    def token_info(self, ca):
        return self._cg("token_info", lambda: self.cg.token_info(ca))

    def token_pools(self, ca):
        return self._cg("pools", lambda: self.cg.token_pools(ca))

    def top_holders(self, ca):
        return self._cg("top_holders", lambda: self.cg.top_holders(ca, holders=10))

    def search_pools(self, symbol):
        return self._cg("search_pools", lambda: self.cg.search_pools(symbol))

    def mint_info(self, ca):
        result = self.rpc.mint_info(ca)
        self.recorded["rpc"]["mint_info"] = result
        return result

    def largest_accounts(self, ca):
        result = self.rpc.largest_accounts(ca)
        self.recorded["rpc"]["largest_accounts"] = result
        return result

    def token_supply(self, ca):
        result = self.rpc.token_supply(ca)
        self.recorded["rpc"]["token_supply"] = result
        return result

    @property
    def cg_calls(self):
        return self.cg.calls

    @property
    def rpc_calls(self):
        return self.rpc.calls


class FixtureSource:
    """Respons rekaman dari file fixture; tidak menyentuh jaringan."""

    def __init__(self, fixture: dict):
        self.responses = fixture.get("responses") or {}
        self.rpc_data = fixture.get("rpc") or {}
        self.recorded = {"responses": self.responses, "rpc": self.rpc_data}

    def token_data(self, ca):
        return self.responses.get("token_data")

    def token_info(self, ca):
        return self.responses.get("token_info")

    def token_pools(self, ca):
        return self.responses.get("pools")

    def top_holders(self, ca):
        return self.responses.get("top_holders")

    def search_pools(self, symbol):
        return self.responses.get("search_pools")

    def mint_info(self, ca):
        return self.rpc_data.get("mint_info")

    def largest_accounts(self, ca):
        return self.rpc_data.get("largest_accounts")

    def token_supply(self, ca):
        return self.rpc_data.get("token_supply")

    @property
    def cg_calls(self):
        return [{"path": "fixture (offline)", "status": "offline", "ok": True}]

    @property
    def rpc_calls(self):
        return [{"method": "fixture (offline)", "ok": True}]


def collect(ca: str, project_root: Path, use_cache: bool = True,
            fixture: dict | None = None) -> dict:
    """Ambil semua fakta untuk satu CA. Kegagalan endpoint dicatat di
    facts['errors'], tidak menghentikan proses (fail-closed di skor).
    Bila fixture diberikan, data diambil dari rekaman (offline)."""
    ca = validate_ca(ca)
    src = FixtureSource(fixture) if fixture is not None else LiveSource(
        project_root, use_cache)
    checked_at = datetime.now(timezone.utc)
    if fixture is not None and fixture.get("recorded_at"):
        try:
            checked_at = datetime.fromisoformat(
                fixture["recorded_at"].replace("Z", "+00:00"))
        except ValueError:
            pass
    facts: dict = {
        "ca": ca,
        "checked_at": checked_at,
        "errors": [],
        "decisions": [],
        "offline": fixture is not None,
    }
    if fixture is not None:
        facts["decisions"].append(
            "Mode offline: data dari fixture rekaman "
            f"{checked_at:%d %b %Y %H:%M} UTC, tanpa panggilan API.")

    def safe(name, fn):
        try:
            return fn()
        except CoinGeckoError as e:
            facts["errors"].append(f"{name}: {e.message}")
            return None

    token = safe("token data", lambda: src.token_data(ca))
    info = safe("token info", lambda: src.token_info(ca))
    pools = safe("pools", lambda: src.token_pools(ca))

    t = _attrs(token)
    i = _attrs(info)
    pool_list = [p.get("attributes", {}) for p in _data_list(pools)
                 if isinstance(p, dict)]
    if not pool_list and isinstance(token, dict):
        pool_list = [p.get("attributes", {}) for p in token.get("included", [])
                     if isinstance(p, dict)]

    facts.update({
        "name": i.get("name") or t.get("name"),
        "symbol": i.get("symbol") or t.get("symbol"),
        "price_usd": _f(t.get("price_usd")),
        "fdv_usd": _f(t.get("fdv_usd")),
        "market_cap_usd": _f(t.get("market_cap_usd")),
        "total_reserve_usd": _f(t.get("total_reserve_in_usd")),
        "volume_24h_usd": _f((t.get("volume_usd") or {}).get("h24")),
        "gt_score": _f(i.get("gt_score")),
        "gt_verified": bool(i.get("gt_verified")),
        "has_metadata": bool(i.get("websites") or i.get("twitter_handle")
                             or i.get("telegram_handle") or i.get("description")),
        "holders_count": (i.get("holders") or {}).get("count"),
        "holders_updated": (i.get("holders") or {}).get("last_updated"),
        "top10_pct": _f(((i.get("holders") or {}).get("distribution_percentage")
                         or {}).get("top_10")),
        "mint_authority": i.get("mint_authority"),
        "freeze_authority": i.get("freeze_authority"),
        "is_honeypot": i.get("is_honeypot"),
        "developer_holding_pct": _f(i.get("developer_holding_percentage")),
        "websites": i.get("websites") or [],
        "twitter_handle": i.get("twitter_handle"),
        "telegram_handle": i.get("telegram_handle"),
    })

    # Pool: likuiditas terbesar, pool tertua, perubahan harga 24 jam.
    reserves = [(_f(p.get("reserve_in_usd")) or 0, p) for p in pool_list]
    if reserves:
        biggest_reserve, biggest = max(reserves, key=lambda x: x[0])
        facts["largest_pool_reserve_usd"] = biggest_reserve or None
        facts["largest_pool_name"] = biggest.get("name")
        facts["price_change_24h_pct"] = _f(
            (biggest.get("price_change_percentage") or {}).get("h24"))
        created = [p.get("pool_created_at") for p in pool_list
                   if p.get("pool_created_at")]
        if created:
            oldest = min(created)
            try:
                dt = datetime.fromisoformat(oldest.replace("Z", "+00:00"))
                facts["oldest_pool_age_hours"] = (
                    facts["checked_at"] - dt).total_seconds() / 3600
                facts["oldest_pool_created_at"] = oldest
            except ValueError:
                pass
    facts["pool_count"] = len(pool_list)

    # Keputusan agent 1: top_holders hanya bila distribusi mencurigakan
    # atau data distribusi kosong (hemat kuota, tetap fail-closed).
    top10 = facts["top10_pct"]
    if top10 is None or top10 > 30:
        facts["decisions"].append(
            "Memanggil top_holders: distribusi top-10 "
            + ("tidak tersedia." if top10 is None else f"{top10:.1f}% (>30%)."))
        th = safe("top holders", lambda: src.top_holders(ca))
        holders = _attrs(th).get("holders") or []
        facts["top_holders"] = holders
        if holders:
            facts["largest_holder_pct"] = _f(holders[0].get("percentage"))
            facts["largest_holder_label"] = holders[0].get("label")
            if facts["top10_pct"] is None:
                facts["top10_pct"] = sum(_f(h.get("percentage")) or 0
                                          for h in holders)
    else:
        facts["decisions"].append(
            f"Melewati top_holders: distribusi top-10 {top10:.1f}% sudah cukup "
            "dari token info (hemat kuota).")

    # Keputusan agent 2: deteksi copycat hanya bila token belum terverifikasi
    # atau FDV kecil — token mapan terverifikasi tidak perlu dicek penirunya.
    # Rival harus bersimbol PERSIS sama (kalibrasi 14 Des: LetsBONK yang sah
    # sempat terflag karena nama pool BONK mengandung simbolnya).
    fdv = facts["fdv_usd"] or 0
    if facts["symbol"] and (not facts["gt_verified"] or fdv < 10_000_000):
        facts["decisions"].append(
            "Memeriksa copycat via search pools: token "
            + ("belum GT Verified." if not facts["gt_verified"]
               else "FDV di bawah $10 juta."))
        found = safe("search pools", lambda: src.search_pools(facts["symbol"]))
        own_reserve = facts.get("largest_pool_reserve_usd") or 0
        own_symbol = _norm_symbol(facts["symbol"])
        rivals = []
        for p in _data_list(found):
            if not isinstance(p, dict):
                continue
            rel = p.get("relationships", {})
            base_id = (rel.get("base_token", {}).get("data", {}) or {}).get("id", "")
            reserve = _f(p.get("attributes", {}).get("reserve_in_usd")) or 0
            pool_name = p.get("attributes", {}).get("name") or ""
            rival_symbol = _norm_symbol(pool_name.split("/")[0])
            if (base_id and not base_id.endswith(ca)
                    and rival_symbol == own_symbol
                    and reserve > 100_000
                    and (reserve > own_reserve * 10
                         or not facts["gt_verified"])):
                rivals.append({"name": pool_name,
                               "reserve_usd": reserve, "base_id": base_id})
        facts["copycat_rivals"] = rivals
        facts["copycat_suspected"] = bool(rivals)
    else:
        facts["decisions"].append(
            "Melewati cek copycat: token GT Verified dengan FDV besar.")

    # Verifikasi silang RPC (best-effort).
    mint = src.mint_info(ca)
    facts["rpc_available"] = mint is not None
    if mint:
        facts["rpc_mint_authority"] = mint["mint_authority"]
        facts["rpc_freeze_authority"] = mint["freeze_authority"]
        facts["decimals"] = mint["decimals"]
    largest = src.largest_accounts(ca)
    supply = src.token_supply(ca)
    if largest and supply and _f(supply.get("uiAmount")):
        total = _f(supply["uiAmount"])
        top = [(_f(a.get("uiAmount")) or 0) / total * 100 for a in largest[:10]]
        facts["rpc_top10_account_pct"] = sum(top)
        facts["rpc_largest_account_pct"] = top[0] if top else None

    facts["cg_calls"] = src.cg_calls
    facts["rpc_calls"] = src.rpc_calls
    facts["recorded"] = src.recorded
    facts["score"] = evaluate(facts)
    return facts
