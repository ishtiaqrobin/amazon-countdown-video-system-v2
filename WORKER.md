# Worker Guide — build ONE countdown video exactly like production

You are a render worker. Your job: take ONE gate-verified input zip and return
ONE finished video + script. **Never upload/schedule/publish to YouTube.
Never delete or modify the input zip.** The main account uploads and schedules.

If a step below is impossible on your machine, STOP and report the exact
blocker — do not improvise a substitute design, voice, font, or intro.

## 1. Setup (once per machine)

```bash
git clone https://github.com/ishtiaqrobin/amazon-countdown-video-system-v2
cd amazon-countdown-video-system-v2
bash setup.sh        # checks ffmpeg/python, installs deps, fonts, Kokoro models
```

`setup.sh` prints the exact env vars to export (`COUNTDOWN_FONT_DIR`,
`KOKORO_MODEL_DIR`). The builder reads them; without them it falls back to
the main account's paths, which will NOT exist on your machine.

Requirements: Python 3.10+, ffmpeg + ffprobe on PATH, ~1 GB free disk,
internet for the one-time font/model download.

## 2. Channel intro clip

The intro clip is a binary and is **not in this repo**. The task message
gives you a Drive link. Download it, then verify before building:

- Smart Picks intro: `intro_clip.mp4`, 5.67 s, 1920×1080, own audio,
  sha256 `1a9453c59aff4fdc808f864e4e513618006273e9c812234adba0ec7f4608eee0`
- Save it as `channel-intro-original-drive.mp4` next to your script file and
  point `channel_intro` in script-v2.json at it.
- If the link 404s or the hash differs, report it — never substitute another
  intro, never reuse a different channel's intro.

## 3. Input zip

Unzip. You need `products.json` (5 products: name, ASIN, rating,
review_count, about/features, images, optional supplier clip per product).
Facts come ONLY from products.json — never invent specs, ratings, or prices.
If rating/review_count is missing/null, leave rating null (builder omits it
on screen); never estimate it.

## 4. Ranking rule (who is #1)

Zip order is collect order, NOT countdown order. Rank yourself:

1. Primary: rating (higher = better rank).
2. Tie-break: review_count (more = better).
3. Then: fit for the keyword (the most complete/typical product for the
   search term ranks higher; a niche variant ranks lower).
4. Same-brand set-size variants (e.g. set of 4 vs set of 6): larger/more
   complete set ranks higher, adjacent ranks are fine.
5. #1 must be defensible in one sentence from products.json data.
   Report your ranking (#5→#1 with rating/count) in your reply.

## 5. Clip selection / fallback rule

Per product, supplier clip is used full-bleed ONLY if all hold:

- duration > 2 s (1-frame placeholders are rejected by the builder),
- it shows THIS product/variant (colour, size, set count match the listing),
- no burned-in brand logo/watermark of a different brand, no price text.

If any fails: set `clip: null` and the builder uses image zoom instead.
Never use another product's clip. Report per product: clip used or
image-zoom + reason. (Pilot lesson: variant-mismatched clips were correctly
rejected — that is the rule, not a deviation.)

Images: ≥3 per product, largest available, product unobstructed.

## 6. Script (script-v2.json)

Schema: see `src/countdown-builder-v2/README.md`. Rules:

- ~150 words/product, 6 lines: hook / spec / material-design / storage-use /
  who-for-not / verdict. Facts only from products.json.
- Rating/review count: shown on screen, NEVER spoken. No price claims ever.
- No "Number N:" prefix in line 1 (spoken over UP NEXT card; builder strips).
- Verdict: #5–#2 end on the main benefit, NO "our number X pick".
  Only #1: "our number one pick for 2027".
- Category + 4 feature pills: short, written from products.json only.
- intro_lines: 2 lines, title case; channel_name as given in the task.
- intro_voice MUST end verbatim: "Discover the best products for your
  lifestyle. We've curated the top selections just for you." — that is the
  fixed intro-card text; NEVER paraphrase it (e.g. "Top selections, curated
  just for you" is wrong). outro_voice verbatim: "Thanks for watching!
  Check the links in description for more details and best prices."
  Builder also enforces both, and self_check.py FAILs on any mismatch.

## 7. Build

```bash
export COUNTDOWN_FONT_DIR=... KOKORO_MODEL_DIR=...   # from setup.sh output
python3 src/countdown-builder-v2/builder.py \
  --script <project>/script-v2.json --work <project>/work-v2 \
  --out <project>/top-5-<slug>-2027.mp4
```

720p is correct — do not render 1080p. Render is chunked/resumable; if it
is killed, rerun the same command and it resumes.

## 8. Self-check (mandatory before reporting done)

```bash
python3 self_check.py --video <project>/top-5-<slug>-2027.mp4 \
  --script <project>/script-v2.json --work <project>/work-v2
```

All checks must PASS. If any FAIL, fix and rebuild — do not report a
failing video as done. Paste the self-check output in your reply.

## 9. Return

1. Finished video uploaded to YOUR Drive, shareable link.
2. Duration. 3. Script file link. 4. Ranking + clip/image choice per
   product. 5. Self-check output.

No YouTube upload. Input zip untouched.
