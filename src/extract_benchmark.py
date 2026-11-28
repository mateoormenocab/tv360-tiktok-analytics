"""Collect the 2024 competitor benchmark from TikTok with Apify.

Downloads public posts from @netflixlat, @americatelevision and @latina.pe with the
Apify actor clockworks/tiktok-profile-scraper: 4 posts in each of 3 windows per month
of 2024. Each run's raw response is saved in data/raw/ and its cost in data/runs_log.csv.
Windows that already have a file are skipped, so an interrupted batch resumes safely.

How to run (from the project root):
    python src/extract_benchmark.py

Collection is disabled by default (RUN_EXTRACTION = False). Set it to True only for a new,
authorized extraction. It requires APIFY_TOKEN in a .env file (see .env.example).
"""
import json
import os
import time
from pathlib import Path

import pandas as pd
import requests
from dotenv import load_dotenv

RUN_EXTRACTION = False  # set to True only when a new, authorized extraction is needed

ACCOUNTS = ["netflixlat", "americatelevision", "latina.pe"]
YEAR = 2024
POSTS_PER_WINDOW = 4
MAX_COST_PER_RUN_USD = 0.05
MAX_BATCH_COST_USD = 1.60
COST_PER_POST_USD = 0.0043  # Apify free tier: $0.003 per result + $0.0013 per date filter

APIFY_API = "https://api.apify.com/v2"
ACTOR_ID = "clockworks~tiktok-profile-scraper"

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
RUNS_LOG_CSV = DATA_DIR / "runs_log.csv"

load_dotenv(PROJECT_DIR / ".env")
APIFY_TOKEN = os.getenv("APIFY_TOKEN")


def apify_request(method, path, json_body=None):
    response = requests.request(
        method,
        f"{APIFY_API}{path}",
        headers={"Authorization": f"Bearer {APIFY_TOKEN}"},
        json=json_body,
        timeout=120,
    )
    response.raise_for_status()
    return response.json()


def free_credit_left():
    plan = apify_request("GET", "/users/me")["data"]["plan"]
    usage_usd = apify_request("GET", "/users/me/limits")["data"]["current"]["monthlyUsageUsd"]
    return plan["monthlyUsageCreditsUsd"] - usage_usd


def sampling_windows():
    windows = []
    for month_start in pd.date_range(f"{YEAR}-01-01", f"{YEAR}-12-01", freq="MS"):
        month_end = month_start + pd.offsets.MonthEnd(0)
        windows.append((month_start, month_start + pd.Timedelta(days=9)))
        windows.append((month_start + pd.Timedelta(days=10), month_start + pd.Timedelta(days=19)))
        windows.append((month_start + pd.Timedelta(days=20), month_end))
    return windows


def build_actor_input(account, window_start, window_end):
    return {
        "profiles": [account],
        "profileScrapeSections": ["videos"],
        "profileSorting": "latest",
        "resultsPerPage": POSTS_PER_WINDOW,
        "oldestPostDateUnified": window_start.strftime("%Y-%m-%d"),
        "newestPostDate": window_end.strftime("%Y-%m-%d"),
        "excludePinnedPosts": True,
        "shouldDownloadVideos": False,
        "shouldDownloadCovers": False,
        "shouldDownloadSlideshowImages": False,
        "shouldDownloadAvatars": False,
        "downloadSubtitlesOptions": "NEVER_DOWNLOAD_SUBTITLES",
        "commentsPerPost": 0,
        "maxFollowersPerProfile": 0,
        "maxFollowingPerProfile": 0,
    }


def run_actor(actor_input):
    run = apify_request(
        "POST",
        f"/acts/{ACTOR_ID}/runs?maxItems={POSTS_PER_WINDOW}"
        f"&maxTotalChargeUsd={MAX_COST_PER_RUN_USD}&waitForFinish=60",
        actor_input,
    )["data"]
    while run["status"] in ("READY", "RUNNING"):
        time.sleep(5)
        run = apify_request("GET", f"/actor-runs/{run['id']}?waitForFinish=60")["data"]
    return run


def raw_file_prefix(account, window_start, window_end):
    return f"{account}_{window_start:%Y%m%d}_{window_end:%Y%m%d}_"


def save_raw(account, window_start, window_end, actor_input, run, items):
    raw_record = {
        "account": account,
        "window_start": f"{window_start:%Y-%m-%d}",
        "window_end": f"{window_end:%Y-%m-%d}",
        "run_id": run["id"],
        "extracted_at_utc": run["startedAt"],
        "actor_input": actor_input,
        "items": items,
    }
    raw_file = RAW_DIR / f"{raw_file_prefix(account, window_start, window_end)}{run['id']}.json"
    raw_file.write_text(json.dumps(raw_record, ensure_ascii=False, indent=1), encoding="utf-8")


def log_run(account, window_start, window_end, run, items):
    pd.DataFrame([{
        "extracted_at_utc": run["startedAt"],
        "account": account,
        "window_start": f"{window_start:%Y-%m-%d}",
        "window_end": f"{window_end:%Y-%m-%d}",
        "run_id": run["id"],
        "status": run["status"],
        "posts_requested": POSTS_PER_WINDOW,
        "items_returned": len(items),
        "charged_events": json.dumps(run.get("chargedEventCounts", {})),
        "cost_usd": run["usageTotalUsd"],
    }]).to_csv(RUNS_LOG_CSV, mode="a", header=not RUNS_LOG_CSV.exists(), index=False)


def refresh_logged_costs():
    # Apify sometimes reports a cost of 0 right after a run; fetch the final value later
    runs_log = pd.read_csv(RUNS_LOG_CSV)
    for row_index in runs_log.index[runs_log["cost_usd"] == 0]:
        run_id = runs_log.at[row_index, "run_id"]
        runs_log.at[row_index, "cost_usd"] = apify_request("GET", f"/actor-runs/{run_id}")["data"]["usageTotalUsd"]
    runs_log.to_csv(RUNS_LOG_CSV, index=False)


def main():
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    pending_windows = [
        (account, window_start, window_end)
        for account in ACCOUNTS
        for window_start, window_end in sampling_windows()
        if not list(RAW_DIR.glob(raw_file_prefix(account, window_start, window_end) + "*.json"))
    ]
    print("Pending windows:", len(pending_windows))

    if not RUN_EXTRACTION:
        print("RUN_EXTRACTION = False: no run was launched and no charges were generated.")
        return
    if not APIFY_TOKEN:
        raise ValueError("APIFY_TOKEN is missing. Create a .env file following .env.example.")

    credit_left_usd = free_credit_left()
    print(f"Free credit left this cycle: ${credit_left_usd:.4f} | batch cap: ${MAX_BATCH_COST_USD:.2f}")
    if credit_left_usd < MAX_BATCH_COST_USD:
        raise RuntimeError("The remaining free credit does not cover the batch cap.")

    batch_cost_usd = 0.0
    for account, window_start, window_end in pending_windows:
        if batch_cost_usd + MAX_COST_PER_RUN_USD > min(MAX_BATCH_COST_USD, credit_left_usd):
            print("Batch cap reached. Remaining windows stay pending.")
            break

        actor_input = build_actor_input(account, window_start, window_end)
        run = run_actor(actor_input)
        items = apify_request("GET", f"/datasets/{run['defaultDatasetId']}/items?clean=true")
        # Cost can be reported late, so count the larger of reported and estimated cost
        batch_cost_usd += max(run["usageTotalUsd"], len(items) * COST_PER_POST_USD)

        if run["status"] == "SUCCEEDED":
            save_raw(account, window_start, window_end, actor_input, run, items)
        log_run(account, window_start, window_end, run, items)
        print(f"{account} {window_start:%Y-%m-%d}→{window_end:%Y-%m-%d}: {run['status']}, {len(items)} items")

    refresh_logged_costs()


if __name__ == "__main__":
    main()
