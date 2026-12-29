#!/bin/bash
# Lets only one whisper-cli process transcribe at a time (the others are paused with SIGSTOP),
# so several process_session.py runs can download in parallel without exhausting 16 GB of RAM.
# Must run under bash: zsh does not word-split unquoted variables.
while true; do
  pids=$(pgrep -x whisper-cli | sort -n)
  if [ -z "$pids" ]; then
    pgrep -f process_session.py >/dev/null || break
    sleep 3
    continue
  fi
  first=$(echo "$pids" | head -1)
  for p in $pids; do
    if [ "$p" = "$first" ]; then kill -CONT "$p" 2>/dev/null; else kill -STOP "$p" 2>/dev/null; fi
  done
  sleep 2
done
echo "all pipelines finished"
