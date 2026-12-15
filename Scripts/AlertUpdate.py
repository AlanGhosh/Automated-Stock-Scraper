import pandas as pd
import requests
import os
import time
import csv

def fetch_fresh_prices(tickers):
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36'
    }
    
    price_map = {}
    
    with requests.Session() as session:
        for ticker in tickers:
            if pd.isna(ticker) or not str(ticker).strip():
                continue
                
            ticker_clean = str(ticker).strip().upper()
            
            try:
                chart_url = f"https://query2.finance.yahoo.com/v8/finance/chart/{ticker_clean}?range=1d&interval=1m"
                resp = session.get(chart_url, headers=headers, timeout=5)
                
                if resp.status_code == 200:
                    res = resp.json().get('chart', {}).get('result', [{}])[0]
                    meta = res.get('meta', {})
                    price = meta.get('regularMarketPrice')
                    
                    if price is not None:
                        price_map[ticker_clean] = price
            except Exception:
                pass
                
            time.sleep(0.2)
                
    return price_map

def update_alerts(csv_path):
    if not os.path.exists(csv_path):
        print(f"Error: {csv_path} not found.")
        return

    updated_rows = []
    fieldnames = []
    tickers_to_fetch = set()

    # 1. READ the existing CSV into memory and gather tickers
    try:
        with open(csv_path, mode='r', newline='', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            
            # Save the headers exactly as they appear
            if reader.fieldnames:
                fieldnames = reader.fieldnames
            else:
                return # File is completely empty
                
            if 'Ticker' not in fieldnames or 'Current Price' not in fieldnames:
                print("Error: 'Ticker' or 'Current Price' column missing in CSV.")
                return

            for row in reader:
                ticker = row.get('Ticker')
                if ticker and str(ticker).strip():
                    tickers_to_fetch.add(str(ticker).strip().upper())
                updated_rows.append(row)
                
    except Exception as e:
        print(f"Error reading Alerts.csv: {e}")
        return

    if not tickers_to_fetch:
        return

    # 2. FETCH the fresh prices via Yahoo Finance API
    fresh_prices = fetch_fresh_prices(tickers_to_fetch)

    # 3. UPDATE the rows in memory with the new prices
    updated_count = 0
    for row in updated_rows:
        ticker = row.get('Ticker')
        if ticker:
            tk_clean = str(ticker).strip().upper()
            if tk_clean in fresh_prices:
                row['Current Price'] = fresh_prices[tk_clean]
                updated_count += 1

    # 4. WRITE the updated data back, overwriting the old CSV
    if updated_rows and fieldnames:
        try:
            with open(csv_path, mode='w', newline='', encoding='utf-8-sig') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(updated_rows)
        except Exception as e:
            print(f"Error saving to Alerts.csv: {e}")