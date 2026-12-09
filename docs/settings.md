# Settings tab

Settings (`#v-set`, `renderSettings`) has no app header; like every tab, it has its own icon-and-title row. The cards, from top to bottom, are described below.

## Language

The **VIE / ENG** switch sets the interface language. Changing it reloads the app.

## You're learning + Study

**Course grid:** six flag buttons for English, Korean, Japanese, Chinese, Thai and Vietnamese.

- Switching course reloads the app.
- The same picker also opens from:
  - the course button in the Vocab and Speak titles (it shows a sheet with a word count per course)
  - the welcome screen
- "Each course keeps its own words, progress and passages. Your streak and settings are shared."

**Study options:**

| Setting | Default | Notes |
|---|---|---|
| New words per day | 10 | 1–100; one limit for all courses, counted separately per course |
| Question types | All 7 on | Grouped as Choose / Type / Speak (see [study.md](study.md#question-types)); at least one must stay on |
| Review reminders on this device | Off | See [Review reminders](#review-reminders) |

The **level** is not set here. Choose it in the Level menus in Add words, Reading and Talk. Those three menus share one level for each course.

## Voice

| Setting | Notes |
|---|---|
| Voice | Lists the device's voices for the course language, best first |
| Speed | Presets: 🐢 Slow 0.7, Learner 0.85, Native 1, plus a slider from 0.5 to 1.2. The reading player and Talk use the same speed. |
| Test | Says the course's greeting, for example 안녕하세요 |
| Test microphone | Checks mic access. If it fails, it gives the exact fix: no mic, mic in use, mic blocked (with steps for your OS), or a copy opened without https. |

- **The voice is not synced:** it is stored for each device and each course.
- **No voice for the language:** the app warns you and shows how to install one.

## AI (Gemini key)

The key powers word generation, example sentences, passages, AI pronunciation feedback, Talk, and AI translation.

**Gemini API key**

- **Getting a key:** free from <https://aistudio.google.com/apikey>. The built-in guide walks through it.
- **Masking:** after saving, the field shows only the first 4 characters followed by dots.
  - Tapping the field clears it so you can paste a new key. Leaving it empty keeps the old key.
  - Copying and dragging the key are blocked.
- **Checking:** the key is checked against Google's free model-list endpoint.
- **🗑 Remove key:** appears once the key has been verified. Tap twice to remove the key.
- **Syncing:** the key syncs through Google Drive if sync is on. It is never included in an exported backup.

**Model**

- The list comes live from Google and is limited to Gemini 3+ Flash and Flash-Lite models, with Flash-Lite first.
  - Gemini 2.x is left out: since Sept 2026 Google only serves it to keys that used it before, and 2.5 Flash is deprecated.
  - A 2.x model picked by hand earlier is switched back to **Automatic**.
- **Automatic (recommended)** uses the first model in that list (Gemini 3.5 Flash-Lite as of Nov 2026).
  - Before the list has loaded, the defaults are `gemini-3.5-flash-lite`, then `gemini-3.8-flash`.
- "Flash-Lite: cheapest, with the most free requests — enough for study and ARMY."
- "Flash: more accurate and stricter on pronunciation, but fewer free requests."
- **Model not available:** if a model isn't found or is overloaded, the request is retried once with the next model.

**Talk with AI: transcribe first, then grade (trial)** — a checkbox, on by default, saved in settings (so it syncs).

- **On:** each Talk turn is heard in two calls: a transcription-only call first, then the grading call (see [speak.md](speak.md), "Talk with AI").
- **Off:** the older single call that transcribes and grades together.
- It is a trial: in the single call the AI sometimes "heard" a grammatically wrong answer as the corrected sentence. If the two steps mishear more, turn it off.

**Test connection** sends a test translation request to check the key. With no key entered, it says so instead ("Chưa điền API key").

**Example sentences:** words you add always get an example sentence when a key is set.

**Errors:**

- **Rate limit (429):** "Gemini limit reached — wait a minute".
- **No answer:** near its limit Gemini sometimes holds a request open instead of answering 429. Every call gives up after 60 s (spoken word-card grading after 30 s) with "Gemini didn't answer — it may be busy or out of free requests", so a spinner never turns forever. A timeout isn't retried on another model.
- **400 / 403:** "API key problem".

**No key: copy/paste fallback.** For AI text features, the app opens a "Use a free chatbot" dialog:

1. Copy the prompt.
2. Paste it into Gemini or ChatGPT (links are provided).
3. Paste the whole reply back and tap **Use answer**.

The dialog also has an **Add key** shortcut.

## Google Drive sync

Keeps words, progress, passages, conversations and settings (including the Gemini key) the same on all your devices. The data lives in a hidden app folder in **your own** Google Drive, in the file `hangul-cards-sync.json` (scope `drive.appdata`).

**Setup:**

- **Sign in with Google** signs you in with Google Identity Services, using the app's own Client ID (`GOOGLE_CLIENT_ID`). While the Google Cloud app is in Testing, each Gmail must first be added as a test user, so the in-app guide tells users to send theirs to Pe Vien. On other devices, sign in with the same Google account.
- The Google script loads only once you tap the button or are already connected.
- **Own Client ID from before:** a device already connected with its own ID stays on it, because each ID has its own hidden Drive folder. After 🗑 disconnecting, it signs in with the app's ID and starts a new folder from this device's data.

**Sync status:**

- Once connected, the card shows a status button under **How it works**: ☁️ ✅ Synced, ☁️ … Syncing or ☁️ ⚠️ (sign-in expired or error).
- Tap it to sync now.
- The 🗑 button beside it disconnects, and looks and works like the one that removes the Gemini key.
- Sync status appears only in Settings.

**When syncing happens:**

- About 4 s after any change.
- When the app is opened or comes back to the foreground.
- When the app goes to the background, if changes are waiting.
- At startup.
- When the sign-in (about 1 hour) has expired, it renews on your next tap anywhere in the app.

**Merging:**

- **Words, passages, conversations, talks:**
  - For each item, the newer edit wins.
  - Deletions are remembered for 180 days, so a deleted item doesn't come back.
  - Duplicate words in a course are merged, keeping the one with more reviews.
- **Settings:**
  - The newer copy wins.
  - Not synced: voice and course, which stay per device.
  - The Gemini key has its own timestamp: the latest add or remove wins, so removing it on one device removes it everywhere, even if another device changed other settings later.
- **Streak:** the later date wins; the studied days from both devices are merged.
- **Daily counts:** the higher number wins.

**🗑 Disconnect** (two taps) turns off sync and signs out. Your data stays on the device, and the Drive file is not deleted.

Test: `tests/sync_test.py` (Google sign-in and the Drive API faked): merge rules, deletions, settings, and "Delete all data".

## Review reminders

**Review reminders on this device** (checkbox at the bottom of the study settings): sends a notification when there are words to review or new words left.

- **Where it works:**
  - Chrome or Edge with the app installed.
  - Over https.
  - With notification permission.
  - Using Periodic Background Sync, which checks about every 4 h.
- **When it stays quiet:**
  - 00:00–05:00.
  - Within 6 h of the last reminder.
  - When nothing is due.
- **The notification:**
  - Title: "🎯 Time to review!"
  - Body, for example: "3 words to review · 5 new words".
- **Not synced:** the setting is per device.
- **Unsupported setup:** when your browser or setup can't send reminders, turning the checkbox on shows a brief message and it stays off.

## Backup

**Export** downloads `grow-with-pv-backup-YYYY-MM-DD.json`. It contains all your data except the API key.

**Import** merges a backup into your current data:

- Words, passages and conversations you don't already have are added.
- Settings and streak are restored only if this device has no words yet. Your current key, course and voice are kept; question types missing from an old backup stay on.
- A word with the same id as one you already have (e.g. edited since the backup) is skipped, so two words never share an id.
- A file with a broken entry adds nothing at all ("Invalid backup file").

**Delete all data** asks for a second tap within 4 s.

- **With sync on:** it also deletes the Drive copy.
- **If deleting the Drive copy fails:** nothing is deleted.
- Your key and Drive connection are removed as well. The interface language and course stay.
- Nothing is left behind for a later sync: connecting Drive again afterwards doesn't delete anything there or on other devices.

Test: `tests/backup_test.py`.

## Guide

Expandable help topics are placed inside the card they relate to; the rest are collected in **General guide**. The topics are:

- **Quick start:** how the Vocab and Speak tabs work.
- **Install the app:** steps for Android, iPhone/iPad and computers. Always open the app from <https://pevien.github.io/korean/>.
- **How to get a free Gemini key.**
- **Drive sync setup and troubleshooting.**
- **Microphone & speaking:** permission steps for each OS.
- **FAQ:** privacy, cost, clearing browser data, and "not seeing the latest version? Close the app fully and reopen it while online."

**↺ Show the welcome screen again** reopens the welcome screen.

## Welcome screen

The welcome screen appears on first launch and has a VI/EN switch. It has two steps:

1. **Introduction:**
   - "Grow a new language with PV 🌿"
   - Three highlights: flashcards, speaking feedback with AI talk, and live translation.
   - A personal note from PV ("보라해!").
2. **"What do you want to learn?":** choose one of the six courses.

Closing it saves the course you chose.

Installing the app is not part of the welcome screen. Instead, an install nudge appears later on the Vocab home screen.
