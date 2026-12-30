#!/usr/bin/env bash
# One-time worker setup: deps, Inter font, Kokoro TTS models.
set -e
cd "$(dirname "$0")"
command -v ffmpeg >/dev/null || { echo "FAIL: ffmpeg not on PATH"; exit 1; }
command -v ffprobe >/dev/null || { echo "FAIL: ffprobe not on PATH"; exit 1; }
python3 -c "import sys; assert sys.version_info>=(3,10)" || { echo "FAIL: Python 3.10+ needed"; exit 1; }
python3 -m pip install -q -r requirements.txt
mkdir -p assets/fonts assets/kokoro-models
if [ ! -f assets/fonts/Inter-Bold.ttf ]; then
  curl -sL -o /tmp/inter.zip https://github.com/rsms/inter/releases/download/v4.1/Inter-4.1.zip
  python3 - <<'EOF'
import zipfile
z=zipfile.ZipFile('/tmp/inter.zip')
for n in z.namelist():
    if n.endswith(('Inter-Bold.ttf','Inter-Regular.ttf')) and 'extras' in n:
        open('assets/fonts/'+n.split('/')[-1],'wb').write(z.read(n))
EOF
fi
[ -f assets/kokoro-models/kokoro-v1.0.onnx ] || curl -sL -o assets/kokoro-models/kokoro-v1.0.onnx \
  https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx
[ -f assets/kokoro-models/voices-v1.0.bin ] || curl -sL -o assets/kokoro-models/voices-v1.0.bin \
  https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin
ls assets/fonts/Inter-Bold.ttf assets/fonts/Inter-Regular.ttf \
   assets/kokoro-models/kokoro-v1.0.onnx assets/kokoro-models/voices-v1.0.bin >/dev/null
echo "SETUP OK. Export before building:"
echo "export COUNTDOWN_FONT_DIR=$PWD/assets/fonts"
echo "export KOKORO_MODEL_DIR=$PWD/assets/kokoro-models"
