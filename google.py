import os
import json
import time
import requests
from datetime import datetime

RENDER_URL = "https://ТВОЙ-СЕРВИС.onrender.com"
TOKEN = "CHANGE_ME_LONG_RANDOM"   # тот же, что в env PULL_TOKEN на Render
POLL_EVERY = 15                   # секунд

def find_desktop():
    home = os.path.expanduser("~")
    for c in (os.path.join(home, "Desktop"),
              os.path.join(home, "OneDrive", "Desktop"),
              os.path.join(home, "Рабочий стол")):
        if os.path.isdir(c):
            return c
    return home

DATA_DIR = os.path.join(find_desktop(), "captured")
os.makedirs(DATA_DIR, exist_ok=True)
JSONL = os.path.join(DATA_DIR, "visits.jsonl")
LAST_TS_FILE = os.path.join(DATA_DIR, ".last_ts")

def load_last_ts():
    if os.path.exists(LAST_TS_FILE):
        with open(LAST_TS_FILE, encoding="utf-8") as f:
            return f.read().strip() or None
    return None

def save_last_ts(ts):
    with open(LAST_TS_FILE, "w", encoding="utf-8") as f:
        f.write(ts)

def pull_once(last_ts):
    url = f"{RENDER_URL}/dump"
    params = {"token": TOKEN}
    if last_ts:
        params["after"] = last_ts
    r = requests.get(url, params=params, timeout=20)
    r.raise_for_status()
    data = r.json()
    visits = data.get("visits", [])
    if not visits:
        return last_ts
    new_last = last_ts
    for v in visits:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        ip = str(v.get("ip", "unknown")).replace(":", "_")
        fname = f"{stamp}_{ip}.json"
        with open(os.path.join(DATA_DIR, fname), "w", encoding="utf-8") as f:
            json.dump(v, f, ensure_ascii=False, indent=2)
        with open(JSONL, "a", encoding="utf-8") as f:
            f.write(json.dumps(v, ensure_ascii=False) + "\n")
        print(f"[Z] pulled {v.get('ip')} -> {fname}")
        if not new_last or v["ts"] > new_last:
            new_last = v["ts"]
    save_last_ts(new_last)
    return new_last

def main():
    print(f"[Z] polling {RENDER_URL} every {POLL_EVERY}s -> {DATA_DIR}")
    last_ts = load_last_ts()
    while True:
        try:
            last_ts = pull_once(last_ts)
        except Exception as e:
            print(f"[Z] pull error: {e}")
        time.sleep(POLL_EVERY)

if __name__ == "__main__":
    main()
