#!/bin/bash
# Checks the tools the skill needs and installs the missing ones. Safe to rerun: does nothing when all is present.
# Exit 0 = ready, 2 = Homebrew missing (its installer needs the Mac password, so the student runs it).
set -u
[ "$(uname -s)" = "Darwin" ] || { echo "This skill is only set up for macOS."; exit 1; }
BREW="$(command -v brew || ls /opt/homebrew/bin/brew /usr/local/bin/brew 2>/dev/null | head -1)"
if [ -z "$BREW" ]; then
  echo "HOMEBREW MISSING. Run this in Terminal, then start again:"
  echo '/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"'
  exit 2
fi
BIN="$("$BREW" --prefix)/bin"
export PATH="$BIN:$PATH"
need() { [ -x "$BIN/$1" ] || { echo "installing $2"; "$BREW" install "$2" || exit 1; }; }
need ffmpeg ffmpeg
need whisper-cli whisper-cpp
need weasyprint weasyprint
need pdftotext poppler
command -v python3 >/dev/null || { "$BREW" install python || exit 1; }
MODEL="${WHISPER_MODEL:-$HOME/.cache/whisper/ggml-large-v3-turbo.bin}"
SIZE=1624555275
if [ ! -s "$MODEL" ]; then
  free=$(df -k "$HOME" | awk 'NR==2 {print int($4/1048576)}')
  [ "$free" -ge 5 ] || { echo "Only $free GB free; at least 5 GB is needed."; exit 1; }
  mkdir -p "$(dirname "$MODEL")"
  echo "downloading the speech model (1.6 GB)"
  curl -fL --retry 5 -C - -o "$MODEL.part" https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-large-v3-turbo.bin || exit 1
  [ "$(stat -f %z "$MODEL.part")" = "$SIZE" ] || { echo "model size is wrong, run again"; exit 1; }
  mv "$MODEL.part" "$MODEL"
fi
echo "ALL TOOLS READY"
