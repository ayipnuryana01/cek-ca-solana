import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cek_ca.score import evaluate

BASE = {
    "symbol": "TEST",
    "price_usd": 0.001,
    "pool_count": 3,
    "fdv_usd": 5_000_000,
    "holders_count": 5_000,
    "is_honeypot": "no",
    "mint_authority": "no",
    "freeze_authority": "no",
    "rpc_available": True,
    "rpc_mint_authority": None,
    "rpc_freeze_authority": None,
    "top10_pct": 20.0,
    "largest_holder_pct": 5.0,
    "developer_holding_pct": 1.0,
    "largest_pool_reserve_usd": 500_000,
    "oldest_pool_age_hours": 24 * 30,
    "volume_24h_usd": 1_000_000,
    "total_reserve_usd": 600_000,
    "gt_score": 80,
    "gt_verified": True,
    "has_metadata": True,
    "copycat_suspected": False,
}

ESTABLISHED = {
    **BASE,
    "fdv_usd": 500_000_000,
    "holders_count": 500_000,
    "oldest_pool_age_hours": 24 * 400,
}


class TestScore(unittest.TestCase):
    def test_clean_token_is_aman(self):
        r = evaluate(dict(BASE))
        self.assertEqual(r.verdict, "AMAN")
        self.assertEqual(r.score, 100)

    def test_honeypot_hard_avoid(self):
        r = evaluate({**BASE, "is_honeypot": "yes"})
        self.assertEqual(r.verdict, "HINDARI")

    def test_active_authorities_penalized(self):
        r = evaluate({**BASE, "rpc_mint_authority": "SomeAddr",
                      "rpc_freeze_authority": "SomeAddr"})
        self.assertEqual(r.score, 45)
        self.assertEqual(r.verdict, "HATI-HATI")

    def test_missing_data_fail_closed(self):
        r = evaluate({"is_honeypot": "unknown", "rpc_available": False})
        self.assertLess(r.score, 70)
        self.assertTrue(any("TIDAK TERSEDIA" in f.text for f in r.findings))

    def test_unknown_token_hard_avoid(self):
        # Kalibrasi 14 Des: CA tanpa simbol/harga/pool bukan 55 HATI-HATI.
        r = evaluate({"is_honeypot": "unknown", "rpc_available": False,
                      "symbol": None, "price_usd": None, "pool_count": 0})
        self.assertEqual(r.verdict, "HINDARI")

    def test_concentration_and_thin_liquidity(self):
        # Ambang kalibrasi: top-10 65% = -12 (dulu -25).
        r = evaluate({**BASE, "top10_pct": 65.0,
                      "largest_pool_reserve_usd": 5_000,
                      "oldest_pool_age_hours": 3})
        self.assertEqual(r.score, 100 - 12 - 20 - 10)
        self.assertEqual(r.verdict, "HATI-HATI")

    def test_concentration_bands(self):
        self.assertEqual(evaluate({**BASE, "top10_pct": 75.0}).score, 75)
        self.assertEqual(evaluate({**BASE, "top10_pct": 55.0}).score, 88)
        self.assertEqual(evaluate({**BASE, "top10_pct": 40.0}).score, 95)

    def test_volume_below_reserve_not_penalized(self):
        # Kalibrasi 14 Des: BONK/WIF volume harian < total reserve itu normal.
        r = evaluate({**BASE, "volume_24h_usd": 150_000,
                      "total_reserve_usd": 1_200_000})
        self.assertEqual(r.score, 100)

    def test_dead_volume_penalized(self):
        r = evaluate({**BASE, "volume_24h_usd": 211,
                      "total_reserve_usd": 80_000})
        self.assertEqual(r.score, 85)

    def test_established_halves_centralization_penalties(self):
        # Pola USDC: authority aktif + konsentrasi, token mapan terverifikasi.
        r = evaluate({**ESTABLISHED, "rpc_mint_authority": "Circle",
                      "rpc_freeze_authority": "Circle", "top10_pct": 42.0,
                      "largest_holder_pct": 21.6, "largest_holder_label": None})
        self.assertEqual(r.score, 100 - 15 - 12 - 2 - 7)
        self.assertEqual(r.verdict, "HATI-HATI")
        self.assertTrue(any("dipotong setengah" in f.text for f in r.findings))

    def test_not_established_no_halving(self):
        r = evaluate({**BASE, "rpc_mint_authority": "Dev",
                      "rpc_freeze_authority": "Dev", "top10_pct": 42.0})
        self.assertEqual(r.score, 100 - 30 - 25 - 5)


if __name__ == "__main__":
    unittest.main()
