#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import asyncio
import logging
import nodriver as uc
import csv
import json
from pathlib import Path
from datetime import datetime
from typing import List, Optional, Dict, Any

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

CSV_INPUT = Path("siv_test.csv")  # must contain column "plaque"
OUT_JSON = Path("personal_data_only.json")
OUT_JSONL = Path("personal_data_only.jsonl")
HOME_URL = "https://www.auto-doc.fr"


# ---------------- CSV ----------------
def get_plates_from_csv() -> List[str]:
    plates: List[str] = []
    with open(CSV_INPUT, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames or "plaque" not in reader.fieldnames:
            raise ValueError(f"CSV must contain a 'plaque' column. Found: {reader.fieldnames}")
        for row in reader:
            plate = (row.get("plaque") or "").strip()
            if plate:
                plates.append(plate)
    if not plates:
        logger.warning("No plaques found in CSV file.")
    return plates


# ---------------- Helpers ----------------
def norm_plate(s: Optional[str]) -> str:
    return (s or "").strip().upper()


def is_valid_plate_result(plate: str, personal: Optional[dict]) -> bool:
    user = (personal or {}).get("userData") or {}
    reg = user.get("regNum")
    return norm_plate(reg) == norm_plate(plate) and norm_plate(reg) != ""


def append_json_array(file_path: Path, obj: Dict[str, Any]) -> None:
    data = []
    if file_path.exists():
        try:
            data = json.loads(file_path.read_text(encoding="utf-8"))
            if not isinstance(data, list):
                data = [data]
        except Exception:
            data = []
    data.append(obj)
    file_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def append_jsonl(file_path: Path, obj: Dict[str, Any]) -> None:
    with open(file_path, "a", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False)
        f.write("\n")


# ---------------- Browser ----------------
async def go_home(tab):
    await tab.get(HOME_URL)
    await tab.sleep(5)


async def submit_plate(tab, plate: str):
    await tab.evaluate(f"""
    (() => {{
        const input = document.getElementById('kba1');
        if (input) {{
            input.focus();
            input.value = "{plate}";
            input.dispatchEvent(new Event('input', {{ bubbles: true }}));
        }}
    }})()
    """)
    await tab.evaluate("""
    (() => {
        const btn = document.querySelector('button.number-search__btn');
        if (btn) btn.click();
    })()
    """)


async def fetch_personal_data(tab) -> Optional[dict]:
    raw = await tab.evaluate("""
    (() => {
        const url = "https://www.auto-doc.fr/ajax/genesys/personal-data-info?t=" + Date.now();
        try {
            const xhr = new XMLHttpRequest();
            xhr.open("GET", url, false); // synchronous
            xhr.withCredentials = true;
            xhr.setRequestHeader("accept", "application/json, text/plain, */*");
            xhr.setRequestHeader("x-requested-with", "XMLHttpRequest");
            xhr.send(null);
            return xhr.responseText || "";
        } catch (e) {
            return "";
        }
    })()
    """)
    if not raw:
        return None
    try:
        return json.loads(raw)
    except Exception:
        return None


# ---------------- Main ----------------
async def main():
    plates = get_plates_from_csv()
    if not plates:
        return

    browser = await uc.start(headless=False, no_sandbox=True)
    tab = await browser.get(HOME_URL)
    logger.info("⏳ Waiting 5s for page load...")
    await tab.sleep(5)

    for plate in plates:
        logger.info(f"🔎 Processing plate: {plate}")
        await go_home(tab)
        await submit_plate(tab, plate)

        personal = None
        # Retry up to 3s for slow responses
        for _ in range(3):
            await tab.sleep(1)
            personal = await fetch_personal_data(tab)
            if personal and is_valid_plate_result(plate, personal):
                break

        if not is_valid_plate_result(plate, personal):
            logger.info(f"🚫 Skipped NOT_FOUND plate: {plate}")
            continue

        record = {
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "license_plate": plate,
            "personal_data_info": personal
        }
        append_json_array(OUT_JSON, record)
        append_jsonl(OUT_JSONL, record)
        logger.info(f"✅ Saved plate: {plate}")

    await browser.quit()  # ✅ proper closing


if __name__ == "__main__":
    asyncio.run(main())
