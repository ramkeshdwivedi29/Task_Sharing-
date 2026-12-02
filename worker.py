"""A WORKER: asks the coordinator for a task, solves it, sends the answer back.
   python worker.py worker1"""
import json, os, random, sys, threading, time, urllib.request

NAME = sys.argv[1]
SERVER = sys.argv[2] if len(sys.argv) > 2 else "http://localhost:9000"
WORK_SECONDS = float(os.environ.get("TASK_SECONDS", 1.5))     # pretend each task takes a while


def call(path, data=None):
    req = urllib.request.Request(SERVER + path, method="POST" if data is not None else "GET",
                                 data=json.dumps(data).encode() if data is not None else None,
                                 headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=3).read())


def heartbeat():
    """Every 2 seconds shout 'I am alive!' so the coordinator knows we are working."""
    while True:
        try:
            call(f"/heartbeat?worker={NAME}")
        except Exception:
            pass
        time.sleep(2)


def solve(task):
    time.sleep(WORK_SECONDS * random.uniform(0.7, 1.3))
    kind, x = task["type"], task["payload"]
    if kind == "square":
        return x * x
    if kind == "primes":                                      # how many prime numbers up to x?
        return sum(all(n % d for d in range(2, int(n ** 0.5) + 1)) for n in range(2, x + 1))
    if kind == "words":
        return len(x.split())
    return "unknown task type"


threading.Thread(target=heartbeat, daemon=True).start()
print(f"{NAME} ready, waiting for tasks...")
while True:
    try:
        task = call(f"/next?worker={NAME}")
        if not task:
            time.sleep(0.5)
            continue
        print(f"{NAME}: working on task #{task['id']} ({task['type']})", flush=True)
        answer = solve(task)
        call("/result", {"id": task["id"], "worker": NAME, "result": answer})
        print(f"{NAME}: finished task #{task['id']} -> {answer}", flush=True)
    except Exception as e:
        print(f"{NAME}: cannot reach coordinator ({type(e).__name__}), retrying...", flush=True)
        time.sleep(2)
