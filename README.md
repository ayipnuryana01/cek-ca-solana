# cek-ca — Agent Cek Contract Address Token Solana

Satu perintah, satu memo: tempel contract address (CA) token Solana yang
beredar di grup sinyal, agent ini memeriksa harga, likuiditas pool,
konsentrasi holder, dan flag keamanan, lalu memberi vonis
**AMAN / HATI-HATI / HINDARI** dengan skor 0–100 yang setiap pengurangannya
dicetak beserta sumber datanya. Memo ditulis dalam Bahasa Indonesia untuk
retail hunter yang paling sering kena rug.

Dibangun untuk hackathon Superteam Earn × CoinGecko "Long Tail", track
AI Agents.

Contoh memo hasil uji nyata:

- [Memo BONK — vonis AMAN](examples/memo-bonk.md)
- [Memo peniru BONK — vonis HINDARI](examples/memo-copycat-bonk.md)
- [Mode batch](docs/batch-output.txt)

## Cara jalan

Butuh Python 3.10+ (tanpa dependensi eksternal — stdlib saja) dan API key
CoinGecko (Analyst plan untuk data top holders).

```bash
cp .env.example .env   # lalu isi COINGECKO_API_KEY di .env
./cek-ca DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263
./cek-ca <CA> --out memo.md --html memo.html
./cek-ca --batch daftar-ca.txt   # satu CA per baris, maks 20
```

Atau pasang sebagai package: `pip install .` lalu perintah `cek-ca` tersedia.

### Mode offline (tanpa API key, tanpa jaringan)

Folder [`fixtures/`](fixtures/) berisi respons API rekaman untuk 4 kasus
(BONK asli, USDC, token pump.fun yang baru lahir, dan peniru BONK).
Demo dan test bisa jalan penuh dari rekaman ini:

```bash
./cek-ca --offline fixtures/bonk.json
./cek-ca --offline fixtures/copycat-bonk.json
python3 -m unittest discover -s tests
```

Fixture baru bisa direkam dari run live:
`./cek-ca <CA> --record-fixture fixtures/nama.json`
(respons mentah saja — API key tidak ikut tersimpan).

Contoh memo ada di folder [`examples/`](examples/), dibuat dari fixture
yang sama supaya hasilnya deterministik.

## How CoinGecko API is used

Data pasar dan keamanan diambil dari CoinGecko Onchain API
(base `https://pro-api.coingecko.com/api/v3`, header `x-cg-pro-api-key`,
network `solana`):

| Endpoint | Dipakai untuk |
|---|---|
| `GET /onchain/networks/solana/tokens/{address}?include=top_pools` | harga, FDV, market cap, total reserve, volume 24 jam |
| `GET /onchain/networks/solana/tokens/{address}/info` | GT Score, jumlah & distribusi holder, mint/freeze authority, honeypot, developer holding, metadata |
| `GET /onchain/networks/solana/tokens/{address}/pools` | likuiditas per pool, umur pool tertua, perubahan harga |
| `GET /onchain/networks/solana/tokens/{address}/top_holders` | holder terbesar (Analyst plan) — dipanggil agent hanya bila distribusi top-10 >30% atau tidak tersedia |
| `GET /onchain/search/pools?query={simbol}&network=solana` | deteksi copycat — dipanggil hanya bila token belum GT Verified atau FDV < $10 juta |

Keputusan agent soal endpoint tambahan mana yang dipanggil dicetak di memo
(bagian "Keputusan agent") supaya hemat kuota dan transparan. Respons di-cache
5 menit di `.cache/`.

Data: CoinGecko API. Atribusi dicantumkan di setiap memo.

## How Solana is used

Solana JSON-RPC publik (`api.mainnet-beta.solana.com`, fallback
`solana-rpc.publicnode.com`) dipakai sebagai verifikasi silang onchain,
tanpa API key:

- `getAccountInfo` (jsonParsed) pada akun mint → mint/freeze authority
  langsung dari chain; hasil ini yang dipakai skor bila CoinGecko dan RPC
  berbeda, dan kecocokannya dicetak di memo.
- `getTokenLargestAccounts` + `getTokenSupply` → konsentrasi 10 akun token
  terbesar sebagai batas atas konsentrasi (akun token, bukan pemilik;
  pool LP ikut terhitung — caveat ini dicetak di memo).

RPC publik punya rate limit dan kadang memutus koneksi; semua panggilan RPC
best-effort dengan fallback endpoint, dan kegagalannya tidak pernah dianggap
"aman" (fail-closed).

## Skor & heuristik

Skor mulai 100, dikurangi per temuan:

| Temuan | Dampak |
|---|---|
| Honeypot terdeteksi | ⛔ HINDARI langsung |
| Token tidak ditemukan (tanpa simbol/harga/pool) | ⛔ HINDARI langsung |
| Mint authority masih aktif | −30 |
| Freeze authority masih aktif | −25 |
| Top-10 holder >70% / 50–70% / 30–50% supply | −25 / −12 / −5 |
| Holder tunggal >20% tanpa label pool/CEX | −15 |
| Developer holding >10% | −15 |
| Likuiditas pool terbesar <$10rb / $10–50rb | −20 / −10 |
| Pool tertua <24 jam | −10 |
| Volume 24 jam <$500 / <0,5% total likuiditas / tidak tersedia | −15 / −5 / −5 |
| GT Score <30 | −15 |
| Belum GT Verified + metadata kosong | −5 |
| Dugaan copycat (simbol persis sama, rival berlikuiditas besar) | −20 |
| Data kunci tidak tersedia (fail-closed) | −10 per kelompok |

**Modifier token mapan:** token GT Verified dengan FDV ≥ $50 juta dan
(pool tertua ≥ 1 tahun atau holder ≥ 100 ribu) mendapat potongan setengah
untuk penalti sentralisasi (authority/konsentrasi/holder tunggal) — data
holder CoinGecko menghitung wallet pool/CEX/treasury yang kebanyakan tidak
berlabel, dan authority institusional adalah desain, bukan sinyal rug.
Potongannya dicetak eksplisit di memo.

Vonis: ≥70 AMAN, 40–69 HATI-HATI, <40 HINDARI.

Ini heuristik, **bukan audit keamanan dan bukan saran keuangan**. Token bisa
lolos semua cek lalu tetap rug. Status LP burned/locked tidak tersedia dari
sumber data yang dipakai dan dinyatakan terbuka di memo, tidak diklaim.

## Kalibrasi (14 Des 2026)

Ambang di atas dikalibrasi dengan menguji 18 CA nyata: stablecoin (USDC),
wrapped SOL, blue-chip DeFi (JUP, RAY), memecoin mapan (BONK, WIF, POPCAT),
menengah (MEW, MOODENG), pump.fun graduated (FARTCOIN, PNUT, GOAT), ai16z,
3 token berumur <1 jam dari `new_pools`, peniru BONK, dan LetsBONK sebagai
kontrol false-positive.

Perubahan dari heuristik awal, berdasarkan data:

1. **Aturan volume lama salah**: "volume 24 jam < total likuiditas (−5)"
   kena ke 11 dari 13 token mapan — volume harian memang normalnya di
   bawah total reserve. Diganti penalti hanya untuk volume nyaris nol.
2. **Ambang konsentrasi dinaikkan** (>70/50/30, dulu >50/30): top-10
   40–65% adalah normal bahkan untuk blue-chip karena wallet pool/CEX/
   treasury ikut terhitung dan kebanyakan tidak berlabel.
3. **Modifier token mapan** (di atas): tanpa ini USDC = 18 HINDARI dan
   JUP/RAY = 55 HATI-HATI. Sesudahnya USDC = 64 HATI-HATI (risiko
   sentralisasi stablecoin tetap dicatat, bukan disembunyikan),
   JUP = 87 dan RAY = 81 AMAN.
4. **Copycat harus bersimbol persis sama**: LetsBONK yang sah sempat
   terflag karena nama pool BONK mengandung simbolnya. Sebaliknya peniru
   BONK berlikuiditas pool palsu $1,7 juta tetap tertangkap (skor 10
   HINDARI) karena tokennya belum GT Verified.
5. **Token tak ditemukan = HINDARI**, bukan 55 HATI-HATI.
6. **Bug crash diperbaiki**: `top_holders` kosong mengembalikan
   `{"data": []}` dan sempat membuat agent crash persis pada token baru —
   kasus utama tool ini. Parsing sekarang defensif dan ada test offline.

Hasil akhir kalibrasi: BONK/WIF/FARTCOIN 98, POPCAT/GOAT 95, wSOL 94,
MOODENG 88, JUP 87, RAY 81, PNUT 75 (semua AMAN); USDC 64, ai16z 60,
MEW 60, token baru 40–55 (HATI-HATI, tidak ada token baru yang AMAN);
peniru BONK 10 (HINDARI).

## Struktur

```
cek_ca/
  coingecko.py   client CoinGecko Onchain + cache
  solana_rpc.py  verifikasi silang Solana RPC publik
  score.py       aturan skor/flag (deterministik, ada unit test)
  agent.py       orkestrasi + keputusan endpoint tambahan + sumber fixture
  memo.py        render memo Markdown & HTML Bahasa Indonesia
  cli.py         antarmuka baris perintah
tests/           unit test skor + test offline fixture (tanpa jaringan)
fixtures/        respons API rekaman untuk demo offline
examples/        memo dari fixture (deterministik)
docs/            screenshot memo & batch
tools/           script render screenshot
```

## Keamanan API key

API key hanya dibaca dari environment variable `COINGECKO_API_KEY` atau file
`.env` lokal (sudah masuk `.gitignore`). Key tidak pernah dicetak, ditulis ke
memo, atau di-commit. `.env.example` tidak berisi key asli.
