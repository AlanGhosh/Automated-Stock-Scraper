import csv
import os
import pandas as pd

def update(info_path, ratings_path, new_stocks):
    """
    Appends new tickers to Info.csv and Ratings.csv with default values.
    """
    if not new_stocks:
        print("No new discovery stocks to add.")
        return

    # 1. Update Info.csv
    if info_path and os.path.exists(info_path):
        with open(info_path, mode='a', newline='', encoding='utf-8-sig') as f:
            writer = csv.writer(f)
            for ticker in new_stocks:
                writer.writerow([ticker, "", "", "", ""])

    # 2. Update Ratings.csv
    if ratings_path and os.path.exists(ratings_path):
        with open(ratings_path, mode='a', newline='', encoding='utf-8-sig') as f:
            writer = csv.writer(f)
            for ticker in new_stocks:
                writer.writerow([ticker, ""])
        print(f"Added {len(new_stocks)} stocks to Ratings.csv")


def extract_loser_list(datadump_path, deep_path):
    """
    Extracts new loser instances from DataDump and appends them to deep_path 
    without overwriting existing rows, custom columns, or creating duplicates.
    """
    if not os.path.exists(datadump_path):
        print(f"Error: {datadump_path} not found.")
        return

    try:
        df = pd.read_csv(datadump_path, encoding='utf-8-sig')
    except Exception as e:
        print(f"Error reading {datadump_path}: {e}")
        return

    # Filter for rows where 'Source' indicates a loser stock
    losers_df = df[df['Source'].str.contains('Loser', case=False, na=False)].copy()
    
    if losers_df.empty:
        print("No loser stocks found in DataDump.")
        return

    if not {'Ticker', 'Entry_Date'}.issubset(losers_df.columns):
        print("Error: Required columns 'Ticker' or 'Entry_Date' missing from DataDump.")
        return

    if 'Source' not in losers_df.columns:
        losers_df['Source'] = 'Biggest Losers'

    # Clean and standardize incoming data
    incoming = losers_df[['Ticker', 'Entry_Date', 'Source']].copy()
    incoming['Ticker'] = incoming['Ticker'].astype(str).str.strip().str.upper()
    # Normalize dates to YYYY-MM-DD so formatting variations never cause false duplicates
    incoming['Entry_Date'] = pd.to_datetime(incoming['Entry_Date'], errors='coerce').dt.strftime('%Y-%m-%d')
    incoming['Source'] = incoming['Source'].astype(str).str.strip()
    incoming = incoming.dropna(subset=['Ticker', 'Entry_Date']).drop_duplicates(subset=['Ticker', 'Entry_Date'])

    # Ensure output directory exists
    os.makedirs(os.path.dirname(deep_path), exist_ok=True)

    # If the deep CSV already exists, check against it
    if os.path.exists(deep_path):
        try:
            existing_df = pd.read_csv(deep_path, encoding='utf-8-sig')
            
            # Clean existing dataframe columns for an accurate comparison
            existing_df['Ticker'] = existing_df['Ticker'].astype(str).str.strip().str.upper()
            existing_df['Entry_Date'] = pd.to_datetime(existing_df['Entry_Date'], errors='coerce').dt.strftime('%Y-%m-%d')
            if 'Source' not in existing_df.columns:
                existing_df['Source'] = 'Biggest Losers'
            existing_df['Source'] = existing_df['Source'].astype(str).str.strip()
            
            # Create a set of existing unique keys (Ticker + Entry_Date)
            existing_keys = set(zip(existing_df['Ticker'], existing_df['Entry_Date']))

            # Filter incoming rows to keep only those NOT already present in the deep CSV
            truly_new_mask = ~incoming.apply(lambda row: (row['Ticker'], row['Entry_Date']) in existing_keys, axis=1)
            truly_new = incoming[truly_new_mask]

            if truly_new.empty:
                print("No new loser instances to add. Deep CSV is already up to date.")
                return

            # Append only the genuinely missing rows while keeping all custom columns/data intact
            final_df = pd.concat([existing_df, truly_new], ignore_index=True)
            final_df.to_csv(deep_path, index=False, encoding='utf-8-sig')
            print(f"Success: Added {len(truly_new)} missing loser instances to {deep_path}. Existing data preserved.")

        except Exception as e:
            print(f"Error updating existing deep CSV: {e}")
    else:
        # Create fresh if it doesn't exist yet
        incoming.to_csv(deep_path, index=False, encoding='utf-8-sig')
        print(f"Success: Created deep CSV at {deep_path} with {len(incoming)} instances.")