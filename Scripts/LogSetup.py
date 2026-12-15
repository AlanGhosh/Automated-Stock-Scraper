import sys
import logging
import datetime
import re
import os
import time
import traceback
from collections import Counter

# Global containers & timing markers
error_counts = Counter()
script_start_time = None
process_metrics = {"proc": 0, "mod": 0, "sync": "Pending"}

def start_timer():
    """Starts the global stopwatch when the program boots."""
    global script_start_time
    script_start_time = time.time()

def set_metrics(proc=None, mod=None, sync=None):
    """Allows individual scripts to log execution counts or sync status."""
    if proc is not None: process_metrics["proc"] = proc
    if mod is not None: process_metrics["mod"] = mod
    if sync is not None: process_metrics["sync"] = sync

def get_active_script():
    """Scans active memory to identify which script triggered an error."""
    for frame in reversed(traceback.extract_stack()):
        filename = os.path.basename(frame.filename)
        if filename != os.path.basename(__file__) and filename.endswith(".py") and not filename.startswith("<"):
            name = filename[:-3]  # Strip .py
            known_abbr = {
                "DataDumpUpdate": "DDU",
                "DailyReport": "DR",
                "Main": "Main",
                "Download": "DL",
                "Upload": "UL",
                "DataLoader": "Load",
                "Main_Dashboard": "Dash",
                "Actions": "Act"
            }
            if name in known_abbr:
                return known_abbr[name]
            caps = "".join(c for c in name if c.isupper())
            return caps if len(caps) >= 2 else name[:4]
    return "App"

class TerminalInterceptor:
    def __init__(self, stream, force_error_capture=False):
        self.stream = stream
        self.force_error_capture = force_error_capture

    def write(self, buf):
        cleaned_buf = buf.strip()
        is_error_msg = any(x in cleaned_buf.lower() for x in ["error", "http", "failed", "exception", "404", "401", "500"])
        
        if (self.force_error_capture or is_error_msg) and cleaned_buf:
            buf_lower = cleaned_buf.lower()
            script_name = get_active_script()
            
            status_match = re.search(r"(?:status|error)\s+(\d{3})", cleaned_buf, re.IGNORECASE)
            if status_match:
                error_msg = status_match.group(1)
            elif any(x in buf_lower for x in ["nameresolutionerror", "getaddrinfo", "max retries exceeded", "connectionpool", "connection refused"]):
                error_msg = "DNS/Conn"
            elif any(x in buf_lower for x in ["timed out", "timeout"]):
                error_msg = "Timeout"
            elif "not found" in buf_lower:
                error_msg = "NoPath"
            else:
                ticker_match = re.search(r"Error(?:\s+on|\s+fetching|:)\s+([\w\.\-]+):?\s*(.*)", cleaned_buf, re.IGNORECASE)
                if ticker_match and "http" not in ticker_match.group(2).lower() and "/" not in ticker_match.group(2):
                    raw_err = ticker_match.group(2).strip()
                    error_msg = raw_err[:10] if raw_err else "SysErr"
                else:
                    error_msg = "SysErr"

            error_counts[(script_name, error_msg)] += 1
        
        self.stream.write(buf)

    def flush(self):
        self.stream.flush()

def start_logging(log_file_path):
    start_timer() # Auto-start duration timer on boot
    file_logger = logging.getLogger("SummaryWriter")
    file_logger.setLevel(logging.INFO)
    if file_logger.hasHandlers():
        file_logger.handlers.clear()

    handler = logging.FileHandler(log_file_path, encoding='utf-8')
    handler.setFormatter(logging.Formatter("%(message)s"))
    file_logger.addHandler(handler)

    sys.stdout = TerminalInterceptor(sys.__stdout__)
    sys.stderr = TerminalInterceptor(sys.__stderr__, force_error_capture=True)

    def handle_exception(exc_type, exc_value, exc_traceback):
        if issubclass(exc_type, KeyboardInterrupt):
            sys.__excepthook__(exc_type, exc_value, exc_traceback)
            return
        err_msg = "".join(traceback.format_exception(exc_type, exc_value, exc_traceback))
        sys.stderr.write(f"Critical System Error: {err_msg}")

    sys.excepthook = handle_exception

def finish(status="Success"):
    file_logger = logging.getLogger("SummaryWriter")
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # Calculate Runtime Duration
    dur_str = "0m 0s"
    if script_start_time:
        elapsed_secs = int(time.time() - script_start_time)
        m, s = divmod(elapsed_secs, 60)
        dur_str = f"{m}m {s}s"

    # Abbreviate main status strings
    if status == "Success":
        final_status = "Done (Err)" if error_counts else "OK"
    elif status.startswith("Failed"):
        final_status = status.replace("Failed", "Fail").replace("Error", "Err")
    else:
        final_status = status

    # Format script-attributed error breakdown
    by_script = {}
    for (script, err), count in error_counts.items():
        if script not in by_script:
            by_script[script] = []
        by_script[script].append(f"{err}:{count}")
        
    err_summary = " | ".join([f"[{script}] " + ", ".join(errs) for script, errs in by_script.items()])
    
    # Assemble the ultra-compact log line
    summary_line = f"{timestamp} - {final_status}"
    if err_summary:
        summary_line += f" - {err_summary}"
    
    summary_line += f" - Proc: {process_metrics['proc']} | Mod: {process_metrics['mod']} - Dur: {dur_str} - Sync: {process_metrics['sync']}"
    
    file_logger.info(summary_line)
    
    if error_counts:
        total = sum(error_counts.values())
        print(f"\n--- Process Finished: {total} total errors logged to file ---")
    else:
        print("\n--- Process Finished: No errors captured ---")