# Translate and ARMY tabs

Both tabs run on one live speech-translation engine, the `AR` object. Its `AR.mode` decides which tab is using it:

| Mode | Tab | What it is |
|---|---|---|
| `talk` | **Translate** | Face-to-face interpreter for two people. Turn-based: you tap the mic, speak, and the app translates and reads the translation aloud. |
| `bts` | **ARMY** | Continuous one-way subtitles for BTS livestreams (Weverse, YouTube), styled like fan subs |

Each mode keeps its own transcript and its own language pair. Both use the same 6 languages: ko, vi, en, zh, ja, th.

---

## Translate tab (interpreter)

The Translate tab is a full-screen overlay (`arInterpOpen`), not a normal page. It opens over whichever tab you were on.

- **Opening:** the overlay always opens clean. Tapping Translate also stops BTS Live if it's running.
- **Closing:** tap any other tab.
- **Reload:** if the overlay was open, it reopens after a reload.

### Layout (Papago-style)

- **Two halves:**
  - **Bottom half:** you, in your language.
  - **Top half:** the other person, in theirs.
  - Each half has a flag, the language name in that language (한국어, Tiếng Việt, …), its own language picker and its own 🎙.
- **↻ Rotate** turns the top half upside down for someone sitting across the table. It resets the next time Translate opens.
- **⇄ Swap** exchanges the two languages.
- **Default pair:** your UI language (Vietnamese or English) ⇄ Korean. The pair you pick is remembered.
- **Toolbar:**
  - **✨ Translate with AI:** shows 🔒 without a key; tapping it then opens the key setup.
  - **Read aloud:** on by default.
- **What each half shows:** only the latest turn.
  - While someone speaks, a wave animation or the live text appears in the speaker's half, and a draft translation in the other half.
  - After the turn, each person sees the text in their own language.

### Turns

1. Tap your half's 🎙 and speak.
2. The turn ends in any of these cases:
   - you tap the mic again
   - you pause for **1.5 s**
   - the turn reaches **30 s**
   - nothing is said for **10 s**
3. The translation appears and is read aloud.

The mic is only open during a turn. It is paused while a translation is being read, so the app doesn't translate its own voice.

### Read-aloud voices

- **Correct language only:** translations are read only with a voice in the right language. A Vietnamese line read by an English voice is worse than silence.
- **Missing voice:** if the device has no voice for one of the languages, a notice explains how to install one, then reload:
  - **iOS:** Settings → Accessibility → Spoken Content → Voices
  - **Android:** Settings → Text-to-speech → Google engine → Install voice data
  - **Mac:** System Settings → Accessibility → Spoken Content → System voice → Manage voices
  - **Windows:** Settings → Time & language → Speech → Add voices

---

## ARMY tab

**Home screen:**

- **ARMY Borahae** banner.
- **BTS Live:** "Live subs for BTS lives."
- **🎵 BTS Songs:** sing along and understand a song (see below).
- **💾 Saved conversations (n):** review a saved conversation, or turn it into a reading passage.

### BTS Live

| Control | Notes |
|---|---|
| Spoken language ⇄ Translate to | Default: Korean → your UI language |
| Listening mode | ⚡ Basic, or ✨ AI (🔒 without a key) |
| Audio source (AI mode, desktop) | 🎙 Microphone, or 🖥 **Tab audio**. For tab audio, share the browser tab and tick "Share tab audio". |
| ▶ Start / ⏹ Stop | The screen stays awake while listening (Wake Lock) |
| 📝 Conversation | Every line, oldest first and newest at the bottom, like a chat. **💾 Save** (no audio is kept) and **🗑 Clear**. Clear asks for a second tap if there are unsaved lines. Under them: A− / A+ text size (0.8–1.8×), and an **Original** toggle to show or hide the source line. |

- **No big subtitle box:** lives are fast and dense, so the list is the only view. The sentence still being heard (Basic) shows faded under the newest line.
- **Latest batch tinted:** the lines of the newest translation batch (one AI chunk, or one line in Basic) get a soft purple background; the previous batch goes back to plain. An AI refinement of a draft doesn't count as a new batch.
- **Scrolling:** while listening, the list follows new lines if you're at the bottom; scrolled up to re-read, it stays put. Start jumps to the bottom; Stop goes back to the top. Switching Basic / AI doesn't scroll.
- **While listening:** the controls collapse to a slim row.
- **No tutor bubble** on this screen: the subtitles need the whole screen.
- **Context for the AI:** a BTS glossary is included in its prompts. It lists the members' stage names and Korean nicknames, plus fandom words (보라해 = "I purple you", 아미, 막내, 위버스…).

### Saved conversations

- **Saving** (💾):
  - The app waits up to 20 s for translations that are still coming in.
  - It stores the transcript as "💜 BTS Live · d/m hh:mm", or "🌐 Interpreter · …" for interpreter conversations.
  - Saving clears the screen: lines heard afterwards start a new transcript, saved separately next time.
  - Tapping **Translate** while a save is finishing shows "Saving the conversation, one moment…" and opens the interpreter once it's done.
- **The list:** two tabs, **BTS Live** and **🌐 Interpreter**.
- **Opening a saved conversation:**
  - Tap the title to rename it.
  - Change the text size, or toggle **Original**.
  - **📖 Save to Read** turns it into a reading passage.
  - **🗑 Delete** (two taps).

**Save to Read** keeps only lines that contain Korean. The Korean side becomes the sentence and the other side its meaning. The passage is always saved as a Korean passage.

---

## Engines

### ⚡ Basic (free)

- **Recognition:** the browser's speech recognition (Chrome/Safari). Recognition needs internet.
  - **ARMY listens continuously, Android included.** In one-sentence mode Android stopped at every short pause and restarted, and what was said during the restart was lost: a live came out as one word per sentence. Android repeats earlier text in continuous mode (each result holds the whole text so far, or old results are sent again from index 0); those repeats are dropped.
  - **Translate on Android** keeps one-sentence mode: the recogniser ending is what ends the turn.
- **When a sentence counts as finished:**
  - **ARMY:** after the words stop changing for 0.9–1.1 s.
  - **Translate:** a turn ends after a 1.5 s pause.
- **Translation steps:**
  1. **Phrase cache**: the last 400 translations are kept, so repeated lines show instantly.
  2. **Chrome's on-device Translator**: gives an instant draft, even while the sentence is still being spoken. The first use may download a language pack, and progress is shown.
  3. **Gemini**, if a key exists: lines are re-translated in batches of up to 6, with the previous 4 lines as context. It also fixes speech-recognition mistakes, and its result replaces the draft.
  4. **Fallback**: the on-device Translator, then MyMemory. If both fail, the line shows "(not translated)".
- **Wrong-language check:** a translation that is just the original copied back, or mostly in the source script (e.g. Hangul left in a Vietnamese line), is thrown away at every step (Gemini, drafts, cache) and the next step is tried.

### ✨ AI (needs a key)

- **Recording:**
  - **Translate:** each turn is recorded whole.
  - **ARMY:** audio is recorded in chunks of **3–8 s**, cut at the first pause of 1 s or more. Subtitles lag about 5–10 s.
- **Processing:** each recording becomes 16 kHz WAV and goes to Gemini, which transcribes it and translates it into subtitle lines.
  - It ignores music, singing, noise, and the app's own voice.
  - Chunks that are only silence are skipped, to save quota.
  - A line whose translation fails the wrong-language check (see Basic) keeps its transcription and is queued for a text-only translation, same steps as Basic.
- **Slow connection:** if 3 chunks are already waiting, new ones are skipped ("Slow connection — skipped a chunk").
- **Out of quota:** after 3 errors in a row saying the Gemini quota is used up, the app switches to Basic by itself.

### Limits

- Each mode keeps at most **3000 lines**. After that the oldest lines are dropped, and a toast suggests saving.
- The live transcript is kept on the device (localStorage `hangulCards.army`).

---

## 🎵 BTS Songs

Lets a fan learn a song: the original, its romanization and its meaning, plus the story behind the song. Songs are kept in `S.songs` and sync like saved conversations.

- **No songs yet:** opening BTS Songs goes straight to the add form; its back button returns to ARMY.
- **The lyrics always come from the fan.** They type the title, tap **🔍 Find the lyrics on Google**, copy the lyrics and paste them. AI never writes the lyrics: it misremembers them, and Gemini blocks quoted lyrics.
- **Song list:** each row shows artist · album · year from the story (`artist` is BTS, a sub-unit or the member for a solo song; stories written before this have none until **Rewrite**). A search box filters by title, lyrics and meanings, accents optional. Drag the ⠿ handle to reorder (saved as `ord`; songs added later go on top).
- **Paste cleanup (`songParse`):**
  - Anything above the first `[section]` line is dropped (contributors, translations, blurb), and so are junk lines ("You might also like", "…Embed").
  - `[Chorus]`-style headers (and blank lines) only start a new section, shown as a gap. Who sings is not tracked: AI kept getting the line distribution wrong and it cost scarce quota.
- **Romanization (`songRom`)** is worked out in code, never by AI: Revised Romanization with the common sound changes (했어 → haesseo, 합니다 → hamnida, 같이 → gachi). It is computed from each line when shown.
- **✨ Analyse (`songAnalyze`, needs a key)** — every song call uses the model picked in Settings:
  - **Meanings (`songMeanings`):** 20 lines per call, in the app's language (not the course's meaning language). Gemini can block an answer that matches published text (`finishReason: RECITATION`), so a refused chunk is split in half and retried, at most twice (20 → 10 → 5); lines still refused get their meaning from free Google Translate.
  - **Out of Gemini quota (429):** wait 20 s once and retry (the free tier counts per minute); if it is still refused, the rest of the song goes to Google Translate, so the analysis always finishes. While it runs, the button shows "Analysing…" (`SONG_BUSY`), even after leaving the song and coming back. On "Analyse again", each line's old meaning is kept aside (`old`) and comes back if Gemini can't redo that line.
- **Lyrics tab:**
  - A 🔊 on every Korean line reads it with a Korean voice (`arVoiceFor("ko")`), whatever course is open, for pronunciation practice.
  - **Original / Romanized / Meaning** toggles hide layers for practice (`settings.songHide`).
- **Story tab (`songStory`):** written as the last step of the first ✨ Analyse (status "Writing the song's story…"), so it's ready without another tap; "Analyse again" leaves an existing story alone, and if this step fails the tab keeps its own button. Two calls, like the Gemini app:
  1. **Research:** a Google-grounded call (`gemini(…, { search: true })`) that only gathers free-text notes in English — album, exact release date, credits, background, meaning, theories, facts. Asking for search + strict JSON + translation in one call made Gemini skim or skip the search and answer from memory.
  2. **Write:** a plain call turns the notes into album, release date, about, origin & inspiration, meaning, theories and fun facts, in the app's language, keeping the notes' facts exactly and without quoting the lyrics. Album and release date are always given and shown at the top; if nothing else is known only those basics show, with a note.
  - **New songs (e.g. 2026)** are newer than the model's training, so it used to swap in an older song it knew (Into the Sun → Jack in the Box). Both prompts now give today's date and a few lyric lines to identify the song (not to quote), say the song may be recent and to trust the search, and forbid describing a different song. Notes count only if Google really returned results (`opts.meta.grounding` has search queries or sources); otherwise the search is asked once more, then dropped. Google finding no BTS song with the title ("NOT FOUND") shows "check the title"; from memory, a song the model doesn't know returns `{"known":false}` and the tab says so instead of telling another song's story.
  - **Free keys:** Google Search grounding isn't on the free tier for Gemini 3+ (Nov 2026). Step 1 is tried on the chosen model, then on `gemini-2.5-flash-lite` (keys that used 2.5 before may still search with it), up to twice each (a model sometimes answers without searching; only an answer with `groundingMetadata` counts).
  - If no search happens, step 2 writes from memory and the story is saved with `searched: false` and `searchWhy` (what each model answered). It shows a ⚠️ note explaining that free keys can't search with Gemini 3, with Google's answers under **Details**. A refused search (403 included) never stops the story. Every Rewrite tries the search again.
- **Without a key:** the AI buttons show 🔒 and lead to the key setup. Songs analysed earlier stay readable.

Test: `.venv/bin/python tests/songs_test.py` (Gemini faked, placeholder lyrics).
