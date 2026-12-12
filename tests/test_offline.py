"""Test mode offline: fixture rekaman jalan tanpa jaringan dan tanpa API key,
supaya demo/juri tidak tergantung API."""
import io
import json
import sys
import unittest
import urllib.request
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from cek_ca.agent import collect
from cek_ca.cli import main
from cek_ca.memo import render_markdown

FIXTURES = {
    "bonk.json": "AMAN",
    "usdc.json": "HATI-HATI",
    "token-baru.json": "HATI-HATI",
    "copycat-bonk.json": "HINDARI",
}


def no_network(*args, **kwargs):
    raise AssertionError("Mode offline tidak boleh menyentuh jaringan")


class TestOffline(unittest.TestCase):
    def test_fixtures_verdicts_without_network(self):
        for name, expected in FIXTURES.items():
            fixture = json.loads((ROOT / "fixtures" / name).read_text())
            with patch.object(urllib.request, "urlopen", no_network):
                facts = collect(fixture["ca"], ROOT, fixture=fixture)
            self.assertEqual(facts["score"].verdict, expected, name)
            memo = render_markdown(facts)
            self.assertIn("CoinGecko", memo)
            self.assertIn("Mode offline", memo)

    def test_cli_offline(self):
        out = io.StringIO()
        with patch.object(urllib.request, "urlopen", no_network), \
                redirect_stdout(out):
            code = main(["--offline", str(ROOT / "fixtures" / "copycat-bonk.json")])
        self.assertEqual(code, 0)
        self.assertIn("HINDARI", out.getvalue())


if __name__ == "__main__":
    unittest.main()
