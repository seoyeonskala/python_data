# run_scheduler_v2.py (선택사항, 있으면 더 완벽)
import schedule
import time
from report import run_once

schedule.every(1).minutes.do(run_once)

while True:
    schedule.run_pending()
    time.sleep(1)