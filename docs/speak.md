# Speak tab

The Speak tab is the `#v-read` section, opened by the nav button `data-v="read"`. Its home screen offers two activities:

- **Reading (Luyện đọc):** "Read aloud, get your pronunciation scored."
- **Talk with AI (Trò chuyện với AI):** "Speak {language}, the AI replies and corrects you." If a conversation is unfinished, this card shows "In progress: {scene}".

The current screen is remembered when the page reloads (sessionStorage). The title row has the course button.

---

## Reading

### Passage list

- **What's listed:** passages for the current course, newest first. Each row shows the title, its translation and the level.
- **"+ New"** opens the create form.
- **No passages yet:** the create form opens directly.

### Creating a passage

There are three sources:

**✨ AI writes**

| Option | Values |
|---|---|
| Topic | Free text, or one of 10 chips: café, introducing yourself, weekend, directions, school, clothes shopping, weather, a cat story, texting a friend, at the doctor |
| Level | Same level setting as Add words and Talk |
| Length | Short (~4 sentences), Medium (~8, the default), Long (~14) |
| Use words I'm learning | Mixes in up to 40 of your words that aren't mastered yet |

- **What you get:** the title and its translation, the sentences with their translations, and 5–10 **key words**.
- **Dialogue:** dialogue lines start with "Speaker:". The label is not read aloud and not scored by the pronunciation coach.
- **Without a key:** this works through the copy/paste fallback.

**Add my own**

- **Paste the text, then tap Split into sentences:**
  - Sentences split at `. ! ? 。 ？ ！` and at line breaks.
  - A short first line with no ending punctuation becomes the title.
  - Lines of romanisation and labels ending in ":" are dropped.
- **Or type sentence by sentence.**
- **Translations:**
  - **With a key:** Gemini supplies exactly one translation per sentence. It can't change the sentences themselves.
  - **Without a key:** if the pasted text contains as many translation lines as sentences, they are paired in order.
  - Anything still missing is filled by free translation, one sentence at a time.
- **Title when there is none:**
  - Korean: the topic phrase is used, for example 제 취미는 becomes 제 취미.
  - Otherwise: the first few words.

**Screenshot**

- **Requires a Gemini key.**
- Tap the box: a sheet offers **Take a photo** (camera; phones only), **Choose a photo** (gallery or files) and **Paste a copied image** (reads the clipboard; shown where the browser allows it). Ctrl/Cmd+V also pastes an image.
- **What Gemini does:**
  - Copies the sentences exactly.
  - Pairs each with the translation printed on the page, or writes one.
  - Drops romanisation, furigana and pinyin.
  - Uses the page heading as the title.
- **Several photos:** each photo appends more rows.

**Review editor:** "Add my own" and "Screenshot" both open the same editor.

- Each row has a drag handle, the sentence, its translation and ✕.
- **＋ Add sentence** adds a row. **Create passage** saves.
- Empty translations are filled automatically.
- Passages made this way have no level. Their key words are added the first time they are opened (see Reader).

### Reader

**Top bar:**

- ← back, the title and its translation.
- ✏️ **Edit**: opens the same editor. A sentence you don't change keeps its best score.
- 🗑 **Delete**: tap twice.

**Sentences:**

- Each sentence shows its translation, the best score ("🎙 best N/100") and a 🎙 button.
- Tap a sentence to hear just that one.

**Key words:**

- A passage without key words (typed, from a photo, saved from ARMY, or older) gets 5–10 from AI the first time it is opened, if a Gemini key is set. The card shows a spinner meanwhile, and the passage stays usable. Tests: `tests/keywords_test.py`.
- The words are saved with the passage and synced, so AI runs once per passage. If it fails nothing is shown, and the next open tries again. Without a key the card stays hidden.
- Key words don't change when the passage is edited afterwards.
- Each key word has 🔊.
- Words already in your deck show their status (New / Learning / Mastered).
- Words not yet in your deck get a **＋** button.
- **+ Save N words** adds all of them at once. It appears when at least 2 words are unsaved.
- A saved word's example sentence is the first passage sentence that contains it.

### Audio player

| Control | What it does |
|---|---|
| ⏮ ▶/⏸ ⏭ | Previous / play-pause / next sentence. When the coach is open, ⏮ and ⏭ move the coach instead. |
| Speed | 0.6×, 0.75×, 0.85× or 1×. This is the same speed as Settings → Voice. |
| ⚙ Options | Repeat each sentence 1×, 2× or 3×; **Shadow mode**; **✨ AI voice**; Hide Korean; Hide translation |

- **Shadow mode** (Nói đuổi):
  - After each sentence, a "🎤 Your turn — repeat it! (n)" countdown appears.
  - The pause lasts 1.4 × the sentence length + 0.6 s, between 1.5 s and 12 s.
- **Without shadow mode:** sentences are 0.45 s apart.
- **Hide Korean / Hide translation:** tap a row to show its hidden text.
- The current sentence is highlighted and kept in view.
- **Keyboard:** Space plays or pauses; ← and → move between sentences.

### ✨ AI voice

Device voices often read a sentence flat, so a question sounds like a statement. With a Gemini key, the reader uses Gemini's speech model (Flash TTS, voice "Kore") instead: questions rise, statements fall.

- **One request per passage.** The free tier allows only about 10 TTS requests a day, so the passage is read in one go and the audio is cut into sentences at the pauses between them. A passage over ~1200 characters takes one request per part.
- **When:** the first ▶, tap on a sentence, or coach 🔊 in a passage that has no clips yet. "✨ Making the AI voice for this passage…" shows while it waits (a few seconds). Older passages work the same way on their first play.
- **Kept on this device** (IndexedDB `growpv-voice`, about 1–2 MB for a 10-sentence passage), so playing again costs nothing. A clip belongs to the sentence text, so editing one sentence only remakes that one.
- **With Drive sync on,** each clip is also uploaded to the app's hidden Drive folder (`voice-<hash>.wav`). Before asking Gemini, another device looks on Drive and downloads the clips, so the AI voice is made once for all your devices. Drive is checked only while the sign-in is valid (no popup during playback). **Delete all data** removes these files too.
- **Crackles trimmed:** Gemini's audio can end with a couple of crackles after the last word. Short, faint or hiss-like bursts set apart by a pause are cut from both ends of the reading and of each clip, and each clip fades out over its last 20 ms. Clips saved before this fix are cleaned when played, so they don't need to be made again.
- **Speed** follows the speed setting (pitch unchanged).
- **Falls back to the device voice**, with no change to how the reader works, when:
  - there's no key, or **✨ AI voice** is off in ⚙;
  - the daily free quota is used up (429 per day). A toast says so once, and the AI voice waits until the quota resets at midnight Pacific time. A per-minute limit waits about a minute;
  - the key is rejected (400/403), for the rest of the session;
  - offline, or Gemini fails or times out;
  - the audio can't be cut to match the sentences (a piece far longer or shorter than its sentence). That passage isn't sent again for 7 days, so no more quota is spent on it.
- iOS only lets audio play later if it first played during a tap, so ▶ / a sentence tap / 🔊 play a short silence to unlock it.

Test: `tests/ai_voice_test.py` (Gemini TTS, Drive and the device voice faked; one request per passage, replay from the device, quota / no key / off / bad cut → device voice, a second device downloads from Drive).

### Pronunciation coach

Tap 🎙 on a sentence to open the coach underneath it. The coach has:

- the sentence and its translation
- 🔊 **Listen to the model**
- 🎙 **Record** (tap again to stop; recording stops by itself after 30 s)
- 🎧 **Play my recording**
- a grading switch: **⚡ Basic** or **✨ AI** (shared with the Vocab speaking questions)

| | ⚡ Basic | ✨ AI |
|---|---|---|
| Needs | A browser with speech recognition (Chrome/Safari). Speech recognition itself may need internet. | A Gemini key |
| Scores | Accuracy and fluency | Accuracy, fluency, intonation, native-like (0–100) |
| How | Lines up what was heard against the sentence, then applies built-in rules | The recording (16 kHz WAV) goes to Gemini twice: first transcribed blind (without the sentence, so it can't "hear" the target instead of what you said) with the chosen model, then graded against the sentence using that transcript as is |

**⚡ Basic in detail:**

- **Accuracy:** matched units minus half the extra units, divided by the sentence length.
  - A unit is a syllable in Korean, a character in Japanese, Chinese and Thai, and a word in English and Vietnamese.
- **Fluency:** your speaking pace compared with native pace, for example 4.5 syllables per second for Korean. Scores stay between 20 and 100.
- **Korean tips** come from analysing the Hangul. They cover:
  - plain, aspirated and tense consonants
  - ㄹ/ㄴ
  - vowel pairs
  - final consonants (받침)
  - sound-change rules (연음, 비음화, 유음화, 격음화, 경음화), each with an example such as 한국말 → [한궁말]
- **Other languages** get "missing" or "came out as X instead of Y" tips.
- **Android:** Android can't record and recognise speech at the same time. Without a key, only the recognised text is checked and 🎧 stays disabled.

**✨ AI in detail:**

- All courses share one prompt (`coachPrompt`) with a per-language checklist (`COACH`). For Korean that's consonant series, vowels, 받침, sound-change rules including 연음 across words, fluency (word-by-word reading counts) and intonation.
- **Strict grading.** Gemini lists every deviation from a native speaker, small ones included (up to 10), and each score starts at 100 with deductions per issue. 95+ is only for native-like speech, and an aspect with any issue gets at most 90.
- The prompt spells out the deductions per score (e.g. a wrong sound −10 to −20 on Accuracy, each hesitation −5 to −10 on Fluency), says Native-like can't be more than 10 above the lowest of the other three, and that the scores must match the issues listed. The scores shown are Gemini's own — the app doesn't adjust them.
- You also get the standard pronunciation, what was heard, and an overall comment in your UI language. Issue types are labelled in the UI language (Nối âm, Patchim, Tốc độ…).

**Numbers (both modes):** recognisers tend to write numbers as digits, so `sameNums` converts what was heard to the sentence's own form before comparing, in either direction (4 giờ ↔ bốn giờ, 네 시 ↔ 4시). It knows the spoken forms for each course up to 9999 (Korean native and Sino-Korean, Vietnamese tư / lăm / mốt…); a different number stays a mismatch. The AI's blind transcription is also told to spell numbers out. Talk with AI gets the same rule: see below.

**The result shows:**

- Problem parts marked in the sentence with numbers.
- Score tiles.
- "We heard", "Correct pronunciation" with 🔊, the numbered tips, and 💡 an overall note.
- A headline based on the average score:

| Average | Headline |
|---|---|
| 85+ | 🌟 Excellent |
| 70+ | 👍 Good |
| 50+ | 💪 Getting there |
| Below 50 | Keep practising |

- A new best score is saved on the sentence.

**Microphone problems:** the app explains the exact fix for each case:

- not opened over https (for example a downloaded copy on Android)
- mic blocked for the site
- no mic found, or the mic is in use by another app
- mic blocked at the OS level

Test: `tests/coach_test.py` (✨ AI grading; Gemini and the mic faked).

---

## Talk with AI

**Requires a Gemini key.** Without one, a card explains this and links to Settings.

### Setup

- **What situation do you want to practise?** Type anything, or pick a scene:

| Scene | Scene |
|---|---|
| 👋 Meeting someone | 🍜 At a restaurant |
| ☕ Ordering at a café | 💊 At the pharmacy |
| 🛍 Shopping | 🎧 Hobbies |
| 🗺 Asking the way | ✨ Free talk |
| 🚕 Taking a taxi | |

- **Where scenes are set:** in the course's city with local characters, for example Seoul with 지민 and 수빈, London with Emma, Tokyo with さくら.
- **Your own topic:** the AI picks a fitting role.
- **Level:** the AI keeps to the level you choose.

### Conversation

- **The AI's lines:**
  - The AI opens with a line in character.
  - Its replies are 1–2 short sentences and usually end with a question.
  - It sees the last 50 turns.
- **Your turn:** tap 🎙, speak, then tap again. Recording stops by itself after 30 s. The button spins for about ¼ s while the mic settles and turns into ⏹ when it's ready: start speaking then. That warm-up (the mic's start-up pop) and the tap on ⏹ (from the moment the finger touches, plus 250 ms) are cut off the recording, with a 20 ms fade at each end. The cleaned audio is levelled by the voice, not by the loudest sample (a pop the trim missed can't hold the boost down): loudness per 20 ms frame, the voice = the 80th percentile of frames above the background noise, brought to speaking level (up to 10×, never turned down), with a soft limiter above 0.8 instead of clipping. Before that, a burst of ≤ 60 ms far louder than the voice (over 4× its level: a late mic pop, a bump, a missed tap) is turned down to the voice, wherever it falls; tested on real English and Korean speech, plosives (p/t/k, 빨리, 택시) are never touched. Holding ⏹ longer cuts up to 3 s from the touch. Every recorder's audio to the AI is levelled the same way (`blobToWavB64`) and that same copy is what the AI hears and what "My recording" plays.
- **What the AI sends back for each turn:**
  - Numbers are spelled out in what it heard, and a "correction" that only changes digits into words (4 giờ → bốn giờ) is dropped, so the turn counts as correct.
  - What it heard, word for word, mistakes included. How it is heard depends on a trial switch in Settings → AI ("Talk with AI: transcribe first, then grade"):
    - **Two steps (on, the default):**
      1. A transcription-only call (`talkHear`) with the recording and only the AI's last line, used to recognize accented words. It doesn't see the rest of the conversation and grades nothing, so there is no corrected sentence in view to "hear" instead of yours.
      2. What it heard shows in the chat right away, with a spinner under it.
      3. The grading call gets that transcript as final (`talkHeardRule`) plus the recording, used only for pronunciation. Missing, extra or wrong words count as your mistakes.
      - Why: in the single call the AI sometimes wrote a wrong answer down as the correct sentence it was also writing as the "fix", so the mistake was never corrected. A fully blind transcription was tried before (commit 6c1ea43) and misheard long, accented or mixed-language answers. Seeing only the AI's last line is the middle ground being tried.
      - Cost: one more Gemini call per turn, a little slower.
    - **One call (off):** heard, grading and reply are written in the same AI call, knowing the whole conversation. The AI is told to write only what is in the recording (every particle and ending as said, a phonetic guess for an unclear word rather than a word that fits better, stop where you stopped), keep mistakes, and not borrow words from its own last line.
    - Nothing heard → "Didn't catch that", try again. In two steps the grading call is then skipped.
  - ✅ "Correct and natural!", or ✏️ a corrected sentence with a one-line reason. A turn counts as a mistake only when there is something to show: a correction that differs from what was said, or at least a reason (then ✏️ "Not quite right" + the reason). The AI marking it wrong with neither counts as correct. The chat, the whole-conversation view and the summary all use this rule (`tkWrong`).
  - A translation.
  - A **pronunciation** score with up to 2 issues. Tap the score to expand it, with "My recording" and "Model" playback.
  - Its reply in character, which is read aloud. The reply and the correction are only in the language you're learning; the translation goes on its own line underneath. The prompt says so last, and if the reply still comes back with words in your UI language mixed in (e.g. Vietnamese mid-sentence), one more short AI call rewrites it fully in the course language.
- **💡 Hint:** explains what was asked and offers 3 answers, from simple to richer. Tap one to hear it.
- **Bottom bar:** speed, 💡, 🎙, and 🔊/🔇 to turn read-aloud on or off.
- **While chatting:** the tab bar is hidden.
- **Recordings** are kept in memory only and never saved.

### Summary and history

- **Finish** shows a summary:
  - turns, correct sentences, average pronunciation
  - **Corrections** (wrong → fixed, with the reason)
  - up to 8 pronunciation notes
  - the whole conversation, which you can expand
- **Summary buttons:** **Keep talking** or **New conversation**.
- **If you never spoke:** the conversation is discarded.
- **🕘 History:** keeps the latest **60** conversations. Each shows the scene, date, number of fixes and average score. From History you can **Keep talking** or delete one (two taps).

Test: `tests/talk_test.py` (Gemini and the mic faked).
