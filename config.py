import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # Auto-Doc URLs
    BASE_URL = "https://www.auto-doc.fr"
    
    # Nodriver settings (using your working configuration)
    HEADLESS = False  # Keep False for CloudFlare bypass
    BROWSER_ARGS = [
        "--disable-blink-features=AutomationControlled",
    ]
    
    # Scraping settings
    MAX_PLATES = 1000
    BATCH_SIZE = 10
    REQUEST_DELAY = 1.5  # seconds between requests
    CLOUDFLARE_WAIT = 10  # seconds to wait for CloudFlare
    
    # Output files
    OUTPUT_FILE = "vehicles_found.json"
    PLATES_FILE = "plates_to_scrape.txt"
    LOG_FILE = "scraper.log"
    
    # Plate generation (French format: AB-123-CD)
    LETTERS = "ABCDEFGHJKLMNPQRSTVWXYZ"  # Excludes I, O, U
    DIGITS = "0123456789"
    
    # Anti-detection
    RANDOM_DELAY_MIN = 0.5
    RANDOM_DELAY_MAX = 2.5

config = Config()