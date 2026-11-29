# Mobile, accessibility and visual design review (public pages)

Reviewed 2026-11-28 (the night after the event ended) against the live site https://eventmanager.extonmalayali.org/. Reviewer: "mobile a11y review" session. Nothing was submitted, no admin PIN entered, no file downloaded. App code not edited.

Viewports: 390x844 @2x (phone, mobile emulation), 768x1024 tablet, 1440x900 desktop, 1920x1080 (/live as a TV). Emulation cleared afterwards.
Pages: `/`, `/schedule` (`/dashboard` redirects to it), `/signup`, `/my-entry`, `/live`, `/gate`.
Screenshots: `docs/review-2026-11-28/img/mobile-*`.

## Read this first

1. **The app still talks as if the event is open.** Home says "Thanks for coming", but then the long guidelines (fee, "arrive 30 minutes early", "sign up on the Food Board") stay. `/schedule` shows "UP NEXT" and "LATER". `/live` says "Waiting for the next performance…" and shows a QR code that says to sign up. `/signup` is fully open. Nobody is told what happens next (photos, next event, thanks). (M-01, M-02, M-03)
2. **The home page downloads a 10.4 MB animated GIF** on every phone visit. That is 99% of the page weight. On slow mobile data this is a 10 to 60 second wait for the top of the page. (M-05)
3. **The accessibility baseline is good.** axe-core found no violations at WCAG 2.2 AA in light or dark mode, except a missing H1 on 3 pages. Keyboard focus is clearly visible, the form validation is announced properly, and there is no horizontal scroll at 390px.
4. **Live data has test rows in it.** The Lineup count went 15, 17, 19 during my review, and there are "ZZTEST Claude …" rows. I did not create them; another review session probably did. Clean these before the participants see the schedule again. (M-17)

## Findings

Severity: Blocker / High / Medium / Low. Type: Bug / UX / A11y / Design / Copy / Perf.
All findings were observed on the live site unless marked LOCAL (none are; I did not need a local server).

| ID | Sev | Type | Page | Viewport | Title |
|---|---|---|---|---|---|
| M-01 | High | Copy/UX | `/` | all | Past-event home still shows pre-event guidance and has no "what next" |
| M-02 | High | UX | `/signup`, `/my-entry` | all | Sign-up and editing are still open after the event |
| M-03 | Medium | UX | `/schedule`, `/live` | all | Past-event states say "Up next", "Waiting for the next performance", "Live" |
| M-04 | Medium | UX | `/live` | 1920 | Venue screen idle state is empty: black panel, tiny QR, nav clutter |
| M-05 | High | Perf | `/` | phone | 10.4 MB hero GIF loaded eagerly, no size hints |
| M-06 | Medium | Perf | `/` | all | Gallery files are `no-store`, so the 10.4 MB GIF is re-downloaded every visit |
| M-07 | Medium | A11y | `/schedule`, `/my-entry` | all | No H1 (axe `page-has-heading-one`) |
| M-08 | Medium | Copy | `/signup` | phone | "Senior" age group does not match "Adult (15 & Above)" on home |
| M-09 | Medium | UX | `/schedule` | phone | Lineup shows the same placeholder "Song to be announced" on 11 of 15 rows |
| M-10 | Low | Design | `/` | all | Poster image has a grey halftone/checker backdrop |
| M-11 | Low | A11y | `/`, `/signup` | phone | Tap targets under 44px (inline links, radios, Appearance) |
| M-12 | Low | A11y | `/signup` | phone | Validation message is announced twice (summary and inline both `role=alert`) |
| M-13 | Low | UX | `/signup` | phone | Fixed "Continue" bar hides the last field; placeholder text is clipped |
| M-14 | Low | Design | `/gate` | phone | Icon tile is empty; page title says "Event Track Manager" |
| M-15 | Low | Perf | all | all | JetBrains Mono (39 KB) and `marked.js` (49 KB) loaded on guest pages; unused aurora files shipped |
| M-16 | Medium | UX/Privacy | `/my-entry`, `/schedule` | all | Anyone can pick any performer's name; minors' names and parent names are public |
| M-17 | High | Bug | `/schedule` | all | Test rows ("ZZTEST …", "Oru Pushpam-test") are on the live lineup |
| M-18 | Low | Design | `/` | phone | Gallery strip logos are tiny (about 78px) and unlabeled |

### M-01 Past-event home still shows pre-event guidance (High, Copy/UX, `/`, all viewports)
- Steps: open `/` after Nov 21. Screenshot `mobile-390-home-full.jpg`.
- Expected: a clear "this event is over" state: thank-you, photos/recordings link, "next event: …", contact, and the old rules collapsed or removed.
- Actual: the card says "Thanks for coming. The program has wrapped up. Browse the final running order on the Schedule, and see you at the next one." Directly below, for another 1,400px, the page still says: "Sign-Up Fee: $10 per performer via Zeffy", "Please arrive at least 30 minutes before start time (by 4:30 PM)", "Check out the Food Board above … sign up for appetizers", "Alcohol is strictly prohibited". The only call to action is "See the Schedule", a list of a finished event. No photos, no next-event date, no feedback or thanks to volunteers.
- Fix idea: when the event is over, hide the guidelines block, make the top card say thanks and show next event or "we will announce it on WhatsApp"; add a photos link when ready.

### M-02 Sign-up and editing remain open after the event (High, UX)
- Steps: open `/signup`, fill name and a 10-digit phone, Continue. Step 2 "Your song" loads and offers "Add another song (you have 1 of 2)". Screenshots `mobile-390-signup-step1.jpg`, `mobile-390-signup-step2.jpg`. The bottom nav on other pages also keeps a bright "Sign up" button. `/my-entry` still offers upload a track, dish, edit.
- Expected: a closed message ("Sign-ups closed, event was Nov 21"), not a three-step form.
- Actual: the form works up to the last step. I did not submit, so I do not know if the server rejects it at the end. If it does not, real people can now add junk to the live lineup.
- Fix idea: server-side `registration_closed` after event end, and the same message on the page and in the nav (swap "Sign up" for "Photos" or "Home").

### M-03 Past-event states on schedule and live (Medium, UX)
- `/schedule`: 15 rows, first one is tagged "UP NEXT" (01), the rest "LATER". Nothing says these were performed. Tab "Food · 16/30" still reads as needing dishes. Screenshot `mobile-390-schedule-full.jpg`.
- `/live`: "Live · 0 of 16 performed" with a green dot, "NOW ON STAGE · Waiting for the next performance… Stage in preparation". The nav also shows a green dot on "Live". Screenshot `mobile-390-live.jpg`.
- Expected: "Event finished", the final running order, and "Thank you". The counts should not look like a failure ("0 of 16 performed").
- Fix idea: one `event_state = ended` that all three pages read.

### M-04 /live at TV size (Medium, UX/Design, 1920x1080)
Screenshot `mobile-1920-live-tv-idle.jpg`.
- Good: large type (stage title 80px, list rows 28px, labels 24px), high contrast text on dark, no overflow, footer shows "Synced just now", clock and URL.
- Idle state: "Waiting for the next performance…" is large and clear, but the right-hand photo panel is a **solid black rectangle** with three carousel dots and no content. Looks broken. The left panel is 60% empty.
- The QR code at bottom-left is about 56px square. It is unreadable from across a hall. Next to it the footer says `eventmanager.extonmalayali.org/signup` at about 14px. Both are tiny for a venue.
- The top bar has the full guest nav (Home, Schedule, Sign up, My entry, Live, Console, Admin) at 14px. On a TV nobody can click these; it is clutter, and "Console/Admin" appear only because the browser was signed in as admin, but "Sign up", "My entry" still show.
- Fix idea: kiosk mode with no nav, a QR of at least 240px, and a branded idle slide (poster, "Next up: …") instead of a black box.

### M-05 10.4 MB hero GIF (High, Perf, `/`, phone)
- Evidence: in-page fetch with `cache:'no-store'`: `/data/paattukoottam_animated.gif` = 10,379 KB (1280px wide, shown at 336 CSS px). Home total decoded size 10,649 KB; everything else is about 270 KB. `<img>` has `loading=auto`, no `width`/`height`, no `fetchpriority`. LCP 724 ms and 21 requests on my warm cache (the GIF came from cache). Cold load on a real phone will be dominated by this file: about 8 s at 10 Mbps, about 50 s at 1.6 Mbps (my arithmetic; I could not throttle the network in this browser).
- Impact: GIF decoding also keeps the phone CPU busy while the poster animates.
- Fix idea: replace with a 100–200 KB WebP or MP4 loop (or the existing `/static/images/poster.jpg`, 149 KB, for the first paint); set `width`/`height`; add `prefers-reduced-motion` to use the still.

### M-06 Gallery files are `no-store` (Medium, Perf)
- `/event-media/gallery/*` returns `cache-control: no-store, no-transform`. That includes `paattukoottam_animated.gif` (10.4 MB again, lazy-loaded) and a 285 KB logo PNG. Static assets use `max-age=14400` (4 h), no `immutable`, and only some have `?v=` hashes.
- Fix idea: `public, max-age=86400` for event media; 1-year `immutable` for versioned static files.

### M-07 No H1 on /schedule and /my-entry (Medium, A11y)
- axe `page-has-heading-one` on both (and on `/dashboard`, same page). Both start at `<h2>Schedule</h2>` / `<h2>My entry</h2>`. `/` and `/signup` are fine.
- Fix idea: make the page title an `h1`.

### M-08 "Senior" vs "Adult (15 & Above)" (Medium, Copy)
- Home guidelines: "Junior (Under 15) and Adult (15 & Above)". Sign-up age group radio: "Junior" / "Senior" with **no age hint**, and Senior is pre-selected. A 12-year-old's parent sees "Senior" and may pick it, or an older participant may feel "Senior" means elderly. Source: `admin-settings.js` seeds "Senior".
- Fix idea: label "Junior (under 15)" / "Adult (15 and over)", no preselection (or preselect nothing and require a choice).

### M-09 Placeholder song titles (Medium, UX)
- 11 of 15 rows read "Song to be announced" or "Song to be selected". Fine before the event; after it, the final running order looks unfinished.
- Fix idea: for finished events show "Song title not recorded" in grey, or hide the line.

### M-10 Poster has a grey checkered backdrop (Low, Design)
- The poster GIF carries a visible light-grey dotted pattern around the logo, as if the transparency checkerboard was baked in. Visible in `mobile-390-home-full.jpg`, `mobile-768-home.jpg`, `mobile-1440-home.jpg`. On dark mode it becomes a light-grey card on a dark page (`mobile-390-dark-home-full.jpg`).
- Fix idea: re-export the poster with a real transparent or white background.

### M-11 Tap targets (Low, A11y, phone 390)
Measured with `getBoundingClientRect`:
- Home: Zeffy Ticketing link 298x42; email link 242x18; Instagram link 151x18 (inline text links, so WCAG 2.2 target-size has an inline exception, but 18px is hard for older users).
- Appearance toggle `<summary>` 44x40.
- Signup: radio rows 167x42, 348x43 (all within 1–2px of 44; fine in practice).
- Everything else, including the bottom nav (about 60px), buttons (52px), inputs (52px) passes. No overlaps, no horizontal scroll (`scrollWidth` = 390 on all pages).
- Fix idea: add `padding-block: 10px` to the contact links.

### M-12 Duplicate announcements on form errors (Low, A11y)
- On "Continue" with empty fields, focus moves to the first invalid field (good), `aria-invalid=true` and `aria-describedby` are set (good), but the summary (`#error-summary`, `role=alert`) **and** each inline message (`#err-performer-name`, `#err-contact-info`, `role=alert`) announce, so screen readers read each error twice.
- Fix idea: keep `role=alert` on the summary only; make inline errors plain text referenced by `aria-describedby`.
- Screenshots: `mobile-390-signup-errors-empty.jpg`, `mobile-390-signup-phone-error.jpg`.

### M-13 Sticky Continue bar and clipped placeholders (Low, UX)
- On `/signup` the "Continue" bar is fixed at the bottom; with the error summary open the "Senior" radio sits behind it until you scroll. When the on-screen keyboard opens I could not test it (see "Could not test").
- Step 2 placeholder "e.g. Needs 2 wireless mics (only the sound…" is cut off in the field.
- Long Malayalam plus emoji name (`ശ്രീകുമാരൻ നമ്പൂതിരിപ്പാട് 🎵🎤 Kunjikuttan Radhakrishnan Menon-Varier`, 70 chars) rendered correctly, no overflow; the field shows the first part only (`mobile-390-signup-long-malayalam-name.jpg`). The schedule row with Malayalam plus emoji ("ഒരു പുഷ്പം 🎵 ZZTEST song") renders fine too.
- Fix idea: shorten the placeholder; add `padding-bottom` equal to the bar height.

### M-14 /gate (Low, Design)
- Reachable at `/gate` even though the event has no passcode (it just shows the form). The icon tile above the title is empty (the Lucide key icon did not draw at capture time; `icons.js` is deferred, so it may be a load race). Page `<title>` is "Event Passcode - Event Track Manager", the only page that does not say EMA. Field is `type=password`, 18px, 48px tall, `autofocus`, proper label. Screenshot `mobile-390-gate.jpg`.
- Fix idea: draw the icon inline (SVG), brand the title.

### M-15 Unneeded bytes (Low, Perf)
- Every guest page loads `jetbrains-mono` (39 KB) just for the "01 02 03" numbers; `/` loads `marked.umd.js` (49 KB) to render a fixed guidelines block; `/schedule` loads `dashboard.js` (36 KB) plus theme/app/schedule CSS. About 21–23 requests per page, 160–230 KB total apart from images; that is fine.
- `aurora.js`/`aurora.css` (15 KB + 3 KB) are in the repo but no public page loads them (no `<canvas>`, no `aurora-background` element on any page I opened). So the "aurora background behind text" and its phone CPU cost do not exist on these pages; contrast was checked on the real flat/gradient background.
- Service worker `sw.js` is registered on the site. I did not test offline.

### M-16 Privacy of names and "pick any name" (Medium, UX/Privacy)
- `/my-entry` lists all 13 registered people in a dropdown ("Choose your name…") with no PIN or phone check. Anyone with the link can pick another person's name and edit their song, partner phone and dish. The schedule shows minors with a parent in brackets, e.g. "Dhyan Menon (Arun)", "Ishan Ratheesh (Sarina)".
- I did not test whether edits need verification (not submitted). The admin/guest sessions may cover this.
- Fix idea: ask for the last 4 digits of the phone (the dish step already uses `family-dish-last4`), and show first name plus initial publicly.

### M-17 Test data on the live site (High, Bug)
- `/schedule` lists "Oru Pushpam-test / Binu Pradeep" as **UP NEXT (01)**, and "ZZTEST Claude Solo · ZZTEST movie" (15). During this review the count changed 15 → 17 → 19 and the Food tab 16/30 → 18/30 → 20/30. This browser's `localStorage` also holds `etm_guest_name = ZZTEST Claude Potluck`, so another session on this machine submitted entries. I submitted nothing.
- Fix idea: delete the test performers and dishes in the admin console; add a "test" flag that hides rows from guests.

### M-18 Gallery strip (Low, Design)
- Bottom of home: a horizontally scrolling strip of three images about 78px tall (Exton logo, EMA logo, animated poster). Unlabeled ("Event gallery"), not clearly sponsors or photos; the first two look like logos. Alt text is the file name ("paattukoottam upscayld").
- Fix idea: if sponsors, label "Our supporters"; if photos, make them larger and link to an album. Use real alt text.

## Accessibility audit

### axe-core 4.x (`wcag2a, wcag2aa, wcag21aa, wcag22aa, best-practice`), 390px phone

| Page | Light | Dark |
|---|---|---|
| `/` | 0 violations | 0 |
| `/schedule` | 1 moderate: `page-has-heading-one` | 0 (WCAG tags only) |
| `/signup` | 0 | 0 |
| `/my-entry` | 1 moderate: `page-has-heading-one` | 0 |
| `/live` | not run in light | 0 |

The best-practice rule set was run in light mode only, so the dark-mode result above covers the WCAG tags. Dark-mode contrast passed on schedule, home, signup, my-entry and live. No colour-contrast failures anywhere. `/gate` and the 1920 `/live` view were not run through axe.
Method: axe injected from a local file server into the page (read-only); the server is stopped.

### Manual checks
- **Keyboard on /signup** (14 Tabs): skip link, brand, (staff links if admin), Appearance, Back/Home, radios, name, phone, age, Continue, footer link. Order is logical. Every stop has a solid 3px dark outline. Skip link works and is first. Native radio groups mean one Tab stop per group (normal).
- **Labels and errors**: every input has a label (name, phone, song fields, selects, search boxes). Errors: summary + inline + `aria-invalid` + `aria-describedby` + focus to the first bad field (see M-12 for the duplicate). Phone is `type=tel`, `inputmode=tel`, `autocomplete=tel`; name has `autocomplete=name`; partner fields `autocomplete=off`; dish last-4 `inputmode=numeric`. No email field on the form. All inputs 16px, so iOS will not zoom on focus.
- **Landmarks**: header, `nav[Main]`, `nav[Staff]`, main, footer; skip link present. `lang=en`. Viewport meta correct (no zoom lock).
- **Headings**: `/` H1 plus H2/H3 (H3s are emoji-prefixed: the emoji is read aloud). `/signup` H1 + H2 per step. `/schedule` and `/my-entry` start at H2 (M-07).
- **Alt text**: poster "Event poster" (fine). Gallery alt text is file names (M-18).
- **Reduced motion**: stylesheets contain 4–5 `prefers-reduced-motion` rules per page. I did not toggle the OS setting, so the effect is not observed. The gallery reel animation was `none` at the time I checked.
- **Appearance toggle**: a `<details>` with Mode (System/Light/Dark) and Accent (Coral/Blue/Green/Purple). Works (`etmTheme.set`), is remembered, and dark mode is clean on all pages (`mobile-390-dark-*.jpg`). Issue: the sun icon alone is the only label; its accessible name is "Appearance" (good), but older users may not know it is a settings button; the menu is hidden inside it (select boxes inside a closed disclosure). Low priority.

## Mobile layout results (390px unless noted)

| Page | Horizontal scroll | Sticky/overlap | Notes |
|---|---|---|---|
| `/` | none | bottom nav covers the last 80px, content has padding | Header collapses well; 768px shows full nav row |
| `/schedule` | none | bottom nav | Long Malayalam, emoji and long English titles wrap cleanly |
| `/signup` | none | fixed Continue bar (M-13) | 3-step form is clear for a first-time user; big labels |
| `/my-entry` | none | bottom nav | Dropdown plus "Not registered yet? Sign up" is clear |
| `/live` | none | bottom nav | Phone layout is sensible: status, now-on-stage card, black carousel box (M-04), list |
| `/gate` | none | none | Centered card |

Bottom nav (Home / Schedule / Sign up / My entry / Live) is the best mobile feature: five clear labels, 60px targets, the current page highlighted. The raised round "Sign up" button is easy to find.

## Performance (measured in-page, warm cache, 390px phone emulation)

| Page | TTFB | FCP | LCP | DCL | Load | CLS | Requests | Decoded |
|---|---|---|---|---|---|---|---|---|
| `/` | 145 ms | 276 ms | 724 ms | 258 ms | 538 ms | 0 | 21 | **10,649 KB** |
| `/schedule` | 147 ms | 580 ms | 808 ms | 569 ms | 710 ms | 0 | 21 | 225 KB |
| `/signup` | 163 ms | n/a | n/a | 593 ms | 775 ms | n/a | 23 | 229 KB |
| `/my-entry` | 174 ms | n/a | n/a | 620 ms | 785 ms | n/a | 34 | 353 KB |

- Numbers are from a warm browser cache on a fast desktop link, so they flatter the real phone experience. They are not Lighthouse scores (Lighthouse was not available). Cold-load and throttled tests were not possible (the browser tool refuses `Network.setCacheDisabled` and throttling).
- Compression: JS/CSS are Brotli (`content-encoding: br`); fonts are woff2. Static cache is 4 hours. Cloudflare fronts the site; `curl` without a browser gets a Cloudflare challenge (403), which the browser passed without help.
- CPU: no aurora (see M-15). The only continuous animation I found is the home poster GIF. CPU cost on a phone was not measured.

## What works well
- Clean, warm, consistent visual language: coral accent, serif headlines, generous spacing, large inputs (52px), 16px+ text. Header and bottom nav are the same on every page.
- The sign-up wizard (3 steps, progress bar, "Step 1 of 3 · About you") is easy for non-technical people. Optional song title ("you can add it later") removes pressure.
- Error handling on the form is better than most apps: summary at the top, inline messages, focus moved to the first problem, plain words ("Enter a 10-digit phone number.").
- Dark mode and accent colours work on all pages and pass axe contrast.
- Keyboard focus is obvious everywhere (3px outline).
- Malayalam script and emoji render correctly in names, titles and fields.
- Event dates are explicit ("Saturday, Nov 21 · 5:00 PM - 9:00 PM EST"), and the venue is a map link.
- `/live` text sizes are right for a TV (24–80px).

## What I could not test
- On-screen keyboard covering fields on a real phone (emulation has no keyboard). Real iOS Safari / Android Chrome behaviour, safe-area insets, pinch zoom.
- Final submit of sign-up and everything after it (confirmation page, duplicate-sign-up block, server-side rejection after the event, upload of a track): forbidden on live data. No local server run, so no LOCAL findings.
- Screen reader (VoiceOver/TalkBack) output; the notes above come from the accessibility tree and ARIA attributes.
- OS-level reduced-motion and 200% zoom / large-text settings.
- True cold-cache and throttled loads; Lighthouse score; phone CPU use.
- The guest (not-signed-in) view of the header: this browser is signed in as admin, so "Console" and "Admin" links appeared in every header. Per `app/guest_navigation.py` they show only for admins; a guest sees the Appearance toggle only. The footer link "Admin sign-in" shows to everyone.
- Admin/console pages (other session's scope), the Food tab in detail, and the schedule's detail view.
- `/live` with a performance on stage (no one is on stage; the stage view with lyrics/photo was not seen).
