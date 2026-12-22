#!/bin/sh
# Re-derive the design-table examples from the os 16 cache at the branch head (new table margins).
# Usage: regen.sh ex16 ex19 ...   (logs -> logs_wt/runlogs/os16m)
B=/tmp/claude-0/s/348936392977/scratchpad/b2
mkdir -p $B/logs_wt/runlogs/os16m
for n in "$@"; do
  F=$(ls $B/b2m_wt/examples/${n}_*.py)
  python $B/run1.py $F $B/logs_wt/runlogs/os16m full
  cat $B/logs_wt/runlogs/os16m/$n.done
done
