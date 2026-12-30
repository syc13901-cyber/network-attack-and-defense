#!/bin/bash
# Regenerate Lab13 screenshots, feeding commands slowly so the pty echoes them after the prompt.
export DISPLAY=:0
SHOTS=/tmp/shots
mkdir -p $SHOTS
rm -f $SHOTS/*.png

feed() {
  sleep 1
  while IFS= read -r line; do
    printf '%s\n' "$line"
    sleep 1.6
  done < "$1"
  sleep 600
}

shot() {
  local name="$1"
  pkill -f "L13SHOT" 2>/dev/null
  sleep 1
  gnome-terminal --maximize --title="$name" -- \
     bash -c "clear; script -q -c 'bash' /dev/null < <(feed /tmp/cmd_$name.txt); sleep 300" >/dev/null 2>&1 &
  sleep 20
  gnome-screenshot -f $SHOTS/$name.png >/dev/null 2>&1
  sleep 1
}

for s in 01_env 02_baseline 03_task1 04_task2 05_task3 06_task4 07_task5; do
  shot $s
  echo "shot $s done $(date +%T)"
done

pkill -f "L13SHOT" 2>/dev/null
pkill -f spoof_dns_task 2>/dev/null
ls -l $SHOTS
