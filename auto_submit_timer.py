"""
Automated Kaggle Submission Timer Script.
Waits until 07:00:05 AM WIB tomorrow (00:00:05 UTC), then submits submission.tar.gz (Agent v11).
"""
import time
import subprocess
from datetime import datetime, timedelta, timezone

# Target time: 00:00:05 UTC tomorrow (07:00:05 AM WIB)
wib_tz = timezone(timedelta(hours=7))
now_wib = datetime.now(wib_tz)

# Calculate target datetime for tomorrow 07:00:05 WIB
target_wib = now_wib.replace(hour=7, minute=0, second=5, microsecond=0)
if target_wib <= now_wib:
    target_wib += timedelta(days=1)

seconds_to_wait = (target_wib - now_wib).total_seconds()

print(f"Current Time (WIB): {now_wib.strftime('%Y-%m-%d %H:%M:%S')}")
print(f"Scheduled Submission Time (WIB): {target_wib.strftime('%Y-%m-%d %H:%M:%S')}")
print(f"Waiting for {seconds_to_wait:.0f} seconds ({seconds_to_wait/3600:.2f} hours)...")

# Sleep until target time
time.sleep(seconds_to_wait)

print("\n[Timer Triggered] Daily Kaggle Quota Reset! Submitting Agent v11 now...")

cmd = [
    "python", "-m", "kaggle", "competitions", "submit", "kaggriculture",
    "-f", "submission.tar.gz",
    "-m", "Agent v11: Column-Strip Parallel Grandmaster Engine (Automated Scheduled Submission)"
]

result = subprocess.run(cmd, capture_output=True, text=True, cwd=r"c:\new era code\kaggle competition")

print("Submission Output:")
print(result.stdout)
print(result.stderr)

if result.returncode == 0:
    print("SUCCESSFULLY SUBMITTED AGENT V11 TO KAGGLE!")
else:
    print(f"Submission failed with exit code {result.returncode}")
