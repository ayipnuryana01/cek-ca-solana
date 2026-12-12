"""CLI cek-ca: cek contract address token Solana sebelum ape.

Contoh:
    cek-ca DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263
    cek-ca --batch daftar-ca.txt
    cek-ca <CA> --out memo.md --html memo.html
    cek-ca --offline fixtures/bonk.json        # demo tanpa API key/jaringan
    cek-ca <CA> --record-fixture fixtures/bonk.json
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from .agent import collect, validate_ca
from .memo import render_html, render_markdown

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="cek-ca",
        description="Agent cek CA token Solana: memo keamanan Bahasa Indonesia "
                    "dari data CoinGecko onchain + verifikasi Solana RPC.")
    parser.add_argument("ca", nargs="?", help="Contract address token Solana")
    parser.add_argument("--batch", metavar="FILE",
                        help="File teks berisi satu CA per baris (maks 20)")
    parser.add_argument("--out", metavar="FILE", help="Simpan memo Markdown ke file")
    parser.add_argument("--html", metavar="FILE", help="Simpan memo HTML ke file")
    parser.add_argument("--no-cache", action="store_true",
                        help="Abaikan cache 5 menit, selalu panggil API")
    parser.add_argument("--offline", metavar="FIXTURE",
                        help="Jalan dari fixture rekaman (tanpa API key/jaringan)")
    parser.add_argument("--record-fixture", metavar="FILE",
                        help="Simpan respons mentah run ini sebagai fixture")
    args = parser.parse_args(argv)

    if args.batch:
        cas = [ln.strip() for ln in Path(args.batch).read_text().splitlines()
               if ln.strip() and not ln.strip().startswith("#")][:20]
        rows = []
        for ca in cas:
            try:
                f = collect(ca, PROJECT_ROOT, use_cache=not args.no_cache)
                s = f["score"]
                rows.append((f.get("symbol") or "?", s.score, s.verdict, ca))
            except ValueError as e:
                rows.append(("INVALID", 0, str(e), ca))
        print(f"{'Simbol':<14} {'Skor':>5}  {'Vonis':<11} CA")
        for symbol, score, verdict, ca in sorted(rows, key=lambda r: -r[1]):
            print(f"{symbol:<14} {score:>5}  {verdict:<11} {ca}")
        print("\nData: CoinGecko API + Solana RPC publik. Skor heuristik, bukan "
              "saran keuangan. DYOR.")
        return 0

    fixture = None
    if args.offline:
        fixture = json.loads(Path(args.offline).read_text(encoding="utf-8"))
        ca = args.ca or fixture.get("ca")
        if not ca:
            print("Fixture tidak memuat CA; berikan CA sebagai argumen.",
                  file=sys.stderr)
            return 2
    elif not args.ca:
        parser.print_help()
        return 2
    else:
        ca = args.ca
    try:
        ca = validate_ca(ca)
    except ValueError as e:
        print(str(e), file=sys.stderr)
        return 2

    facts = collect(ca, PROJECT_ROOT, use_cache=not args.no_cache,
                    fixture=fixture)
    memo = render_markdown(facts)
    print(memo)
    if args.out:
        Path(args.out).write_text(memo, encoding="utf-8")
        print(f"Memo Markdown tersimpan: {args.out}", file=sys.stderr)
    if args.html:
        Path(args.html).write_text(render_html(facts), encoding="utf-8")
        print(f"Memo HTML tersimpan: {args.html}", file=sys.stderr)
    if args.record_fixture:
        record = {
            "ca": ca,
            "recorded_at": datetime.now(timezone.utc).isoformat(),
            "responses": facts["recorded"]["responses"],
            "rpc": facts["recorded"]["rpc"],
        }
        out = Path(args.record_fixture)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(record, indent=1), encoding="utf-8")
        print(f"Fixture tersimpan: {out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
