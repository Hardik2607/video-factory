#!/usr/bin/env bash
# Produce videos one at a time with Hermes until TARGET finished videos exist.
# Usage: nohup bin/batch.sh 50 > logs/batch.log 2>&1 &     Stop: touch STOP
set -u
VF="$HOME/hermes-workspace/video-factory"; cd "$VF"; mkdir -p logs
TARGET="${1:-50}"; fails=0; n=0
done_count() { python3 bin/vf.py list | awk '$1 ~ /^(review|scheduled|published|approved)$/' | wc -l; }
while :; do
  [ -f STOP ] && { echo "$(date -Is) STOP file found"; rm -f STOP; break; }
  d=$(done_count); [ "$d" -ge "$TARGET" ] && { echo "$(date -Is) target reached: $d"; break; }
  grep -q '^- \[ \]' topics.md || python3 bin/vf.py list | grep -qE '^(researching|scripted|built|rendered|needs-revision) ' || { echo "$(date -Is) no topics left"; break; }
  n=$((n+1)); log="logs/run-$(date +%m%d-%H%M)-$n.log"
  echo "$(date -Is) run $n start (done=$d)"
  timeout 1800 hermes chat -s video-factory -q "Mode A, unattended: produce exactly ONE video (resume an in-progress job first, else take the next topic). Use the template builder. Apply step 7b auto-publish. Finish with the short report." > "$log" 2>&1
  rc=$?; d2=$(done_count)
  if [ "$d2" -gt "$d" ]; then fails=0; echo "$(date -Is) run $n ok (rc=$rc, done=$d2)"
  else fails=$((fails+1)); echo "$(date -Is) run $n NO new video (rc=$rc, consecutive fails=$fails) — $log"
       [ "$fails" -ge 3 ] && { echo "$(date -Is) 3 consecutive failures, stopping"; break; }
  fi
done
python3 bin/vf.py list
