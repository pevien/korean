"""Speak → Reading: ✨ AI voice (Gemini TTS) with the device voice as fallback (see sayLine() in index.html).

Drives the real index.html in headless Chromium. Gemini's TTS answer is faked: a 24 kHz PCM "reading" with one tone
per line and pauses between them (plus a short pause inside a line, which must not be taken for a sentence break).
speechSynthesis is faked too, so we see whether the device voice was used.

Checks: one request per passage, clips cached (playing again costs nothing), out of quota / no key / AI voice off /
a reading that can't be cut into the sentences → the device voice; with Drive sync on, the clips go to Drive and another
device downloads them instead of asking Gemini (Drive is faked in Python, shared by both "devices").

Run from the repo root (add scenario letters to run only those, e.g. `... ai_voice_test.py B`):
    .venv/bin/python tests/ai_voice_test.py
"""
import functools, http.server, json, os, sys, threading, traceback
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT))
_srv.RequestHandlerClass.log_message = lambda *a: None
threading.Thread(target=_srv.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{_srv.server_address[1]}/index.html"

SENTS = [{ "ko": "민수: 안녕하세요, 만나서 반가워요.", "meaning": "Hi" }, { "ko": "어디에서 왔어요?", "meaning": "Where from?" }, { "ko": "저는 베트남에서 왔어요.", "meaning": "From Vietnam" }]

def init(key=True, mode="ok", ai_voice=None, sync=False):
    settings = { "course": "ko", "uiLang": "en", "voice": "Yuna", "rate": 1, "model": "gemini-3.5-flash-lite" }
    if key: settings["apiKey"] = "FAKE"
    if ai_voice is not None: settings["aiVoice"] = ai_voice
    st = { "cards": [], "passages": [{ "id": "p1", "lang": "ko", "title": "Test", "titleMean": "", "created": 1, "vocab": [], "sentences": SENTS }], "settings": settings }
    return r"""
if (!sessionStorage.getItem("seeded")) {
  sessionStorage.setItem("seeded", "1");
  localStorage.setItem("hangulCards.v1", %s);
  localStorage.setItem("hangulCards.welcomed", "1");
  localStorage.setItem("hangulCards.voiceGoogle", "1");
  if (%s) {
    localStorage.setItem("hangulCards.sync", JSON.stringify({ clientId: "test.apps.googleusercontent.com", on: true, last: 1, fileId: "" }));
    localStorage.setItem("hangulCards.gtoken", JSON.stringify({ t: "TOKEN", exp: Date.now() + 3600e3 }));
  }
}
const MODE = %s;
window.__tts = []; window.__said = [];
// a fake reading: per line, speech as long as the line (with a short breath inside), then a 0.7 s pause
function fakePcm(lines){
  const rate = 24000, parts = [];
  const tone = ms => { const n = rate * ms / 1000, a = new Int16Array(n); for (let i = 0; i < n; i++) a[i] = Math.round(8000 * Math.sin(i / 6)); return a; };
  const quiet = ms => new Int16Array(rate * ms / 1000);
  parts.push(quiet(200));
  lines.forEach(l => { const ms = 60 * l.replace(/\s/g, "").length + 200; parts.push(tone(ms / 2), quiet(100), tone(ms / 2), quiet(700)); });
  // Gemini sometimes ends on two crackles after the last word: hiss-like bursts that must not stay in the last clip
  const crackle = ms => { const n = rate * ms / 1000, a = new Int16Array(n); for (let i = 0; i < n; i++) a[i] = Math.round((Math.random() * 2 - 1) * 2500); return a; };
  parts.push(crackle(90), quiet(200), crackle(90), quiet(300));
  const len = parts.reduce((x, p) => x + p.length, 0), pcm = new Int16Array(len); let o = 0; parts.forEach(p => { pcm.set(p, o); o += p.length; });
  const bytes = new Uint8Array(pcm.buffer); let bin = ""; for (let i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
  return btoa(bin);
}
const realFetch = window.fetch;
window.fetch = async (url, opts) => {
  url = String(url);
  if (url.includes("generativelanguage")) {
    if (url.includes("/models?")) return new Response(JSON.stringify({ models: [
      { name: "models/gemini-3.5-flash-lite", supportedGenerationMethods: ["generateContent"] },
      { name: "models/gemini-3.1-flash-tts-preview", supportedGenerationMethods: ["generateContent"] },
      { name: "models/gemini-3.1-pro-tts-preview", supportedGenerationMethods: ["generateContent"] }] }));
    const body = JSON.parse(opts.body);
    if (body.generationConfig && body.generationConfig.responseModalities) {
      const text = body.contents[0].parts[0].text;
      window.__tts.push({ url, text, voice: body.generationConfig.speechConfig.voiceConfig.prebuiltVoiceConfig.voiceName });
      await new Promise(r => setTimeout(r, 200));
      if (MODE === "quota") return new Response(JSON.stringify({ error: { code: 429, message: "Quota exceeded for metric: generate_requests_per_model_per_day", details: [{ violations: [{ quotaId: "GenerateRequestsPerDayPerProjectPerModel-FreeTier" }] }] } }), { status: 429 });
      const notes = text.split("### TRANSCRIPT\n")[0], lines = text.split("### TRANSCRIPT\n")[1].split("\n");
      // "mismatch": the model ran two lines together — 2 pieces for 3 sentences
      // "leak": the model read the director's notes aloud before the text (a long English piece in front)
      const said = MODE === "mismatch" ? [lines[0] + lines[1], ...lines.slice(2)] : MODE === "leak" ? [notes.slice(0, 160), ...lines] : lines;
      return new Response(JSON.stringify({ candidates: [{ content: { parts: [{ inlineData: { mimeType: "audio/L16;codec=pcm;rate=24000", data: fakePcm(said) } }] } }] }));
    }
    return new Response(JSON.stringify({ candidates: [{ content: { parts: [{ text: "{}" }] } }] }));
  }
  return realFetch(url, opts);
};
const fake = { speaking: false, pending: false, cur: null, t: null,
  getVoices: () => [{ name: "Yuna", lang: "ko-KR" }], addEventListener(){}, onvoiceschanged: null,
  cancel(){ clearTimeout(this.t); const u = this.cur; this.cur = null; this.speaking = false; if (u && u.onerror) u.onerror({}); },
  speak(u){ __said.push(u.text); this.cur = u; this.speaking = true; if (u.onstart) u.onstart({});
    this.t = setTimeout(() => { this.speaking = false; this.cur = null; if (u.onend) u.onend({}); }, 300); } };
Object.defineProperty(window, "speechSynthesis", { value: fake, configurable: true });
window.SpeechSynthesisUtterance = function(text){ this.text = text; };
""" % (json.dumps(json.dumps(st)), "true" if sync else "false", json.dumps(mode))

results = []
def check(name, cond, info=""): results.append((name, bool(cond), info))
ONLY = {x.upper() for x in sys.argv[1:]}

# a fake Drive appDataFolder: name → bytes, shared by every browser in this run
DRIVE = {}
def drive_route(route):
    req, url = route.request, route.request.url
    if "/upload/drive/" in url and req.method == "POST":
        body = req.post_data_buffer or b""
        import re
        m = re.search(rb'"name":"([^"]+)"', body); name = m.group(1).decode() if m else ""
        if name.startswith("voice-"):
            b = body.split(b"\r\n", 1)[0]            # --boundary
            part = body.split(b + b"\r\n")[2]        # the audio part
            DRIVE[name] = part.split(b"\r\n\r\n", 1)[1].rsplit(b"\r\n" + b + b"--", 1)[0]
        return route.fulfill(status=200, content_type="application/json", body=json.dumps({ "id": name or "F1" }))
    if req.method in ("PATCH", "DELETE"):
        if req.method == "DELETE": DRIVE.pop(url.split("/files/")[1].split("?")[0], None)
        return route.fulfill(status=200, content_type="application/json", body="{}")
    if "alt=media" in url:
        fid = url.split("/files/")[1].split("?")[0]
        if fid in DRIVE: return route.fulfill(status=200, content_type="audio/wav", body=DRIVE[fid])
        return route.fulfill(status=404, body="")
    from urllib.parse import unquote
    import re
    names = re.findall(r"name='(voice-[^']+)'", unquote(url))
    return route.fulfill(status=200, content_type="application/json", body=json.dumps({ "files": [{ "id": n, "name": n } for n in names if n in DRIVE] }))

def run(pw, name, fn, **kw):
    if ONLY and name not in ONLY: return
    b = pw.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
    page = b.new_page(viewport={"width": 390, "height": 844})
    page.route("https://www.googleapis.com/**", drive_route)
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.add_init_script(init(**kw))
    try:
        page.goto(URL); page.wait_for_timeout(1000)
        fn(page)
    except Exception:
        check(name + ": ran without exception", False, traceback.format_exc()[-600:])
    check(name + ": no page errors", not errs, "; ".join(errs)[:300])
    b.close()

def open_reader(page):
    page.click('nav [data-v="read"]'); page.wait_for_timeout(300)
    page.click('#spHome .sp-pick[data-s="read"]'); page.wait_for_timeout(300)
    page.click('#passList li[data-id="p1"]'); page.wait_for_timeout(300)

def play_all(page):
    page.click("#pPlay")
    page.wait_for_function("document.querySelector('#pTurn').textContent.includes('Finished')", timeout=20000)

tts = lambda page: page.evaluate("__tts")
said = lambda page: page.evaluate("__said")
# the clips saved on this device (IndexedDB "growpv-voice")
clips = lambda page: page.evaluate("""new Promise(res => { const r = indexedDB.open("growpv-voice", 1);
  r.onupgradeneeded = () => r.result.createObjectStore("clips");
  r.onsuccess = () => { const q = r.result.transaction("clips").objectStore("clips").getAllKeys(); q.onsuccess = () => res(q.result); }; })""")

def A(page):
    """Key + AI voice: one request for the whole passage, every sentence from its clip, replay costs nothing."""
    open_reader(page); play_all(page)
    t = tts(page)
    check("A: one TTS request for the passage", len(t) == 1, len(t))
    check("A: Flash TTS model, not Pro", t and "flash-tts" in t[0]["url"], t and t[0]["url"])
    check("A: prompt asks for natural intonation", t and "questions rise" in t[0]["text"], t and t[0]["text"][:200])
    check("A: speaker label dropped, every line sent", t and "민수" not in t[0]["text"] and "어디에서 왔어요?" in t[0]["text"], t and t[0]["text"])
    check("A: device voice not used", said(page) == [], said(page))
    check("A: 3 clips cached", len(clips(page)) == 3, clips(page))
    # clip lengths in ms: speech (60 ms per character + 200, plus the 100 ms breath) and ~280 ms of margin; no crackles at the end
    durs = page.evaluate("""new Promise(res => { const r = indexedDB.open("growpv-voice", 1);
      r.onsuccess = () => { const q = r.result.transaction("clips").objectStore("clips").getAll(); q.onsuccess = () => res(q.result.map(b => (b.size - 44) / 48)); }; })""")
    want = sorted(60 * len(x.replace(" ", "")) + 300 for x in ["안녕하세요, 만나서 반가워요.", "어디에서 왔어요?", "저는 베트남에서 왔어요."])
    check("A: clips hold their sentence and no crackles", len(durs) == 3 and all(abs(d - w) < 450 for d, w in zip(sorted(durs), want)), (sorted(durs), want))
    page.reload(); page.wait_for_timeout(1000)   # the clips now come from IndexedDB
    open_reader(page); play_all(page)
    check("A: replay after reload makes no request", tts(page) == [], len(tts(page)))
    check("A: replay still uses the clips", said(page) == [], said(page))
    page.click("#sentList .sent .smic"); page.wait_for_timeout(300)
    page.click("#cListen"); page.wait_for_timeout(500)
    check("A: coach 🔊 uses the clip too", said(page) == [] and tts(page) == [], (said(page), len(tts(page))))

def B(page):
    """Out of free requests (429 per day): the device voice reads, the AI voice waits until the quota resets."""
    open_reader(page); play_all(page)
    check("B: device voice read every sentence", len(said(page)) == 3, said(page))
    blk = page.evaluate("JSON.parse(localStorage.getItem('hangulCards.aiVoiceBlock') || 'null')")
    check("B: blocked for hours (daily quota)", blk and blk["until"] - page.evaluate("Date.now()") > 3600e3 - 60e3 or blk and blk["until"] > page.evaluate("Date.now()") + 60e3, blk)
    play_all(page)
    check("B: no new request while blocked", len(tts(page)) == 1, len(tts(page)))

def C(page):
    """No key: device voice, no request."""
    open_reader(page); play_all(page)
    check("C: no TTS request", tts(page) == [], tts(page))
    check("C: device voice used", len(said(page)) == 3, said(page))

def D(page):
    """The reading can't be cut into the 3 sentences: device voice, and the passage isn't sent again."""
    open_reader(page); play_all(page)
    check("D: device voice used", len(said(page)) == 3, said(page))
    check("D: nothing cached", clips(page) == [], clips(page))
    play_all(page)
    check("D: not requested again", len(tts(page)) == 1, len(tts(page)))

def G(page):
    """The model read its instructions aloud first: that piece is dropped, each sentence still gets its own clip."""
    open_reader(page); play_all(page)
    check("G: device voice not used", said(page) == [], said(page))
    check("G: 3 clips cached", len(clips(page)) == 3, clips(page))
    durs = page.evaluate("""new Promise(res => { const r = indexedDB.open("growpv-voice", 1);
      r.onsuccess = () => { const q = r.result.transaction("clips").objectStore("clips").getAll(); q.onsuccess = () => res(q.result.map(b => (b.size - 44) / 48)); }; })""")
    want = sorted(60 * len(x.replace(" ", "")) + 300 for x in ["안녕하세요, 만나서 반가워요.", "어디에서 왔어요?", "저는 베트남에서 왔어요."])
    check("G: clips hold their own sentence, not the instructions", len(durs) == 3 and all(abs(d - w) < 450 for d, w in zip(sorted(durs), want)), (sorted(durs), want))

def E(page):
    """AI voice switched off in ⚙: device voice, no request; the switch shows it."""
    open_reader(page)
    page.click("#pOptBtn"); page.wait_for_timeout(200)
    check("E: switch shows off", not page.is_checked("#pAiVoice"))
    page.keyboard.press("Escape"); page.click("#rdTitle")
    play_all(page)
    check("E: no TTS request", tts(page) == [], tts(page))
    check("E: device voice used", len(said(page)) == 3, said(page))

def F1(page):
    """Device 1, Drive sync on: makes the voice once and puts one clip per sentence on Drive."""
    open_reader(page); play_all(page)
    check("F1: one TTS request", len(tts(page)) == 1, len(tts(page)))
    page.wait_for_timeout(800)
    check("F1: 3 clips uploaded to Drive", len(DRIVE) == 3 and all(n.startswith("voice-") and n.endswith(".wav") for n in DRIVE), list(DRIVE))
    check("F1: uploaded clips are WAV", all(v[:4] == b"RIFF" for v in DRIVE.values()), [v[:4] for v in DRIVE.values()])

def F2(page):
    """Device 2, same Drive: downloads the clips — no Gemini request, no device voice."""
    open_reader(page); play_all(page)
    check("F2: no TTS request", tts(page) == [], len(tts(page)))
    check("F2: device voice not used", said(page) == [], said(page))
    check("F2: clips saved on this device", len(clips(page)) == 3, clips(page))

with sync_playwright() as pw:
    run(pw, "A", A)
    run(pw, "B", B, mode="quota")
    run(pw, "C", C, key=False)
    run(pw, "D", D, mode="mismatch")
    run(pw, "E", E, ai_voice=False)
    run(pw, "G", G, mode="leak")
    if not ONLY or "F" in ONLY:
        DRIVE.clear(); ONLY.discard("F")
        run(pw, "F1", F1, sync=True)
        run(pw, "F2", F2, sync=True, key=False)

fails = [r for r in results if not r[1]]
for n, ok, info in results: print(("PASS " if ok else "FAIL ") + n + ("" if ok else f"  — {info}"))
print(f"\n{len(results) - len(fails)}/{len(results)} passed")
sys.exit(1 if fails else 0)
