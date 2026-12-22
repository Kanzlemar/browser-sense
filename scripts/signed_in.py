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
FLUSH = pathlib.Path(tempfile.mkdtemp()) / "flush.js"
FLUSH.write_text("""async page => { const soon = Date.now() / 1000 + 60; const before = Date.now();
await page.context().addCookies(Array.from({length: 520}, (_, n) => ({name: 'n' + n, value: '1', domain: `d${n % 4}.browser-sense.invalid`, path: '/', expires: soon})));
return Date.now() - before; }""")
lock, stats, waits = threading.Lock(), {}, []
def pw(session, *args):
    began = time.monotonic()
    env = {**os.environ, "PW_BROWSER_MODE": "standalone"}
    p = subprocess.Popen([sys.executable, PW, "--session=" + session, *args], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env)
    try: out = p.communicate(timeout=60)[0]
    except subprocess.TimeoutExpired:
        with lock:
            print("HANG", session, args, flush=True)
            subprocess.run("ps -eo pid,ppid,etimes,stat,wchan:20,args --forest | grep -vE 'ps -eo|type=(gpu|utility|renderer|zygote)' | tail -40 | cut -c1-260; ss -xp | grep -E 'node|MainThread' | head -20", shell=True)
            for q in subprocess.run(["pgrep", "-P", str(p.pid)], capture_output=True, text=True).stdout.split():
                subprocess.run(f"echo HANG node {q}; ls -l /proc/{q}/fd | cut -c30-200; kill -USR1 {q}; sleep 1; node scripts/where.js", shell=True); subprocess.run(["kill", "-9", q])
        stats["HANG " + args[0]] = stats.get("HANG " + args[0], 0) + 1
        out = "HANG " + p.communicate()[0]
    return p.returncode, out, round(time.monotonic() - began, 1)
def files(prof):
    out = {}
    for place in ("Default/Network", "Default"):
        for p in sorted((pathlib.Path(prof) / place).glob("Cookies*")):
            s = p.stat(); out[place[-7:] + "/" + p.name] = (s.st_size, round(s.st_mtime, 2))
    return out
def worker(n):
    turn = n
    while time.monotonic() < END:
        turn += 1; how = ("headless plain", "headless plain")[turn % 2]
        s = f"w{n}-{turn}"; folder = tempfile.mkdtemp(prefix="bs-signed-"); p = os.path.join(folder, "p"); prof = ("--profile", p)
        a = pw(s, "open", *(["--headed"] if "headed" in how else []), *prof, URL)
        b = pw(s, "eval", "() => { document.cookie = 'signedin=yes; max-age=9999'; localStorage.setItem('signedin', 'yes') }")
        note = ""; f = (0, "", 0)
        if "flush" in how:
            was = files(p); began = time.monotonic(); f = pw(s, "--raw", "run-code", "--filename=" + str(FLUSH))
            while files(p) == was and time.monotonic() - began < 6: time.sleep(0.05)
            took = round(time.monotonic() - began, 2); waits.append(took); note = f"flush said {f[1].strip()[-80:]} file changed after {took}s {was} -> {files(p)}"
        c = pw(s, "close")
        d = pw(s + "b", "open", *prof, URL); e = pw(s + "b", "--raw", "eval", "() => document.cookie + ' store:' + localStorage.getItem('signedin')"); pw(s + "b", "close")
        bad = [x[1][-300:] for x in (a, b, f, c, d, e) if x[0]]
        with lock:
            for what, ok in (("cookie", "signedin=yes" in e[1]), ("store", "store:yes" in e[1])):
                k = f"{how}, {what} " + ("error" if bad else "kept" if ok else "LOST"); stats[k] = stats.get(k, 0) + 1
            if bad or len(waits) in (1, 2) or ("flush" in how and "signedin=yes" not in e[1]): print("NOTE", how, bad[:1], note, "|", e[1].strip()[:80], flush=True)
        shutil.rmtree(folder, ignore_errors=True)
pw("warm", "open", URL); pw("warm", "close")
ts = [threading.Thread(target=worker, args=(n,)) for n in range(3)]
[t.start() for t in ts]; [t.join() for t in ts]
for k, v in sorted(stats.items()): print("RESULT", sys.platform, k, v, flush=True)
print("RESULT waits", sorted(waits), flush=True)
