# Distributed Task Processing and Monitoring System (Cloud Computing)

## The story (explained like to a child)
Imagine a classroom. The **teacher** has a big pile of homework. Three **students** sit at desks.
Each student walks up and says "Give me a problem!", solves it, and hands back the answer.
Three students finish the pile much faster than one student alone.

Every 2 seconds each student shouts "I'm here!". The teacher listens. If one student goes silent
(falls asleep, goes home), the teacher says "Uh-oh", takes that student's unfinished problem and puts it
back on the pile so another student can do it. Nobody loses any homework, and the teacher writes
everything on a big board that anyone can look at.

| In the story | In the project | In the cloud |
|---|---|---|
| Teacher | coordinator.py | A master/scheduler service |
| Students | worker.py (run 3 copies) | Servers/VMs/containers |
| Homework | tasks (square a number, count primes, count words) | Jobs in a queue |
| "I'm here!" | heartbeat | Health check |
| The big board | dashboard (http://localhost:9000) | Monitoring dashboard |

## Files
- coordinator.py - queue + scheduling + monitoring + dashboard server
- worker.py - takes tasks, solves them, sends results, sends heartbeats
- submit_tasks.py - adds tasks to the queue
- dashboard.html - live monitoring page
- test.py - automatic test (6 checks)

## How to run (Python only, nothing to install)
Open 5 terminals in this folder:

    python coordinator.py
    python worker.py worker1
    python worker.py worker2
    python worker.py worker3
    python submit_tasks.py 20

Open http://localhost:9000 in your browser.

## Demo for your presentation
1. Start everything and submit 20 tasks. Watch the dashboard: pending goes down, done goes up, all 3 workers busy.
2. While tasks run, press Ctrl+C in the worker2 terminal (a crash!).
3. After ~5 seconds the dashboard shows worker2 DEAD, and the event log says its task was put back in the queue.
4. The other two workers finish everything: progress reaches 100%. No task was lost.
5. Restart worker2 (python worker.py worker2): it comes back ALIVE and helps again.

## Concepts demonstrated
Distributed processing | Task queue | Load distribution | Heartbeat monitoring | Fault detection |
Fault tolerance (task re-queue) | Horizontal scaling (start worker4, it just joins) | REST communication | Monitoring dashboard

## Viva questions
- What does the system do? Splits a big job into small tasks run in parallel by many workers, and monitors them.
- How does it know a worker died? Missing heartbeats for 5 seconds.
- What happens to the dead worker's task? It goes back to "pending" and another worker takes it.
- How do you scale? Start more workers. No code change.
- Weakness? The coordinator is a single point of failure; tasks are kept in memory. Real systems use replicated queues (SQS, RabbitMQ, Kafka) or a database.
- Real-world examples? AWS SQS + EC2 workers, Celery, Hadoop/Spark, Kubernetes Jobs.
