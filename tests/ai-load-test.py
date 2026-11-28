import subprocess
import time
import os
import sys
import math
from concurrent.futures import ThreadPoolExecutor

def test_request(number):
    env = os.environ.copy()
    port = 11434 if number % 2 == 0 else 11435
    env["OLLAMA_URL"] = f"http://localhost:{port}"

    start = time.monotonic()

    try:
        result = subprocess.run(
            [sys.executable, "ai/rag.py"],
            input="What does chmod do?\n",
            capture_output=True,
            text=True,
            env=env,
            timeout=240
        )

        success = (
            result.returncode == 0
            and "permissions" in result.stdout.lower()
            and "Source: chmod.txt" in result.stdout
        )
    except subprocess.TimeoutExpired:
        success = False

    elapsed = time.monotonic() - start
    status = "PASS" if success else "FAIL"

    print(f"Request {number + 1}: {elapsed:.2f}s - {status}", flush=True)
    return elapsed, success

count = int(sys.argv[1]) if len(sys.argv) > 1 else 1

print(f"Testing {count} concurrent requests", flush=True)

with ThreadPoolExecutor(max_workers=count) as executor:
    results = list(executor.map(test_request, range(count)))

times = sorted(t for t, success in results)
passed = sum(success for t, success in results)
failed = count - passed

print("\nTest Results")
print(f"Successful: {passed}/{count}")
print(f"Failed: {failed}/{count}")
print(f"Average latency: {sum(times)/count:.2f}s")
print(f"P50 latency: {times[math.ceil(count * 0.50)-1]:.2f}s")
print(f"P95 latency: {times[math.ceil(count * 0.95)-1]:.2f}s")
print(f"Error rate: {failed/count*100:.2f}%")
