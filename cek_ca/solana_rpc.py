"""Verifikasi silang lewat Solana JSON-RPC publik (tanpa API key).

Dipakai untuk mint/freeze authority langsung dari chain dan konsentrasi
akun token terbesar. RPC publik punya rate limit ketat, jadi semua metode
di sini best-effort: kegagalan dicatat, tidak pernah dianggap "aman".
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request

RPC_URLS = [
    "https://api.mainnet-beta.solana.com",
    "https://solana-rpc.publicnode.com",
]


class SolanaRPC:
    def __init__(self, urls: list[str] | None = None):
        self.urls = urls or RPC_URLS
        self.calls: list[dict] = []

    def _call(self, method: str, params: list) -> dict | None:
        body = json.dumps(
            {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
        ).encode()
        last_error = None
        for url in self.urls:  # RPC publik sering 429/memutus koneksi: coba berikutnya
            req = urllib.request.Request(
                url, data=body, headers={"content-type": "application/json"}
            )
            try:
                with urllib.request.urlopen(req, timeout=30) as resp:
                    payload = json.loads(resp.read().decode("utf-8"))
            except Exception as e:
                last_error = str(e)
                continue
            if "error" in payload:
                last_error = str(payload["error"])[:200]
                continue
            self.calls.append({"method": method, "ok": True, "endpoint": url})
            return payload.get("result")
        self.calls.append({"method": method, "ok": False, "error": last_error})
        return None

    def mint_info(self, address: str) -> dict | None:
        """mintAuthority / freezeAuthority / decimals / supply dari akun mint."""
        result = self._call(
            "getAccountInfo", [address, {"encoding": "jsonParsed"}]
        )
        if not result or not result.get("value"):
            return None
        try:
            info = result["value"]["data"]["parsed"]["info"]
        except (KeyError, TypeError):
            return None
        return {
            "mint_authority": info.get("mintAuthority"),
            "freeze_authority": info.get("freezeAuthority"),
            "decimals": info.get("decimals"),
            "supply": info.get("supply"),
            "is_initialized": info.get("isInitialized"),
        }

    def largest_accounts(self, address: str) -> list[dict] | None:
        """20 akun token terbesar (akun token, bukan pemilik; pool LP ikut)."""
        result = self._call("getTokenLargestAccounts", [address])
        if not result:
            return None
        return result.get("value")

    def token_supply(self, address: str) -> dict | None:
        result = self._call("getTokenSupply", [address])
        if not result:
            return None
        return result.get("value")
