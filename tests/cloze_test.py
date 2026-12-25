"""Fill in the blank (cz2pick / cz2type) — end-to-end tests (see docs/study.md, "Fill in the blank").

Drives the real index.html in headless Chromium with Gemini faked, so it needs no key and no network. Checks that AI
writes each word's question once and it's kept on the card (an unusable answer is dropped), that the sentence shows
without its translation, that the options keep the answer's form, that the answer reveals the translation and an
explanation in the app's language, and that a typed answer in another correct form is checked by Gemini.

Run from the repo root (add scenario letters to run only those, e.g. `... cloze_test.py B`):
    .venv/bin/python tests/cloze_test.py

Screenshots land in $CLOZE_TEST_OUT (default: a temp folder). Exit code 1 when anything fails.
"""
import functools, http.server, json, os, sys, tempfile, threading, traceback
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SP = os.environ.get("CLOZE_TEST_OUT") or os.path.join(tempfile.gettempdir(), "cloze-test")
os.makedirs(SP, exist_ok=True)
_srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT))
_srv.RequestHandlerClass.log_message = lambda *a: None
threading.Thread(target=_srv.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{_srv.server_address[1]}/index.html"

ALL = ["ko2m", "listen2m", "listen2kc", "m2ko", "listen2ko", "ko2say", "m2say", "cz2pick", "cz2type"]
WORDS = [  # word, meaning, example, translation
    ("먹다", "ăn", "어제 친구랑 비빔밥을 먹었어요.", "Hôm qua mình ăn bibimbap với bạn."),
    ("사과", "quả táo", "아침에 사과를 먹어요.", "Buổi sáng mình ăn táo."),
    ("학교", "trường học", "", ""),                       # no example: AI writes the sentence too
    ("책", "sách", "도서관에서 책을 읽어요.", "Mình đọc sách ở thư viện."),   # AI's answer isn't in the sentence: dropped
]
# what the fake Gemini answers per word
FAKE = {
    "먹다": { "a": "먹었어요", "d": ["먹어요", "먹다", "마셨어요"], "whyA": "먹다 (ăn) + 었어요: đuôi quá khứ lịch sự; câu có 어제 (hôm qua) nên dùng quá khứ.",
             "whyD": ["먹어요 là hiện tại — câu có 어제 nên cần quá khứ 먹었어요.", "먹다 là dạng từ điển, không dùng làm đuôi câu.", "마시다 là uống — không ai uống bibimbap."] },
    "사과": { "a": "사과를", "d": ["사과가", "사과", "의자를"], "whyA": "사과 (quả táo) + 를: tân ngữ của 먹어요.", "whyD": ["가 là tiểu từ chủ ngữ — tân ngữ cần 를.", "Thiếu tiểu từ tân ngữ 를.", "Ghế không ăn được."] },
    "학교": { "ex": "저는 매일 학교에 가요.", "exMean": "Ngày nào mình cũng đi học.", "a": "학교에", "d": ["학교를", "학교", "냉장고에"],
             "whyA": "학교 (trường học) + 에: chỉ nơi đến của 가요.", "whyD": ["가다 chỉ nơi đến bằng 에, không phải 를.", "Thiếu 에 chỉ nơi đến.", "Không đi vào tủ lạnh mỗi ngày."] },
    "책": { "a": "책들을", "d": ["물", "바람", "소리"], "whyA": "x", "whyD": ["x", "x", "x"] },
}

def card(i):
    w, m, ex, exm = WORDS[i]
    return { "id": f"c{i}", "lang": "ko", "ko": w, "meaning": m, "ex": ex, "exMean": exm, "ease": 2.5, "interval": 1, "reps": 1,
             "lapses": 0, "due": 1 + i, "last": 1, "created": i + 1 }

def init(modes, ui="vi", key="FAKE"):
    st = { "cards": [card(i) for i in range(len(WORDS))],
           "settings": { "course": "ko", "apiKey": key, "uiLang": ui, "model": "gemini-3.5-flash-lite", "newPerDay": 0, "speakAuto": True,
                         "modes": { m: m in modes for m in ALL } } }
    return r"""
if (!sessionStorage.getItem("seeded")) {
  sessionStorage.setItem("seeded", "1");
  localStorage.setItem("hangulCards.v1", %s);
  localStorage.setItem("hangulCards.welcomed", "1");
}
const FAKE = %s;
window.__prompts = [];
const realFetch = window.fetch;
window.fetch = async (url, opts) => {
  if (String(url).includes("generativelanguage")) {
    if (String(url).includes("/models?")) return new Response(JSON.stringify({ models: [{ name: "models/gemini-3.5-flash-lite", supportedGenerationMethods: ["generateContent"] }] }));
    const body = JSON.parse(opts.body), p = body.contents[0].parts[0].text || "";
    window.__prompts.push(p);
    await new Promise(r => setTimeout(r, 100));
    let out = {};
    if (p.includes("fill-in-the-blank vocabulary questions")) {
      const items = JSON.parse(p.match(/^Items: (.*)$/m)[1]);
      out = { items: items.map(it => Object.assign({ id: it.id, ex: it.example, exMean: "" }, FAKE[it.word])) };
    } else if (p.includes("The learner typed:")) {
      const t = p.match(/The learner typed: "(.*)"/)[1];
      out = t === "학교로" ? { ok: true, why: "Đúng: 학교로 가요 cũng tự nhiên, 로 chỉ hướng đi." }
                             : { ok: false, why: "Sai đuôi: 다고 là đuôi trích dẫn gián tiếp (nói rằng…), không dùng để kết thúc câu; ở đây cần 먹었어요." };
    }
    return new Response(JSON.stringify({ candidates: [{ content: { parts: [{ text: JSON.stringify(out) }] } }] }));
  }
  return realFetch(url, opts);
};
""" % (json.dumps(json.dumps(st)), json.dumps(FAKE))

results = []
def check(name, cond, info=""): results.append((name, bool(cond), info))
ONLY = {x.upper() for x in sys.argv[1:]}

def run(pw, name, fn, modes, **kw):
    if ONLY and name not in ONLY: return
    b = pw.chromium.launch()
    page = b.new_page(viewport={"width": 390, "height": 844})
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.add_init_script(init(modes, **kw))
    try:
        page.goto(URL); page.wait_for_timeout(800)
        page.evaluate("speechSynthesis.speak = () => {}")
        fn(page)
    except Exception:
        check(name + ": ran without exception", False, " / ".join(l.strip() for l in traceback.format_exc().splitlines() if "Error" in l or "cloze_test.py" in l)[-400:])
        page.screenshot(path=f"{SP}/fail-{name}.png")
    check(name + ": no page errors", not errs, "; ".join(errs)[:300])
    b.close()

def state(page): return page.evaluate("JSON.parse(localStorage.getItem('hangulCards.v1'))")
def cards(page): return { c["ko"]: c for c in state(page)["cards"] }

def restart(page):
    """The round that started on load came before the questions were written: wait for them, then load again."""
    page.wait_for_function("JSON.parse(localStorage.getItem('hangulCards.v1')).cards.filter(c => c.cz).length >= 3", timeout=5000)
    page.wait_for_timeout(200)
    page.reload(); page.wait_for_timeout(800)   # the round that starts on load now has its questions
    page.evaluate("speechSynthesis.speak = () => {}")

def word_of(page):
    """Which card the question is about, by its sentence."""
    s = page.inner_text("#qBox .cz-s") if page.query_selector("#qBox .cz-s") else ""
    for w, c in cards(page).items():
        if c.get("cz") and s and s.replace(" ", "")[:3] == c["cz"]["ex"].replace(" ", "")[:3]: return w
    return None

def A(page):
    """Choose: AI writes the questions once, the sentence shows without translation, a wrong pick explains itself in Vietnamese."""
    restart(page)
    cs = cards(page)
    check("A: questions written for words that have them", all(cs[w].get("cz") for w in ("먹다", "사과", "학교")), str({w: bool(c.get("cz")) for w, c in cs.items()}))
    check("A: unusable AI answer dropped (answer not in its sentence)", not cs["책"].get("cz"))
    check("A: example written when the word had none", cs["학교"]["ex"] == "저는 매일 학교에 가요." and cs["학교"]["exMean"])
    check("A: kept with the app language", cs["먹다"]["cz"]["ui"] == "vi" and cs["먹다"]["cz"]["d"] == FAKE["먹다"]["d"])
    gen = [p for p in page.evaluate("window.__prompts") if "fill-in-the-blank vocabulary" in p]
    check("A: prompt asks for Vietnamese explanations and clearly wrong options", gen and "ONLY in Vietnamese" in gen[0] and "never another correct way" in gen[0])
    seen = set()
    for _ in range(4):
        w = word_of(page)
        if not w:
            check("A: word without a question gets another type", "điền" not in page.inner_text("#qBox .qtype").lower())
            if page.query_selector("#typeIn"): page.fill("#typeIn", "책"); page.click("#checkBtn")
            else: page.query_selector_all("#qBox .choice")[0].click()
            page.wait_for_selector("#fb .dock"); page.click("#fb .dock .btn"); page.wait_for_timeout(150)
            continue
        seen.add(w); z = cards(page)[w]["cz"]
        q = page.inner_text("#qBox")
        check(f"A {w}: titled Fill in the blank", "điền vào chỗ trống" in page.inner_text("#qBox .qtype").lower())
        check(f"A {w}: sentence has a blank, answer hidden", page.query_selector("#qBox .cz-s .cz-gap") and z["a"] not in page.inner_text("#qBox .cz-s"))
        check(f"A {w}: no translation before answering", cards(page)[w]["exMean"] not in q and not page.query_selector("#qBox .cz-mean"))
        opts = [b.inner_text().split("\n")[-1].strip() for b in page.query_selector_all("#qBox .choice")]
        check(f"A {w}: 4 options, the right form among them", sorted(opts) == sorted([z["a"]] + z["d"]), str(opts))
        if w == "먹다": page.screenshot(path=f"{SP}/pick-question.png")
        wrong = next(b for b in page.query_selector_all("#qBox .choice") if b.inner_text().split("\n")[-1].strip() == z["d"][1])
        wrong.click(); page.wait_for_selector("#fb .dock")
        fb = page.inner_text("#fb")
        check(f"A {w}: wrong pick explained, then why the answer fits", z["whyD"][1] in fb and z["whyA"] in fb and fb.index(z["whyD"][1]) < fb.index(z["whyA"]))
        check(f"A {w}: wrong pick red, answer green in the explanation", page.inner_text("#fb .cz-why b.wrong") == z["d"][1] and page.inner_text("#fb .cz-why b.right") == z["a"])
        check(f"A {w}: blank filled with the answer", page.inner_text("#qBox .cz-s b.cz-gap") == z["a"])
        check(f"A {w}: translation shown after answering", cards(page)[w]["exMean"] in page.inner_text("#qBox .cz-mean"))
        check(f"A {w}: no answer line (the explanation starts with the answer)", "Từ đúng" not in fb and fb.index(z["whyA"]) > 0)
        if w == "먹다": page.screenshot(path=f"{SP}/pick-answer.png", full_page=True)
        page.click("#contBtn"); page.wait_for_timeout(150)
    check("A: all three asked", seen == {"먹다", "사과", "학교"}, str(seen))
    check("A: questions not written again", len([p for p in page.evaluate("window.__prompts") if "fill-in-the-blank vocabulary" in p]) == 1)

def B(page):
    """Type: the meaning is the cue; the sentence's form is right; another correct form is accepted by Gemini; a wrong tense explained."""
    restart(page)
    typed = { "먹다": "먹었다고", "사과": "사과를", "학교": "학교로" }
    for _ in range(4):
        w = word_of(page)
        if not w:
            page.fill("#typeIn", "책"); page.click("#checkBtn"); page.wait_for_selector("#fb .dock"); page.click("#fb .dock .btn"); page.wait_for_timeout(150); continue
        c = cards(page)[w]; z = c["cz"]
        check(f"B {w}: meaning shown as the cue", c["meaning"] in page.inner_text("#qBox .cz-cue"))
        page.click("#hintBtn")
        check(f"B {w}: hint starts the expected form", page.inner_text("#hintTxt").find(z["a"][0]) >= 0 and str(len(z["a"])) in page.inner_text("#hintTxt"))
        page.fill("#typeIn", typed[w]); page.click("#checkBtn"); page.wait_for_selector("#fb .dock")
        fb = page.inner_text("#fb")
        if w == "사과":
            check("B 사과: exact form is right, no Gemini check", "Chính xác" in fb and z["whyA"] in fb and not any("The learner typed" in p and "사과" in p for p in page.evaluate("window.__prompts")))
            check("B 사과: the sentence shows the right form", page.inner_text("#qBox .cz-s b.cz-gap") == "사과를")
        if w == "학교":
            check("B 학교: another correct form accepted by Gemini", "Chính xác" in fb and "로 chỉ hướng" in fb, fb[:200])
            check("B 학교: accepted in another form: nothing red in the typed box", not page.query_selector("#qBox .cz-typed .wrong") and page.inner_text("#fb .cz-why b.right") == "학교로")
            page.screenshot(path=f"{SP}/type-ok.png", full_page=True)
        if w == "먹다":
            check("B 먹다: wrong answer: verdict", "Chưa đúng" in fb or "Incorrect" in fb)
            check("B 먹다: Gemini's why and the answer's why, no 'you wrote' line", "Sai đuôi" in fb and z["whyA"] in fb and "Bạn gõ" not in fb, fb[:300])
            check("B 먹다: what was typed leads the explanation in red, the answer in green", page.inner_text("#fb .cz-why b.wrong") == "먹었다고" and page.inner_text("#fb .cz-why b.right") == "먹었어요")
            check("B 먹다: the typed box marks the wrong part red", "".join(b.inner_text() for b in page.query_selector_all("#qBox .cz-typed b.wrong")) == "다고")
            ft = fb.replace("\n", " ")
            check("B 먹다: verdict, then the explanation — no answer line, no label", "Từ đúng" not in ft and "Giải thích" not in ft and ft.index("Sai đuôi") < ft.index("먹었어요 —"), ft[:200])
            check("B 먹다: I was right offered", page.query_selector("#typoBtn"))
            sizes = page.evaluate("[...document.querySelectorAll('#fb .fb-t, #fb .cz-why p, #fb .cz-why b, #qBox .cz-mean')].map(e => getComputedStyle(e).fontSize)")
            check("B 먹다: explanation, verdict and translation share one size", len(set(sizes)) == 1, str(sizes))
            page.screenshot(path=f"{SP}/type-wrong.png", full_page=True)
        page.click("#fb .dock .btn"); page.wait_for_timeout(150)

def C(page):
    """English app: explanations asked in English; changing the example makes the question stale."""
    page.wait_for_function("JSON.parse(localStorage.getItem('hangulCards.v1')).cards.filter(c => c.cz).length >= 3", timeout=5000)
    gen = [p for p in page.evaluate("window.__prompts") if "fill-in-the-blank vocabulary" in p]
    check("C: English explanations asked", gen and "ONLY in English" in gen[0])
    page.evaluate("""(() => { const st = JSON.parse(localStorage.getItem('hangulCards.v1')); st.cards.find(x => x.ko === "사과").ex = "사과가 맛있어요."; localStorage.setItem('hangulCards.v1', JSON.stringify(st)); })()""")
    page.reload(); page.wait_for_timeout(1500)
    again = [p for p in page.evaluate("window.__prompts") if "fill-in-the-blank vocabulary" in p and "사과가 맛있어요" in p]
    check("C: edited example → question written again", len(again) == 1)

def D(page):
    """No key: the types are skipped and Settings says they need one."""
    page.wait_for_timeout(4500)
    check("D: no fill-in-the-blank question without a key", not page.query_selector("#qBox .cz-s") and not page.evaluate("window.__prompts.length"))
    page.click("nav button[data-v=set]"); page.wait_for_timeout(300)
    check("D: Settings note about the key", page.is_visible("#czNote") and "Gemini key" in page.inner_text("#czNote"))

with sync_playwright() as pw:
    run(pw, "A", A, ["cz2pick"])
    run(pw, "B", B, ["cz2type"])
    run(pw, "C", C, ["cz2pick"], ui="en")
    run(pw, "D", D, ["cz2pick", "ko2m"], key="")

bad = [r for r in results if not r[1]]
for n, ok, info in results: print(("PASS " if ok else "FAIL ") + n + (f"  [{info}]" if info and not ok else ""))
print(f"\n{len(results) - len(bad)}/{len(results)} passed · screenshots in {SP}")
sys.exit(1 if bad else 0)
