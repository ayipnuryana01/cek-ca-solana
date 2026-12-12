"""Render memo Bahasa Indonesia (Markdown + HTML statis satu file)."""
from __future__ import annotations

import html
from datetime import timezone, timedelta

WIB = timezone(timedelta(hours=7))
ICONS = {"ok": "✅", "warn": "⚠️", "bad": "⛔", "info": "ℹ️"}


def _usd(v) -> str:
    if v is None:
        return "TIDAK TERSEDIA"
    if v != 0 and abs(v) < 0.01:
        return f"${v:.8f}".rstrip("0")
    if abs(v) < 1:
        return f"${v:.4f}".rstrip("0").rstrip(".")
    return f"${v:,.0f}"


def _num(v) -> str:
    return "TIDAK TERSEDIA" if v is None else f"{v:,}".replace(",", ".")


def _age(hours) -> str:
    if hours is None:
        return "TIDAK TERSEDIA"
    if hours < 48:
        return f"{hours:.1f} jam"
    return f"{hours / 24:.1f} hari"


def conclusion(f: dict) -> str:
    s = f["score"]
    bad = [x.text for x in s.findings if x.level in ("bad", "warn") and x.delta < 0]
    if s.verdict == "AMAN":
        base = ("Tidak ditemukan flag keamanan berat dari data yang tersedia. "
                "Tetap cek ulang CA dari sumber resmi sebelum transaksi.")
    elif s.verdict == "HATI-HATI":
        base = ("Ada flag yang perlu ditimbang sebelum masuk: "
                + "; ".join(b.split(" (")[0].rstrip(".") for b in bad[:3]) + ". "
                "Kalau tetap masuk, pakai ukuran posisi kecil.")
    else:
        base = ("Flag keamanan berat terdeteksi. Hindari token ini kecuali kamu "
                "benar-benar paham risikonya dan siap kehilangan seluruh posisi.")
    return base + " Ini bukan saran keuangan. DYOR."


def render_markdown(f: dict) -> str:
    s = f["score"]
    when = f["checked_at"].astimezone(WIB).strftime("%d %b %Y %H:%M WIB")
    name = f.get("name") or "Token tidak dikenal"
    symbol = (f.get("symbol") or "?").lstrip("$")
    lines = [
        f"# Memo Cek CA — {name} (${symbol})",
        f"**Vonis: {s.verdict} (skor {s.score}/100)** · Dicek {when}",
        f"CA: `{f['ca']}` · Data: CoinGecko API + Solana RPC publik",
        "",
        "## Ringkasan pasar",
        f"- Harga: {_usd(f.get('price_usd'))} · FDV: {_usd(f.get('fdv_usd'))} · "
        f"Market cap: {_usd(f.get('market_cap_usd'))}",
        f"- Volume 24 jam: {_usd(f.get('volume_24h_usd'))}"
        + (f" · Perubahan 24 jam: {f['price_change_24h_pct']:+.1f}%"
           if f.get("price_change_24h_pct") is not None else ""),
        f"- Likuiditas pool terbesar"
        + (f" ({f['largest_pool_name']})" if f.get("largest_pool_name") else "")
        + f": {_usd(f.get('largest_pool_reserve_usd'))} · "
        f"Total reserve: {_usd(f.get('total_reserve_usd'))} · "
        f"Pool terdata: {f.get('pool_count', 0)}",
        f"- Umur pool tertua: {_age(f.get('oldest_pool_age_hours'))}",
        f"- Holder: {_num(f.get('holders_count'))} alamat"
        + (f" (data {f['holders_updated']})" if f.get("holders_updated") else "")
        + f" · GT Score: {f['gt_score']:.1f}/100" if f.get("gt_score") is not None
        else f"- Holder: {_num(f.get('holders_count'))} alamat · GT Score: TIDAK TERSEDIA",
        f"- GT Verified: {'ya' if f.get('gt_verified') else 'belum'}",
        "",
        "## Flag keamanan",
    ]
    for finding in s.findings:
        src = f" [{finding.source}]" if finding.source else ""
        lines.append(f"- {ICONS[finding.level]} {finding.text}{src}")

    if f.get("top_holders"):
        lines += ["", "## Top holder (CoinGecko, data Beta)"]
        for h in f["top_holders"][:5]:
            label = f" ({h['label']})" if h.get("label") else ""
            lines.append(
                f"- #{h.get('rank')} `{h.get('address')}`{label}: "
                f"{_f_pct(h.get('percentage'))} supply")
    if f.get("rpc_top10_account_pct") is not None:
        lines += [
            "",
            f"Verifikasi RPC: 10 akun token terbesar = "
            f"{f['rpc_top10_account_pct']:.1f}% supply (akun token, bukan pemilik; "
            "pool LP ikut terhitung — batas atas konsentrasi).",
        ]
    if f.get("copycat_rivals"):
        lines += ["", "## Dugaan copycat"]
        for r in f["copycat_rivals"][:3]:
            lines.append(f"- {r['name']}: likuiditas {_usd(r['reserve_usd'])}")

    lines += ["", "## Keputusan agent"]
    lines += [f"- {d}" for d in f.get("decisions", [])]
    if f.get("errors"):
        lines += ["", "## Endpoint yang gagal (fail-closed)"]
        lines += [f"- {e}" for e in f["errors"]]

    lines += [
        "",
        "## Kesimpulan agent",
        conclusion(f),
        "",
        "---",
        "Data pasar & keamanan: CoinGecko API (onchain) · Verifikasi authority: "
        "Solana RPC publik · Skor adalah heuristik, bukan audit keamanan.",
    ]
    return "\n".join(lines) + "\n"


def _f_pct(v) -> str:
    try:
        return f"{float(v):.2f}%"
    except (TypeError, ValueError):
        return "TIDAK TERSEDIA"


def render_html(f: dict) -> str:
    md = render_markdown(f)
    s = f["score"]
    color = {"AMAN": "#1a7f37", "HATI-HATI": "#b25e09", "HINDARI": "#b42318"}[s.verdict]
    body = []
    for line in md.splitlines():
        esc = html.escape(line)
        if line.startswith("# "):
            body.append(f"<h1>{esc[2:]}</h1>")
        elif line.startswith("## "):
            body.append(f"<h2>{esc[3:]}</h2>")
        elif line.startswith("- "):
            body.append(f"<li>{esc[2:]}</li>")
        elif line.startswith("---"):
            body.append("<hr>")
        elif line.strip():
            body.append(f"<p>{esc}</p>")
    return f"""<!DOCTYPE html>
<html lang="id"><head><meta charset="utf-8">
<title>Memo Cek CA — {html.escape(str(f.get('symbol') or f['ca']))}</title>
<style>
body{{font-family:system-ui,sans-serif;max-width:760px;margin:2rem auto;padding:0 1rem;line-height:1.55;color:#1c1c1c}}
h1{{font-size:1.5rem}} h2{{font-size:1.1rem;margin-top:1.4rem}}
li{{margin:.25rem 0}} code{{background:#f0f0f0;padding:.1rem .3rem;border-radius:4px;word-break:break-all}}
.verdict{{display:inline-block;padding:.35rem .8rem;border-radius:999px;color:#fff;font-weight:700;background:{color}}}
</style></head><body>
<p><span class="verdict">{s.verdict} · {s.score}/100</span></p>
{''.join(body)}
</body></html>
"""
