"""The TEACHER: keeps the homework pile, hands tasks to workers, watches who is alive.
   python coordinator.py        (dashboard: http://localhost:9000)"""
import json, os, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

PORT = 9000
TIMEOUT = float(os.environ.get("HEARTBEAT_TIMEOUT", 5))   # silent this long => worker is DEAD
lock = threading.Lock()
tasks, workers, events = {}, {}, []


def log(msg):
    events.insert(0, {"t": time.strftime("%H:%M:%S"), "msg": msg})
    del events[40:]
    print(msg, flush=True)


def beat(name):                       # caller holds the lock
    w = workers.setdefault(name, {"last_seen": 0, "done": 0, "alive": False})
    if not w["alive"]:
        log(f"Worker {name} is online")
    w["alive"], w["last_seen"] = True, time.time()


def monitor():
    """MONITORING: every second look for workers that stopped sending heartbeats."""
    while True:
        time.sleep(1)
        with lock:
            for name, w in workers.items():
                if w["alive"] and time.time() - w["last_seen"] > TIMEOUT:
                    w["alive"] = False
                    log(f"Worker {name} stopped responding -> marked DEAD")
                    for t in tasks.values():          # FAULT TOLERANCE: give its work to others
                        if t["status"] == "running" and t["worker"] == name:
                            t["status"], t["worker"] = "pending", None
                            log(f"Task #{t['id']} put back in the queue")


def status():
    with lock:
        now = time.time()
        counts = {s: sum(t["status"] == s for t in tasks.values()) for s in ("pending", "running", "done")}
        ws = [{"name": n, "alive": w["alive"], "done": w["done"], "ago": round(now - w["last_seen"], 1),
               "current": next((t["id"] for t in tasks.values() if t["status"] == "running" and t["worker"] == n), None)}
              for n, w in sorted(workers.items())]
        recent = sorted(tasks.values(), key=lambda t: -t["id"])[:25]
        return {"counts": counts, "total": len(tasks), "workers": ws, "tasks": recent, "events": events[:15]}


class Handler(BaseHTTPRequestHandler):
    def send(self, obj, code=200, ctype="application/json"):
        body = obj.encode() if isinstance(obj, str) else json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        u = urlparse(self.path)
        name = parse_qs(u.query).get("worker", [""])[0]
        if u.path == "/":
                        return self.send(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "dashboard.html"), encoding="utf-8").read(), ctype="text/html; charset=utf-8")
        if u.path == "/status":
            return self.send(status())
        if u.path == "/heartbeat":
            with lock:
                beat(name)
            return self.send({"ok": True})
        if u.path == "/next":                       # a worker asks: "give me work!"
            with lock:
                beat(name)
                pending = sorted((t for t in tasks.values() if t["status"] == "pending"), key=lambda t: t["id"])
                if not pending:
                    return self.send({})
                t = pending[0]
                t["status"], t["worker"] = "running", name
                return self.send(t)
        self.send({"error": "not found"}, 404)

    def do_POST(self):
        data = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        if self.path == "/submit":                  # a user adds homework to the pile
            with lock:
                for item in data["tasks"]:
                    tid = len(tasks) + 1
                    tasks[tid] = {"id": tid, "type": item["type"], "payload": item["payload"],
                                  "status": "pending", "worker": None, "result": None}
                log(f"{len(data['tasks'])} new task(s) submitted")
            return self.send({"ok": True})
        if self.path == "/result":                  # a worker hands in finished work
            with lock:
                t = tasks.get(data["id"])
                if t and t["status"] != "done":     # ignore duplicates
                    t["status"], t["result"], t["worker"] = "done", data["result"], data["worker"]
                    workers[data["worker"]]["done"] += 1
                beat(data["worker"])
            return self.send({"ok": True})
        self.send({"error": "not found"}, 404)

    def log_message(self, *a):
        pass


threading.Thread(target=monitor, daemon=True).start()
print(f"Coordinator running -> open http://localhost:{PORT}")
ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
