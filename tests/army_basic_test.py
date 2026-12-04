"""ARMY → BTS Live, ⚡ Basic engine on Android: every sentence must come through whole, once.

Android's one-sentence mode stopped at each short pause and lost what was said while it restarted, so a fast live came out
as scattered words. BTS Live now listens continuously on Android too; this drives the real index.html with an Android user
agent and a fake recogniser that repeats earlier text the ways Android does, and checks the transcript.

Run from the repo root:
    .venv/bin/python tests/army_basic_test.py
"""
import functools, http.server, json, os, sys, threading
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT))
_srv.RequestHandlerClass.log_message = lambda *a: None
threading.Thread(target=_srv.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{_srv.server_address[1]}/index.html"
UA = "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36"

def init():
    st = { "settings": { "course": "ko", "uiLang": "en", "armyEngine": "free", "newPerDay": 0 } }
    return r"""
if (!sessionStorage.getItem("seeded")) {
  sessionStorage.setItem("seeded", "1");
  localStorage.setItem("hangulCards.v1", %s);
  localStorage.setItem("hangulCards.welcomed", "1");
}
window.__srs = [];
class FakeSR {
  constructor(){ this.on = false; window.__srs.push(this); }
  start(){ this.on = true; this.starts = (this.starts || 0) + 1; setTimeout(() => this.onstart && this.onstart(), 0); }
  stop(){ this.on = false; setTimeout(() => this.onend && this.onend(), 10); }
  abort(){ this.on = false; }
}
// emit([[text, final], ...], resultIndex): one onresult event with that results list
window.__emit = (list, idx = 0) => {
  const r = window.__srs[window.__srs.length - 1];
  const results = list.map(([t, f]) => Object.assign([{ transcript: t }], { isFinal: f }));
  r.onresult({ resultIndex: idx, results });
};
window.__end = () => { const r = window.__srs[window.__srs.length - 1]; r.onend(); };
window.SpeechRecognition = window.webkitSpeechRecognition = FakeSR;
window.fetch = async () => new Response("{}", { status: 500 });   // no translators: only the transcript matters here
if (navigator.permissions) { const q = navigator.permissions.query.bind(navigator.permissions); navigator.permissions.query = d => d && d.name === "microphone" ? Promise.resolve({ state: "granted" }) : q(d); }
""" % json.dumps(json.dumps(st))

results = []
def check(name, cond, info=""): results.append((name, bool(cond), info))

S1, S2, S3 = "안녕하세요 여러분", "오늘 정말 재밌었어요", "다음에 또 만나요"

def start(page):
    page.click('nav [data-v="army"]'); page.wait_for_timeout(300)
    page.click('#v-army .ar-pick[data-m="bts"]'); page.wait_for_timeout(300)
    page.click("#arGo"); page.wait_for_timeout(200)

def lines(page): return page.evaluate("[...document.querySelectorAll('#arHist li .ko')].map(e => [...e.childNodes].filter(n => !(n.classList && n.classList.contains('fl'))).map(n => n.textContent).join('').trim())")

def scenario(pw, name, steps, want):
    b = pw.chromium.launch()
    page = b.new_page(user_agent=UA, viewport={"width": 390, "height": 844})
    errs = []; page.on("pageerror", lambda e: errs.append(str(e)))
    page.add_init_script(init())
    page.goto(URL); page.wait_for_timeout(800)
    start(page)
    check(f"{name}: listens continuously on Android", page.evaluate("window.__srs.at(-1).continuous === true"))
    for s in steps:
        if s == "pause": page.wait_for_timeout(1500)   # longer than the 1.1 s "words stopped changing" commit
        elif s == "end": page.evaluate("window.__end()"); page.wait_for_timeout(50)
        else: page.evaluate("([l, i]) => window.__emit(l, i)", s); page.wait_for_timeout(60)
    page.wait_for_timeout(1500)
    got = lines(page)
    check(f"{name}: every sentence whole, once", [x.replace(" ", "") for x in got] == [x.replace(" ", "") for x in want], f"got {got}")
    check(f"{name}: no page errors", not errs, "; ".join(errs)[:300])
    b.close()

with sync_playwright() as pw:
    # A — Android re-sends the whole text so far in every result (cumulative), at growing indexes
    scenario(pw, "A cumulative", [
        ([["안녕하세요", False]], 0),
        ([["안녕하세요", True]], 0),
        ([["안녕하세요", True], ["안녕하세요 여러분", True]], 1),
        "pause",
        ([["안녕하세요", True], ["안녕하세요 여러분", True], ["안녕하세요 여러분 오늘 정말", False]], 2),
        ([["안녕하세요", True], ["안녕하세요 여러분", True], ["안녕하세요 여러분 오늘 정말 재밌었어요", True]], 2),
        "pause",
    ], [S1, S2])

    # B — resultIndex stays 0 and earlier finals come again in every event; each new sentence is its own result
    scenario(pw, "B resend from 0", [
        ([["안녕하세요 여러분", False]], 0),
        ([["안녕하세요 여러분", True]], 0),
        ([["안녕하세요 여러분", True], ["오늘 정말", False]], 0),
        ([["안녕하세요 여러분", True], ["오늘 정말 재밌었어요", True]], 0),
        ([["안녕하세요 여러분", True], ["오늘 정말 재밌었어요", True], ["다음에", False]], 0),
        ([["안녕하세요 여러분", True], ["오늘 정말 재밌었어요", True], ["다음에 또 만나요", True]], 0),
        "pause",
    ], [S1, S2, S3])

    # C — no pauses at all (a fast live): sentences follow each other, and the session ends and restarts midway
    scenario(pw, "C fast + restart", [
        ([["안녕하세요 여러분", True]], 0),
        ([["안녕하세요 여러분", True], ["오늘 정말 재밌었어요", True]], 1),
        "end",
        ([["다음에 또", False]], 0),
        ([["다음에 또 만나요", True]], 0),
        "end",
    ], [S1, S2, S3])

    # the interpreter keeps one-sentence mode on Android (the recogniser ending is what ends the turn)
    b = pw.chromium.launch()
    page = b.new_page(user_agent=UA, viewport={"width": 390, "height": 844})
    page.add_init_script(init()); page.goto(URL); page.wait_for_timeout(800)
    page.click('nav [data-v="tr"]'); page.wait_for_timeout(400)
    page.click("#arConv .ar-pane.me .ar-mic"); page.wait_for_timeout(300)
    check("interpreter: one sentence per session on Android", page.evaluate("window.__srs.length && window.__srs.at(-1).continuous === false"))
    b.close()

bad = [r for r in results if not r[1]]
for n, ok, info in results: print(("PASS " if ok else "FAIL ") + n + ("" if ok or not info else "  — " + info))
print(f"\n{len(results) - len(bad)}/{len(results)} passed")
sys.exit(1 if bad else 0)
