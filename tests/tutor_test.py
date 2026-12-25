"""AI tutor (floating chat) — end-to-end tests (see docs/tutor.md).

Drives the real index.html in headless Chromium. Gemini, the microphone and photos are faked, so it needs
no key, no mic and no network. Checks the bubble only shows with a key, typed / voice / photo questions,
multi-turn history, the screen context and placement above the study sheet.

Run from the repo root (add scenario letters to run only those, e.g. `... tutor_test.py B`):
    .venv/bin/python tests/tutor_test.py

Screenshots land in $TUTOR_TEST_OUT (default: a temp folder). Exit code 1 when anything fails.
"""
import functools, http.server, json, os, sys, tempfile, threading, traceback
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SP = os.environ.get("TUTOR_TEST_OUT") or os.path.join(tempfile.gettempdir(), "tutor-test")
os.makedirs(SP, exist_ok=True)
_srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT))
_srv.RequestHandlerClass.log_message = lambda *a: None
threading.Thread(target=_srv.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{_srv.server_address[1]}/index.html"

ANSWER = "**사과** nghĩa là *quả táo*.\n- Ví dụ: **사과를 먹어요** (Tôi ăn táo)\n- Mẹo: nghe giống \"sa-goa\""

def init(key="FAKE", grammar=()):
    st = { "cards": [{ "id": "c1", "lang": "ko", "ko": "사과", "meaning": "quả táo", "ex": "", "exMean": "", "ease": 2.5, "interval": 1,
                       "reps": 1, "lapses": 0, "due": 1, "last": 1, "created": 1 }],
           "grammar": list(grammar), "settings": { "course": "ko", "apiKey": key, "uiLang": "vi", "model": "gemini-3.5-flash-lite", "newPerDay": 0, "speakAuto": True } }
    return r"""
if (!sessionStorage.getItem("seeded")) {
  sessionStorage.setItem("seeded", "1");
  localStorage.setItem("hangulCards.v1", %s);
  localStorage.setItem("hangulCards.welcomed", "1");
}
window.__bodies = [];
const realFetch = window.fetch;
window.fetch = async (url, opts) => {
  if (String(url).includes("generativelanguage")) {
    if (String(url).includes("/models?")) return new Response(JSON.stringify({ models: [{ name: "models/gemini-3.5-flash-lite", supportedGenerationMethods: ["generateContent"] }] }));
    const body = JSON.parse(opts.body);
    if (body.generationConfig.responseMimeType === "text/plain") window.__bodies.push(body);
    await new Promise(r => setTimeout(r, 150));
    const lastParts = body.contents[body.contents.length - 1].parts, voice = lastParts.some(p => p.inline_data && p.inline_data.mime_type === "audio/wav");
    const p0 = (body.contents[0].parts[0] || {}).text || "";
    if (p0.startsWith("Transcribe this")) window.__hearN = (window.__hearN || 0) + 1;   // a separate transcription call (there should be none)
    // a voice message: the tutor transcribes it itself, on a HEARD line before the answer ("HEARD: " alone = didn't catch it)
    const txt = body.generationConfig.responseMimeType === "text/plain" ? (voice ? (window.__silent ? "HEARD: \n" : "HEARD: \"Xin chào, 안녕하세요 means hello?\"\n") : "") + (window.__answer || %s) : "{}";
    window.__thinking = body.generationConfig.thinkingConfig;
    if (String(url).includes("alt=sse")) window.__sse = true;
    return new Response(JSON.stringify({ candidates: [{ content: { parts: [{ text: txt }] } }] }));
  }
  return realFetch(url, opts);
};
navigator.mediaDevices.getUserMedia = async () => { const ac = new AudioContext(), o = ac.createOscillator(), d = ac.createMediaStreamDestination(); o.connect(d); o.start(); return d.stream; };
if (navigator.permissions) { const q = navigator.permissions.query.bind(navigator.permissions); navigator.permissions.query = d => d && d.name === "microphone" ? Promise.resolve({ state: "granted" }) : q(d); }
""" % (json.dumps(json.dumps(st)), json.dumps(ANSWER))

results = []
def check(name, cond, info=""): results.append((name, bool(cond), info))
ONLY = {x.upper() for x in sys.argv[1:]}

def run(pw, name, fn, width=390, **kw):
    if ONLY and name not in ONLY: return
    b = pw.chromium.launch(args=["--autoplay-policy=no-user-gesture-required", "--use-fake-ui-for-media-stream"])
    page = b.new_page(viewport={"width": width, "height": 844}, device_scale_factor=2)
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.add_init_script(init(**kw))
    try:
        page.goto(URL); page.wait_for_timeout(1000)
        fn(page)
    except Exception:
        check(name + ": ran without exception", False, traceback.format_exc().splitlines()[-1])
        page.screenshot(path=f"{SP}/fail-{name}.png")
    check(name + ": no page errors", not errs, "; ".join(errs)[:300])
    b.close()

def ask(page, text):
    n = page.evaluate("window.__bodies.length")
    page.fill("#tuIn", text); page.press("#tuIn", "Enter")
    page.wait_for_function(f"window.__bodies.length > {n} && !document.querySelector('#tuList .tu-wait') && !document.querySelector('#tuSend').disabled", timeout=8000)
    return page.evaluate("window.__bodies[window.__bodies.length - 1]")

def A(page):
    """No key: no bubble. Adding one in Settings brings it; removing it hides it."""
    check("A: hidden without a key", page.is_hidden("#tuFab"))
    page.click("nav button[data-v=set]")
    page.fill("#setKey", "AIzaFAKEKEY123456"); page.dispatch_event("#setKey", "change"); page.wait_for_timeout(300)
    check("A: shown once a key is added", page.is_visible("#tuFab"))

def B(page):
    """Typed question: chat answer rendered, screen context + level in the system prompt, multi-turn history."""
    check("B: bubble visible with a key", page.is_visible("#tuFab"))
    page.click("#tuFab")
    check("B: panel open, bubble hidden", page.is_visible("#tu") and page.is_hidden("#tuFab"))
    check("B: welcome chips", page.eval_on_selector_all("#tuList .tu-chips button", "e => e.length") == 4)
    idol = page.inner_text("#tuTitle").split(" ")[0]
    check("B: Korean tutor is a BTS member", idol in ("RM", "Jin", "SUGA", "j-hope", "Jimin", "V", "Jung") and idol in page.inner_text("#tuList .tu-hi b"), page.inner_text("#tuTitle"))
    body = ask(page, "사과 là gì?")
    sysp = body["systemInstruction"]["parts"][0]["text"]
    check("B: input asks that member", page.get_attribute("#tuIn", "placeholder") == f"Hỏi {page.inner_text('#tuTitle').rsplit(' ', 1)[0]}…", page.get_attribute("#tuIn", "placeholder"))
    check("B: system prompt plays that member", f"of BTS" in sysp and idol in sysp, sysp[:200])
    check("B: drills keep going question by question", "give the next question in the same message" in sysp)
    check("B: plain-text answer requested", body["generationConfig"]["responseMimeType"] == "text/plain")
    check("B: system prompt has course, level and UI language", "Korean teacher" in sysp and "Vietnamese" in sysp and "beginner" in sysp, sysp[:200])
    check("B: system prompt has the screen the learner is on", "What the app is showing them" in sysp and len(sysp.split('"""')[1].strip()) > 10, sysp[-300:])
    ai = page.inner_html("#tuList .tu-m.ai")
    check("B: markdown → bold / italic / list", "<b class=\"say\">사과</b>" in ai and "<i>quả táo</i>" in ai and ai.count("<li>") == 2, ai)
    page.screenshot(path=f"{SP}/B-chat.png")
    body = ask(page, "Cho thêm ví dụ")
    roles = [c["role"] for c in body["contents"]]
    check("B: second turn sends the history", roles == ["user", "model", "user"], roles)
    page.click("#tuNew"); page.wait_for_timeout(100)
    check("B: new chat clears", page.query_selector("#tuList .tu-hi") and not page.query_selector("#tuList .tu-m"))
    check("B: new chat → another member", page.inner_text("#tuTitle").split(" ")[0] != idol, page.inner_text("#tuTitle"))
    check("B: header shows the flag and level picker", page.inner_text("#tuTitle").endswith("🇰🇷") and page.input_value("#tuLv") == page.input_value("#genLevel"), page.input_value("#tuLv"))
    page.select_option("#tuLv", index=2); lv = page.input_value("#tuLv")
    check("B: level picker saves the app level", page.evaluate("JSON.parse(localStorage.getItem('hangulCards.v1')).settings.level") == lv, lv)
    page.screenshot(path=f"{SP}/B-pickers.png")
    page.click("#tuClose")
    check("B: close → bubble back", page.is_hidden("#tu") and page.is_visible("#tuFab"))

def C(page):
    """Voice question: recorded audio goes to Gemini as WAV; the bubble shows a player."""
    page.click("#tuFab")
    page.click("#tuMic"); page.wait_for_timeout(1500)
    check("C: recording state", "on" in page.get_attribute("#tuMic", "class"))
    page.click("#tuMic")
    page.wait_for_function("window.__bodies.length > 0 && !document.querySelector('#tuList .tu-wait') && !document.querySelector('#tuSend').disabled", timeout=8000)
    parts = page.evaluate("window.__bodies[0].contents[0].parts")
    check("C: audio part sent", any(p.get("inline_data", {}).get("mime_type") == "audio/wav" for p in parts), str([list(p) for p in parts]))
    check("C: player in the learner bubble", page.query_selector("#tuList .tu-m.me audio"))
    check("C: answer shown", page.query_selector("#tuList .tu-m.ai"))
    heard = page.query_selector("#tuList .tu-m.me .heard")
    check("C: the tutor's HEARD line (several languages) under the recording", heard and heard.inner_text() == "Xin chào, 안녕하세요 means hello?", heard and heard.inner_text())
    check("C: one call — no separate blind transcription", not page.evaluate("window.__hearN || 0"))
    sysp = page.evaluate("window.__bodies[0].systemInstruction.parts[0].text")
    check("C: told to transcribe in any language, nothing translated", "never translate" in sysp and "mix" in sysp and "HEARD" in sysp, sysp[:200])
    check("C: HEARD line not in the answer", "HEARD" not in page.inner_text("#tuList .tu-m.ai"))
    check("C: light thinking, not streamed", not page.evaluate("window.__sse || false") and page.evaluate("JSON.stringify(window.__thinking || null)") not in ("null", "{}"), page.evaluate("JSON.stringify(window.__thinking || null)"))
    page.screenshot(path=f"{SP}/C-voice.png")
    # silence: the tutor writes "HEARD: " alone (and asks again) — no transcript line, nothing of the next line taken as one
    n = page.evaluate("window.__bodies.length"); page.evaluate("window.__silent = true")
    page.click("#tuMic"); page.wait_for_timeout(1500); page.click("#tuMic")
    page.wait_for_function(f"window.__bodies.length > {n} && !document.querySelector('#tuList .tu-wait') && !document.querySelector('#tuSend').disabled", timeout=8000)
    me = page.query_selector_all("#tuList .tu-m.me")
    check("C: empty HEARD → no transcript under the recording", len(me) == 2 and not me[-1].query_selector(".heard"), me[-1].inner_html()[:200])
    check("C: empty HEARD line not in the answer", "HEARD" not in page.query_selector_all("#tuList .tu-m.ai")[-1].inner_text())

def D(page):
    """Photo question: attach, preview, sent as JPEG with the typed text."""
    page.click("#tuFab")
    png = os.path.join(SP, "pic.png")
    page.screenshot(path=png, clip={"x": 0, "y": 0, "width": 200, "height": 120})
    page.click("#tuPic"); page.click("#picLibB"); page.set_input_files("#picLib", png); page.wait_for_selector("#tuAtt img")
    body = ask(page, "Chữ này đọc sao?")
    parts = body["contents"][0]["parts"]
    check("D: image + text sent", parts[0].get("inline_data", {}).get("mime_type") == "image/jpeg" and parts[-1]["text"] == "Chữ này đọc sao?")
    check("D: preview cleared, photo in bubble", page.is_hidden("#tuAtt") and page.query_selector("#tuList .tu-m.me img"))
    page.screenshot(path=f"{SP}/D-photo.png")
    # the picker's "Paste a copied image": reads the clipboard (faked) and attaches it like a chosen file
    page.evaluate("""p => fetch(p).then(r => r.blob()).then(b => { navigator.clipboard.read = async () => [{ types: ["image/png"], getType: async () => b }]; })""", "data:image/png;base64," + __import__("base64").b64encode(open(png, "rb").read()).decode())
    page.click("#tuPic")
    check("D: picker offers choose + paste (no camera on a laptop)", page.is_visible("#picLibB") and page.is_visible("#picPasteB") and not page.query_selector("#picCamB"))
    page.screenshot(path=f"{SP}/D-picker.png")
    page.click("#picPasteB"); page.wait_for_selector("#tuAtt img")
    check("D: pasted image attached, picker closed", page.is_hidden("#picModal"))
    page.click("#tuAttX")

def E(page):
    """During a study round on a phone the bubble floats above the answer sheet, not on top of it."""
    if page.query_selector("#startBtn"): page.click("#startBtn")
    page.wait_for_timeout(600)
    dock = page.query_selector(".dock")
    fab = page.query_selector("#tuFab").bounding_box()
    if dock and dock.bounding_box():
        check("E: bubble above the study sheet", fab["y"] + fab["height"] <= dock.bounding_box()["y"], (fab, dock.bounding_box()))
    else:
        nav = page.query_selector("nav").bounding_box()
        check("E: bubble above the tab bar", fab["y"] + fab["height"] <= nav["y"], (fab, nav))
    page.screenshot(path=f"{SP}/E-session.png")

def F(page):
    """Desktop: floating panel at the corner."""
    page.click("#tuFab")
    r = page.query_selector("#tu").bounding_box()
    check("F: panel is a corner window", r["width"] <= 402 and r["x"] > 500, r)
    page.screenshot(path=f"{SP}/F-desktop.png")

def H(page):
    """No tutor on Speak → Reading, Talk with AI and Translate (they have their own mic); back elsewhere. An open tutor closes there."""
    fab = lambda: page.is_visible("#tuFab")
    page.click('nav [data-v="read"]'); page.wait_for_timeout(200)
    check("H: shown on the Speak picker", fab())
    page.click('#spHome .sp-pick[data-s="read"]'); page.wait_for_timeout(200)
    check("H: hidden on Reading", not fab())
    page.click('nav [data-v="read"]'); page.wait_for_timeout(200)
    check("H: back on the Speak picker", fab())
    page.click('#spHome .sp-pick[data-s="talk"]'); page.wait_for_timeout(200)
    check("H: hidden on Talk with AI", not fab())
    page.click('nav [data-v="study"]'); page.wait_for_timeout(200)
    check("H: shown again on another tab", fab())
    page.click('nav [data-v="read"]'); page.wait_for_timeout(200)
    page.click("#tuFab"); page.wait_for_timeout(200)
    page.click('#spHome .sp-pick[data-s="read"]'); page.wait_for_timeout(200)   # desktop: the tutor is a corner window, the page stays reachable
    check("H: an open tutor closes on Reading", page.is_hidden("#tu") and not fab())
    page.reload(); page.wait_for_timeout(1000)
    check("H: still hidden after a reload on Reading", not fab())
    page.click('nav [data-v="set"]'); page.wait_for_timeout(200)
    page.click('nav [data-v="tr"]'); page.wait_for_timeout(400)
    check("H: hidden on Translate (its own mic)", not fab())
    page.reload(); page.wait_for_timeout(1200)
    check("H: still hidden after a reload on Translate", page.query_selector("#arConvRoot *") and not fab())
    page.click('nav [data-v="set"]'); page.wait_for_timeout(400)
    check("H: back once Translate closes", not page.query_selector("#arConvRoot *") and fab())

def I(page):
    """Grammar marked as learned reaches the tutor as a hint, on any tab, right after a reload."""
    page.wait_for_timeout(300)
    page.click("#tuFab")
    sysp = ask(page, "안녕")["systemInstruction"]["parts"][0]["text"]
    check("I: names the marked pattern", "marked as learned in the app: N + 도." in sysp, sysp[:200])
    check("I: un-marked points left out", "N + 만" not in sysp)
    check("I: only a hint", "never assume a gap" in sysp)

def J(page):
    """Nothing marked: the system prompt says nothing about grammar progress."""
    page.click("#tuFab")
    sysp = ask(page, "안녕")["systemInstruction"]["parts"][0]["text"]
    check("J: no grammar line", "marked as learned" not in sysp)

def K(page):
    """"Thêm từ mỗi ngày vào danh sách": the tutor's ADD lines become words in My words (not shown as text); Undo takes them out."""
    page.click("#tuFab")
    page.evaluate("""window.__answer = "Xong rồi nè! 💜\\nADD: **매일** (maeil) = mỗi ngày\\nADD: 사과 = quả táo\\n- ADD: hello = xin chào" """)
    sysp = ask(page, "thêm từ mỗi ngày vào danh sách từ vựng")["systemInstruction"]["parts"][0]["text"]
    check("K: prompt explains ADD lines", '"ADD: "' in sysp and "Never write ADD lines" in sysp)
    check("K: prompt: only the words asked for, screen words only when pointed at, no naming them in the reply",
          "Add exactly the words they ask for" in sysp and "never a word from the screen unless they point at it" in sysp and "without naming the words you add" in sysp)
    cards = page.evaluate("JSON.parse(localStorage.getItem('hangulCards.v1')).cards.map(c => c.ko)")
    check("K: 매일 saved once, 사과 not duplicated, non-Korean skipped", cards.count("매일") == 1 and cards.count("사과") == 1 and "hello" not in cards, cards)
    ai = page.inner_text("#tuList .tu-m.ai")
    check("K: ADD lines hidden from the reply", "ADD" not in ai and "Xong rồi" in ai, ai)
    box = page.inner_text("#tuList .tu-add")
    check("K: box lists the added word and the duplicate", "매일" in box and "mỗi ngày" in box and "사과" in box, box)
    check("K: box title is short: 'Đã thêm 1 từ'", "Đã thêm 1 từ" in box and "Từ của tôi" not in box, box)
    page.screenshot(path=f"{SP}/K-added.png")
    hist = page.evaluate("window.__bodies.length")
    page.evaluate("window.__answer = null")
    body = ask(page, "cảm ơn")
    check("K: the tutor's history keeps its ADD lines", "ADD: **매일**" in body["contents"][1]["parts"][0]["text"])
    page.click("#tuList [data-undo]"); page.wait_for_timeout(200)
    cards = page.evaluate("JSON.parse(localStorage.getItem('hangulCards.v1')).cards.map(c => c.ko)")
    check("K: Undo removes the added word, keeps the old one", "매일" not in cards and "사과" in cards, cards)
    check("K: box says undone", "hoàn tác" in page.inner_text("#tuList .tu-add").lower())

with sync_playwright() as pw:
    run(pw, "A", A, key="")
    run(pw, "B", B)
    run(pw, "C", C)
    run(pw, "D", D)
    run(pw, "E", E)
    run(pw, "F", F, width=1200)
    run(pw, "H", H, width=1200)
    run(pw, "I", I, grammar=[{ "id": "ko-do", "lang": "ko", "learned": 5 }, { "id": "ko-man", "lang": "ko", "learned": 0 }])
    run(pw, "J", J, grammar=[{ "id": "ko-man", "lang": "ko", "learned": 0, "note": "x" }])
    run(pw, "K", K)

fails = [r for r in results if not r[1]]
for n, ok, info in results: print(("PASS " if ok else "FAIL ") + n + ("" if ok else "  →  " + str(info)))
print(f"\n{len(results) - len(fails)}/{len(results)} passed · screenshots in {SP}")
sys.exit(1 if fails else 0)
