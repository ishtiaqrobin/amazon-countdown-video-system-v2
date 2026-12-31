# Amazon Countdown Video System v2

Reference-based countdown video system for Smart Picks, designed and locked
part-by-part with the channel owner on 2026-12-27 to 2026-12-29. This repo is
the handoff package: another Muse (for example the Neat Habitat Muse) should be
able to read this file, adapt the reference builder, and produce videos in the
same design without re-asking design questions.

> Status: design is final and approved. `build_ziplock_final.py` is the
> reference full-video builder (Ziplock Bag Organizer, 5:36, reviewed
> 2026-12-29). A few timing refinements were approved *after* that full render
> (pill exit 700 ms, 80 ms gap, random-effect transition into UP NEXT, crown
> 46 px). They are specified below and proven in their own demo scripts —
> apply them on top of the reference builder; do not ship the older
> 850 ms tail / 120 ms card delay behaviour.

## Output format

- 1280×720, 30 fps, H.264, CRF 16.
- Overlays are rendered at 2× (2560×1440 logical supersample, `S=2`) and
  downscaled with Lanczos for crisp text.
- Font: Inter (Bold/Regular). Font files are **not** in this repo (binary);
  install Inter locally and point the scripts at it (see "Paths to adapt").
- Voice: Kokoro TTS (`kokoro-onnx`, voice `af_heart` in the current pipeline).
  Model files are not in this repo.
- Loudness target about −16 LUFS / mean ≈ −16.5 dB.
- Product count is variable (3, 5, 6 …), countdown N → 1. #1 segment may run
  slightly longer. Chapters are generated from the timeline.

## Video structure

1. **Intro title card** (~10 s incl. voiceover)
2. **Channel intro clip** (owner-supplied; Smart Picks uses its Drive original,
   Neat Habitat must use its own — never reuse another channel's intro,
   affiliate tag, or data)
3. Per product, countdown order:
   - **UP NEXT card** (1.5 s for #5–#2, 2.0 s for #1; counter number
     spoken over it)
   - **Product segment** (voiceover-driven, ~55–65 s)
4. **Outro card**

## Script rules (locked 2026-12-29)

Per product: **~150 words, 55–65 s**, six parts, in this order:

1. **Hook** — the problem and the solution (1 sentence). The counter
   number is **not** part of the segment voiceover: "Number N." (/#1
   "Number 1, our top pick.") is spoken over the UP NEXT card as it starts
   entering, and the segment voice starts directly with the product
   ("The …") the moment the product clip starts. If a script line still
   carries a "Number N:" prefix, the production builder strips it.
2. **Spec** — what is included / key specifications (2 sentences).
3. **Material / design** — from listed material and design only.
4. **Storage / use** — where it lives, how it is used, assembly.
5. **Who it is for / who it is not for** — include one honest limitation
   (size, fit, requirement) taken from the data.
6. **Verdict** — closing statement, **no price claims**. For #5–#2 it ends
   on the product's main benefit with **no "our number X pick"** (owner
   decision 2026-12-30: the counter number is already spoken over the
   UP NEXT card and shown on screen, so repeating it sounds robotic).
   Only #1 keeps "our number one pick for <year>", so the top pick
   stands apart.

Hard rules:

- Facts, dimensions and counts come **only from `products.json`** (the scraper
  output). Never invent a spec, dimension, rating or review count. If a value
  is missing, omit it — do not estimate.
- No repetition: a fact (e.g. drawer size) appears once, not in both the
  storage part and the who-it-is-not-for part.
- **Rating/review count is shown on screen but never spoken** in voiceover.
- No prices spoken. The outro line keeps "best prices" as-is (owner decision
  2026-12-29): *"Thanks for watching! Check the links in description for more
  details and best prices."*
- No first-person hands-on claims ("I tested…", "feels sturdy in hand").
  Describe material/design as listed/shown.
- Avoid raw listing language ("hodgepodge", "reserved hole", "distorted
  baggies"); rewrite naturally. Verified example fixes are in
  `examples/ziplock-final-script.txt`.
- Category pill text (e.g. `BEST OVERALL`, `BEST FOR FRIDGE`) and the four
  feature-pill texts are **written by AI at script time, from `products.json`
  only**. Short, concrete, no invented claims, no word repetition with the
  title/category.
- Works for any niche (not kitchen-only): parts 2–4 adapt to the product
  (tools → spec, kitchen → capacity/cleaning, etc.), structure stays.
- Intro voiceover pattern: "The N best \<keyword\> \<year\>. Discover the best
  products for your lifestyle. We've curated the top selections just for you."

Full approved example: `examples/ziplock-final-script.txt`
(809 words segment voiceover, 150–158 words per product; updated
2026-12-30 for the verdict rule above, counter numbers excluded as they
are spoken over UP NEXT).

## Design specification (all values logical px in 1280×720)

### General

- Pill backgrounds: **90 % opacity** (alpha 230) so the product image/video is
  slightly visible behind them. Text, icons, borders and shadows stay fully
  opaque. (85 % was tried; owner chose 90 %.)
- Pill shadow: wide and soft — blur 15, alpha 170, offset (+6, +14).
- No glassmorphism (tried, rejected). No #1 gold glow (tried, rejected).
  No logo watermark (YouTube adds the channel watermark itself).
- Channel pill shows the channel name only — no "OFFICIAL PICKS".

### Pills (segment overlays)

Final reference: `build_transparent_pills_90.py` (geometry from
`build_pill_final_v10.py`).

- Feature pills (4, left side, stacked): thin accent-coloured border 0.5 px,
  no white gloss bar. Accent bar 6 px wide × 36 px high, +3.5 px from the
  pill's left edge; icon at +16 px (bar→icon gap 6.5 px); icon 36 px.
- Title pill (bottom-left): accent bar +11 px, 6×36 px; text at +29.5 px
  (gap 12.5 px).
- Category + rating pill (top-left): rank pill + orange category pill +
  stars + rating. Rating number in gold; review count in grey (same grey as
  an inactive star), e.g. `4.7 (106)`, `4.4 (1.3K+)`.
- CTA pill (under title): orange, bag icon (smaller), text
  "Check Description Links for Today's Best Deal & Price", arrow icon in a
  circle on the right, equal 7 px padding; arrow-circle fill `#F28C28`.
  Title + CTA sit 20 px higher than the first draft position.
- Subscribe pills (top-right): true 40×40 circles, 8 px padding, pill height
  56 px, total width **291 px**. YouTube icon 34×24. Bells are Lucide SVG
  paths (bell / bell-ring, stroke 2, viewBox 24 — path data is in the pill
  scripts). Active bell: dark-teal 40×40 circle, bell-ring 26 px.
- Borders: feature coloured 0.5 px · channel white 0.5 px · SUBSCRIBE white
  1 px · SUBSCRIBED teal 1 px · title white 0.5 px · CTA white 0.5 px
  (arrow circle 3 px) · category+review white 0.5 px · rank white 1 px.

### Intro card

Final reference: `build_intro_outro_3d_v9.py`, transition
`build_intro_transition_soft150.py`.

- Card **800×300**, radius 24, gradient `#183454 → #061022`, border
  `#07faf9` 1 px. `#07faf9` is used **only** on this card (border + title).
- "2027 BUYER'S GUIDE" pill 222×34, radius 17, top padding 30, side ≈22–24,
  gradient `#20cde1 → #4664e6`, border `#07faf9` 0.5 px, text 17 px bold
  white, **no pill shadow** (card shadow stays).
- Title 46 px bold `#07faf9`, line spacing 54. Subtitle 20 px, spacing 28.
  Pill-bottom → title-top gap 41 px.
- Background: #1 product image, Gaussian blur **32 px constant for the whole
  intro**, brightness 0.42. Inpaint the card area before blurring so no colour
  trail/smears appear above the moving card.
- Entrance: card **fully opaque from the first frame, no fade-in**, rises
  75 px in 0.65 s. Trim only empty milliseconds before it.
- Exit: card moves **down 60 px in 0.52 s** (same speed/profile as entrance,
  mirror smoothstep), opaque while descending, black shadow travels with the
  card (no halo rectangle), then the channel intro comes in with a
  **150 ms soft crossfade** (audio fades in over the same 150 ms). No wipe,
  no scale, no empty screen. (Right-wipe, behind-scale, hard-cut and 300 ms
  variants were all tried; 150 ms crossfade is final.)

### UP NEXT card

Final references: `build_upnext_v9.py`, `build_upnext_crown_down.py`,
`build_upnext_trans_effects.py`.

- Both cards height **220**, y = 250–470, side margins 165, gap 30.
- Rank card **215×220**, radius 24, gradient `#963CF5 → #5C10CD`, border
  white 2.5 px, inner inset 14 px / inset radius 16 / inset border 0.6 px.
  Star 40×40 `#FFD34D`, "#N" 62 px bold, "COUNTDOWN" 17 px bold.
- #1: gold crown `#FFC400`, **46 px wide** (reduced from 60), moved **8 px
  down** from the first position; text "TOP PICK", header
  "OUR #1 TOP PICK" in `#FFC21C`.
- Product card **705×220** (710 would overflow 1280), radius 24, gradient
  `#26304E → #080C1A`, border `#7C50DC` 1 px.
- Image box **188×188** white, radius 16, 16 px padding on all sides, product
  image max 156×156 contain-fit.
- Text: 26 px gap after image box. Header "UP NEXT • CATEGORY" 19 px bold
  `#3DB9E8` (top at y≈276). Title 30 px bold white, max 3 lines, line
  spacing 38. **Title → rating gap is a constant 14 px** for both 2-line and
  3-line titles (rating flows below the title, never merges).
- Rating line: stars 20 px, spacing 23, text 17 px —
  "4.3/5 Customer Rating".
- Decorative lines: top purple `#6A1FF2`, bottom blue `#3D9BD6`, 4 px,
  travelling in opposite directions.
- Card stays **1.5 s for #5–#2 and 2.0 s for #1** (approved 2026-12-30,
  option 2 — #1's counter voice runs ~1.56 s, the others ~0.92–0.94 s, so
  the pause after the number is ≈0.56–0.58 s / ≈0.44 s). Both cards
  **start together and arrive together in 500 ms** (rank from left, product
  from right — the product card travels further, so it moves faster; no
  120 ms delay). The decorative top/bottom bars traverse the whole UP NEXT
  duration, never sitting static at the end.

### Outro card

Final reference: `build_intro_outro_3d_v9.py`.

- Card **800×250**, radius 24, gradient `#26304e → #080c1a`, border white
  1 px. (Intro and outro widths are equal: 800.)
- Pill 304×34, radius 17, top 30, side 24, gradient `#8fa8c8 → #3d6fe0`,
  border white 0.5 px, text 17 px bold, no pill shadow.
- Text 33 px white, 3 lines, spacing 44:
  "THANKS FOR WATCHING! CHECK THE LINKS IN DESCRIPTION FOR MORE DETAILS AND
  BEST PRICES." (No invented stars/subscribe elements.)
- Background: **no product image** — only a subtle diagonal gradient based on
  `#2A7588` (stops 0 % `#317E92` · 45 % `#2A7588` · 100 % `#226474`),
  main colour dominant, not too light.

### Product media

- Supplier clip when usable: full-bleed. Otherwise product image with a slow
  zoom: **the image itself zooms** (not inside a fixed box), near-full-height
  framing with ~5 % (36 px) top/bottom padding, zoom ≈16 % over a 5.4 s slot,
  smooth, no jitter.
- Image/clip slot switches use varied transition effects (xfade family:
  `slideright`, `slideleft`, `circleopen`, `diagtl`, `vertopen`,
  `horizopen`), ~0.7 s, eased. The same random-effect set is used for
  UP NEXT → segment and (final rule) segment-end → UP NEXT.
- Check clip windows frame-by-frame; exclude packshots, brand cards, QR
  codes, comparison charts and variant-conflict moments. A 1-frame
  placeholder "clip" is not a clip — fall back to image zoom.

## Timing rules (final, 2026-12-29; UP NEXT counter voice 2026-12-30)

1. **Voiceover end = segment end.** Pill exit starts exactly as the
   voiceover ends — no gap before exit, no empty tail after it.
2. **Pill exit: 700 ms per pill**, same direction they entered, staggered
   delays (last pill, CTA: 140 ms delay + 700 ms ⇒ all pills gone at
   840 ms). Entrance and exit use the same easing profile.
3. **80 ms gap** after the last pill has fully left the screen: only the
   product is visible — no pills, no cards, no blur screen.
4. **UP NEXT cards enter together, arrive in 500 ms; card stays 1.5 s
   (#5–#2) / 2.0 s (#1).** The transition into UP NEXT is a **random
   xfade-family effect** (same set as slot switches, 700 ms, eased),
   starting at card start (after the 80 ms gap). **Counter voice** —
   "Number N." / #1 "Number 1, our top pick." — starts the moment the cards
   start entering; the whoosh plays at the same moment **ducked to 35 %
   volume** so the number is clearly audible. Product voiceover then starts
   the moment the product clip/segment starts, with no "Number N:" prefix.
   Pills must be completely gone before cards appear — never overlap pill
   exit with card entrance.
5. Subscribe sequence: SUBSCRIBE pill enters ≈6.9 s before voiceover end;
   it **activates (SUBSCRIBED + bell + ding) 3–4 s before voiceover end**
   (implemented at −3.5 s).
6. Feature pills appear one by one timed to the narration lines and stay
   stacked until segment end.
7. Intro: card rise 0.65 s; exit down 60 px / 0.52 s; 150 ms crossfade to
   channel intro.

Reference implementations: `upnext_timing_v3_render.py` (700/80/500),
`build_upnext_trans_effects.py` (random-effect transition; renders all six
effects for review), `build_upnext_timing_v3_base.py` (shared base it
`exec`s).

## Audio rules

- **No background music at all** (removed entirely 2026-12-29; supersedes any
  earlier low-level music).
- Sounds only at three moments, soft and under/around the voice:
  1. feature-pill entry (soft pop),
  2. UP NEXT / product-card start (whoosh at **35 % volume** under the
     counter-number voice),
  3. subscribe activation (ding).
- Silent: subscribe-pill entrance, CTA/description-link movement, image/clip
  switches.
- Channel intro keeps its own audio; crossfade audio over 150 ms.

## Data inputs

Each product needs, from the ASIN scraper zip / `products.json`:

- rank, short clean product name, category label, 4 feature-pill texts
  (AI-written at script time from the data only),
- `rating` and `review_count` (scraped from the dp page; missing ⇒ `null`,
  shown as nothing — never invented). Display format: gold rating number,
  grey count, `1.3K+` style for thousands,
- 3+ product images (>1000 px where possible) and a supplier clip if present,
- the 6-part script lines (see Script rules).

ASINs must be dp-checked before production use; never invent ASINs or stats.
Keep each channel's data, tags and intro completely separate.

## Repository layout

```
README.md                                  this spec (source of truth)
docs/reference-video-breakdown-2026-12-27.md   original reference analysis
examples/ziplock-final-script.txt          approved full script example
examples/ziplock-final-chapters.txt        chapter list from that render
src/design-scripts/                        all 79 design/build scripts
src/countdown-builder-v2/                  production builder (builder.py + README)
docs/NEAT-HABITAT-HANDOFF.md               operating sequence for Neat Habitat
requirements.txt
```

### Key scripts (start here)

| Script | What it proves / builds |
|---|---|
| `build_ziplock_final.py` | Reference full video (intro → channel intro → UP NEXT/segments → outro, TTS, SFX, chapters). Apply the final timing rules above on top. |
| `build_transparent_pills_90.py` | Final pill design at 90 % opacity |
| `build_pill_final_v10.py` | Pill geometry/borders, Lucide bells, CTA `#F28C28` |
| `build_intro_outro_3d_v9.py` | Final intro + outro cards |
| `build_intro_transition_soft150.py` | Card down 60 px + 150 ms crossfade |
| `build_upnext_v9.py` | UP NEXT geometry (2-line/3-line, annotated) |
| `build_upnext_crown_down.py` | #1 crown 46 px, 8 px down |
| `upnext_timing_v3_render.py` | Pill 700 ms / gap 80 ms / cards 500 ms |
| `build_upnext_trans_effects.py` | Random-effect transition into UP NEXT (6 variants) |
| `build_rating_segment.py`, `build_rating_upnext.py` | Rating shown (final state after safe-variant undo) |

All other scripts in `src/design-scripts/` are the iteration history
(v2…v9, rejected variants such as glassmorphism pills, safe/no-rating
design, thumbnail templates A/B/C). They are kept for reference — **the
README values win** wherever an old script disagrees. Thumbnail design was
explicitly deferred by the owner; do not treat the templates as final.

## Paths to adapt before running

The scripts were written for the Smart Picks workspace and contain absolute
paths such as `~/workspace/ref-design/demo/…`, `~/workspace/your_files/…`,
product asset folders, the channel-intro file, Inter font paths
(`fonts/extras/ttf/Inter-*.ttf`) and Kokoro model paths
(`~/workspace/kokoro-models/kokoro-v1.0.onnx`, `voices-v1.0.bin`).
Before running on another machine/channel:

1. `pip install -r requirements.txt` and install `ffmpeg`.
2. Install Inter Bold/Regular; update the font path constants.
3. Provide Kokoro model + voices; update the model path.
4. Replace the `PRODUCTS` data and asset paths with your channel's own
   products, images/clips and channel-intro clip.
5. Change output paths. Render sequentially (parallel renders can OOM).

## Verification checklist (before calling a video done)

- ffprobe: 1280×720, 30 fps, expected duration, chapters present.
- Frames checked: intro card, 150 ms crossfade midpoint, UP NEXT (2-line and
  3-line titles), segment with all pills, subscribe activation, pill exit,
  80 ms gap frame (product only), card entrance (no pills visible), outro.
- No background music; only the three allowed sounds.
- Rating visible in pill + UP NEXT, never spoken; no price spoken.
- Every script fact traceable to `products.json`; dimensions checked
  (whole-set vs per-piece), no repeated facts.
- Loudness ≈ −16 LUFS.

## Decisions log (owner, 2026-12-27 → 30)

- Rating/review count shown (new system only), Best Price CTA kept,
  "best prices" outro wording kept as-is.
- Kokoro TTS; no background music; sounds only as listed.
- Glassmorphism pills rejected; #1 gold glow rejected; logo watermark
  rejected; safe spec/badge alternative to rating shown, then undone —
  rating stays.
- Intro pill ("2027 BUYER'S GUIDE") stays; UP NEXT badge pill removed.
- Pill opacity 90 %; crown 46 px and 8 px down; intro transition 150 ms
  crossfade; segment-end timing 700/80/500 with random-effect transition.
- Script ≈150 words/product, six-part structure; category/feature pill text
  AI-written from `products.json` only.
- Various niches again (not kitchen-only).
- UP NEXT counter voice (2026-12-30): number spoken as cards enter,
  whoosh 35%, card 1.5 s (#5–#2) / 2.0 s (#1), segment voice without
  "Number N:" prefix, product voice starts with the clip.
- Verdict wording (2026-12-30): #5–#2 end on the benefit, no
  "our number X pick"; only #1 keeps "our number one pick for <year>".

## Render workers

Other accounts building videos: read **WORKER.md** first (setup.sh, intro clip, ranking + clip rules, mandatory self_check.py). Do not improvise substitutes.

## License

The code and documentation in this repository are released under the
[MIT License](LICENSE) — you may use, copy, modify, merge, publish,
distribute, sublicense, and/or sell copies of the software, subject to the
conditions in the LICENSE file (keep the copyright and permission notices).

Third-party material is **not** covered by the MIT License and remains the
property of its respective owners, including:

- Product names, brand names, and trademarks mentioned in example scripts
  and documentation (for example "Ziplock" and "Amazon") — these are used
  only to describe the example videos this system was built for.
- Product images, supplier clips, channel intro clips, logos, and any other
  media you feed into the pipeline. None of those assets are included in
  this repository; supply your own and make sure you have the rights to use
  them.
- Third-party tools and models the pipeline depends on but does not bundle,
  such as the Inter font, Kokoro TTS models, ffmpeg, and Python packages —
  each is governed by its own license.

## Contributing

Issues and pull requests are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md)
for setup, the mandatory self-check, and PR expectations, and
[SECURITY.md](SECURITY.md) for reporting vulnerabilities.
