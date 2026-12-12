# Draf Submit Superteam Earn — CoinGecko "Long Tail" (AI Agents)

Status: DRAF, belum disubmit. Submit final hanya setelah persetujuan user.
Deadline: 16 Des 2026 06:59 WIB (15 Des 23:59 UTC). Target submit 15 Des malam.

## Isian form (tinggal tempel, sisa placeholder video demo)

**Project title:**
cek-ca — Solana Token Safety Agent with Indonesian Risk Memos

**One-liner:**
Paste a Solana contract address, get a 0–100 safety score and an
AMAN / HATI-HATI / HINDARI (safe / caution / avoid) verdict memo in
Bahasa Indonesia — every point deducted is printed with its data source.

**Description:**
Indonesian retail hunters meet new Solana tokens first in signal groups,
where a contract address circulates long before any research exists.
cek-ca turns that CA into a decision in one command. It pulls market and
security data from the CoinGecko Onchain API (price, liquidity, GT Score,
mint/freeze authority, honeypot flags, holder concentration via top
holders), cross-checks mint/freeze authority against a public Solana RPC,
and scores the token 0–100. The output is a memo in Bahasa Indonesia with
a clear verdict and an itemised list of every deduction and its source,
so the user can see *why*, not just a number.

Highlights:
- Copycat detection: a fake BONK scores 10/100 HINDARI, while real
  BONK/WIF/POPCAT score 95–98 AMAN (calibrated on 18 live tokens).
- Batch mode: check up to 20 CAs from a signal-group dump at once.
- Offline fixtures: recorded API responses let judges run the full demo
  and test suite with no API key and no network.
- Zero external dependencies (Python stdlib only); the CoinGecko key is
  read from a local `.env` and never stored in the repo or fixtures.

**GitHub repo:** https://github.com/ayipnuryana01/cek-ca-solana
**Demo video (≤3 min, YouTube/Loom):** [ISI SETELAH VIDEO DIREKAM]

## Checklist menuju submit

1. [x] Repo publik https://github.com/ayipnuryana01/cek-ca-solana dibuat user,
       proyek di-push (`.env` di-gitignore; scan ulang sebelum push: key hanya
       ada di `.env` lokal, 0 hasil di 30 file teks yang di-push; 3 screenshot
       PNG di `docs/` belum ikut — unggah manual lewat web GitHub bila perlu).
2. [ ] Rekam demo ≤3 menit sesuai `naskah-demo.md` (masalah → cek CA live →
       memo + vonis → peniru BONK ketangkap → batch).
3. [ ] Isi dua placeholder di atas, tunjukkan draf final ke user.
4. [ ] Submit hanya setelah user menyetujui. Tanpa aksi X (MAIN AMAN).
