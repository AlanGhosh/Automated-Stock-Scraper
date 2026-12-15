import pandas as pd
import requests
import os
import time
import re

def get_yahoo_session_info():
    """Initializes a session and retrieves a crumb token."""
    session = requests.Session()
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8',
    }
    try:
        response = session.get("https://finance.yahoo.com/quote/AAPL", headers=headers, timeout=10)
        match = re.search(r'"crumb":"(.*?)"', response.text)
        crumb = match.group(1).encode().decode('unicode-escape') if match else None
        return session, crumb
    except Exception:
        return session, None

def get_yahoo_data(ticker, session, crumb):
    """Fetches fundamental info and the 'birth' date using authenticated API calls."""
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    }
    
    data = {'Name': None, 'Sector': None, 'Industry': None, 'Birth': None}
    
    try:
        # 1. Fetch Fundamentals (Name, Sector, Industry)
        fundamental_url = f"https://query2.finance.yahoo.com/v10/finance/quoteSummary/{ticker}?modules=assetProfile,quoteType,price"
        if crumb:
            fundamental_url += f"&crumb={crumb}"
            
        resp = session.get(fundamental_url, headers=headers, timeout=10)
        if resp.status_code == 200:
            json_data = resp.json().get('quoteSummary', {}).get('result', [{}])[0]
            profile = json_data.get('assetProfile', {})
            q_type = json_data.get('quoteType', {})
            price = json_data.get('price', {})

            data['Name'] = price.get('shortName') or q_type.get('longName')
            data['Sector'] = profile.get('sector') or q_type.get('quoteType') 
            data['Industry'] = profile.get('industry')

        # 2. Fetch Birth Date (Earliest Historical Point)
        chart_url = f"https://query2.finance.yahoo.com/v8/finance/chart/{ticker}?range=99y&interval=1mo"
        resp_chart = session.get(chart_url, headers=headers, timeout=10)
        if resp_chart.status_code == 200:
            timestamps = resp_chart.json().get('chart', {}).get('result', [{}])[0].get('timestamp', [])
            if timestamps:
                data['Birth'] = time.strftime('%Y-%m-%d', time.gmtime(timestamps[0]))

    except Exception:
        pass
        
    return data

def update(info_path):
    if not os.path.exists(info_path):
        print(f"Error: {info_path} not found.")
        return

    df = pd.read_csv(info_path, encoding='utf-8-sig')
    
    # Cast target columns to avoid pandas dtype warnings
    for col in ['Name', 'Sector', 'Industry', 'Birth']:
        if col in df.columns:
            df[col] = df[col].astype(object)

    print(f"Loaded {len(df)} tickers from CSV. Initializing session...")
    session, crumb = get_yahoo_session_info()
    
    updated_count = 0
    
    # Iterates through the entire dataframe without a subset constraint
    for index, row in df.iterrows():
        ticker_symbol = str(row['Ticker']).strip()
        
        missing_name = pd.isna(row['Name'])
        missing_sector = pd.isna(row['Sector'])
        missing_industry = pd.isna(row['Industry'])
        missing_birth = pd.isna(row['Birth'])
        
        if missing_name or missing_sector or missing_industry or missing_birth:
            new_info = get_yahoo_data(ticker_symbol, session, crumb)
            
            if missing_name and new_info['Name']: df.at[index, 'Name'] = new_info['Name']
            if missing_sector and new_info['Sector']: df.at[index, 'Sector'] = new_info['Sector']
            if missing_industry and new_info['Industry']: df.at[index, 'Industry'] = new_info['Industry']
            if missing_birth and new_info['Birth']: df.at[index, 'Birth'] = new_info['Birth']
            
            updated_count += 1
            time.sleep(0.1) 

    if updated_count > 0:
        try:
            df.to_csv(info_path, index=False, encoding='utf-8-sig')
            print(f"Success! Processed data updates complete. {updated_count} tickers modified and saved to {info_path}.")
        except Exception as e:
            print(f"Error saving CSV file: {e}")
    else:
        print("No new updates were needed; CSV was not rewritten.")