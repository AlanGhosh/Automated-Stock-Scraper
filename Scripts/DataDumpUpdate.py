import pandas as pd
import requests
from datetime import datetime, timedelta
import os
import time
import re

def get_yahoo_session_info():
    """
    Initializes a session and retrieves a crumb token from Yahoo Finance.
    """
    session = requests.Session()
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8',
    }
    
    try:
        # 1. Visit a high-traffic page to set the 'B' cookie
        response = session.get("https://finance.yahoo.com/quote/AAPL", headers=headers, timeout=10)
        
        # 2. Extract the crumb from the page source
        # In 2026, Yahoo usually hides this in the window.history or context objects
        content = response.text
        match = re.search(r'"crumb":"(.*?)"', content)
        
        crumb = None
        if match:
            crumb = match.group(1).encode().decode('unicode-escape')
            print(f"Session Initialized. Crumb acquired.")
        else:
            print("Warning: Could not find crumb. Proceeding without it (may cause 401).")
            
        return session, crumb
    except Exception as e:
        print(f"Session initialization failed: {e}")
        return session, None

def get_dump_data(ticker, session, crumb):
    """
    Fetches financial and recommendation data using the session and crumb.
    """
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36',
        'Referer': f'https://finance.yahoo.com/quote/{ticker}',
        'Origin': 'https://finance.yahoo.com'
    }
    
    # Construct URL with crumb
    url = f"https://query2.finance.yahoo.com/v10/finance/quoteSummary/{ticker}?modules=financialData,recommendationTrend"
    if crumb:
        url += f"&crumb={crumb}"
    
    data = {
        'Current_Price': None, 'Target_Low': None, 'Target_Avg': None, 'Target_High': None,
        'Strong_Buy': 0, 'Buy': 0, 'Hold': 0, 'Underperform': 0, 'Sell': 0
    }
    
    try:
        resp = session.get(url, headers=headers, timeout=10)
        
        if resp.status_code == 200:
            json_resp = resp.json()
            result_list = json_resp.get('quoteSummary', {}).get('result')
            
            if result_list:
                result = result_list[0]
                
                # Financial Data extraction
                fin_data = result.get('financialData', {})
                def get_raw(field):
                    val = fin_data.get(field)
                    return val.get('raw') if isinstance(val, dict) else None

                data['Current_Price'] = get_raw('currentPrice')
                data['Target_Low'] = get_raw('targetLowPrice')
                data['Target_Avg'] = get_raw('targetMeanPrice')
                data['Target_High'] = get_raw('targetHighPrice')
                
                # Recommendation Trend extraction
                trends = result.get('recommendationTrend', {}).get('trend', [])
                if trends:
                    latest = trends[0]
                    data['Strong_Buy'] = latest.get('strongBuy', 0)
                    data['Buy'] = latest.get('buy', 0)
                    data['Hold'] = latest.get('hold', 0)
                    data['Underperform'] = latest.get('sell', 0)
                    data['Sell'] = latest.get('strongSell', 0)
        else:
            print(f"Error: {ticker} returned status {resp.status_code}")
                
    except Exception as e:
        print(f"Request failed for {ticker}: {e}")
        
    return data

def update(daily_stocks, dump_path):
    new_rows = []
    yesterday = (datetime.now() - timedelta(days=1)).strftime('%m/%d/%Y')

    # Step 1: Set up session and crumb
    session, crumb = get_yahoo_session_info()
    
    print(f"Processing {len(daily_stocks)} tickers...")

    for item in daily_stocks:
        ticker = item['Ticker']
        source = item['Source']
        
        enriched = get_dump_data(ticker, session, crumb)
        
        row = {
            'Ticker': ticker,
            'Entry_Date': yesterday,
            'Source': source,
            'Current_Price': enriched['Current_Price'],
            'Target_Low': enriched['Target_Low'],
            'Target_Avg': enriched['Target_Avg'],
            'Target_High': enriched['Target_High'],
            'Strong_Buy': enriched['Strong_Buy'],
            'Buy': enriched['Buy'],
            'Hold': enriched['Hold'],
            'Underperform': enriched['Underperform'],
            'Sell': enriched['Sell']
        }
        
        new_rows.append(row)
        price_display = enriched['Current_Price'] if enriched['Current_Price'] else "MISSING"
        #print(f"Fetched: {ticker} | Price: {price_display}")
        
        # Ethical delay to avoid IP blocking
        time.sleep(0.1)

    # Step 2: Save and Handle FutureWarning
    if new_rows:
        df_new = pd.DataFrame(new_rows)
        
        if os.path.exists(dump_path):
            df_existing = pd.read_csv(dump_path)
            
            if not df_existing.empty:
                # Filter out all-NA columns from df_new to satisfy the Future Warning requirements
                df_new = df_new.dropna(axis=1, how='all')
                df_final = pd.concat([df_existing, df_new]).drop_duplicates(
                    subset=['Ticker', 'Entry_Date', 'Source'], keep='first'
                )
                df_final.to_csv(dump_path, index=False)
            else:
                df_new.to_csv(dump_path, index=False)
        else:
            df_new.to_csv(dump_path, index=False)
            
        print(f"Success: DataDump updated with {len(new_rows)} entries.")