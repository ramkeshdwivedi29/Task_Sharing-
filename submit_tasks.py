"""Put homework in the pile.   python submit_tasks.py 12"""
import json, random, sys, urllib.request

n = int(sys.argv[1]) if len(sys.argv) > 1 else 12
sentences = ["cloud computing is fun", "distributed systems share the work", "many computers one big job"]
tasks = []
for i in range(n):
    kind = random.choice(["square", "primes", "words"])
    payload = {"square": random.randint(2, 50), "primes": random.randint(100, 5000),
               "words": random.choice(sentences)}[kind]
    tasks.append({"type": kind, "payload": payload})
req = urllib.request.Request("http://localhost:9000/submit", data=json.dumps({"tasks": tasks}).encode(),
                             method="POST", headers={"Content-Type": "application/json"})
urllib.request.urlopen(req)
print(f"Submitted {n} tasks. Watch them at http://localhost:9000")
