# Vocab tab (Study)

The Vocab tab (`#v-study`) is a flashcard trainer that uses spaced repetition. It has three sub-pages: **Add words** (`#v-add`), **My words** (`#v-words`) and **Alphabet** (`#v-abc`). The tab stays highlighted on all three.

## Home screen

**Title row:** "Vocab:" followed by the course button (tap it to switch course). "+ Add words" appears in the title row once the deck has words.

**Stat tiles** (`refreshStats`):

| Tile | Meaning |
|---|---|
| Due today (Cần học) | Reviews due now + new words still allowed today. Shown as `left/total`; the tile is highlighted while work remains. |
| Learning (Đang học) | Cards studied at least once with an interval under 21 days |
| Mastered (Đã thuộc) | Cards with an interval of 21 days or more |
| Day streak (Chuỗi ngày) | Consecutive days with at least one review |

Tapping one of the first three tiles opens My words filtered to that group. Tapping the streak tile opens the streak calendar.

**Auto-start:** tapping the Vocab tab when there is work goes straight to the first question. No Start screen is shown.

**States of the home card** (`refreshHome`):

- **Empty deck:** a prompt to add words, plus buttons for the Alphabet and "+ Add words".
- **Work pending:** "Ready to study", the count of reviews and new words, and "▶ Start".
- **All done, some missed:** "X/Y correct — let's lock in the words you missed" with **Practice N missed words**. Each missed word comes up twice. This practice does not change the schedule.
- **All done, none missed:** the time until the next review, plus **Extra practice** and **Learn 5 more**. Learn 5 more raises today's new-word allowance by 5 (kept as its own count, so a Drive sync doesn't undo it). A new word counts toward the allowance once its first question is answered, not when its intro card is seen. The day's counters start over at midnight even if the app stays open.

**Nudge card** (`renderNudge`). At most one appears at a time:

- **Install:** shown in the browser (not the installed app) after you have studied. Gives platform-specific steps or an Install button.
- **Backup:** shown when Drive sync is off and the course has 20 or more words. The button opens the sync guide in Settings.
- ✕ ("Later") hides that nudge for 14 days.

## Streaks and celebrations

- Any graded answer counts toward today. Studying yesterday adds one to the streak. A missed day resets it to 1.
- **Streak calendar** (tap the streak tile): three tiles — current streak, best streak (longest run of consecutive days) and total days studied — over a month calendar.
  - Studied days are filled in the streak colour; consecutive days in the same week join into one band. Today has a ring.
  - The arrows move between months, from the first studied month up to this month. Weeks start on Monday.
  - Every studied day is kept in `streak.days`. Data from before the calendar only had the current run, so the history is rebuilt once from that run plus each word's last review day; older days may be missing.
  - Tests: `tests/streak_test.py` (headless Chromium, same setup as [ielts.md](ielts.md#tests)).
- **Milestones:** 7, 14, 30, 50, 100, 200 and 365 days, then every 100 days and every full year (730, 1095…).
  - Reaching one plays a large confetti burst and shows a "🔥 N-day streak!" toast.
  - When a milestone is close, a countdown cheer appears: within 1 day for targets under 30, 2 days for 30 and up, 3 days for 100 and up.
- **Cheers** appear in the course language with a 🔊 button and a translation, plus a random BTS emoji. Korean has its own set ("보라해 💜").
- A perfect session plays confetti. Confetti is skipped when the device asks for reduced motion.

## Review session

`startSession` builds one of four queues:

| Session | Contents | Changes the schedule? |
|---|---|---|
| Normal | All due cards, plus today's new words mixed in about every 3rd item | Yes |
| Extra practice | 15 cards weighted toward shaky ones (`pickWeak`): many lapses, low ease, short interval or due soon. If nothing has been studied yet, 10 random cards. | No |
| Practice missed | Each missed word twice, shuffled | No |
| Picked words | The words ticked in My words, shuffled, each once. New words get their intro card first. | New words: yes, as usual. Known words: only when answered wrong |

- The tab bar is hidden during a session. **End** stops early.
- **Keyboard shortcuts:** 1–4 pick an answer, Space replays audio, Enter presses the main button.

### New words

A new word first appears as a **NEW WORD** card. It shows the word with 🔊 beside it (same row as on quiz cards), the meaning and both example sentences: each sentence with a small muted 🔊 at its end (as in My words), its translation under it, both behind one thin rule like My words (no boxes). A long word shrinks to fit the card instead of breaking mid-word. Tap **Got it →** to continue. The word comes back as a quiz 2–3 items later. Letters from the alphabet table are introduced before ordinary words, oldest first.

### Question types

Turn these on or off in Settings → Study. At least one must stay on.

| Key | Settings label | The question |
|---|---|---|
| `ko2m` | Korean → meaning | See the word, choose 1 of 4 meanings |
| `listen2m` | 🔊 → meaning | Hear the word, choose 1 of 4 meanings |
| `listen2kc` | 🔊 → Korean word | Hear the word, choose 1 of 4 look-alike or sound-alike words |
| `m2ko` | Meaning → Korean | See the meaning, type the word |
| `listen2ko` | 🔊 Dictation | Hear the word, type it |
| `ko2say` | 🎙 Read aloud | See the word, say it |
| `m2say` | 🎙 From meaning | See the meaning, say the word (has a Hint button) |
| `cz2pick` | Fill in the blank (Choose) | See the example sentence with a blank, choose 1 of 4 (needs a Gemini key) |
| `cz2type` | Fill in the blank (Type) | See the sentence with a blank and the word's meaning, type the word in the sentence's form (needs a Gemini key) |

In non-Korean courses, "Korean" in these labels is replaced by the course name.

**Choosing the question type** (`pickMode`):

- One enabled type is picked at random for each card.
- Speaking types are skipped when the browser can't record or recognise speech.
- Meaning-based types are skipped for cards that have no meaning.
- Multiple-choice types are skipped when fewer than 3 other different answers exist (e.g. a deck of 1–2 words): the card is typed or spoken instead.

**Wrong choices (distractors):**

- **Meaning questions:** 3 different meanings from other cards (never two identical choices). Letters are paired with letters and words with words.
- **"What you hear" questions:** sound-alikes (`soundAlikes`):
  - Deck words within an edit distance of 2.
  - For Korean, generated **minimal pairs** (`minimalPairs`). Each pair swaps one confusable sound, such as ㄱ/ㅋ/ㄲ, ㅓ/ㅗ or final consonants. Swaps that pronunciation rules would make sound identical are left out, for example tensing and nasalisation.
  - For letters, others from the same group.

**Typing:**

- Answers are checked ignoring spaces, punctuation (including full-width ！？、 and curly ’ “ ” from phone keyboards) and case.
- Japanese letters say whether to write them in Hiragana or Katakana; Korean ㅐ/ㅔ/ㅙ/ㅚ/ㅞ in dictation show their romanisation, since they sound alike.
- **Hint** reveals the first characters and the length.
- Using a hint removes the Easy grade for that card.

### Fill in the blank

The two fill-in-the-blank types (`cz2pick`, `cz2type`) test a word inside one of its two example sentences.

- **Questions written by AI, once per sentence** (`czPrep` → `czWrite`, 10 sentences per call), kept on the card as `cz` (for `ex`) and `cz2` (for `ex2`) and synced with it. Each question picks one of the word's ready sentences at random (`item.czk`), and the translation shown is that sentence's own. Each question holds:
  - `a`: the answer, which is the word exactly as it stands in the sentence, ending and particle included (먹었어요, 비빔밥을). The finished sentence is therefore always grammatical.
  - `d`: 3 wrong options. The prompt leaves their kind to the AI (the word in a wrong form, other words, or a mix) and welcomes words close in meaning, since telling them apart is good practice. What it requires is that each is wrong in this sentence: the AI puts every option into the blank and replaces any that a native speaker would accept (휴가 for 휴일 in "＿에 집에서 쉬어요" fitted too). Questions carry the prompt version (`v`, `CZ_V`); older ones are written again.
  - `whyA` / `whyD`: why the answer fits (meaning, the form it takes and why) and why each wrong option doesn't. Always written in the app language (Vietnamese or English), never in the course language.
  - A missing sentence (no example, or no second example yet) is written in the same call, in a different situation from the other one. An answer that is not in its sentence, fewer than 3 options, or a second sentence identical to the first is dropped and not asked again until reload.
- **When they are written:** 4 s after the app opens and at the start of each round: this round's words first, then words due within 2 days and the next 10 new words (`czSoon`). A round that starts before a word's question is ready gives that word another type.
- **Stale questions:** a changed word, example or app language makes the question stale (`czOk`); it is written again.
- **Without a key** these types are skipped, and Settings says they need one (`#czNote`). Letters from the alphabet table never get them, and typing also needs the word's meaning.
- **The question:** the sentence with an underlined blank and **its translation under it**. Without the meaning of the sentence, close words could both fit (휴가 / 휴일), so the translation is always shown. When a sentence has no translation, typing shows the word's meaning as its cue instead. Typing's Hint reveals the start of the expected form and removes the Easy grade.
- **After answering:** the blank fills with the answer (green), a 🔊 for the whole sentence appears at its end, and the sentence is read aloud. The 🔊 sits at the end of the Korean sentence (glued to its last word, so a long sentence never wraps it alone) and reads that sentence; the translation is on its own line. The result box is the verdict and the explanation only: the wrong pick's reason first (red), then "<answer> — why it fits" (green; it already names the base word and its meaning). Choosing also explains every other option, their names muted, last: right → the answer then all three wrong ones; wrong → the pick, the answer, then the other two. Typing explains only what was typed and the answer (the wrong options were never shown). Only when AI gave no explanation for the answer does a "Correct: <form> 🔊 (<word> — <meaning>)" line stand in. Typed: there is no "You wrote" line; the typed box itself turns into what was written, with the wrong part in red. With a key, **↻ Explain again** at the top right of the result box has AI rewrite it (`czRedo`: the answer's and every wrong option's reason, plus the verdict on what was typed), plainly and without grammar jargon; the new text replaces the one kept on the card.
- **Typed answers:** the exact form is right. One of the wrong options is wrong, with its ready reason. Anything else goes to Gemini (`czJudge`), which accepts the same word in another correct form (another ending or politeness level) and explains what is wrong otherwise. "I was right" still works.
- Test: `tests/cloze_test.py` (fake Gemini, same setup as `pick_test.py`).

### Speaking questions

- Tap 🎙, say the word, then tap ⏹. Recording stops by itself after 8 s.
- **Grading:** choose **⚡ Basic** or **✨ AI**. This setting is shared with the reading coach.

| Grading | How it works | What you see |
|---|---|---|
| ⚡ Basic | The browser's speech recognition. It accepts any of its top 5 guesses that contains the word. If speech was detected but not understood, you get one retry. | A miss shows "Match N/100"; 70 or more adds a "close" hint. |
| ✨ AI | Needs a key. The recording is sent to Gemini: first transcribed blind (without the expected word, so a wrong or partial answer isn't "heard" as the right one; nothing heard → "Didn't catch that", try again), then graded with that transcript as final. Tones count for Chinese, Thai and Vietnamese. | "N/100", every pronunciation issue as a numbered list laid out like the reading coach (type, then "**part** → you said …", then the fix, split by hairlines), the standard pronunciation next to the word itself (under it in Read aloud, after it on the "Correct:" line otherwise — never next to what was heard), and a Replay button for your own recording |

- **AI score is strict.** Whether the answer counts as right only needs a native listener to understand it. The score is separate: Gemini checks sounds, final consonants, linking and sound rules, tone/stress/intonation and pace, and lists every deviation, small ones included (up to 6), each with its type and a fix. It starts at 100 and deducts per issue by a fixed rubric in the prompt; 95+ is only for native-like speech, any issue means at most 90, and the score must match the issues listed. The score shown is Gemini's own — the app doesn't adjust it.

- **Numbers:** speech recognition (Basic and AI alike) tends to write numbers as digits, so `sameNums` puts what was heard into the card's own form first: "4 giờ" counts as "bốn giờ". A different number stays a mismatch.
- **Letters:** the letter's name or its sound is accepted. Korean vowels that have merged in speech count as equal: ㅐ/ㅔ, ㅒ/ㅖ and ㅙ/ㅚ/ㅞ.
- **AI score decides** (AI grading): under 70 counts as not known yet, even when the word itself was right. It shows "❌ Incorrect" with I was right / Continue, and the schedule counts a miss. At 70 or more the title says how well: 90+ "✅ Correct!", 70–89 "👍 Pretty good". Basic grading has no score and keeps "✅ Correct!".
- **What was heard** gets its own line under the score ("We heard: …"), followed by "Correct: …" on a miss. Syllables that differ from the word are red, and so are the parts the AI's issues name, each with the issue's number in superscript (음¹악²). That way a miss on pronunciation alone (heard = the word) still shows where the problem is.
- **🎙 Practice again** (a full-width button at the top of the bottom dock, above Hard/Good/Easy or Continue; the recording status shows above it): record again as often as you like. It's graded again the same way (AI or Basic) and the new score and issues replace the old ones, with "last time N" next to the AI score. From the meaning, a retry is graded as reading the right word aloud, since it's on screen by now. The verdict, the "Correct:" line, the example and the Hard/Good/Easy buttons stay from the first try, so the schedule only counts the first answer. The title follows the latest try by the same rule as the first one (90+ Correct, 70–89 Pretty good, under 70 or a wrong word Incorrect).
- **Can't speak now** switches the card to a question type that doesn't need speaking.
- The first time a key is added, the speaking question types are switched on automatically (once).

- **AI errors:** out of quota (429) or no answer within 30 s → the message shows above the 🎙 button, which comes back so you can try again.

Test: `tests/say_test.py` (✨ AI grading, 429 and a Gemini that never answers; Gemini and the mic faked).

### Feedback and grading

- **After each answer:** ✅ or ❌, the correct word and its meaning, what you typed or what was heard (wrong characters in red), and both example sentences. The word is read aloud.
- **I was right:** shown after a typed or spoken answer marked wrong. It counts the answer as correct and grades it Hard.
- **Correct answers** offer three grades. Each grade button shows its next interval.

| Button | Grade value |
|---|---|
| Hard (Khó) | 3 |
| Good (Tốt) | 4 |
| Easy (Dễ) | 5 |

- **Easy is hidden** right after a word is introduced, after a hint, and on a re-ask.
- **Wrong answers:** the card is graded "again" and asked again 3–5 items later. Getting it right then counts as relearned, and the card returns tomorrow.

### Spaced-repetition algorithm

`grade()` uses a modified SM-2. New cards start with ease 2.5.

| Event | Result |
|---|---|
| Wrong (again) | Repetitions reset; next review in **10 min**; lapses +1; ease −0.2, but never below 1.3 |
| 1st success | 1 day (Easy: 3 days) |
| 2nd success | Hard 3 / Good 6 / Easy 7 days |
| Later successes | `interval × ease × (Hard 0.8 / Good 1.0 / Easy 1.3)`, rounded, at least 1 day |
| Ease change | Hard −0.14, Good ±0, Easy +0.1; never below 1.3 |

A card is **New** until it has been graded once. It is **Learning** while its interval is under 21 days and **Mastered** from 21 days.

## Daily limit

- **New words per day** (Settings) can be 1–100. The default is 10.
- The limit is shared by all courses, but each course keeps its own count.
- Daily counters reset at local midnight.

## Add words

Open it from "+ Add words". It has four tabs. Before anything is added, a **preview** opens.

| Tab | How it works |
|---|---|
| **✨ AI** | Enter a topic, or pick one of 15 topic chips plus one course-specific chip (e.g. "K-drama phrases"). Choose a Level and How many (3–40, default 10). Results skip words you already have; the prompt also sends your 400 most recent words so they aren't suggested. **Needs a key** (otherwise copy/paste fallback). |
| **Single** | Fill in the word and its meaning. **Fill meaning** translates for free. Words not written in the course's script are rejected. |
| **Paste list** | One word per line. Separate the word and its meaning with `-`, `:`, `=` or a tab. Lines without a meaning are translated automatically. |
| **Screenshot** | Tap the box: a sheet offers **Take a photo** (camera; phones only), **Choose a photo** (gallery or files) and **Paste a copied image** (reads the clipboard; shown where the browser allows it). Ctrl/Cmd+V also pastes an image. Gemini reads the words, keeping the layout and skipping headings and romanisation. **Needs a key.** |

**Paste list details** (`parseLines` / `parseLinesOther`):

- Numbering and bullets are removed.
- A line with no course-language text becomes the meaning of the word on the line above.
- Spreadsheet rows with several word/meaning pairs are split into separate words.

**The preview** ("Review before adding"):

- Each row has a checkbox, an editable word, an editable meaning, 🔊, and the example sentence if there is one.
- Words that already exist (ignoring upper/lower case and punctuation) show "Already in your list" and start unticked.
- **Fill meanings** translates any rows that are missing a meaning.
- **Add (N)** saves the ticked rows. Duplicates are skipped and counted in the confirmation message.

**Example sentences:** every word has two (`ex` / `exMean`, `ex2` / `exMean2`; a letter from the alphabet table only its own). If a key is set, new words get what they lack at your current level: two sentences, or a second one when the word came with one, in a different situation and preferably another form (`genExamples`, `needEx`). Words are processed in batches of 30.

**Free translation** (`translate`) uses the Google Translate web endpoint first, then MyMemory. Results are rejected when they come back untranslated or in the wrong script.

**Alphabet bar:** "Learn the alphabet? (N left)" sits above the tabs until every letter is in the deck. ✕ hides it for the course.

## Alphabet

**What it shows:**

- The course's letters, grouped. Tap a letter to hear it.
- **Add N letters** puts the whole table in your deck. Letters are reviewed like words.
- Each letter card holds the letter, its sound, an example word, and, where it helps, the letter's name.

| Course | Groups |
|---|---|
| Korean | Basic vowels (10), basic consonants (14), tense consonants (5), compound vowels (11) |
| English | Vowels (5), consonants (21) |
| Vietnamese | Vowels, consonants, letter pairs (ch, gh, gi…), tone marks. Letters are read by their sound (bờ, cờ); the name is shown alongside. |
| Japanese | Hiragana, hiragana with ゛゜, katakana |
| Chinese | Pinyin: tones, initials, simple finals, nasal finals |
| Thai | Middle-, high- and low-class consonants (each with its word, e.g. ก ไก่), vowels, tone marks |

## My words

**What's on the page:**

- **Search** looks in both the word and the meaning.
- **Filters:**
  - Due today, New, Learning, Mastered.
  - Tapping the active filter again shows all words.
  - "Due today" lists exactly what the next session will ask.
- **Each row** shows 🔊, the word, a badge (New / `interval/21 d` / `interval d`), the meaning and both examples, each as its own block (the sentence with the word in bold and a small muted 🔊 glued to its end, its translation on the next line) behind one thin rule. Newest words come first.
- **Missing examples bar:** "N words without 2 example sentences — ✨ Add now" (words with one get the second).
- **Bottom buttons:** Study, or Extra practice when nothing is due, and **Select**.

**Select** ticks specific words for one round:

- A tap on a row ticks it; 🔊 still plays. Ticks stay while you change tab or search.
- **Select all** covers the rows on screen. ✕ or the phone's Back leaves pick mode.
- **Study (N)** runs just those words.
  - **New words** get the intro card and a quiz, then go on the schedule. They count toward today's new words, so the home card offers fewer; picking more than are left is allowed.
  - **Known words** are quizzed once, with Continue instead of Hard/Good/Easy. Right leaves the schedule alone. Wrong counts like a wrong review (once per round): the word comes back until it's right, then returns tomorrow. It doesn't count toward the streak or the day's reviews.
- Test: `tests/pick_test.py`.

**The ⋯ menu on each row:**

- **Edit:** change the word, meaning, and both examples with their translations.
  - **Reset** clears that word's progress.
  - Enter saves.
- **Delete:** tap twice. The first tap changes the button to "Tap again to delete" and disarms after 3 s. A deleted word is also removed from a session that is running.

## Text-to-speech

- The app uses the browser's built-in voices (`speechSynthesis`).
- **Voice ranking:**
  - Voices are ranked by quality.
  - Korean uses a hand-made list of good voices, e.g. Yuna Premium.
  - Google, "natural", "neural" and "premium" voices rank higher.
  - Google's voice is the default when the device has it.
- **Voice choice and speed:**
  - The voice is stored per device and per course.
  - Speed is set in Settings (0.5–1.2×, default 0.85).
  - Short single words of up to 3 syllables play at 0.8× that speed.
- **Before reading aloud:** speaker labels such as "민수:" and symbols are removed.
- **No voice installed:** if the device has no voice for the course, a toast points to Settings → Voice. Settings lists the steps to install one on each OS.
- **Auto-play:** the word is always read aloud when a new word is introduced and on "Korean → meaning" and listening questions.

Test: `tests/tts_test.py` (the start of a word is never cut off; rapid taps read only the last word).
