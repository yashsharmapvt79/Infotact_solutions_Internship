import requests
from bs4 import BeautifulSoup
import smtplib
import schedule
import time
import os
import csv
import sys
from datetime import datetime
from dotenv import load_dotenv

# Load configuration from .env
load_dotenv()
EMAIL_ADDRESS = os.getenv("EMAIL_ADDRESS")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD")
PRICE_THRESHOLD = os.getenv("PRICE_THRESHOLD")
PRODUCT_URL = os.getenv("PRODUCT_URL")

if not PRODUCT_URL:
    raise ValueError("PRODUCT_URL not set in .env file")
if PRICE_THRESHOLD is None:
    raise ValueError("PRICE_THRESHOLD not set in .env file")
try:
    PRICE_THRESHOLD = float(PRICE_THRESHOLD)
except ValueError:
    raise ValueError("PRICE_THRESHOLD must be a number")

def fetch_product_data(url):
    headers = {
        # slightly fuller header helps with ecommerce sites
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                      "(KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
        "Accept-Language": "en-IN,en;q=0.9"
    }
    try:
        resp = requests.get(url, headers=headers, timeout=15)
        resp.raise_for_status()
    except requests.exceptions.RequestException as e:
        print(f"❌ Network error: {e}")
        return None, None

    soup = BeautifulSoup(resp.text, "html.parser")

    try:
        title_tag = soup.find("span", {"id": "productTitle"})
        if not title_tag:
            raise AttributeError("productTitle not found")
        title = title_tag.get_text(strip=True)

        # Try multiple price patterns (Amazon varies these)
        price_tag = (
            soup.find("span", {"id": "priceblock_ourprice"}) or
            soup.find("span", {"id": "priceblock_dealprice"}) or
            soup.find("span", {"class": "a-price-whole"}) or
            soup.select_one("span.a-price > span.a-offscreen")
        )
        if not price_tag:
            raise AttributeError("Price element not found")

        price_text = price_tag.get_text(strip=True)
        # normalize ₹ and commas
        digits = "".join(ch for ch in price_text if ch.isdigit() or ch == ".")
        if not digits:
            raise AttributeError(f"Could not parse price from '{price_text}'")
        price = float(digits)
        return title, price
    except AttributeError as e:
        print(f"❌ Parsing error: {e}")
        return None, None

def send_email(title, price, url):
    subject = f"Price Drop Alert: {title}"
    body = f"The price has dropped to ₹{price}!\n\nLink: {url}"
    message = f"Subject: {subject}\n\n{body}"

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
            server.sendmail(EMAIL_ADDRESS, EMAIL_ADDRESS, message)
        print("✅ Email alert sent")
    except Exception as e:
        print(f"❌ Email error: {e}")

def save_to_csv(title, price, url, path="product_prices.csv"):
    file_exists = os.path.isfile(path)
    try:
        with open(path, "a", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["Timestamp", "Title", "Price", "URL"])
            if not file_exists:
                writer.writeheader()
            writer.writerow({
                "Timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "Title": title,
                "Price": price,
                "URL": url
            })
        print(f"📊 Saved to {path}")
    except Exception as e:
        print(f"❌ CSV error: {e}")

def job():
    print(f"\n⏳ [{datetime.now().strftime('%H:%M:%S')}] Fetching product data...")
    title, price = fetch_product_data(PRODUCT_URL)
    if title and price:
        print(f"➡ {title}\n💰 Current price: ₹{price}")
        save_to_csv(title, price, PRODUCT_URL)
        if price <= PRICE_THRESHOLD:
            print(f"🔔 Price ≤ threshold ({PRICE_THRESHOLD}). Sending alert…")
            send_email(title, price, PRODUCT_URL)
        else:
            print(f"ℹ Threshold is ₹{PRICE_THRESHOLD}. No alert.")
    else:
        print("⚠ Skipping this run due to errors.")

def main():
    run_once = "--once" in sys.argv  # Option 1: run and exit
    debug_every_min = os.getenv("DEBUG_EVERY_MINUTES")  # Optional: set e.g. 1 during testing

    if run_once:
        job()
        return

    # Schedules
    schedule.every().day.at("09:00").do(job)  # normal daily run
    if debug_every_min:
        try:
            mins = int(debug_every_min)
            schedule.every(mins).minutes.do(job)
            print(f"🧪 Debug schedule enabled: every {mins} minute(s)")
        except ValueError:
            print("⚠ DEBUG_EVERY_MINUTES must be an integer (skipping debug schedule)")

    # Option 2: also run immediately once at startup
    job()

    # Show next run time
    try:
        print(f"🗓 Next scheduled run: {schedule.next_run()}")
    except Exception:
        pass

    print("🚀 Price Tracker running. Press Ctrl+C to stop.")
    try:
        while True:
            schedule.run_pending()
            time.sleep(5)
    except KeyboardInterrupt:
        print("\n👋 Exiting gracefully.")

if __name__ == "__main__":
    main()
