# Neat Habitat handoff — using this video system

Read `../README.md` first; it is the source of truth for design, timing,
script and audio rules. This file is only the operating sequence.

1. Use Neat Habitat's own products.json data, affiliate tag, channel intro
   clip and assets. Never reuse Smart Picks data, tag or intro.
2. For each product write the ~150-word six-part script (hook, spec,
   material/design, storage/use, who for/not, verdict) using facts only from
   products.json. Rating is shown on screen, never spoken. No price claims.
   Verdict rule (2026-12-30): #5–#2 end on the product benefit, no
   "our number X pick"; only #1 keeps "our number one pick for <year>".
3. Write the category label and four feature-pill texts at script time, from
   products.json only.
4. Adapt paths in `src/design-scripts/build_ziplock_final.py` (fonts, Kokoro
   models, asset folders, channel intro, output) — see README "Paths to
   adapt".
5. Apply the final timing on top of the reference builder: voiceover end =
   segment end; pill exit 700 ms each (all gone at 840 ms); 80 ms gap with
   product only; UP NEXT cards together, arrive in 500 ms, card stays 1.5 s
   (#5-#2) / 2.0 s (#1), with a random xfade-family transition (slideright,
   slideleft, circleopen, diagtl, vertopen, horizopen) starting at card
   start. Counter voice "Number N." (/#1 "Number 1, our top pick.") starts
   as the cards start entering, whoosh ducked to 35% under it; segment
   voiceover starts with the product clip and has no "Number N:" prefix.
   The production builder in `src/countdown-builder-v2/` already implements
   all of this. Reference demos: `upnext_timing_v3_render.py` +
   `build_upnext_trans_effects.py`.
6. Pill backgrounds 90% opacity; #1 crown 46 px wide, 8 px down; intro card
   down 60 px/0.52 s then 150 ms soft crossfade to channel intro; no
   background music; sounds only feature-pill pop, UP NEXT whoosh,
   subscribe ding (activation 3.5 s before voiceover end).
7. Render sequentially, then run the README verification checklist
   (ffprobe, frames incl. gap/entrance, loudness, fact traceability).
8. Thumbnail design is deferred by the owner — do not treat
   `build_thumbnail_templates.py` as final.
