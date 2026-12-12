# Memo Cek CA — USD Coin ($USDC)
**Vonis: HATI-HATI (skor 64/100)** · Dicek 13 Dec 2026 01:26 WIB
CA: `EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v` · Data: CoinGecko API + Solana RPC publik

## Ringkasan pasar
- Harga: $0.9992 · FDV: $8,474,206,920 · Market cap: $69,723,276,576
- Volume 24 jam: $335,955,558 · Perubahan 24 jam: +0.4%
- Likuiditas pool terbesar (GRAM / USDC): $9,917,438,946 · Total reserve: $296,610,443 · Pool terdata: 20
- Umur pool tertua: 225.8 hari
- Holder: 9.686.704 alamat (data 2026-12-12T18:16:35Z) · GT Score: 79.2/100
- GT Verified: ya

## Flag keamanan
- ℹ️ Status honeypot: TIDAK TERSEDIA (unknown) dari CoinGecko. [CoinGecko token info]
- ⛔ Mint authority MASIH AKTIF (-15) (dipotong setengah dari -30: token mapan terverifikasi) — dev masih bisa mencetak token baru dan mengencerkan holder. [Solana RPC getAccountInfo]
- ⛔ Freeze authority MASIH AKTIF (-12) (dipotong setengah dari -25: token mapan terverifikasi) — dev bisa membekukan token di wallet holder. [Solana RPC getAccountInfo]
- ⚠️ Konsentrasi sedang: top-10 holder memegang 42.3% supply (-2) (dipotong setengah dari -5: token mapan terverifikasi). [CoinGecko token info]
- ⚠️ Holder terbesar tunggal 21.6% supply tanpa label pool/CEX (-7) (dipotong setengah dari -15: token mapan terverifikasi). [CoinGecko top_holders]
- ✅ Likuiditas pool terbesar $9,917,438,946. [CoinGecko pools]
- ℹ️ LP burned/locked: TIDAK TERSEDIA dari sumber data yang dipakai. [keterbatasan data]

## Top holder (CoinGecko, data Beta)
- #1 `7VHUFJHWu2CuExkJcJrzhQPJ2oygupTWkL2A2For4BmE`: 21.65% supply
- #2 `H8BgJgae6qhMtf7BM2JtddywSQt11WdxHHxkGLNX5hss`: 8.34% supply
- #3 `4Dg89gRmz8rUrTRiBP6XzfWJWtEuAxEYAWXn64AE3xvi`: 2.58% supply
- #4 `8Vkgsarud8mSc1gkzayGA7XhNQfq4wDJRxTWDgq8RaJD`: 1.92% supply
- #5 `DBD8hAwLDRQkTsu6EqviaYNGKPnsAMmQonxf7AH8ZcFY`: 1.77% supply

## Keputusan agent
- Mode offline: data dari fixture rekaman 12 Dec 2026 18:26 UTC, tanpa panggilan API.
- Memanggil top_holders: distribusi top-10 42.3% (>30%).
- Melewati cek copycat: token GT Verified dengan FDV besar.

## Kesimpulan agent
Ada flag yang perlu ditimbang sebelum masuk: Mint authority MASIH AKTIF; Freeze authority MASIH AKTIF; Konsentrasi sedang: top-10 holder memegang 42.3% supply. Kalau tetap masuk, pakai ukuran posisi kecil. Ini bukan saran keuangan. DYOR.

---
Data pasar & keamanan: CoinGecko API (onchain) · Verifikasi authority: Solana RPC publik · Skor adalah heuristik, bukan audit keamanan.
