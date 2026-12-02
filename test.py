"""Automatic test:  python test.py"""
import json, os, subprocess, sys, time, urllib.request
env = dict(os.environ, HEARTBEAT_TIMEOUT="3", TASK_SECONDS="0.4")
procs = {}
def start(key, *cmd):
    procs[key] = subprocess.Popen([sys.executable, *cmd], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
def get(p): return json.loads(urllib.request.urlopen("http://localhost:9000" + p, timeout=3).read())
def submit(tasks):
    urllib.request.urlopen(urllib.request.Request("http://localhost:9000/submit", data=json.dumps({"tasks": tasks}).encode(), method="POST"))
def wait_done(total, secs=40):
    end = time.time() + secs
    while time.time() < end:
        s = get("/status")
        if s["counts"]["done"] == total: return s
        time.sleep(0.5)
    return get("/status")
ok = True
def check(name, cond):
    global ok; ok &= bool(cond); print(("PASS  " if cond else "FAIL  ") + name)

start("c", "coordinator.py"); time.sleep(1.5)
for n in ("w1", "w2", "w3"): start(n, "worker.py", n)
time.sleep(2)
submit([{"type": "square", "payload": 12}, {"type": "primes", "payload": 100}, {"type": "words", "payload": "a b c d"}] * 4)
s = wait_done(12)
res = {t["type"]: t["result"] for t in s["tasks"]}
check("12 tasks all completed", s["counts"]["done"] == 12)
check("results are correct (12^2=144, 25 primes<=100, 4 words)", res == {"square": 144, "primes": 25, "words": 4})
check("work shared by all 3 workers", all(w["done"] > 0 for w in s["workers"]))

submit([{"type": "square", "payload": i} for i in range(2, 11)])
time.sleep(0.6)
procs["w2"].kill(); procs["w2"].wait()                   # a worker CRASHES mid-job
s = wait_done(21)
check("worker crashed: ALL 21 tasks still completed", s["counts"]["done"] == 21)
check("crashed worker detected as DEAD", next(w for w in s["workers"] if w["name"] == "w2")["alive"] is False)
check("dashboard page served", "Distributed Task Processing" in urllib.request.urlopen("http://localhost:9000/").read().decode())
print("Event log:"); [print("   ", e["t"], e["msg"]) for e in reversed(s["events"][:8])]
for p in procs.values(): p.kill()
print("\nALL TESTS PASSED" if ok else "\nSOME FAILED"); sys.exit(0 if ok else 1)
