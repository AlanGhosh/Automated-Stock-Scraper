import pandas as pd
import numpy as np
import requests
import os
import time
import re

def get_performance_metrics(close_prices, days):
    """Calculates Gain % and R2 for a given number of trading days."""
    if len(close_prices) < days:
        return None, None
    data = close_prices[-days:]
    if len(data) < 2: return None, None
    
    start_price, end_price = data[0], data[-1]
    gain = ((end_price - start_price) / start_price * 100) if start_price != 0 else 0
    
    y = np.array(data)
    x = np.arange(len(y))
    slope, intercept = np.polyfit(x, y, 1)
    predict = slope * x + intercept
    y_mean = np.mean(y)
    ss_res = np.sum((y - predict) ** 2)
    ss_tot = np.sum((y - y_mean) ** 2)
    r2 = 1 - (ss_res / ss_tot) if ss_tot != 0 else 0
    return gain, r2

def get_weekly_win_ratio(close_prices, days):
    """Calculates the decimal ratio of 5-day trading weeks with a positive gain."""
    if len(close_prices) < days:
        return None
    data = close_prices[-days:]
    
    total_weeks = len(data) // 5
    if total_weeks == 0: 
        return None
        
    positive_weeks = 0
    for w in range(total_weeks):
        # Chunk backwards to ensure the most recent days form the most recent week
        week_data = data[len(data) - (w + 1) * 5 : len(data) - w * 5]
        
        # A positive week means the 5th day's close is higher than the 1st day's close
        if len(week_data) > 1 and week_data[-1] > week_data[0]:
            positive_weeks += 1
            
    return round(positive_weeks / total_weeks, 4)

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
        if crumb: print("Session Initialized. Crumb acquired.")
        return session, crumb
    except Exception as e:
        print(f"Session failed: {e}")
        return session, None

def generate(info_path, report_path, error_path):
    report_rows = []
    error_rows = []
    periods = {'3W': 15, '1M': 21, '3M': 63, '6M': 126, '1Y': 252}

    # 1. Read the CSV to get the list of tickers
    if not os.path.exists(info_path):
        print(f"Error: {info_path} not found.")
        return

    try:
        df_info = pd.read_csv(info_path, encoding='utf-8-sig')
        if 'Ticker' not in df_info.columns:
            print("Error: 'Ticker' column not found in info CSV.")
            return
            
        # Extract valid tickers into a clean list
        tickers_to_process = df_info['Ticker'].dropna().astype(str).str.strip().tolist()
    except Exception as e:
        print(f"Error reading {info_path}: {e}")
        return

    session, crumb = get_yahoo_session_info()
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/124.0.0.0 Safari/537.36'}

    print(f"Generating Daily Report for {len(tickers_to_process)} tickers...")

    # 2. Iterate directly over the ticker strings
    for ticker in tickers_to_process:
        
        try:
            # 1. Fetch History
            chart_url = f"https://query2.finance.yahoo.com/v8/finance/chart/{ticker}?range=2y&interval=1d"
            c_resp = session.get(chart_url, headers=headers, timeout=10)
            hist_data, chart_price = [], None
            if c_resp.status_code == 200:
                res = c_resp.json().get('chart', {}).get('result', [{}])[0]
                hist_data = [p for p in res.get('indicators', {}).get('quote', [{}])[0].get('close', []) if p is not None]
                chart_price = res.get('meta', {}).get('regularMarketPrice')

            # 2. Fetch Analyst Targets & Trends
            summ_url = f"https://query2.finance.yahoo.com/v10/finance/quoteSummary/{ticker}?modules=financialData,recommendationTrend"
            if crumb: summ_url += f"&crumb={crumb}"
            
            s_resp = session.get(summ_url, headers=headers, timeout=10)
            fin_data, rec_trend = {}, {}
            if s_resp.status_code == 200:
                s_res = s_resp.json().get('quoteSummary', {}).get('result', [{}])[0]
                fin_data = s_res.get('financialData', {})
                trends = s_res.get('recommendationTrend', {}).get('trend', [])
                if trends: rec_trend = trends[0]

            # 3. Fetch Quote Fallback
            quote_url = f"https://query2.finance.yahoo.com/v7/finance/quote?symbols={ticker}"
            q_resp = session.get(quote_url, headers=headers, timeout=10)
            v7_data = {}
            if q_resp.status_code == 200:
                v7_data = q_resp.json().get('quoteResponse', {}).get('result', [{}])[0]

            # Data Consolidation
            def get_val(d, key): return d.get(key, {}).get('raw') if isinstance(d.get(key), dict) else d.get(key)

            curr_price = get_val(fin_data, 'currentPrice') or v7_data.get('regularMarketPrice') or chart_price

            # FIX: Track missing prices AND skip processing this ticker further
            if curr_price is None:
                error_rows.append({'Ticker': ticker, 'Error': 'Price Missing', 'Timestamp': time.strftime("%Y-%m-%d %H:%M:%S")})
                continue # Skip to the next ticker so we don't save broken data to the main report
            
            t_low = get_val(fin_data, 'targetLowPrice') or v7_data.get('targetPriceLow')
            t_avg = get_val(fin_data, 'targetMeanPrice') or v7_data.get('targetPriceMean')
            t_high = get_val(fin_data, 'targetHighPrice') or v7_data.get('targetPriceHigh')

            row = {'Ticker': ticker, 'Current_Price': curr_price}
            
            for label, days in periods.items():
                gain, r2 = get_performance_metrics(hist_data, days)
                pos_week_ratio = get_weekly_win_ratio(hist_data, days)
                
                row[f'{label}_Gain%'] = gain
                row[f'{label}_R2'] = r2
                row[f'{label}_PosWeekRatio'] = pos_week_ratio

            row.update({
                'Target_Low': t_low, 'Target_Avg': t_avg, 'Target_High': t_high,
                'Strong_Buy': rec_trend.get('strongBuy', 0),
                'Buy': rec_trend.get('buy', 0),
                'Hold': rec_trend.get('hold', 0),
                'Underperform': rec_trend.get('sell', 0),
                'Sell': rec_trend.get('strongSell', 0),
                'Low/Curr': t_low / curr_price if t_low else None,
                'Average/Curr': t_avg / curr_price if t_avg else None,
                'High/Curr': t_high / curr_price if t_high else None
            })
            
            report_rows.append(row)
            time.sleep(0.1)

        except Exception as e:
            print(f"Error on {ticker}: {e}")
            error_rows.append({'Ticker': ticker, 'Error': str(e), 'Timestamp': time.strftime("%Y-%m-%d")})

    # ==========================================
    # 1. Save Main Results (OVERWRITES previous file)
    # ==========================================
    if report_rows:
        df = pd.DataFrame(report_rows)
        cols = ['Ticker', 
                '3W_Gain%', '3W_R2', '3W_PosWeekRatio',
                '1M_Gain%', '1M_R2', '1M_PosWeekRatio',
                '3M_Gain%', '3M_R2', '3M_PosWeekRatio',
                '6M_Gain%', '6M_R2', '6M_PosWeekRatio', 
                '1Y_Gain%', '1Y_R2', '1Y_PosWeekRatio', 
                'Target_Low', 'Target_Avg',
                'Target_High', 'Current_Price', 'Strong_Buy', 'Buy', 'Hold', 
                'Underperform', 'Sell', 'Low/Curr', 'Average/Curr', 'High/Curr']
        df = df.reindex(columns=cols)
        
        # By not defining a 'mode', pandas defaults to 'w' (write), which overwrites the file.
        df.to_csv(report_path, index=False)
        print(f"Success: Saved {len(df)} rows to new report at {report_path}")

    # ==========================================
    # 2. Save Errors (APPENDS to previous file)
    # ==========================================
    if error_rows:
        err_df = pd.DataFrame(error_rows)
        error_exists = os.path.isfile(error_path)
        
        # mode='a' appends data. header=not error_exists ensures headers only print the first time.
        err_df.to_csv(error_path, mode='a', index=False, header=not error_exists)
        print(f"Logged {len(err_df)} missing items to {error_path}")