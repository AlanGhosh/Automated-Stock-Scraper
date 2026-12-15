import csv

def compile_daily_list(yahoo_data, local_csv_path):
    """
    Reads local stock data directly from CSV, compares it against Yahoo data, 
    and returns a list of completely new tickers not found locally.
    """
    local_tickers = set()
    
    # 1. Read local CSV to build a fast-lookup set of existing tickers
    if not local_csv_path:
        print("Warning: No path provided for local data.")
    else:
        try:
            with open(local_csv_path, mode='r', newline='', encoding='utf-8-sig') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    ticker = row.get('Ticker')
                    if ticker:
                        local_tickers.add(ticker.strip().upper())
        except FileNotFoundError:
            print(f"Error: File not found at {local_csv_path}")
        except Exception as e:
            print(f"An unexpected error occurred reading local data: {e}")

    # 2. Process Yahoo data against the local set
    new_stocks = []
    
    for ticker, category in yahoo_data:
        ticker_upper = str(ticker).strip().upper()
        
        # Filter for completely new discoveries (and prevent duplicates)
        if ticker_upper not in local_tickers and ticker_upper not in new_stocks:
            new_stocks.append(ticker_upper)
            
    return new_stocks