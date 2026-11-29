import json
import time
import math
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

def test(i):
    start = time.monotonic()
    try:
        req = urllib.request.Request(
            "http://web:5000/ask",
            data=json.dumps({
                "question": "What does chmod do?"
            }).encode(),
            headers={"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(req, timeout=300) as r:
            data = json.load(r)
        passed = ("permission" in data.get("answer", "").lower()
                  and "chmod.txt" in data.get("answer", ""))
    except Exception as e:
        print(e)
        passed = False
    return time.monotonic() - start, passed

print(datetime.now().isoformat(), flush=True)

for n in [1, 5, 10]:
    with ThreadPoolExecutor(max_workers=n) as pool:
        results = list(pool.map(test, range(n)))

    times = sorted(t for t, ok in results)
    errors = sum(not ok for t, ok in results)

    print(f"\nConcurrency: {n}")
    print(f"P50: {times[math.ceil(n * .50)-1]:.2f}s")
    print(f"P95: {times[math.ceil(n * .95)-1]:.2f}s")
    print(f"Error rate: {errors/n*100:.1f}%")
    print(f"Successful: {n-errors}/{n}", flush=True)
