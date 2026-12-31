# Contributing

Thanks for your interest in the Amazon Countdown Video System. Issues and
pull requests are welcome.

## Setup

Requirements: Python 3.10+, ffmpeg + ffprobe on PATH, ~1 GB free disk, and
internet for the one-time font/model download.

```bash
git clone https://github.com/ishtiaqrobin/amazon-countdown-video-system-v2
cd amazon-countdown-video-system-v2
bash setup.sh
```

`setup.sh` checks ffmpeg/Python, installs the Python dependencies from
`requirements.txt`, and downloads the Inter font and Kokoro TTS models into
`assets/`. It prints the exact `COUNTDOWN_FONT_DIR` and `KOKORO_MODEL_DIR`
environment variables to export before building.

Read `README.md` for the locked design/script rules and `WORKER.md` for the
end-to-end build workflow (input format, ranking and clip rules, build and
self-check commands).

## Building a video

```bash
export COUNTDOWN_FONT_DIR=... KOKORO_MODEL_DIR=...   # from setup.sh output
python3 src/countdown-builder-v2/builder.py \
  --script <project>/script-v2.json --work <project>/work-v2 \
  --out <project>/top-5-<slug>-2027.mp4
```

Supply your own product data, images/clips, and channel intro clip — none of
those assets are in this repo, and you are responsible for having the rights
to use whatever you feed into the pipeline. Facts in scripts must come from
your product data; never invent specs, ratings, or prices.

## Before opening a pull request

- Run the mandatory self-check on a video built with your change and make
  sure every check passes:

  ```bash
  python3 self_check.py --video <project>/top-5-<slug>-2027.mp4 \
    --script <project>/script-v2.json --work <project>/work-v2
  ```

  Paste the self-check output (`RESULT: ALL PASS`) in the pull request.
- Keep changes focused: one fix or feature per pull request.
- Do not change the locked design/timing/script rules in `README.md`
  without explaining why in the pull request — those values were tuned
  frame-by-frame.
- Never commit secrets, tokens, personal data, product images/clips, intro
  clips, fonts, or model files. The `.gitignore` already excludes media and
  font files; keep it that way.

## Reporting issues

Open a GitHub issue with: what you ran (exact command), what you expected,
what happened instead, your OS, Python and ffmpeg versions, and the
self-check output if a video was produced. For security problems, see
[SECURITY.md](SECURITY.md) instead of opening a public issue with exploit
details.

## License

By contributing, you agree that your contributions will be licensed under
the [MIT License](LICENSE).
