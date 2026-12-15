import AlertUpdate, LogSetup, YahooListCompile, DailyListCompile, DataDumpUpdate, InternalUpdate, InfoUpdate, DailyReport, CloudSync, UpdateDeep
import pathlib

# 1. Resolve local project paths relative to this script
script_folder = pathlib.Path(__file__).parent.resolve()
base_path = script_folder.parent
local_csv_dir = base_path / "CSV"

local_log          = base_path / "log.txt"
local_alerts       = local_csv_dir / "Alerts.csv"
local_ratings      = local_csv_dir / "Ratings.csv"
local_data_dump    = local_csv_dir / "DataDump.csv"
local_info         = local_csv_dir / "Info.csv"
local_daily_report = local_csv_dir / "DailyReport.csv"
local_errors       = local_csv_dir / "BadStocks.csv"
local_deep         = local_csv_dir / "Deep.csv"

# 2. Optional sync destination (update to your own folder path if used)
cloud_base = pathlib.Path("path/to/sync/folder") / "Stocks"
cloud_csv_dir = cloud_base / "CSV"

cloud_log          = cloud_base / "log.txt"
cloud_alerts       = cloud_csv_dir / "Alerts.csv"
cloud_ratings      = cloud_csv_dir / "Ratings.csv"
cloud_daily_report = cloud_csv_dir / "DailyReport.csv"
cloud_data_dump    = cloud_csv_dir / "DataDump.csv"
cloud_info         = cloud_csv_dir / "Info.csv"
cloud_deep         = cloud_csv_dir / "Deep.csv"
cloud_errors       = cloud_csv_dir / "BadStocks.csv"

# Initial download sync from cloud
sources = [cloud_ratings, cloud_alerts]
targets = [local_ratings, local_alerts]
CloudSync.load(sources, targets)

# 2. Start logging and initialize runtime stopwatch
LogSetup.start_logging(local_log)

try:

    yahoo_stocks = YahooListCompile.get_yahoo_market_lists()
    
    # Track processing volume metric dynamically
    total_processed = len(yahoo_stocks) if yahoo_stocks else 0
    LogSetup.set_metrics(proc=total_processed)
    
    new_stocks = DailyListCompile.compile_daily_list(yahoo_stocks, local_ratings)
    DataDumpUpdate.update(yahoo_stocks, local_data_dump)
    InternalUpdate.update(local_info, local_ratings, new_stocks)
    InfoUpdate.update(local_info)
    InternalUpdate.extract_loser_list(local_data_dump, local_deep)
    DailyReport.generate(local_info, local_daily_report, local_errors)
    AlertUpdate.update_alerts(local_alerts)
    AlertCheck.check_price_alerts(local_alerts)

    
    # Mark metrics as successful before finishing
    LogSetup.set_metrics(mod=len(new_stocks), sync="OK")
    LogSetup.finish(status="Success")

except Exception as e:
    LogSetup.set_metrics(sync="Fail")
    LogSetup.finish(status=f"Failed ({type(e).__name__})")
    raise  

# Final upload sync back to cloud
sources = [local_log, local_daily_report, local_data_dump, local_info, local_ratings, local_alerts, local_deep]
targets = [cloud_log, cloud_daily_report, cloud_data_dump, cloud_info, cloud_ratings, cloud_alerts, cloud_deep]
CloudSync.load(sources, targets)