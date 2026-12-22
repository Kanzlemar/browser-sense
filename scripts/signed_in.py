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
    r = subprocess.run([sys.executable, PW, "--session=" + session, *args], capture_output=True, text=True, encoding="utf-8", errors="replace", env={**os.environ, "PW_BROWSER_MODE": "standalone"})
    return r.returncode, r.stdout + r.stderr, round(time.monotonic() - began, 1)
def files(prof):
    out = {}
    for place in ("Default/Network", "Default"):
        for p in sorted((pathlib.Path(prof) / place).glob("Cookies*")):
            s = p.stat(); out[place[-7:] + "/" + p.name] = (s.st_size, round(s.st_mtime, 2))
    return out
def worker(n):
    turn = n
    while time.monotonic() < END:
        turn += 1; how = ("headless close", "headed close", "headed replaced")[turn % 3]
        s = f"w{n}-{turn}"; folder = tempfile.mkdtemp(prefix="bs-signed-"); p = os.path.join(folder, "p"); prof = ("--profile", p)
        a = pw(s, "open", *(["--headed"] if "headed" in how else []), *prof, URL)
        b = pw(s, "eval", "() => { document.cookie = 'signedin=yes; max-age=9999'; localStorage.setItem('signedin', 'yes') }")
        note = ""; f = (0, "", 0)
        if "flush" in how:
            was = files(p); began = time.monotonic(); f = pw(s, "--raw", "run-code", "--filename=" + str(FLUSH))
            while files(p) == was and time.monotonic() - began < 6: time.sleep(0.05)
            took = round(time.monotonic() - began, 2); waits.append(took); note = f"flush said {f[1].strip()[-80:]} file changed after {took}s {was} -> {files(p)}"
        if "replaced" in how: c = pw(s, "open", *prof, "--mobile", URL); s2 = s
        else: c = pw(s, "close"); s2 = s + "b"; waits.append(c[2])
        d = pw(s2, "open", *prof, URL); e = pw(s2, "--raw", "eval", "() => document.cookie + ' store:' + localStorage.getItem('signedin')"); pw(s2, "close")
        bad = [x[1][-300:] for x in (a, b, f, c, d, e) if x[0]]
        with lock:
            for what, ok in (("cookie", "signedin=yes" in e[1]), ("store", "store:yes" in e[1])):
                k = f"{how}, {what} " + ("error" if bad else "kept" if ok else "LOST"); stats[k] = stats.get(k, 0) + 1
            if bad or "signedin=yes" not in e[1]: print("NOTE", how, bad[:1], note, "|", e[1].strip()[:80], flush=True)
        shutil.rmtree(folder, ignore_errors=True)
pw("warm", "open", URL); pw("warm", "close")
ts = [threading.Thread(target=worker, args=(n,)) for n in range(2)]
[t.start() for t in ts]; [t.join() for t in ts]
for k, v in sorted(stats.items()): print("RESULT", sys.platform, k, v, flush=True)
print("RESULT waits", sorted(waits), flush=True)
