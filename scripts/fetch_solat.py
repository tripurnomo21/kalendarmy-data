#!/usr/bin/env python3
"""Ambil waktu solat setahun untuk semua zon JAKIM dan simpan ke
public/solat/YYYY/ZONE.json. Sumber: Waktu Solat Malaysia API
(https://api.waktusolat.app, data daripada e-Solat JAKIM).

Guna: python3 scripts/fetch_solat.py 2027   (tahun lalai = tahun semasa)
Bulan yang belum tersedia dilangkau; jalankan semula kemudian.
"""
import datetime as dt
import json
import pathlib
import sys
import time
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
API = "https://api.waktusolat.app/v2/solat/{zone}?year={year}&month={month}"
MY_TZ = dt.timezone(dt.timedelta(hours=8))


def fetch(url: str):
    req = urllib.request.Request(url, headers={"User-Agent": "kalendarmy-data/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def main() -> None:
    year = int(sys.argv[1]) if len(sys.argv) > 1 else dt.date.today().year
    zones = json.loads((ROOT / "source" / "zones.json").read_text(encoding="utf-8"))["zones"]
    out_dir = ROOT / "public" / "solat" / str(year)
    out_dir.mkdir(parents=True, exist_ok=True)
    total_missing = 0
    for z in zones:
        code = z["code"]
        days = []
        for month in range(1, 13):
            try:
                data = fetch(API.format(zone=code, year=year, month=month))
            except urllib.error.HTTPError as e:
                total_missing += 1
                print(f"  {code} {year}-{month:02d}: belum ada ({e.code})")
                continue
            except Exception as e:  # rangkaian
                total_missing += 1
                print(f"  {code} {year}-{month:02d}: ralat {e}")
                continue
            for p in data.get("prayers", []):
                date = dt.date(year, month, int(p["day"]))
                days.append({
                    "date": date.isoformat(),
                    "hijri": p.get("hijri"),
                    "imsak": p.get("imsak"),
                    "fajr": p["fajr"],
                    "syuruk": p["syuruk"],
                    "dhuhr": p["dhuhr"],
                    "asr": p["asr"],
                    "maghrib": p["maghrib"],
                    "isha": p["isha"],
                })
            time.sleep(0.3)  # beri ruang kepada API percuma
        if days:
            (out_dir / f"{code}.json").write_text(json.dumps({
                "zone": code,
                "year": year,
                "source": "e-Solat JAKIM via api.waktusolat.app",
                "prayers": days,
            }, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
            print(f"{code}: {len(days)} hari")
    print(f"Selesai. Bulan belum tersedia: {total_missing}")


if __name__ == "__main__":
    main()
