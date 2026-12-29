#!/bin/bash
# Local progress dashboard - works without internet.
# Usage: progress.sh JOBDIR   (run in a terminal; refreshes every 5 s, Ctrl+C to quit)
J=${1:-$HOME/hermes-workspace/video-factory/jobs/myth-001-bal-hanuman/anim}
while true; do
  clear
  echo "=== Bal Hanuman render progress ===   $(date '+%H:%M:%S')"
  echo
  L=$(ls -t "$J"/run_*.log 2>/dev/null | head -1)
  if pgrep -f "wgp.py.*--process" >/dev/null; then echo "Status : RENDERING"; else echo "Status : idle (no render running)"; fi
  [ -n "$L" ] && echo "Job    : $(basename "$L" .log | sed 's/^run_//')"
  [ -n "$L" ] && echo "Step   : $(tr '\r' '\n' < "$L" | grep -aE 'Prompt [0-9]+/[0-9]+' | tail -1 | sed 's/^ *//')"
  echo
  nvidia-smi --query-gpu=temperature.gpu,utilization.gpu,memory.used,power.draw --format=csv,noheader \
    | awk -F', ' '{print "GPU    : "$1"C  load "$2"  mem "$3"  power "$4}'
  W=$(nmcli -t -f DEVICE,STATE dev | grep '^wlp' | cut -d: -f2)
  echo "Wi-Fi  : ${W:-unknown}"
  journalctl -k --since "-10min" --no-pager 2>/dev/null | grep -q "driver own failed" && echo "         !! Wi-Fi chip froze (reboot needed later; render keeps going)"
  echo
  echo "Finished clips:"
  ls -1t "$J"/clips/*.mp4 2>/dev/null | head -20 | sed 's|.*/|  |' || true
  [ -f "$J/EVENTS.txt" ] && { echo; echo "Events:"; tail -6 "$J/EVENTS.txt" | sed 's/^/  /'; }
  sleep 5
done
