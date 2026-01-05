import asyncio
import logging
import nodriver as uc
import csv
import json
from pathlib import Path
from datetime import datetime
import re
from typing import Dict, Any, List

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# File paths
CSV_FILE = Path("vehicle_results.csv")
JSON_FILE = Path("vehicle_results.json")
JSON_LINES_FILE = Path("vehicle_results.jsonl")  # JSON Lines format
CSV_INPUT = Path("siv.csv")  # Input CSV with id and plaque

# ---------------- CSV Input ----------------
def get_plates_from_csv(start_id: int = 701, end_id: int = 703) -> List[str]:
    plates = []
    with open(CSV_INPUT, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if 'id' not in reader.fieldnames or 'plaque' not in reader.fieldnames:
            logger.error(f"CSV must contain 'id' and 'plaque' columns. Found: {reader.fieldnames}")
            return []
        for row in reader:
            try:
                row_id = int(row.get("id", -1))
                if start_id <= row_id <= end_id:
                    plate = row.get("plaque", "").strip()
                    if plate:
                        plates.append(plate)
            except ValueError:
                continue
    if not plates:
        logger.warning(f"No plates found in ID range {start_id}-{end_id}. Check your CSV!")
    return plates

# ---------------- Vehicle Parsing ----------------
def parse_vehicle_string(vehicle_string: str) -> Dict[str, Any]:
    result = {
        "make": "", "model": "", "generation_code": "", "year_range": "",
        "engine": "", "fuel": "", "power": "", "engine_code": ""
    }
    try:
        prefixes = ["Pièces détachées", "Pièces auto", "Auto pieces"]
        for prefix in prefixes:
            vehicle_string = vehicle_string.replace(prefix, "").strip()
        
        hyphen_brands = ["MERCEDES-BENZ", "ALFA-ROMEO", "LAND-ROVER"]
        for brand in hyphen_brands:
            if brand in vehicle_string:
                result["make"] = brand
                vehicle_string = vehicle_string.replace(brand, "BRAND_PLACEHOLDER", 1)
                break
        
        if not result["make"]:
            regular_brands = ["AUDI", "BMW", "MERCEDES", "VOLKSWAGEN", "RENAULT", 
                              "PEUGEOT", "CITROEN", "FORD", "OPEL", "TOYOTA"]
            for brand in regular_brands:
                if brand in vehicle_string:
                    result["make"] = brand
                    vehicle_string = vehicle_string.replace(brand, "BRAND_PLACEHOLDER", 1)
                    break
        
        if "BRAND_PLACEHOLDER" in vehicle_string:
            vehicle_string = vehicle_string.replace("BRAND_PLACEHOLDER", result["make"])
        
        if result["make"]:
            make_pos = vehicle_string.find(result["make"])
            if make_pos != -1:
                model_start = make_pos + len(result["make"])
                remaining = vehicle_string[model_start:].strip()
                end_markers = re.search(r'(\(|\d+\.\d+\s*[-tT]|\))', remaining)
                if end_markers:
                    result["model"] = remaining[:end_markers.start()].strip()
                else:
                    words = remaining.split()[:4]
                    result["model"] = " ".join(words).strip()
        
        gen_match = re.search(r'\(([^)]+)\)', vehicle_string)
        if gen_match:
            result["generation_code"] = gen_match.group(1).strip()
        
        year_match = re.search(r'(\d{4})\s*[—-]\s*(\d{4})', vehicle_string)
        if year_match:
            result["year_range"] = f"{year_match.group(1)}-{year_match.group(2)}"
        
        if result["generation_code"]:
            pattern = rf'\)\s*(.+?)\s*(?=\d{{2,3}}\s*CV|\d{{4}}\s*[—-]|$)'
        else:
            pattern = r'Van\s*(.+?)\s*(?=\d{2,3}\s*CV|\d{4}\s*[—-]|$)'
        engine_match = re.search(pattern, vehicle_string)
        if engine_match:
            result["engine"] = engine_match.group(1).strip()
        else:
            engine_patterns = [
                r'(\d{3}\s+[A-Z]+\s+[A-Z]+)',
                r'(\d+\.\d+\s+[A-Z]+\s+[A-Z]+)',
                r'([A-Z]+\s+\d+\.\d+\s+[A-Z]+)'
            ]
            for pattern in engine_patterns:
                match = re.search(pattern, vehicle_string)
                if match:
                    result["engine"] = match.group(1).strip()
                    break
        
        fuel_match = re.search(r'\b(Essence|Diesel|Électrique|Hybride)\b', vehicle_string, re.IGNORECASE)
        if fuel_match:
            result["fuel"] = fuel_match.group(1).capitalize()
        
        power_match = re.search(r'(\d{2,3}\s*CV\s*/\s*\d{2,3}\s*KW)', vehicle_string)
        if not power_match:
            power_match = re.search(r'(\d{2,3}\s*(?:CV|KW))', vehicle_string)
        if power_match:
            result["power"] = power_match.group(1).strip()
        
        words = vehicle_string.split()
        if len(words) >= 2:
            for i in range(1, 4):
                if i <= len(words):
                    last_words = " ".join(words[-i:])
                    if re.search(r'^[A-Z]{1,3}\s*\d+\.?\d*$', last_words) or \
                       re.search(r'^[A-Z]{3,4}\d+[A-Z]?$', last_words):
                        result["engine_code"] = last_words.strip()
                        break
        if not result["engine_code"]:
            code_match = re.search(r'([A-Z]{2,5}(?:\s*\d+\.?\d*)?)\s*$', vehicle_string)
            if code_match:
                result["engine_code"] = code_match.group(1).strip()
    except Exception as e:
        logger.warning(f"Parsing error: {e}")
    return result

# ---------------- Save Functions ----------------
def save_to_csv(data: Dict[str, Any], csv_path: Path = CSV_FILE) -> None:
    csv_headers = ["timestamp","license_plate","url","vehicle_name",
                   "make","model","generation_code","year_range",
                   "engine","fuel","power","engine_code"]
    csv_row = [data[h] for h in csv_headers]
    write_header = not csv_path.exists()
    with open(csv_path, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if write_header:
            writer.writerow(csv_headers)
        writer.writerow(csv_row)
    logger.info(f"💾 CSV data saved to {csv_path}")

def save_to_json(data: Dict[str, Any], json_path: Path = JSON_FILE) -> None:
    json_data = []
    if json_path.exists():
        try:
            with open(json_path, "r", encoding="utf-8") as f:
                json_data = json.load(f)
                if not isinstance(json_data, list):
                    json_data = [json_data]
        except (json.JSONDecodeError, FileNotFoundError):
            json_data = []
    json_data.append(data)
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(json_data, f, ensure_ascii=False, indent=2)
    logger.info(f"💾 JSON data saved to {json_path}")

def save_to_jsonl(data: Dict[str, Any], jsonl_path: Path = JSON_LINES_FILE) -> None:
    with open(jsonl_path, "a", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
        f.write("\n")
    logger.info(f"💾 JSON Lines data saved to {jsonl_path}")

# ---------------- Main Function ----------------
async def main():
    try:
        logger.info("🚀 STEP 3: Starting browser...")
        browser = await uc.start(headless=False, no_sandbox=True)
        tab = await browser.get("https://www.auto-doc.fr")
        logger.info("⏳ Waiting 15 seconds for page load & Cloudflare...")
        await tab.sleep(15)

        plates_to_process = get_plates_from_csv(701, 703)
        if not plates_to_process:
            logger.warning("No plates to process. Exiting.")
            await browser.close()
            return
        
        logger.info(f"🚀 Plates to process: {plates_to_process}")

        for plate_number in plates_to_process:
            logger.info(f"🔎 Processing plate: {plate_number}")
            await tab.evaluate(f"""
            const input = document.getElementById('kba1');
            if (input) {{
                input.focus();
                input.value = '{plate_number}';
                input.dispatchEvent(new Event('input', {{ bubbles: true }}));
            }}
            """)
            await tab.evaluate("""
            const btn = document.querySelector('button.number-search__btn');
            if (btn) btn.click();
            """)
            await tab.sleep(10)  # wait for results

            final_url = await tab.evaluate("window.location.href")
            vehicle_name = await tab.evaluate("""
            document.querySelector('.head-page__title .head-page__name') 
                ? document.querySelector('.head-page__title .head-page__name').innerText.trim()
                : 'Vehicle name not found'
            """)
            parsed = parse_vehicle_string(vehicle_name)
            timestamp = datetime.now().isoformat(timespec='seconds')
            complete_data = {
                "timestamp": timestamp,
                "license_plate": plate_number,
                "url": final_url,
                "vehicle_name": vehicle_name,
                **parsed,
                "scraped_at": timestamp,
                "source_url": "https://www.auto-doc.fr"
            }

            save_to_csv(complete_data)
            save_to_json(complete_data)
            save_to_jsonl(complete_data)

            logger.info("👀 Waiting 5 seconds before next plate...")
            await tab.sleep(5)

    except KeyboardInterrupt:
        logger.info("👋 User interrupted")
    except Exception as e:
        logger.error(f"❌ STEP 3 FAILED: {e}")
        import traceback
        traceback.print_exc()
    finally:
        await browser.close()
        logger.info("🏁 STEP 3 FINISHED")

if __name__ == "__main__":
    asyncio.run(main())
