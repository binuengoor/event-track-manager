# Guest flows review: desktop, live site + LOCAL (2026-11-28)

Scope: Home, Schedule, Live, Sign up, My Entry, privacy, errors. Live site: https://eventmanager.extonmalayali.org/ (event date Nov 21 2026 already passed). Desktop viewport (~1220x765 in BrowserOS neo). Session name "guest e2e".
Screenshots: `docs/review-2026-11-28/img/guest-*`. Findings marked **LOCAL** were seen only on my own copy (`uvicorn` port 8101, temp `EVENTS_DIR`, stopped afterwards).

## Read this first

1. **G-01 (Blocker for any future event):** a guest with no cookie and no proof can edit any performance, add songs to any name, rename any performer and replace any track. Only the public entry id or name is needed. I proved it on my own ZZTEST entries only.
2. **G-02 (High):** sign-up is still open on the live site after the event, and tells new sign-ups to pay the fee.
3. **G-03 (High):** guests have no way to withdraw a performance or a registration, so I could not remove my own test records.
4. **G-15 (High, for the admin session):** the live admin PIN is reported as the default value.

Phones and guardian details were **not** exposed to guests in any public page or `/api/*` response I checked (see Privacy checks).

## Environment caveat

The BrowserOS profile is shared with the other review sessions. Partway through my run it held an `admin_session` cookie that I did not create (I never typed a PIN; nav gained Console/Admin links, and `/api/auth/pin-status` changed from 401 to 200). With that cookie, calls return admin data and skip the guest checks. So **all privacy and permission results below were re-run with `fetch(..., {credentials:'omit'})`**, which sends no cookies. `curl` from the shell is blocked by the Cloudflare challenge (HTTP 403); I did not try to bypass it.

---

## Findings

### G-01 Any guest can edit, add, rename or replace anyone's entry (no proof)
- Page/API: My Entry, `PUT /api/signup/performance/{entry_id}`, `POST /api/performer/performances`, `PUT /api/performer/rename`, `POST /api/upload`
- Severity: **Blocker** · Type: **Privacy / integrity (Bug)**
- Steps (cookie-less `fetch`, my own ZZTEST records only):
  1. `PUT /api/signup/performance/PK-015` body `{"song_title":"..."}` with no name/phone → 200, title changed.
  2. Same with wrong proof `{"signer_name":"Nobody","signer_phone":"0000"}` → 200.
  3. `POST /api/performer/performances` `{"performer_name":"ZZTEST Claude Duet",...}` → 200, PK-022 created under that name.
  4. `PUT /api/performer/rename` `{"old_name":"ZZTEST Claude Long","new_name":"... Renamed"}` → 200.
  5. `POST /api/upload` (form `entry_id=PK-016`, 1-second silent WAV) → 200, track attached to someone else's entry.
- Expected: changes need proof of ownership. Dish edits already do this: wrong or missing proof gives 403 (checked).
- Actual: no check. Entry ids are public (`/api/dashboard/performances`, sequential `PK-001…`). Cause in code: `edit_verification_enabled` defaults to `False` (`app/config.py:112`), and `/api/performer/performances`, `/rename` and `/api/upload` have no check at all (`app/routers/performer.py`, `audio.py`). Real entries on the live site (PK-001…PK-014) are exposed the same way. I did not test them.
- Evidence: cookie-less responses above, quoted from my network capture; ZZTEST titles on `img/guest-schedule-long-text-live.jpg`.
- Fix idea: require name + phone last-4 (or a per-entry edit code shown at sign-up) on every guest write route, enable verification by default, and rate-limit.

### G-02 Sign-up is still open after the event, and still asks for the fee
- Page: Sign up, confirmation
- Severity: **High** · Type: **Bug / UX**
- Steps: open `/signup` on the live site (event ended Nov 21), complete sign-up.
- Expected: closed page ("Sign-ups are closed") like the closed state, or at least a notice that the event is over.
- Actual: `/api/signup/config` returns `signup_enabled: true`. Sign-up succeeds (PK-015…PK-021 created). The confirmation shows "Pay the sign-up fee (opens the organizer's payment page)" and "Upload track now". The home page says "Thanks for coming" while the nav still says "Sign up".
- Evidence: `img/guest-signup-confirmation-live.jpg`.
- Fix idea: auto-close sign-up (and hide Sign up nav, fee link, upload prompts) once the event end time passes; keep a "see you next year" page.

### G-03 No self-service withdraw or cancel for a performance or registration
- Page: My Entry
- Severity: **High** · Type: **UX / Bug**
- Steps: open `/my-entry?name=ZZTEST Claude Solo`; look for withdraw/cancel.
- Expected: a guest can remove a song or withdraw (spec/README describe self-service edits).
- Actual: only "Release dish", "Change dish", "Edit", "Add Another Performance". No guest route deletes a performance (`@router.delete` exists only under `/api/admin/*` and for food). A guest who signs up by mistake must contact an organizer. I could not clean up my test records for this reason (see ZZTEST list).
- Fix idea: add "Withdraw this song" and "Withdraw me completely" with the same proof as edits.

### G-04 Phone-number oracle on the family-dish check; full name list public
- Page: Sign up step 3, `POST /api/signup/family-dish-check`, `GET /api/performer/names`
- Severity: **Medium** · Type: **Privacy**
- Steps (no cookie): `POST /api/signup/family-dish-check {"contact_info":"610-555-0102"}`.
- Expected: no confirmation about a phone number to an unauthenticated caller.
- Actual: returns the dish and the signer's name when the phone matches, `{"matched_dish":null}` otherwise. Anyone can test phone numbers (10-digit space, no rate limit seen). `/api/performer/names` lists every performer and partner, including juniors with the parent's first name in brackets (by design).
- Fix idea: rate-limit and require name + phone together; return only "a dish exists" without the signer name.

### G-05 Home page still reads as if the event is ahead
- Page: Home
- Severity: **Medium** · Type: **Copy / UX**
- Steps: open `/`.
- Actual: top card says "Event ended / Thanks for coming" (good), but the notes below still say "Check out the **Food Board above**" (there is none), "upload your karaoke audio track in advance right here", "Sign-Up Fee … via Zeffy", "arrive by 4:30 PM". Nav keeps Sign up and My entry. Age group is "Adult (15 & Above)" in the notes but "Senior" on the form.
- Fix idea: event-over mode swaps the notes for a thank-you plus contact block; use one label for the age group.

### G-06 Live page after the event
- Page: Live
- Severity: **Medium** · Type: **Bug / Copy**
- Actual: shows "NOW ON STAGE: Waiting for the next performance… Stage in preparation", "Live · 0 of 21 performed" with a green dot, and **"Up next · 21 ZZTEST group song"** (the last entry) while "Coming up" starts at 01. Schedule says "Up next 01". Placeholders differ: Schedule shows "Song to be announced", Live shows raw "Song 1", "TBD", "Tbd". The QR code still invites people to /signup.
- Evidence: `img/guest-live-after-event.jpg`.
- Fix idea: after the event show a "Show finished" state; "Up next" must follow sequence order; share one placeholder helper.

### G-07 Test and placeholder data on the public schedule
- Page: Schedule, Live, My Entry ("Others' songs")
- Severity: **Medium** · Type: **Design / data**
- Actual: PK-001 is "Oru Pushpam-test" (Binu Pradeep) and sits at position 1 as "Up next". Many rows read "Song 1", "Song 2", "TBD", "Tbd", "Song to be selected", never filled. Every row has status "upcoming" (nothing marked performed).
- Fix idea: clean before publishing the final lineup; mark who actually performed.

### G-08 Length limits are inconsistent; long text breaks layouts
- Page: Sign up, My Entry, Schedule, Live
- Severity: **Medium** · Type: **Bug**
- Steps: sign up with a 600-character title / 300-character movie / 200-character name (accepted, 200 OK). Edit the title to 200 chars → "Song title is too long (max 150)".
- Actual: sign-up has no length cap, edit caps at 150. A 600-character unbroken string overflows the row on Schedule and Live and the duplicate-song warning overflows the edit modal.
- Evidence: `img/guest-schedule-long-text-live.jpg` (rows 18, 19). HTML and `<script>` text in names/titles is escaped correctly (row 20).
- Fix idea: apply the same limits on sign-up and edit; add `overflow-wrap:anywhere`.

### G-09 A dish is mandatory for performers, with no skip
- Page: Sign up step 3
- Severity: **Medium** · Type: **UX**
- Steps: perform → continue → Submit without picking a dish → "Fix 1 thing to continue: Pick an open dish to continue." API says "Please select a potluck dish to register a performance."
- Expected/Actual: page copy says "Performers bring a dish" but also "Your dish" is the last step; someone who cannot cook, or a second family member, is blocked unless they find the "My family already signed up" toggle. The toggle works well (see What works well).
- Evidence: `img/guest-signup-dish-required-live.jpg`.
- Fix idea: allow "I'll decide later / no dish" or state the requirement on step 1.

### G-10 Native browser dialogs for errors and proof
- Page: My Entry
- Severity: **Medium** · Type: **UX**
- Steps: (a) edit a song with 200 characters → error shown with `alert()`; (b) change or release a dish → `prompt("Enter the full name used to claim this dish:")`, then another prompt for the phone.
- Actual: native dialogs (blocked in some in-app browsers, not styled, not announced well). A family dish is shown publicly as "ZZTEST Claude Duet & ZZTEST Claude Sibling (ZZTEST)" but proof must be the stored name without the "(ZZTEST)" suffix; typing what you see fails with 403 "Name and phone do not match" (reproduced: release only worked with the unbracketed name).
- Fix idea: inline form with the two proof fields; accept the displayed name.

### G-11 Sticky Continue bar covers form fields
- Page: Sign up steps 2 and 3
- Severity: **Low** · Type: **Design**
- Actual: at ~765px high the fixed button bar sits over the lower fields (partner phone, "Add another song"); automation could not click the partner phone field ("covered by p#upload-hint"). A person can scroll, but fields look cut off. Full-page screenshots show the bar mid-page.
- Evidence: `img/guest-signup-step2-live.jpg`.
- Fix idea: add bottom padding equal to the bar height.

### G-12 Small copy issues on sign-up
- Severity: **Low** · Type: **Copy**
- "Keep this entry id; you can edit from My entry", but My Entry does not ask for an entry id (it is name-based). Step label "Step 1 of 1" on the dish-only form. Closed-event nav still offers "Event Payment" on My Entry. Movie/album entered at sign-up is not shown in the "songs added so far" list. "Add Another Performance" and "Add another song" use different words.

### G-13 Public API docs and service info
- Severity: **Low** · Type: **Privacy / hygiene**
- `/docs` (Swagger) and `/openapi.json` (full route list, 63 KB) are public. `/api/health` shows the downloader name and yt-dlp version. `robots.txt` is `Disallow: /` (only a hint). `/sw.js` lists console asset paths.
- Fix idea: disable docs in production or put them behind the admin PIN.

### G-14 Placeholder rows reveal who has not chosen a song
- Severity: **Low** · Type: **Privacy / UX**
- "Others' registered songs" and Schedule show juniors' names with a parent's first name, e.g. "Veda Vishnu (Lekshmi)". This is by design ("Shown publicly as…" is told to the junior at sign-up) but the notice appears only below the guardian fields and is easy to miss.

### G-15 Admin PIN is reported as the default (for the admin session to confirm)
- Page: n/a (`GET /api/auth/pin-status`)
- Severity: **High** · Type: **Security**
- While the profile held an admin cookie, `GET /api/auth/pin-status` returned `{"is_default": true}` on the live site. I did not type, test or guess any PIN. Source: `is_default` is `settings.admin_pin == "2026"`. If true, anyone who knows the repo default can open the admin and console.
- Fix idea: force a PIN change on first login; refuse to start with the default in production.

### G-16 Performance and errors
- Severity: **Low** · Type: **Perf**
- Page loads 1.0–1.3 s (`/live`, `/my-entry`, `/dashboard`), `/schedule` 3.2 s once; API calls 125–200 ms (one 1 s outlier on `/api/admin/events`, 401). No failed requests besides expected 401/403/409/400 validation responses. Console errors were not collected (see not tested).

### G-17 LOCAL: closed-state behaviour
- Severity: **Low** · Type: **UX**
- LOCAL (sign-up disabled, food enabled): `/signup` silently becomes a potluck-only form titled "Bring a dish"; nothing says performer sign-up is closed. With both disabled the page is good ("Sign-ups are closed", "You can still: check the Schedule…") but gives no organizer contact. API message is clear: "Stage performance sign-ups for this event are currently closed." My Entry stays fully editable and still shows "Event Payment". The sample event's notes and Zeffy link show the live event's details (config defaults).
- Evidence: seen in browser; no screenshot saved (kept in session only).

---

## Privacy checks (no cookie)

| Check | Result |
|---|---|
| `/api/dashboard/performances`, `/api/dashboard/food`, `/api/performances`, `/api/performer/profile?name=…` for all 12 real names | No phone, guardian, email or `contact_info` keys. Key list confirmed. Profile returns `participant_id`, `entry_id`, and the dish `signup_id` for that name. |
| `/api/performances` with admin cookie | Includes `contact_info`, guardian fields, `stage_notes` (expected for admin; guests get a redacted list). |
| Profile lookup by partial name (`binu`) | 0 results (exact match only, good). |
| Anyone can open `/my-entry?name=<any listed name>` | Yes, no login. They see that person's songs, dish, upload state, and (per G-01) can change them. |
| `/api/admin/*`, `/api/export-zip`, `/api/vault/manifest`, `/api/download-track/*` | 401 without cookie. |
| Dish edit/release with missing or wrong name+phone | 403 (good). |
| Name `<b>Bold</b>` and `<script>` title | Rendered as text on Schedule, Live, My Entry. |

## What works well
- Sign-up is a clear 3-step form with an error summary ("Fix 1 thing to continue") and good messages: blank name, 10-digit phone, duplicate name ("You do not need to sign up again: open My Entry…"), duet needs partner, junior needs guardian.
- Malayalam script and emoji save and display correctly everywhere.
- Multi-song sign-up ("Add another song (you have 1 of 2)", Remove) works; blank second song is dropped silently.
- Junior flow: guardian name/phone, "use guardian's phone as sign-up phone", and a "Shown publicly as…" note.
- "My family already signed up" auto-found the family dish by guardian phone and shared it (PK-017 shared Egg Curry).
- Potluck-only is one short step; open/taken slots are clear and the board hides phones.
- My Entry: file extension and size rules shown; `.txt` rejected with a friendly message; 2-second silent WAV accepted, pre-check shows duration, format, loudness, gain and a "Track on file" player; bad links give "We could not use that link"; dish change/release work.
- Post-event home headline ("Thanks for coming") is clear. Closed sign-up page (LOCAL) is polite and offers next steps.

## ZZTEST records created on the live site

| Record | Details | Cleanup |
|---|---|---|
| PK-015 | ZZTEST Claude Solo, phone 610-555-0101, solo, silent track uploaded, title edited several times | **Not removed** (no guest delete) |
| PK-016 | ZZTEST Claude Duet with partner ZZTEST Claude Partner, 610-555-0102 / 0108, silent track uploaded via G-01 test | **Not removed** |
| PK-017 | ZZTEST Claude Sibling (junior, guardian ZZTEST Claude Duet) | **Not removed** |
| PK-018 | ZZTEST Claude Long → renamed "ZZTEST Claude Long Renamed" (G-01 test), 600-char title | **Not removed** |
| PK-019 | "ZZTEST Claude XXXX…" (200-char name), title `t` | **Not removed** |
| PK-020 | "ZZTEST Claude <b>Bold</b>", `<script>` title | **Not removed** |
| PK-021 | ZZTEST Claude Group (partner ZZTEST Claude Partner) | **Not removed** |
| PK-022 | extra song under ZZTEST Claude Duet, added by guest without proof | **Not removed** |
| ZZTEST Claude Potluck | potluck-only, 610-555-0107 (no PK id) | participant record not removable by guest |
| Dishes (7 claims: Curd Rice → Dessert 4, Veg Curry 2, Egg Curry, Non-Veg Pulav, Veg Appetizer 2/3, Non-Veg Appetizer 4) | all released with the self-service release | **Removed.** Open slots back to 15 (same as before). |

An organizer must delete PK-015 to PK-022 and the participants named ZZTEST Claude * (Solo, Duet, Partner, Sibling, Potluck, Long Renamed, Group, XXXX…, `<b>Bold</b>`) in the admin. I did not use any admin session or PIN. Phones used: 610-555-0101, 0102, 0107, 0108, 0109, 0110, 0111, 0112.
Also created: tracks for PK-015 and PK-016 (silent, 1–2 s) sit on the server until the entries are deleted.

## Not tested, and why
- **Real participants' entries:** read only by design; G-01 risk on them was not exercised.
- **YouTube/SoundCloud link that downloads:** only invalid links were tried (no copyrighted audio; the downloader was not asked to fetch anything).
- **Video upload, files over the size limit, drag and drop:** not tried.
- **Edit verification ON (`edit_verification_enabled`):** live setting is off; not toggled and not run locally.
- **Console error log:** `read_console_messages` was not used; only network responses were reviewed.
- **Live page while a show is running, countdown before the event, "event today" state:** the event is over; not simulated locally.
- **Group with a junior member:** server refused it ("ask an organizer to add group members who are juniors"); a group of adults was tested.
- **Mobile, accessibility, visual design, admin/console:** other sessions.
- **Cloudflare/curl:** shell `curl` is challenged; not bypassed. Cookie-less browser `fetch` was used instead.
- **Withdraw/cancel:** no guest feature exists (G-03); nothing to test beyond dish release.
