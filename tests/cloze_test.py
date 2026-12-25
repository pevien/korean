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
# what the fake Gemini answers per word: [question on sentence 1, question on sentence 2 (with the sentence it writes)]
FAKE = {
    "먹다": [{ "a": "먹었어요", "d": ["먹어요", "먹다", "마셨어요"], "whyA": "먹다 (ăn) + 었어요: đuôi quá khứ lịch sự; câu có 어제 (hôm qua) nên dùng quá khứ.",
              "whyD": ["먹어요 là hiện tại — câu có 어제 nên cần quá khứ 먹었어요.", "먹다 là dạng từ điển, không dùng làm đuôi câu.", "마시다 là uống — không ai uống bibimbap."] },
             { "ex": "내일 같이 점심을 먹을까요?", "exMean": "Mai mình ăn trưa cùng nhau nhé?", "a": "먹을까요", "d": ["먹었어요", "마실까요", "먹다"],
              "whyA": "먹다 + (으)ㄹ까요: rủ cùng làm; câu có 내일 nên không dùng quá khứ.", "whyD": ["Quá khứ không hợp với 내일.", "Không uống bữa trưa.", "Dạng từ điển không làm đuôi câu."] }],
    "사과": [{ "a": "사과를", "d": ["사과가", "사과", "의자를"], "whyA": "사과 (quả táo) + 를: tân ngữ của 먹어요.", "whyD": ["가 là tiểu từ chủ ngữ — tân ngữ cần 를.", "Thiếu tiểu từ tân ngữ 를.", "Ghế không ăn được."] },
             { "ex": "이 사과는 정말 달아요.", "exMean": "Quả táo này ngọt thật.", "a": "사과는", "d": ["사과를", "의자는", "사과"],
              "whyA": "사과 + 는: chủ đề của câu.", "whyD": ["달아요 không cần tân ngữ.", "Ghế không ngọt.", "Thiếu tiểu từ."] }],
    "학교": [{ "ex": "저는 매일 학교에 가요.", "exMean": "Ngày nào mình cũng đi học.", "a": "학교에", "d": ["학교를", "학교", "냉장고에"],
              "whyA": "학교 (trường học) + 에: chỉ nơi đến của 가요.", "whyD": ["가다 chỉ nơi đến bằng 에, không phải 를.", "Thiếu 에 chỉ nơi đến.", "Không đi vào tủ lạnh mỗi ngày."] },
             { "ex": "학교 앞에 서점이 있어요.", "exMean": "Trước trường có hiệu sách.", "a": "학교", "d": ["학교에", "병원을", "학교가"],
              "whyA": "학교 앞: trước trường.", "whyD": ["x", "x", "x"] }],
    "책": [{ "a": "책들을", "d": ["물", "바람", "소리"], "whyA": "x", "whyD": ["x", "x", "x"] },
           { "ex": "책이 재미있어요.", "exMean": "Sách hay.", "a": "책들이", "d": ["물", "바람", "소리"], "whyA": "x", "whyD": ["x", "x", "x"] }],
}

def card(i):
    w, m, ex, exm = WORDS[i]
    return { "id": f"c{i}", "lang": "ko", "ko": w, "meaning": m, "ex": ex, "exMean": exm, "ease": 2.5, "interval": 1, "reps": 1,
             "lapses": 0, "due": 1 + i, "last": 1, "created": i + 1 }

def init(modes, ui="vi", key="FAKE", only1=False, rnd=None, deck=None, new=0):
    st = { "cards": deck or [card(i) for i in range(len(WORDS))],
           "settings": { "course": "ko", "apiKey": key, "uiLang": ui, "model": "gemini-3.5-flash-lite", "newPerDay": new, "speakAuto": True,
                         "modes": { m: m in modes for m in ALL } } }
    return r"""
if (!sessionStorage.getItem("seeded")) {
  sessionStorage.setItem("seeded", "1");
  localStorage.setItem("hangulCards.v1", %s);
  localStorage.setItem("hangulCards.welcomed", "1");
}
const FAKE = %s, ONLY1 = %s, RND = %s;
if (RND != null) Math.random = () => RND;   // decides which of the two sentences is asked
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
      // sentence 1 or 2: a given example is sentence 1 when it's the original one; a missing one is sentence 2 when the other exists,
      // and for a word with neither, the first item asks sentence 1 and the second sentence 2
      const n = {};
      out = { items: items.map(it => {
        const qs = FAKE[it.word], k = it.example ? (qs[1].ex === it.example ? 1 : 0) : it.other ? 1 : (n[it.word] = (n[it.word] || 0) + 1) - 1;
        if (ONLY1 && k === 1) return { id: it.id, a: "zzz", d: [] };
        return Object.assign({ id: it.id, ex: it.example, exMean: "" }, qs[k], it.example ? { ex: it.example } : {});
      }) };
    } else if (p.includes("Write them again")) {
      out = { whyA: "MỚI: giải thích lại đáp án.", whyD: ["MỚI 1.", "MỚI 2.", "MỚI 3."], whyT: "MỚI: nhận xét câu gõ." };
    } else if (p.includes("The learner typed:")) {
      const t = p.match(/The learner typed: "(.*)"/)[1];
      out = t === "학교로" ? { ok: true, why: "Đúng: 학교로 가요 cũng tự nhiên, 로 chỉ hướng đi." }
                             : { ok: false, why: "Sai đuôi: 다고 là đuôi trích dẫn gián tiếp (nói rằng…), không dùng để kết thúc câu; ở đây cần 먹었어요." };
    }
    return new Response(JSON.stringify({ candidates: [{ content: { parts: [{ text: JSON.stringify(out) }] } }] }));
  }
  return realFetch(url, opts);
};
""" % (json.dumps(json.dumps(st)), json.dumps(FAKE), json.dumps(only1), json.dumps(rnd))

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
    page.wait_for_timeout(400)
    page.reload(); page.wait_for_timeout(800)   # the round that starts on load now has its questions
    page.evaluate("speechSynthesis.speak = () => {}")

def which(page):
    """Which card and which of its sentences the question is about: (word, question, k) or (None, None, None)."""
    s = page.inner_text("#qBox .cz-s").replace(" ", "") if page.query_selector("#qBox .cz-s") else ""
    for w, c in cards(page).items():
        for k, f in enumerate(("cz", "cz2")):
            z = c.get(f)
            if z and s and s == z["ex"].replace(z["a"], "", 1).replace(" ", ""): return w, z, k
    return None, None, None
def word_of(page): return which(page)[0]

def gen_ok(page):
    g = [p for p in page.evaluate("window.__prompts") if "fill-in-the-blank vocabulary" in p]
    return g and "close in meaning are welcome" in g[0] and "Check every option" in g[0]

def A(page):
    """Choose: AI writes the questions once, the sentence shows without translation, a wrong pick explains itself in Vietnamese."""
    restart(page)
    cs = cards(page)
    check("A: a question for each of the two sentences", all(cs[w].get("cz") and cs[w].get("cz2") for w in ("먹다", "사과", "학교")), str({w: (bool(c.get("cz")), bool(c.get("cz2"))) for w, c in cs.items()}))
    check("A: unusable AI answer dropped (answer not in its sentence)", not cs["책"].get("cz") and not cs["책"].get("cz2") and not cs["책"].get("ex2"))
    check("A: both examples written when the word had none", cs["학교"]["ex"] == "저는 매일 학교에 가요." and cs["학교"]["ex2"] == "학교 앞에 서점이 있어요." and cs["학교"]["exMean2"])
    check("A: second example written next to the first one", cs["먹다"]["ex"] == WORDS[0][2] and cs["먹다"]["ex2"] == "내일 같이 점심을 먹을까요?" and cs["먹다"]["exMean2"])
    check("A: kept with the app language", cs["먹다"]["cz"]["ui"] == "vi" and cs["먹다"]["cz"]["d"] == FAKE["먹다"][0]["d"])
    check("A: prompt keeps close words but checks each option in the sentence", gen_ok(page))
    gen = [p for p in page.evaluate("window.__prompts") if "fill-in-the-blank vocabulary" in p]
    check("A: prompt asks for Vietnamese explanations and only one right option", gen and "ONLY in Vietnamese" in gen[0] and "Only \"a\" may be right" in gen[0])
    seen = set()
    for _ in range(4):
        w = word_of(page)
        if not w:
            check("A: word without a question gets another type", "điền" not in page.inner_text("#qBox .qtype").lower())
            if page.query_selector("#typeIn"): page.fill("#typeIn", "책"); page.click("#checkBtn")
            else: page.query_selector_all("#qBox .choice")[0].click()
            page.wait_for_selector("#fb .dock"); page.click("#fb .dock .btn"); page.wait_for_timeout(150)
            continue
        seen.add(w); _, z, k = which(page); mean = cards(page)[w]["exMean2" if k else "exMean"]
        q = page.inner_text("#qBox")
        check(f"A {w}: titled Fill in the blank", "điền vào chỗ trống" in page.inner_text("#qBox .qtype").lower())
        check(f"A {w}: sentence has a blank, answer hidden", page.query_selector("#qBox .cz-s .cz-gap") and z["a"] not in page.inner_text("#qBox .cz-s"))
        check(f"A {w}: the sentence's translation shown with the question", mean in page.inner_text("#qBox .cz-mean") and not page.query_selector("#czHint"))
        opts = [b.inner_text().split("\n")[-1].strip() for b in page.query_selector_all("#qBox .choice")]
        check(f"A {w}: 4 options, the right form among them", sorted(opts) == sorted([z["a"]] + z["d"]), str(opts))
        if w == "먹다": page.screenshot(path=f"{SP}/pick-question.png")
        wrong = next(b for b in page.query_selector_all("#qBox .choice") if b.inner_text().split("\n")[-1].strip() == z["d"][1])
        wrong.click(); page.wait_for_selector("#fb .dock")
        fb = page.inner_text("#fb")
        check(f"A {w}: wrong pick explained, then why the answer fits", z["whyD"][1] in fb and z["whyA"] in fb and fb.index(z["whyD"][1]) < fb.index(z["whyA"]))
        names = [b.inner_text() for b in page.query_selector_all("#fb .cz-why b")]
        check(f"A {w}: every option explained: the pick, the answer, then the other two (muted)", names == [z["d"][1], z["a"], z["d"][0], z["d"][2]] and len(page.query_selector_all("#fb .cz-why b.other")) == 2, str(names))
        check(f"A {w}: wrong pick red, answer green in the explanation", page.inner_text("#fb .cz-why b.wrong") == z["d"][1] and page.inner_text("#fb .cz-why b.right") == z["a"])
        check(f"A {w}: blank filled with the answer", page.inner_text("#qBox .cz-s b.cz-gap") == z["a"])
        check(f"A {w}: translation of that sentence shown after answering", mean in page.inner_text("#qBox .cz-mean"))
        check(f"A {w}: still one translation line", len(page.query_selector_all("#qBox .cz-mean")) == 1)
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
        check(f"B {w}: the translation is the cue (no separate meaning line)", c["exMean"] in page.inner_text("#qBox .cz-mean") and not page.query_selector("#qBox .cz-cue"))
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
            ft = fb.replace("\n", " ").replace("Giải thích lại", "")   # the Explain again button isn't a label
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

def G(page):
    """A question written by the older prompt (no version) is written again."""
    page.wait_for_function("JSON.parse(localStorage.getItem('hangulCards.v1')).cards.filter(c => c.cz).length >= 3", timeout=5000)
    page.evaluate("""(() => { const st = JSON.parse(localStorage.getItem('hangulCards.v1')); st.cards.forEach(c => { if (c.cz) c.cz.v = 1; }); localStorage.setItem('hangulCards.v1', JSON.stringify(st)); })()""")
    page.reload(); page.wait_for_timeout(1500)
    st = state(page)
    check("G: old questions written again", all(c["cz"].get("v") == 2 for c in st["cards"] if c.get("cz")), str([c["cz"].get("v") for c in st["cards"] if c.get("cz")]))

def H(page):
    """Explain again: AI rewrites the explanation, it shows at once and replaces the old one on the card."""
    restart(page)
    w, z, k = which(page)
    if not w: check("H: a fill-in-the-blank question", False); return
    page.query_selector_all("#qBox .choice")[0].click(); page.wait_for_selector("#fb .dock")
    check("H: Explain again offered", page.query_selector("#fb .fb-t .cz-redo") and "Giải thích lại" in page.inner_text("#fb .cz-redo"))
    page.click("#fb .cz-redo")
    page.wait_for_function("document.querySelector('#fb .cz-why') && document.querySelector('#fb .cz-why').innerText.includes('MỚI 1.')", timeout=5000)
    fb = page.inner_text("#fb .cz-why")
    check("H: new explanations shown, old ones gone", "MỚI: giải thích lại" in fb and "MỚI 3." in fb and z["whyA"] not in fb, fb[:200])
    check("H: button back for another try", len(page.query_selector_all("#fb .cz-redo")) == 1 and not page.query_selector("#fb .cz-redo[disabled]"))
    saved = cards(page)[w]["cz2" if k else "cz"]
    check("H: saved over the old explanation on the card", saved["whyA"] == "MỚI: giải thích lại đáp án." and saved["whyD"] == ["MỚI 1.", "MỚI 2.", "MỚI 3."] and saved["a"] == z["a"] and saved["d"] == z["d"])
    redo = [p for p in page.evaluate("window.__prompts") if "Write them again" in p]
    check("H: rewrite prompt in Vietnamese, avoids jargon, shows the old text", redo and "in Vietnamese" in redo[0] and "jargon" in redo[0] and z["whyA"] in redo[0])
    page.screenshot(path=f"{SP}/redo.png", full_page=True)

def D(page):
    """No key: the types are skipped and Settings says they need one."""
    page.wait_for_timeout(4500)
    check("D: no fill-in-the-blank question without a key", not page.query_selector("#qBox .cz-s") and not page.evaluate("window.__prompts.length"))
    page.click("nav button[data-v=set]"); page.wait_for_timeout(300)
    check("D: Settings note about the key", page.is_visible("#czNote") and "Gemini key" in page.inner_text("#czNote"))

def E(page):
    """Two sentences: the question can come from the second one, and its own translation shows."""
    restart(page)
    w, z, k = which(page)
    check("E: asked on the second sentence", k == 1 and w in ("먹다", "사과", "학교"), str((w, k)))
    if not w: return
    btn = next(b for b in page.query_selector_all("#qBox .choice") if b.inner_text().split("\n")[-1].strip() == z["a"])
    btn.click(); page.wait_for_selector("#fb .dock")
    check("E: the second sentence's translation", cards(page)[w]["exMean2"] in page.inner_text("#qBox .cz-mean"))
    check("E: right answer: its explanation", z["whyA"] in page.inner_text("#fb") and "Chính xác" in page.inner_text("#fb"))
    names = [b.inner_text() for b in page.query_selector_all("#fb .cz-why b")]
    check("E: right answer: the answer, then all three wrong options (muted)", names == [z["a"]] + z["d"] and len(page.query_selector_all("#fb .cz-why b.other")) == 3, str(names))
    page.screenshot(path=f"{SP}/pick-right.png", full_page=True)

def F(page):
    """Both examples, each with its own small 🔊 at the end, on the new-word card and in the result box (no key, ordinary question types)."""
    intro = result = False
    for _ in range(10):
        if intro and result: return
        if page.query_selector("#gotIt"):
            check("F: new word: both examples", len(page.query_selector_all("#qBox .ex")) == 2 and "물이 차가워요." in page.inner_text("#qBox") and "물을 마셔요." in page.inner_text("#qBox"))
            check("F: new word: a small 🔊 at the end of each sentence, none on the left", len(page.query_selector_all("#qBox .ex .ex-end .ex-say")) == 2 and not page.query_selector("#qBox .ex > .speak"))
            page.screenshot(path=f"{SP}/intro-2ex.png", full_page=True); intro = True
            page.click("#gotIt"); page.wait_for_timeout(150); continue
        if page.query_selector("#qBox .choice"):
            page.query_selector_all("#qBox .choice")[0].click(); page.wait_for_selector("#fb .dock")
            if not result:
                check("F: result box: both examples, each with its 🔊", len(page.query_selector_all("#fb .ex")) == 2 and len(page.query_selector_all("#fb .ex .ex-say")) == 2)
                page.screenshot(path=f"{SP}/result-2ex.png", full_page=True); result = True
            page.click("#fb .dock .btn"); page.wait_for_timeout(150); continue
        page.wait_for_timeout(200)
    check("F: saw the new-word card and a result", intro and result, str((intro, result)))

def two_ex():
    d = [card(i) for i in range(len(WORDS))]
    for c, (ex2, m2) in zip(d, [("내일 같이 먹을까요?", "Mai ăn cùng nhé?"), ("사과가 빨개요.", "Táo đỏ."), ("학교가 커요.", "Trường to."), ("책이 두꺼워요.", "Sách dày.")]):
        c.update(ex=c["ex"] or "학교에 가요.", exMean=c["exMean"] or "Đi học.", ex2=ex2, exMean2=m2)
    d.append({ "id": "n1", "lang": "ko", "ko": "물", "meaning": "nước", "ex": "물을 마셔요.", "exMean": "Uống nước.", "ex2": "물이 차가워요.", "exMean2": "Nước lạnh.",
               "ease": 2.5, "interval": 0, "reps": 0, "lapses": 0, "due": 0, "last": 0, "created": 9 })
    return d

with sync_playwright() as pw:
    run(pw, "A", A, ["cz2pick"])
    run(pw, "B", B, ["cz2type"], only1=True)
    run(pw, "C", C, ["cz2pick"], ui="en")
    run(pw, "D", D, ["cz2pick", "ko2m"], key="")
    run(pw, "E", E, ["cz2pick"], rnd=0.99)
    run(pw, "G", G, ["cz2pick"])
    run(pw, "H", H, ["cz2pick"])
    run(pw, "F", F, ["ko2m"], key="", deck=two_ex(), new=1)

bad = [r for r in results if not r[1]]
for n, ok, info in results: print(("PASS " if ok else "FAIL ") + n + (f"  [{info}]" if info and not ok else ""))
print(f"\n{len(results) - len(bad)}/{len(results)} passed · screenshots in {SP}")
sys.exit(1 if bad else 0)
