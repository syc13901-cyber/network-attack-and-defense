#!/bin/bash
echo "DISPLAY test"
echo "XDG_SESSION_TYPE=$XDG_SESSION_TYPE"
ls /tmp/.X11-unix/ 2>&1
echo "--- tools"
for t in tmux xdotool gnome-terminal xterm scrot import gnome-screenshot wmctrl; do
  printf '%-18s %s\n' "$t" "$(command -v $t || echo MISSING)"
done
echo "--- session"
who 2>&1
echo "--- xauth"
ls -l /home/seed/.Xauthority 2>&1