#!/usr/bin/env python3
"""
Scraper Harga Emas Harian Indonesia (09:00 WIB)
Sumber:
1. Galeri 24 / Pegadaian (https://galeri24.co.id/harga-emas & https://pegadaian.co.id/harga-emas)
2. Logam Mulia Antam (https://www.logammulia.com/id/harga-emas-hari-ini)
3. Spot XAU/IDR Global (https://cdn.jsdelivr.net/npm/@fawazahmed0/currency-api@latest/v1/currencies/xau.json)

Menjaga ketahanan data: jika salah satu situs gagal diakses atau berubah struktur HTML,
nilai valid terakhir dari prices.json akan dipertahankan agar aplikasi tidak rusak.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
from pathlib import Path
from typing import Any

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
PRICES_PATH = ROOT / "prices.json"
TROY_OUNCE_IN_GRAMS = 31.1034768

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/128.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "id-ID,id;q=0.9,en-US;q=0.8,en;q=0.7",
}


def parse_idr(raw: str) -> int | None:
    """Mengubah string seperti 'Rp 2.366.000' atau '2.366.000' menjadi integer."""
    cleaned = re.sub(r"[^\d]", "", raw or "")
    if not cleaned:
        return None
    val = int(cleaned)
    return val if val > 0 else None


def parse_gram(raw: str) -> float | None:
    """Mengubah string berat seperti '0,5', '0.5 gram', '10' menjadi float."""
    match = re.search(r"(\d+(?:[.,]\d+)?)", raw or "")
    if not match:
        return None
    val = float(match.group(1).replace(",", "."))
    return val if val > 0 else None


def load_existing_prices() -> dict[str, Any]:
    if PRICES_PATH.exists():
        return json.loads(PRICES_PATH.read_text(encoding="utf-8"))
    return {
        "updated_at": "",
        "source_label": "Resmi Pegadaian & Logam Mulia (Auto-Update)",
        "spot_idr_per_gram": 2199884,
        "tabungan_emas": {"buy_per_001g": 22860, "sell_per_001g": 22120},
        "brands": {
            "antam_lm": [],
            "antam_pegadaian": [],
            "galeri24": [],
            "ubs": [],
        },
        "scrape_status": {},
    }


def fetch_spot_xau_idr() -> int | None:
    urls = [
        "https://cdn.jsdelivr.net/npm/@fawazahmed0/currency-api@latest/v1/currencies/xau.json",
        "https://latest.currency-api.pages.dev/v1/currencies/xau.json",
    ]
    for url in urls:
        try:
            resp = requests.get(url, headers=HEADERS, timeout=15)
            resp.raise_for_status()
            data = resp.json()
            xau_idr = data.get("xau", {}).get("idr")
            if isinstance(xau_idr, (int, float)) and xau_idr > 0:
                return round(xau_idr / TROY_OUNCE_IN_GRAMS)
        except Exception as exc:
            print(f"[WARN] Spot XAU/IDR gagal dari {url}: {exc}")
    return None


def scrape_galeri24_table() -> dict[str, list[dict[str, Any]]]:
    """
    Mengambil daftar harga jual & buyback Galeri 24, Antam (Pegadaian), dan UBS
    dari halaman resmi galeri24.co.id/harga-emas.
    """
    result: dict[str, list[dict[str, Any]]] = {}
    resp = requests.get("https://galeri24.co.id/harga-emas", headers=HEADERS, timeout=25)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    # Pemetaan judul bagian di galeri24.co.id ke key internal
    section_map = {
        "HARGA GALERI 24": "galeri24",
        "HARGA ANTAM": "antam_pegadaian",
        "HARGA UBS": "ubs",
    }

    text_blocks = soup.get_text("\n", strip=True).splitlines()
    current_key: str | None = None
    collected: dict[str, list[dict[str, Any]]] = {k: [] for k in section_map.values()}

    i = 0
    while i < len(text_blocks):
        line_upper = text_blocks[i].strip().upper()
        if line_upper in section_map:
            current_key = section_map[line_upper]
            i += 1
            continue
        if line_upper.startswith("HARGA ") and line_upper not in section_map:
            current_key = None
            i += 1
            continue

        if current_key and i + 2 < len(text_blocks):
            g_val = parse_gram(text_blocks[i])
            if g_val is not None and re.fullmatch(r"\d+(?:[.,]\d+)?", text_blocks[i].strip()):
                p_sell = parse_idr(text_blocks[i + 1])
                p_buyback = parse_idr(text_blocks[i + 2])
                if p_sell and p_sell >= 500_000:
                    collected[current_key].append(
                        {
                            "gram": int(g_val) if g_val.is_integer() else g_val,
                            "price": p_sell,
                            "buyback": p_buyback,
                        }
                    )
                    i += 3
                    continue
        i += 1

    for key, rows in collected.items():
        if len(rows) >= 5:
            # Urutkan dari gramasi terkecil dan hapus duplikat
            dedup = {row["gram"]: row for row in rows}
            result[key] = [dedup[g] for g in sorted(dedup.keys())]

    return result


def scrape_pegadaian_tabungan_emas() -> dict[str, int] | None:
    """Mengambil harga Beli & Jual Tabungan Emas (per 0,01 gr) dari pegadaian.co.id/harga-emas."""
    resp = requests.get("https://pegadaian.co.id/harga-emas", headers=HEADERS, timeout=25)
    resp.raise_for_status()
    text = BeautifulSoup(resp.text, "html.parser").get_text(" ", strip=True)

    # Pola umum di halaman Pegadaian: Beli Emas Rp 22.860 / 0,01 gr & Jual Emas Rp 22.120 / 0,01 gr
    buy_match = re.search(r"Beli\s+Emas[^R]{0,40}Rp\s*([\d.]+)", text, re.IGNORECASE)
    sell_match = re.search(r"Jual\s+Emas[^R]{0,40}Rp\s*([\d.]+)", text, re.IGNORECASE)
    buy_val = parse_idr(buy_match.group(1)) if buy_match else None
    sell_val = parse_idr(sell_match.group(1)) if sell_match else None

    if buy_val and sell_val and 5_000 <= buy_val <= 100_000 and 5_000 <= sell_val <= 100_000:
        return {"buy_per_001g": buy_val, "sell_per_001g": sell_val}
    return None


def scrape_antam_lm() -> list[dict[str, Any]]:
    """Mengambil harga dasar resmi emas batangan Antam dari logammulia.com."""
    resp = requests.get(
        "https://www.logammulia.com/id/harga-emas-hari-ini",
        headers=HEADERS,
        timeout=25,
    )
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    rows: list[dict[str, Any]] = []

    for table in soup.find_all("table"):
        for tr in table.find_all("tr"):
            cols = [td.get_text(" ", strip=True) for td in tr.find_all("td")]
            if len(cols) >= 2 and "gr" in cols[0].lower():
                g_val = parse_gram(cols[0])
                price_val = parse_idr(cols[1])
                if g_val and price_val and price_val >= 500_000:
                    rows.append(
                        {
                            "gram": int(g_val) if g_val.is_integer() else g_val,
                            "price": price_val,
                            "buyback": None,
                        }
                    )
        if len(rows) >= 5:
            break

    dedup = {row["gram"]: row for row in rows}
    return [dedup[g] for g in sorted(dedup.keys())]


def run_update(dry_run: bool = False) -> None:
    data = load_existing_prices()
    now_wib = dt.datetime.now(dt.timezone(dt.timedelta(hours=7)))
    status: dict[str, str] = {}

    if dry_run:
        print(f"[DRY-RUN] Validasi prices.json OK. Jumlah merek: {len(data.get('brands', {}))}")
        return

    # 1. Spot XAU/IDR
    spot = fetch_spot_xau_idr()
    if spot:
        data["spot_idr_per_gram"] = spot
        status["spot_xau_idr"] = "ok"
    else:
        status["spot_xau_idr"] = "fallback_cached"

    # 2. Galeri 24 / Pegadaian (Galeri 24, Antam Pegadaian, UBS)
    try:
        g24_brands = scrape_galeri24_table()
        if g24_brands:
            for k, v in g24_brands.items():
                data["brands"][k] = v
            status["pegadaian_galeri24"] = f"ok ({', '.join(g24_brands.keys())})"
        else:
            status["pegadaian_galeri24"] = "fallback_cached"
    except Exception as exc:
        print(f"[WARN] Scrape Galeri 24 gagal: {exc}")
        status["pegadaian_galeri24"] = "fallback_cached"

    # 3. Tabungan Emas Pegadaian
    try:
        tab = scrape_pegadaian_tabungan_emas()
        if tab:
            data["tabungan_emas"] = tab
            status["tabungan_emas"] = "ok"
        else:
            status["tabungan_emas"] = "fallback_cached"
    except Exception as exc:
        print(f"[WARN] Scrape Tabungan Emas Pegadaian gagal: {exc}")
        status["tabungan_emas"] = "fallback_cached"

    # 4. Logam Mulia Antam
    try:
        antam_rows = scrape_antam_lm()
        if len(antam_rows) >= 5:
            data["brands"]["antam_lm"] = antam_rows
            status["antam_lm"] = "ok"
        else:
            status["antam_lm"] = "fallback_cached"
    except Exception as exc:
        print(f"[WARN] Scrape Logam Mulia Antam gagal: {exc}")
        status["antam_lm"] = "fallback_cached"

    data["updated_at"] = now_wib.strftime("%Y-%m-%d %H:%M WIB")
    data["scrape_status"] = status

    PRICES_PATH.write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(f"[DONE] prices.json diperbarui pada {data['updated_at']} | Status: {status}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Update prices.json dari situs resmi emas Indonesia.")
    parser.add_argument("--dry-run", action="store_true", help="Validasi berkas tanpa akses internet.")
    args = parser.parse_args()
    run_update(dry_run=args.dry_run)
