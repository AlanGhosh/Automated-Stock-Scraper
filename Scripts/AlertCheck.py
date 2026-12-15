import csv
import os
from Notify import send_phone_notification

def check_price_alerts(csv_path):
    """
    Opens the stock CSV file, dynamically locates columns based on header text,
    and flags stock prices based on the direction specified in the 'Target' column.
    """
    if not os.path.exists(csv_path):
        return False

    try:
        with open(csv_path, mode='r', newline='', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            
            if not reader.fieldnames:
                return False

            # 1. Scan headers and clean the text to make it case/space insensitive
            key_map = {}
            for field in reader.fieldnames:
                if field:
                    clean_field = str(field).strip().lower()
                    if clean_field in ["ticker", "current price", "target price", "target"]:
                        key_map[clean_field] = field
                        
            # Safety Catch: If CSV doesn't have all required headers, exit quietly
            if not all(k in key_map for k in ["ticker", "current price", "target price", "target"]):
                return False
                
            # 2. Loop through the rows in the CSV
            for row in reader:
                ticker = row.get(key_map["ticker"])
                current_price = row.get(key_map["current price"])
                target_price = row.get(key_map["target price"])
                target_direction = row.get(key_map["target"])
                
                # Skip row if any crucial data is missing or totally blank
                if not ticker or not current_price or not target_price or not target_direction:
                    continue
                    
                try:
                    curr = float(current_price)
                    target = float(target_price)
                    
                    # Standardize the direction text to avoid case/space issues
                    direction = str(target_direction).strip().lower()
                    
                    # Flag to check if an alert logic match occurs
                    is_triggered = False
                    
                    if direction == "lower than" and curr < target:
                        is_triggered = True
                    elif direction == "higher than" and curr > target:
                        is_triggered = True
                    
                    # If conditions are met, format the clean message and transmit
                    if is_triggered:
                        alert_message = (
                            f"Ticker: {ticker}\n"
                            f"Price Target: ${target:.2f}\n"
                            f"Current Price: ${curr:.2f}"
                        )
                        send_phone_notification(alert_message)
                        
                except ValueError:
                    # Silently skip formatting mismatches or numeric parsing faults
                    continue
                    
        return True
    except Exception:
        return False