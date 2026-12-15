import pandas as pd
import yfinance as yf
from yfinance import EquityQuery
import time

def get_yahoo_market_lists():
    # Restored the 6 streamlined lists you requested!
    custom_queries = {
        "Most Active": EquityQuery('and', [
            EquityQuery('eq', ['region', 'us']),
            EquityQuery('gt', ['avgdailyvol3m', 5000000])
        ]),
        "Day Gainers": EquityQuery('and', [
            EquityQuery('eq', ['region', 'us']),
            EquityQuery('gt', ['percentchange', 3])
        ]),
        "Day Losers": EquityQuery('and', [
            EquityQuery('eq', ['region', 'us']),
            EquityQuery('lt', ['percentchange', -3])
        ]),
        "Trending": EquityQuery('and', [
            EquityQuery('eq', ['region', 'us']),
            EquityQuery('gt', ['percentchange', 2]),
            EquityQuery('gt', ['avgdailyvol3m', 1000000])
        ]),
        "Small Cap": EquityQuery('and', [
            EquityQuery('eq', ['region', 'us']),
            EquityQuery('lt', ['intradaymarketcap', 2000000000]),
            EquityQuery('gt', ['intradaymarketcap', 300000000])
        ]),
        "Unusual Volume": EquityQuery('and', [
            EquityQuery('eq', ['region', 'us']),
            EquityQuery('gt', ['avgdailyvol3m', 100000])
        ])
    }

    all_stocks = [] # Will hold raw dictionaries before deduplication
    
    for label, query_logic in custom_queries.items():
        offset = 0
        size = 250
        seen_in_source = set()
        
        while True:
            try:
                # Query the backend database directly
                response = yf.screen(query_logic, offset=offset, size=size)
                
                if not isinstance(response, dict) or 'quotes' not in response:
                    break
                    
                quotes = response['quotes']
                if not quotes:
                    break 
                    
                page_symbols = [q['symbol'] for q in quotes if 'symbol' in q]
                if not page_symbols:
                    break
                    
                new_found = 0
                for sym in page_symbols:
                    # Exclude weird warrants/options (symbols with '=' or '^') 
                    if isinstance(sym, str) and not any(char in sym for char in ["=", "^", "-"]):
                        if sym not in seen_in_source:
                            seen_in_source.add(sym)
                            all_stocks.append({'Ticker': sym, 'Source': label})
                            new_found += 1
                            
                if new_found == 0:
                    break 
                    
                offset += len(page_symbols)
                
                if offset >= 10000:
                    break # Hard limit to prevent infinite loops
                    
                time.sleep(0.2) # Gentle pacing
                
            except Exception:
                break
                
    # Process and deduplicate the data
    if all_stocks:
        df = pd.DataFrame(all_stocks)
        
        # Drop duplicates: If a stock is in multiple lists, keep the first one it appeared in
        unique_df = df.drop_duplicates(subset=['Ticker'], keep='first')
        
        # Calculate the final counts for your summary printout
        final_counts = unique_df['Source'].value_counts().to_dict()
        
        # Build your custom summary line dynamically
        summary_parts = [f"{final_counts.get(label, 0)} from {label}" for label in custom_queries.keys()]
        summary_line = "scraped " + ", ".join(summary_parts)
        print(summary_line)
        
        final_array = unique_df[['Ticker', 'Source']].to_dict('records')
        return final_array
        
    else:
        print("scraped 0 stocks overall.")
        return []

# --- Example of how to use it in your code ---
if __name__ == "__main__":
    my_compiled_data = get_yahoo_market_lists()
    
    # Optional: peek at the first 5 results to verify the 2-column structure
    print("\nArray Preview:")
    print(my_compiled_data[:5])