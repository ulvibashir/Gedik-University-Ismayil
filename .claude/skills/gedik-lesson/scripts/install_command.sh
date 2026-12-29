#!/bin/bash
# Installs the terminal command `status` (live progress of the Gedik repo in the current folder; `gedik` is the same).
# The command runs the progress.py of the repo you stand in, so any one Gedik repo on the Mac is enough. Safe to rerun.
for d in "$HOME/.local/bin" "$(brew --prefix 2>/dev/null)/bin"; do case ":$PATH:" in *":$d:"*) [ -d "$d" ] && [ -w "$d" ] && D="$d" && break;; esac; done
[ -n "${D:-}" ] || { echo "No writable folder on PATH; run: python3 \"$(cd "$(dirname "$0")" && pwd)/progress.py\""; exit 1; }
for n in status gedik; do
  if [ -e "$D/$n" ] && ! grep -q "gedik-lesson" "$D/$n"; then echo "$D/$n exists and is something else; not touched"; continue; fi
  cat > "$D/$n" <<'CMD' && chmod +x "$D/$n" && echo "command installed: $D/$n"
#!/bin/sh
# gedik-lesson progress screen: runs the script of the repo in the current folder
P="$(git rev-parse --show-toplevel 2>/dev/null)/.claude/skills/gedik-lesson/scripts/progress.py"
[ -f "$P" ] || { echo "Bura Gedik dərs reposu deyil. Əvvəlcə reponun folderinə keç (cd ...), sonra status yaz."; exit 1; }
exec python3 "$P" "$@"
CMD
done
