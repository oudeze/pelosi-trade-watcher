import requests
import schedule
import time
import smtplib
import os
from datetime import datetime
from email.message import EmailMessage

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # python-dotenv is optional

# Configs
API_KEY = os.getenv('FINNHUB_API_KEY')
EMAIL_ADDRESS = os.getenv('EMAIL_ADDRESS')
EMAIL_PASSWORD = os.getenv('EMAIL_PASSWORD')
EMAIL_RECEIVER = os.getenv('EMAIL_RECEIVER')

if not all([API_KEY, EMAIL_ADDRESS, EMAIL_PASSWORD, EMAIL_RECEIVER]):
    raise ValueError(
        "Missing required environment variables. "
        "Please set: FINNHUB_API_KEY, EMAIL_ADDRESS, EMAIL_PASSWORD, EMAIL_RECEIVER"
    )

# Track seen trades
seen_trades = set()

def send_email(body):
    msg = EmailMessage()
    msg['From'] = EMAIL_ADDRESS
    msg['To'] = EMAIL_RECEIVER
    msg['Subject'] = ""
    msg.set_content(body[:160]) 

    try:
        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
            smtp.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
            smtp.send_message(msg)
        print(f"[{datetime.now()}] Text alert sent!")
    except Exception as e:
        print(f"Error sending text: {e}")

def check_pelosi_trades():
    print(f"[{datetime.now()}] Checking Pelosi trades...")

    url = 'https://finnhub.io/api/v1/stock/congressional-trading'
    params = {
        'from': '2024-12-01',
        'to': datetime.today().strftime('%Y-%m-%d'),
        'token': API_KEY
    }

    response = requests.get(url, params=params)

    if response.status_code != 200:
        print(f"Error fetching data: {response.status_code}")
        return

    try:
        trades = response.json()
        pelosi_trades = [
            t for t in trades if 'Pelosi' in t.get('name', '')
        ]

        new_trades = []
        for trade in pelosi_trades:
            key = (trade['transactionDate'], trade['ticker'], trade['transactionType'])
            if key not in seen_trades:
                seen_trades.add(key)
                new_trades.append(trade)

        for trade in new_trades:
            body = (f"{trade['name']} {trade['transactionType']} {trade['ticker']} "
                    f"(${trade['amount']}) on {trade['transactionDate']}")
            send_email(body)

        if not new_trades:
            print("No new Pelosi trades found.")
    except Exception as e:
        print(f"Error parsing response: {e}")

# Scheduler
check_pelosi_trades()
schedule.every(1).hours.do(check_pelosi_trades)

print("Watching Pelosi trades via Finnhub...")
while True:
    schedule.run_pending()
    time.sleep(1)

