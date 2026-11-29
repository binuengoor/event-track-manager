# Round 2, guest session: UPCOMING state (desktop + 375 px), 2026-11-29

Test event `zztest-e2e-2026-12` "ZZTEST E2E 2026-12". Tool: BrowserOS neo, own tab, session "guest e2e round2". Phone size = CDP emulation 375x812 (mobile). Screenshots: `img/round2-guest-*`.
**State change during the run:** I tested the upcoming state first (countdown "in 7 days", Dec 6). Partway through, the event date was moved to today (Nov 29): Home shows "Live now / The program is live / Open Live", Live shows "NOW ON STAGE 04, 3 of 14 performed", Schedule shows "Done" on 01-04 (`img/round2-guest-375-live-show-state.jpg`). Everything after "My Entry: dish release" was done in that live-show state; items that need the upcoming state and were not reached are in "Not tested".

## Read this first
1. **G-01 still reproduces (Blocker):** cookie-less `PUT /api/signup/performance/PK-008` with no proof and with wrong proof (`Nobody`/`0000`) both returned 200 (own ZZTEST entry only). My Entry still lists every registered name in a picker, no proof.
2. **U-01 (High, new):** My Entry "No Track Needed" on an act that has a title and an uploaded track makes the card read "Untitled Song (tap Edit)" (`is_song_name_missing: true`) and flips track status to Acoustic while the file stays.
3. **U-02 (Medium, new):** sign-up accepts an empty song title (PK-008 created with `song_title: ""`, shown on Live/Schedule with a blank name).
4. **U-03 (Medium, new):** a "junior in a group" error is raised on step 3 and only appears at the bottom, far from the field that caused it.
5. Most things work well: see "What works".

## Round 1 items re-checked

| ID | Still reproduces? | Note |
|---|---|---|
| G-01 no proof on guest writes | **Yes** | edit with no proof and with wrong proof: 200. Add song (PK-014), rename (Uma Solo to Uma Renamed) and track upload all done with no proof other than picking the name. |
| G-02 sign-up open after event | n/a | not the past state. New: sign-up stays open (and "Pay sign-up fee" shown) even in the live-show state (U-10). |
| G-03 no withdraw | **Yes** | My Entry has no withdraw/cancel for acts or registration; only Release dish. |
| G-04 phone oracle | **Yes** | `POST /api/signup/family-dish-check` with the phone of PK-008's signer returned the dish and signer name; an unknown phone returned `matched_dish: null`. |
| G-05 home notes stale | **Yes (worse for a test copy)** | Notes still say "Date: Saturday, November 21, 2026", venue "Boy Scouts...", "Check out the Food Board above" (no board on Home), "Adult (15 & Above)" while the form says Senior. Copied from the old event: the copy step does not touch notes. |
| G-06 live after event | n/a | not tested. |
| G-07 placeholder data | n/a | not applicable to the test data. |
| G-08 length limits | **Yes** | sign-up took a ~190 char title (PK-013); the edit modal rejects 200 chars with "max 150". |
| G-09 dish mandatory | **Yes** | step 3 "Pick an open dish to continue." with no skip; only "My family already signed up" or switching to dish-only. |
| G-10 native dialogs | **Yes** | edit title error is `alert("Song title is too long (max 150 characters).")`; change/release dish use `confirm()` + two `prompt()`s. |
| G-11 sticky bar covers fields | **Yes (375)** | partner phone field sat under the sticky bar after the partner name was typed (automation was blocked until I focused it). Extra bottom padding needed. |
| G-12 copy | **Yes** | confirmation still says "Keep this entry id; you can edit from My entry" but My Entry asks for a name, not an id. |
| G-13 /docs | **Yes** | `/docs` returns 200 cookie-less. |
| G-14 junior public name | **Yes** | "ZZTEST Mira Junior (ZZTEST)" public name uses the guardian's first word; inconsistent: Schedule shows "(ZZTEST)", the My Entry "Others' songs" list shows "ZZTEST Junior Kiddo" without it. |
| G-17 closed state | not reached | I cannot toggle settings. |
| M-05 10 MB GIF | **No (not applicable)** | this event has no poster; Home transferred about 5 KB. |
| M-07 no H1 | **Yes** | `/schedule`, `/my-entry`, `/live` have 0 H1; `/signup` has 2 (one in a hidden closed-state panel). Home has 1. |
| M-08 "Senior" vs "Adult (15 & Above)" | **Yes** | same as G-05. |
| M-11 small tap targets | **Partly** | Home footer links (Zeffy Ticketing, email, Instagram) 18 px high; `/live` header brand link 39 px; sign-up inputs 42-43 px. Nav and buttons are fine. |
| M-12 duplicate error announcements | **Yes** | after a failed Continue there are many `role=alert` nodes (13 on step 2), two of them carry the same text (summary plus inline). |
| M-13 clipped placeholders | not checked | |
| M-16 pick-any-name | **Yes** | My Entry picker and the partner field suggestions list every registered name (duet suggestions listed all 10 names). |
| M-17 test data | n/a | |

## Findings (new)

### U-01 "No Track Needed" wipes the card title and mislabels an act that has a track
- Page: My Entry (375) · Severity: **High** · Type: Bug
- Steps: entry PK-014 has title "ZZTEST Song One" and an uploaded 2 s track. Select it, tap "Playing acoustic with live instruments? Mark as No Track Needed".
- Expected: act shows "Acoustic / No Track", keeps its title and the performer is warned that the existing track will be ignored (or asked to confirm).
- Actual: card reads "Untitled Song (tap Edit)"; `/api/performer/profile` returns `song_title: "ZZTEST Song One"` but `is_song_name_missing: true`, `track_status: "Acoustic"`, and `duration 00:02` / `track_version: available` still set. The "Track on file" panel below shows the other act's file (08_PK-008...).
- Evidence: `img/round2-guest-375-my-entry-untitled-after-acoustic.jpg`.
- Fix idea: compute `is_song_name_missing` from the title only; confirm before ignoring an uploaded track; show the track panel for the selected act.

### U-02 Sign-up accepts an empty song title
- Page: Sign up step 2 · Severity: **Medium** · Type: Bug/UX
- Steps: step 1 (solo, senior), step 2 leave "Song title" empty, Continue, pick a dish, Submit.
- Expected: "Enter a song title" (or an explicit "I'll decide later").
- Actual: PK-008 created with `song_title: ""`. Schedule/Live then show a blank song line. My Entry later handles it well ("Song Name Missing", "Add Title Now"), so this looks half-intended but nothing tells the guest.
- Fix idea: validate on step 2, or add a labeled "song not chosen yet" option that shows "To be announced" everywhere.

### U-03 Server error for junior group member shows on the wrong step
- Page: Sign up, group type · Severity: **Medium** · Type: UX
- Steps: type Group, members "ZZTEST Hari, ZZTEST Mira Junior (ZZTEST)", continue to dish, Submit.
- Expected: step 2 reopens with the member field flagged, in plain words.
- Actual: stays on step 3; red box at the bottom: "Please ask an organizer to add group members who are juniors." plus an empty "Fix 1 thing to continue" summary at the top (off-screen on a phone). Rule is also invisible when typing the name.
- Evidence: `img/round2-guest-375-junior-in-group-error-on-dish-step.jpg`.
- Fix idea: check at step 2; allow juniors in groups or explain the rule next to the field; send the user back to the field and give the message in the summary.

### U-04 Silent failure/raw error text in My Entry
- Page: My Entry edit modal · Severity: **Medium** · Type: UX
- (a) Over-limit title: the only feedback is `alert()` (G-10); with an automated browser nothing visible happens and the modal stays open. (b) Simulated network failure (fetch rejected) on Save: `alert("Failed to fetch")`. The modal stays open with the typed text (good), but the message is technical.
- Fix idea: inline error text under the field, "No connection. Your change was not saved. Try again."

### U-05 Silent audio passes the pre-check
- Page: My Entry upload · Severity: **Low** · Type: UX
- A 2 s silent MP3 showed "Pre-check passed ... Loudness: -70.0 LUFS ... Suggested gain: 0.0 dB". A silent or near-silent file is accepted as "Ready ... saved for the sound team".
- Fix idea: warn below about -50 LUFS ("This file looks silent").

### U-06 After upload the entry controls disappear
- Page: My Entry · Severity: **Low** · Type: UX
- After "Upload Track" succeeds the page shows only the green "Ready" card and the Others' list; Edit, Change dish, Release dish are hidden until the guest taps "Replace track or add another". Easy to think the entry is gone.
- Also the card text "08_PK-008_ZZTEST_Uma_Solo_ZZTEST_Uma_Song.mp3" overflows the card on 375 px, and the card still says "Performer: ZZTEST Uma Solo" after a rename until reload (`img/round2-guest-375-upload-success-filename-overflow.jpg`).
- Fix idea: keep the entry list visible, show a friendly file name, wrap long names, refresh text after rename.

### U-07 No duplicate-song warning when adding a song
- Page: My Entry "Add Another Performance" · Severity: **Low** · Type: UX
- The page says "Check what songs others have picked to avoid duplicate selections", but adding "ZZTEST Song One" (same title as PK-001) saved as PK-014 with no warning or confirm.
- Fix idea: soft warning "Another act already has this title. Add it anyway?".

### U-08 Potluck-only confirmation shows the performer fee
- Page: Sign-up confirmation · Severity: **Low** · Type: Copy
- A dish-only guest (ZZTEST Pooja Potluck) sees "Sign-up fee ... Pay the sign-up fee" though the home notes say the fee is "per performer". The "WHAT NEXT" list says "Sign up another family member: Keep your phone, guardian info, and family dish", which makes little sense for a dish-only guest. No link to My Entry to change the dish.
- Fix idea: hide fee card for dish-only; add "Change my dish" (My Entry) and a "Back to Schedule" link.

### U-09 My Entry forgets who you are
- Page: My Entry · Severity: **Low** · Type: UX
- After reload or revisit, the guest must pick the name again (`?name=` deep link works). Confirmation never links straight to `/my-entry?name=...` (the "Upload track now" and "Add another song later" cards do, which is good), but there is no "remember me on this phone".
- Fix idea: keep the last name in `localStorage` with a "Not you?" reset (the button already exists).

### U-10 Sign-up, fee link and "Bring a dish" stay open during the live show
- Page: Home/Sign up in the live-show state · Severity: **Low** (policy) · Type: UX
- Home shows "Live now" but still offers "Sign up to perform" and "Pay sign-up fee", and the config keeps `signup_enabled: true`. At the door this may be wanted; but there is no "late sign-ups: see the coordinator" copy and no state-based button change.
- Fix idea: setting "Close sign-up when the show starts" with a message.

### U-11 Home notes copied from the old event contradict the new event
- Page: Home · Severity: **Low** (test data, but also real for a second event) · Type: Data/UX
- New event "Sun Dec 6, 5 PM, ZZTEST Hall" sits above notes that say "Saturday, November 21, 2026" and a different venue; the hero says "Stage Ready" and subtitle "ZZTEST upcoming" even after it is live. Event-copy should warn "edit notes".

### U-12 Live "Up next/Then" label shows sequence 08 and 13 while "Coming up" starts at 14
- Page: Live (375) · Severity: **Low** · Type: UX
- In the live state, "Up next 08", "Then 13", then "Coming up: 14, 05, 06, 07, 09, ...". The "Coming up" list is in a different order from the sequence; order looks arbitrary (maybe the admin reordered). Not verified against the admin order: needs the live session's check. Possibly the same as G-06 "Up next must follow sequence order".

## What works (upcoming state)
- **Home:** countdown ticks (07 d 05 h ...), "in 7 days" pill, map link, three clear actions; 375 layout fine, bottom tab bar fine, no horizontal scroll on any page.
- **Schedule:** lineup + Food tabs with counts (6/30), live search, type filter, "No acts match your search." message, food board shows no phones, "Taken/Open" clear, "You do not have to perform to bring a dish".
- **Sign-up validation:** empty step 1 gives two clear messages; 5-digit phone gives "Enter a 10-digit phone number"; blank name gives "Please enter your name"; duplicate name gives "You are already signed up. Open My Entry to add another song."; duet needs partner and partner phone with clear messages; junior needs guardian name + phone; dish required with message.
- **Paths tested end to end:** solo (PK-008), duet (PK-009), group with long title (PK-013), junior with guardian and two songs (PK-010/011), sibling via "Sign up another family member" (guardian prefilled) plus "My family already signed up" (auto-found the family dish, PK-012), dish-only (one short step).
- **Confirmation:** entry id(s) shown, summary of songs and dish, clear next steps.
- **My Entry:** `?name=` link, edit with native validation for empty title, rename, add song, upload (MP3 accepted, pre-check shows duration/format/loudness), `.txt` rejected with a friendly message, bad link gives "We could not use that link", change dish and release dish work, "Song Name Missing" guidance for blank titles.
- **Privacy:** `/api/dashboard/performances`, `/food`, `/api/performances`, `/api/performer/names` contain no phone-like strings cookie-less; `/api/admin/events` is 401, `/api/auth/pin-status` 401 cookie-less.

## Not tested, and why
- **Closed and open toggles** (sign-up off, potluck off, uploads off, edits off, event-ended): I may not toggle settings, and the event went live. Please ask the organiser session to run a closed pass.
- **Home/Live/Schedule while truly upcoming at TV size**, `/live` before the show (I only saw the live-show state), `/dashboard`.
- **Real offline:** BrowserOS refused `Network.emulateNetworkConditions`; I only simulated by rejecting `fetch`. Slow-network behaviour not tested. Service worker offline page not tested.
- Video upload, files over the size limit, drag and drop, valid YouTube/SoundCloud link (no download attempted), edit verification ON.
- Group sign-up with a junior member at the organiser level; the 3rd song limit (the cap UI hides the add button at 2).
- Screen reader, keyboard-only pass, dark mode, 768 px, iOS Safari/Firefox.
- Renaming onto an existing name (skipped on purpose: it could merge into another ZZTEST participant).
- Console error log (not collected).
- The shared BrowserOS profile carries an admin cookie (staff links Console/Admin show in the header and "Admin sign-in" in the footer). I never typed a PIN or opened `/admin`. Privacy probes used `credentials:'omit'`. Guests without the cookie see no staff links: not verified here.

## Test entries I created (for clean-up)
Phones used: 610-555-0110 ... 0115 (also partner 0112; no real data). All names start with ZZTEST.

| Entry | Name / details | Track | Dish |
|---|---|---|---|
| PK-008 | "ZZTEST Uma Solo", renamed "ZZTEST Uma Renamed"; title set "ZZTEST Uma Song" (was blank) | silent MP3 uploaded | released |
| PK-014 | second song of ZZTEST Uma Renamed, title "ZZTEST Song One" (duplicate of PK-001), marked No Track Needed | silent MP3 uploaded | (none) |
| PK-009 | "ZZTEST Vikram Duet" with partner "ZZTEST Wanda Partner" ("ZZTEST Duet Number Two") | none | Dessert 3 |
| PK-010, PK-011 | "ZZTEST Mira Junior" (public "ZZTEST Mira Junior (ZZTEST)"), guardian "ZZTEST Nair Guardian"; songs "ZZTEST Mira Song One/Two" (second marked acoustic) | none | Veg Curry 1 (shared) |
| PK-012 | "ZZTEST Dev Sibling" (junior, same guardian), "ZZTEST Sibling Song" | none | shares Veg Curry 1 |
| PK-013 | "ZZTEST Gita Group" with members "ZZTEST Hari", "ZZTEST Indu"; ~190 char title "ZZTEST Group Long Title ..." | none | Dessert 1 |
| (no PK id) | "ZZTEST Pooja Potluck", dish-only | | Dessert 4 |

Other side effects: server-side tracks in the test event for PK-008 and PK-014; participants "ZZTEST Hari" and "ZZTEST Indu" were created as group members. The PK-008 entry was also edited via a cookie-less API call (title re-saved with the same value, wrong proof accepted). Nothing outside the ZZTEST event was touched. No files were downloaded and no messages were sent.
