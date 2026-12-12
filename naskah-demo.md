# Naskah Demo Video — cek-ca (maks 3 menit)

Target: YouTube unlisted atau Loom. **Tanpa X.** Suara bisa voice-over
Bahasa Indonesia; tambahkan subtitle Inggris sederhana bila sempat
(juri internasional). Rekam layar terminal ukuran font besar, tema gelap.

Persiapan sebelum rekam:
- Terminal bersih di folder proyek, `.env` sudah terisi (jangan tampilkan
  isi `.env` atau API key di layar).
- Siapkan file `daftar-ca.txt` berisi 5 CA demo (BONK, WIF, POPCAT,
  peniru BONK, satu token baru) — atau pakai fixture offline bila API
  sedang lambat: `./cek-ca --offline fixtures/copycat-bonk.json`.
- Tutup tab/notifikasi lain.

---

## 0:00–0:25 — Masalah

**Layar:** grup sinyal/Telegram (blur nama) atau teks judul.

**Narasi:**
"Setiap hari, contract address token Solana beredar di grup sinyal
Indonesia. Sekali salah tempel CA peniru, uang hilang. Cek manual itu
lama: buka explorer, cek authority, cek holder, cek likuiditas.
cek-ca melakukannya dalam satu perintah, dan hasilnya memo Bahasa
Indonesia yang bisa diaudit."

## 0:25–1:10 — Cek token asli (BONK)

**Layar:** ketik perintah, memo keluar, scroll perlahan.

```bash
./cek-ca DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263
```

**Narasi:**
"Ini BONK asli. Vonis di baris pertama: AMAN, skor 98. Di bawahnya
ringkasan pasar dari CoinGecko Onchain API — harga, FDV, likuiditas,
holder. Lalu flag keamanan: mint dan freeze authority sudah dicabut,
dan itu diverifikasi silang langsung ke Solana RPC, bukan cuma percaya
satu sumber. Setiap pengurangan skor dicetak beserta sumber datanya."

## 1:10–1:55 — Cek peniru (momen utama)

**Layar:** perintah kedua, vonis merah HINDARI.

```bash
./cek-ca BonkUg9t46HnxF4erZzmnB4Ae6oEcDS4V66zqUoUhwWY
```

**Narasi:**
"Sekarang CA lain yang juga mengaku BONK, likuiditas pool-nya bahkan
terlihat besar. Agent menandai: freeze authority masih aktif, top-10
holder memegang 100% supply, volume 24 jam satu dolar, dan ada token
lain bersimbol persis sama yang resmi. Skor 10, HINDARI. Inilah CA yang
menghabiskan uang retail."

## 1:55–2:25 — Mode batch + keputusan agent

**Layar:** mode batch 5 CA, tabel keluar. Lalu tunjuk bagian
"Keputusan agent" di memo.

```bash
./cek-ca --batch daftar-ca.txt
```

**Narasi:**
"Dari grup biasanya datang banyak CA sekaligus — mode batch memeriksa
semuanya dan mengurutkan dari yang paling aman. Agent juga memutuskan
sendiri endpoint tambahan mana yang perlu dipanggil: top holders hanya
bila konsentrasi mencurigakan, cek copycat hanya bila token belum
terverifikasi. Keputusannya dicetak di memo, jadi hemat kuota dan
transparan."

## 2:25–3:00 — Penutup

**Layar:** README/repo, lalu teks penutup.

**Narasi:**
"cek-ca dibangun di atas CoinGecko Onchain API — token data, token
info, pools, top holders Analyst, dan search pools — diverifikasi
silang dengan Solana RPC publik. Skornya dikalibrasi ke 18 token nyata,
dari USDC sampai token berumur lima menit, dan ada mode offline dari
fixture rekaman supaya demo tidak tergantung jaringan. Skor ini
heuristik, bukan jaminan — tapi satu perintah ini bisa menyelamatkan
satu kali ape yang salah. Terima kasih."

**Teks penutup di layar:**
`cek-ca — Data: CoinGecko API · Solana RPC publik · DYOR`

---

## Cadangan bila API lambat saat rekam

Ganti perintah live dengan fixture (hasil identik, deterministik):

```bash
./cek-ca --offline fixtures/bonk.json
./cek-ca --offline fixtures/copycat-bonk.json
```

Jangan tampilkan `.env`, API key, atau folder `.cache` di rekaman.
