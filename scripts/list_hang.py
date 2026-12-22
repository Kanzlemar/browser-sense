"""Does `list` hang when files vanish from the folder it watches? And with an empty folder?"""
import os, pathlib, subprocess, sys, tempfile, threading, time, json
CLI = sys.argv[1].split(" ", 1); HOME = tempfile.mkdtemp()
busy, empty = pathlib.Path(tempfile.mkdtemp()), tempfile.mkdtemp()
END = time.monotonic() + 40; stats = {}; lock = threading.Lock()
def churn():
    n = 0
    while time.monotonic() < END + 8:
        n += 1; f = busy / f"browser@{n}"; f.write_text(json.dumps({"browser": {"guid": f.name}, "endpoint": "/nowhere"})); time.sleep(0.03); f.unlink(missing_ok=True)
def ask(folder, name):
    while time.monotonic() < END:
        try: r = subprocess.run([*CLI, "list", "--json"], capture_output=True, text=True, timeout=8, env={**os.environ, "HOME": HOME, "PWTEST_SERVER_REGISTRY": str(folder)}); k = "answered" if '"browsers"' in r.stdout else "odd " + r.stderr[:80]
        except subprocess.TimeoutExpired as e: k = f"HUNG, printed {e.stdout!r}"
        with lock: stats[name, k] = stats.get((name, k), 0) + 1
ts = [threading.Thread(target=churn)] + [threading.Thread(target=ask, args=a) for a in ((busy, "busy folder"), (busy, "busy folder"), (empty, "empty folder"))]
[t.start() for t in ts]; [t.join() for t in ts]
for k, v in sorted(stats.items()): print(*k, v)
