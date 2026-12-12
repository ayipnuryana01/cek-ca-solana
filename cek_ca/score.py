"""Aturan skor & flag keamanan (heuristik, deterministik, bisa diuji).

Skor 0-100 mulai dari 100, dikurangi per temuan. Setiap pengurangan dicatat
beserta sumber datanya supaya memo bisa diaudit. Fail-closed: data kunci yang
tidak tersedia mengurangi skor dan ditandai eksplisit — tidak pernah dianggap
aman. Vonis: >=70 AMAN, 40-69 HATI-HATI, <40 HINDARI. Honeypot = HINDARI
langsung berapa pun skornya.

Kalibrasi 14 Des 2026 (uji 16 CA nyata: stablecoin, blue-chip DeFi, memecoin
mapan/menengah, pump.fun graduated, token baru, copycat):
- Aturan lama "volume 24 jam < total likuiditas (-5)" kena ke 11 dari 13
  token mapan (BONK/WIF/JUP/RAY) — volume harian memang normalnya di bawah
  total reserve. Diganti: penalti hanya bila volume nyaris nol.
- Ambang konsentrasi top-10 dinaikkan (>70% -25, 50-70% -12, 30-50% -5):
  data holder CoinGecko menghitung wallet pool/CEX/treasury yang kebanyakan
  tidak berlabel, jadi top-10 40-65% adalah normal bahkan untuk blue-chip.
- Modifier token mapan: GT Verified + FDV >= $50 juta + (pool tertua
  >= 1 tahun atau holder >= 100 ribu) -> penalti authority/konsentrasi
  dipotong setengah, dicetak eksplisit di memo. Tanpa ini USDC = 18 HINDARI
  dan JUP/RAY = 55 HATI-HATI; sesudahnya USDC 64 HATI-HATI (risiko
  sentralisasi stablecoin tetap dicatat), JUP/RAY AMAN.
- Token yang sama sekali tidak ditemukan (tanpa simbol, harga, dan pool)
  = HINDARI langsung, bukan 55 HATI-HATI.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Finding:
    level: str  # "ok" | "warn" | "bad" | "info"
    text: str
    delta: int = 0
    source: str = ""


@dataclass
class ScoreResult:
    score: int
    verdict: str
    findings: list[Finding] = field(default_factory=list)


def _authority_state(value) -> str:
    """Normalisasi mint/freeze authority dari CoinGecko maupun RPC.

    CoinGecko info mengembalikan "yes"/"no" (terverifikasi 13 Des 2026);
    RPC mengembalikan alamat (aktif) atau None (dicabut).
    """
    if value is None:
        return "unknown"
    if isinstance(value, str):
        v = value.strip().lower()
        if v in ("no", "false", "renounced", "null", ""):
            return "renounced"
        if v in ("yes", "true"):
            return "active"
        if v in ("unknown",):
            return "unknown"
        return "active"  # berupa alamat
    return "unknown"


def evaluate(f: dict) -> ScoreResult:
    """f = fakta ternormalisasi dari agent.collect(). Lihat agent.py."""
    findings: list[Finding] = []
    score = 100
    hard_avoid = False

    def add(level: str, text: str, delta: int = 0, source: str = ""):
        nonlocal score
        score += delta
        findings.append(Finding(level, text, delta, source))

    # Token mapan terverifikasi: penalti sentralisasi (authority/konsentrasi)
    # dipotong setengah karena wallet pool/CEX/treasury mendominasi data
    # holder dan authority institusional adalah desain, bukan rug signal.
    # Potongannya dicetak di memo, tidak disembunyikan.
    established = bool(
        f.get("gt_verified")
        and (f.get("fdv_usd") or 0) >= 50_000_000
        and ((f.get("oldest_pool_age_hours") or 0) >= 24 * 365
             or (f.get("holders_count") or 0) >= 100_000)
    )

    def scaled(delta: int) -> int:
        return int(delta / 2) if established else delta

    def scale_note(delta: int) -> str:
        return (f" (dipotong setengah dari {delta}: token mapan terverifikasi)"
                if established and scaled(delta) != delta else "")

    # --- Token tidak ditemukan ----------------------------------------------
    if not f.get("symbol") and f.get("price_usd") is None \
            and not f.get("pool_count"):
        hard_avoid = True
        add("bad", "⛔ Token tidak ditemukan di CoinGecko: tanpa simbol, harga, "
                   "dan pool aktif. CA salah ketik, token sudah mati, atau "
                   "belum terindeks — jangan transaksi.", 0, "CoinGecko")

    # --- Honeypot ---------------------------------------------------------
    honeypot = str(f.get("is_honeypot") or "unknown").lower()
    if honeypot == "yes":
        hard_avoid = True
        add("bad", "⛔ Honeypot terdeteksi — token kemungkinan tidak bisa dijual.",
            0, "CoinGecko token info")
    elif honeypot == "no":
        add("ok", "Bukan honeypot menurut CoinGecko.", 0, "CoinGecko token info")
    else:
        # Di Solana status honeypot sering "unknown"; risiko jual-tidak-bisa
        # terutama datang dari freeze authority, yang dinilai terpisah di bawah.
        add("info", "Status honeypot: TIDAK TERSEDIA (unknown) dari CoinGecko.",
            0, "CoinGecko token info")

    # --- Mint / freeze authority ------------------------------------------
    for label, cg_key, rpc_key, penalty, risk in [
        ("Mint authority", "mint_authority", "rpc_mint_authority", -30,
         "dev masih bisa mencetak token baru dan mengencerkan holder"),
        ("Freeze authority", "freeze_authority", "rpc_freeze_authority", -25,
         "dev bisa membekukan token di wallet holder"),
    ]:
        cg_state = _authority_state(f.get(cg_key))
        rpc_present = f.get("rpc_available", False)
        # RPC menjawab: None = authority dicabut, alamat = masih aktif.
        rpc_state = ("renounced" if f.get(rpc_key) is None else "active") \
            if rpc_present else "unknown"
        # RPC adalah sumber kebenaran onchain; CoinGecko jadi pembanding.
        state = rpc_state if rpc_state != "unknown" else cg_state
        src = "Solana RPC getAccountInfo" if rpc_state != "unknown" else "CoinGecko token info"
        if state == "active":
            applied = scaled(penalty)
            add("bad", f"{label} MASIH AKTIF ({applied}){scale_note(penalty)} "
                       f"— {risk}.", applied, src)
        elif state == "renounced":
            agree = ""
            if rpc_state != "unknown" and cg_state != "unknown":
                agree = " (CoinGecko & RPC cocok)" if cg_state == rpc_state else \
                    " (⚠️ CoinGecko & RPC berbeda — RPC yang dipakai)"
            add("ok", f"{label} sudah dicabut{agree}.", 0, src)
        else:
            add("warn", f"{label}: TIDAK TERSEDIA dari CoinGecko maupun RPC (-10).",
                -10, "fail-closed")

    # --- Konsentrasi holder -------------------------------------------------
    top10 = f.get("top10_pct")
    if top10 is None:
        add("warn", "Distribusi holder: TIDAK TERSEDIA (-10).", -10, "fail-closed")
    elif top10 > 70:
        applied = scaled(-25)
        add("bad", f"Konsentrasi tinggi: top-10 holder memegang {top10:.1f}% "
                   f"supply ({applied}){scale_note(-25)}.",
            applied, "CoinGecko token info")
    elif top10 > 50:
        applied = scaled(-12)
        add("warn", f"Konsentrasi sedang-tinggi: top-10 holder memegang "
                    f"{top10:.1f}% supply ({applied}){scale_note(-12)}.",
            applied, "CoinGecko token info")
    elif top10 > 30:
        applied = scaled(-5)
        add("warn", f"Konsentrasi sedang: top-10 holder memegang {top10:.1f}% "
                    f"supply ({applied}){scale_note(-5)}.",
            applied, "CoinGecko token info")
    else:
        add("ok", f"Distribusi holder relatif menyebar: top-10 = {top10:.1f}% supply.",
            0, "CoinGecko token info")

    largest = f.get("largest_holder_pct")
    largest_label = f.get("largest_holder_label")
    if largest is not None and largest > 20 and not largest_label:
        applied = scaled(-15)
        add("warn", f"Holder terbesar tunggal {largest:.1f}% supply tanpa label "
                    f"pool/CEX ({applied}){scale_note(-15)}.",
            applied, "CoinGecko top_holders")

    dev_pct = f.get("developer_holding_pct")
    if dev_pct is not None and dev_pct > 10:
        add("warn", f"Developer holding {dev_pct:.1f}% supply (-15).",
            -15, "CoinGecko token info")
    elif dev_pct is not None:
        add("ok", f"Developer holding {dev_pct:.1f}% supply.", 0, "CoinGecko token info")

    # --- Likuiditas & umur pool ---------------------------------------------
    liq = f.get("largest_pool_reserve_usd")
    if liq is None:
        add("warn", "Likuiditas pool: TIDAK TERSEDIA (-10).", -10, "fail-closed")
    elif liq < 10_000:
        add("bad", f"Likuiditas pool terbesar sangat tipis: ${liq:,.0f} (-20).",
            -20, "CoinGecko pools")
    elif liq < 50_000:
        add("warn", f"Likuiditas pool terbesar tipis: ${liq:,.0f} (-10) — "
                    "jual dalam jumlah berarti bisa menggeser harga besar.",
            -10, "CoinGecko pools")
    else:
        add("ok", f"Likuiditas pool terbesar ${liq:,.0f}.", 0, "CoinGecko pools")

    age_hours = f.get("oldest_pool_age_hours")
    if age_hours is not None and age_hours < 24:
        add("warn", f"Pool tertua baru berumur {age_hours:.1f} jam (-10) — token sangat muda.",
            -10, "CoinGecko pools")

    vol = f.get("volume_24h_usd")
    total_reserve = f.get("total_reserve_usd")
    if vol is None and f.get("pool_count"):
        add("warn", "Volume 24 jam: TIDAK TERSEDIA (-5).", -5, "fail-closed")
    elif vol is not None and vol < 500:
        add("warn", f"Volume 24 jam nyaris nol: ${vol:,.0f} (-15) — pasar mati, "
                    "keluar posisi bisa mustahil tanpa geser harga besar.",
            -15, "CoinGecko token data")
    elif vol is not None and total_reserve and vol < total_reserve * 0.005:
        add("warn", "Volume 24 jam di bawah 0,5% total likuiditas (-5) — "
                    "pasar sangat sepi.", -5, "CoinGecko token data")

    # --- GT Score & verifikasi ----------------------------------------------
    gt = f.get("gt_score")
    if gt is not None and gt < 30:
        add("warn", f"GT Score rendah: {gt:.1f}/100 (-15).", -15, "CoinGecko token info")
    if not f.get("gt_verified") and not f.get("has_metadata"):
        add("warn", "Belum GT Verified dan metadata kosong (tanpa website/sosial) (-5).",
            -5, "CoinGecko token info")

    # --- Copycat --------------------------------------------------------------
    if f.get("copycat_suspected"):
        add("bad", "Dugaan copycat: ada token lain bersimbol persis sama "
                   "berlikuiditas besar (-20). Pastikan CA ini yang resmi.", -20,
            "CoinGecko search pools")

    add("info", "LP burned/locked: TIDAK TERSEDIA dari sumber data yang dipakai.",
        0, "keterbatasan data")

    score = max(0, min(100, score))
    if hard_avoid or score < 40:
        verdict = "HINDARI"
    elif score < 70:
        verdict = "HATI-HATI"
    else:
        verdict = "AMAN"
    return ScoreResult(score=score, verdict=verdict, findings=findings)
