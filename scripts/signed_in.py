"""Save a cookie, close, open again, look. Counts, never fails."""
import functools, http.server, os, pathlib, shutil, subprocess, sys, tempfile, threading, time
ROOT = pathlib.Path(__file__).resolve().parents[1]
PW = str(ROOT / "skills/browser-sense/scripts/pw.py")
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(ROOT / "tests/fixtures")))
threading.Thread(target=server.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{server.server_port}/listen-chat.html"
END = time.monotonic() + float(sys.argv[1]) * 60
lock, stats = threading.Lock(), {}
def pw(session, *args):
    began = time.monotonic()
    r = subprocess.run([sys.executable, PW, "--session=" + session, *args], capture_output=True, text=True, encoding="utf-8", errors="replace", env={**os.environ, "PW_BROWSER_MODE": "standalone"})
    return r.returncode, r.stdout + r.stderr, round(time.monotonic() - began, 1)
def worker(n):
    turn = 0
    while time.monotonic() < END:
        turn += 1; pause = (0, 3)[turn % 2]
        s = f"w{n}-{turn}"; folder = tempfile.mkdtemp(prefix="bs-signed-"); prof = ("--profile", os.path.join(folder, "p"))
        a = pw(s, "open", *prof, URL); b = pw(s, "eval", "() => { document.cookie = 'signedin=yes; max-age=9999' }")
        time.sleep(pause); c = pw(s, "close")
        d = pw(s + "b", "open", *prof, URL); e = pw(s + "b", "--raw", "eval", "() => document.cookie"); pw(s + "b", "close")
        ok = "signedin=yes" in e[1]; bad = [x[1][-300:] for x in (a, b, c, d, e) if x[0]]
        with lock:
            k = "error" if bad else ("kept" if ok else "LOST"); stats[(pause, k)] = stats.get((pause, k), 0) + 1
            if k != "kept": print(k, "pause", pause, "close took", c[2], "open took", d[2], bad[:1], e[1][:80], flush=True)
        shutil.rmtree(folder, ignore_errors=True)
pw("warm", "open", URL); pw("warm", "close")
ts = [threading.Thread(target=worker, args=(n,)) for n in range(2)]
[t.start() for t in ts]; [t.join() for t in ts]
print("RESULT", sys.platform, {f"{p}s {k}": v for (p, k), v in sorted(stats.items())}, flush=True)
