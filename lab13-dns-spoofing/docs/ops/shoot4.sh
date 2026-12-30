#!/bin/bash
# Regenerate Lab13 screenshots (v3): external feeder + fixed font size.
export DISPLAY=:0
SHOTS=/tmp/shots
mkdir -p $SHOTS
rm -f $SHOTS/*.png

# 1) ????????????????????????
PROFILE=$(gsettings get org.gnome.Terminal.ProfilesList default | tr -d "'")
gsettings set org.gnome.Terminal.Legacy.Profile:/org/gnome/terminal/legacy/profiles:/:$PROFILE/ font 'Ubuntu Mono 11'
gsettings set org.gnome.Terminal.Legacy.Profile:/org/gnome/terminal/legacy/profiles:/:$PROFILE/ use-system-font false

# 2) ???????????????????????? pty
cat > /tmp/feed.sh <<'EOF'
#!/bin/bash
sleep 1
while IFS= read -r line; do
  printf '%s\n' "$line"
  sleep 3.0
done < "$1"
sleep 600
EOF
chmod +x /tmp/feed.sh

shot() {
  local name="$1"
  pkill -f "L13SHOT" 2>/dev/null
  sleep 1
  gnome-terminal --maximize --title="$name" -- \
     bash -c "clear; script -q -c 'bash' /dev/null < <(/tmp/feed.sh /tmp/cmd_$name.txt)" >/dev/null 2>&1 &
  sleep 32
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
