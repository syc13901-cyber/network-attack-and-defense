#!/bin/bash
export DISPLAY=:0
SHOTS=/tmp/shots
mkdir -p $SHOTS
PROFILE=$(gsettings get org.gnome.Terminal.ProfilesList default | tr -d "'")
gsettings set org.gnome.Terminal.Legacy.Profile:/org/gnome/terminal/legacy/profiles:/:$PROFILE/ font 'Ubuntu Mono 11'
gsettings set org.gnome.Terminal.Legacy.Profile:/org/gnome/terminal/legacy/profiles:/:$PROFILE/ use-system-font false
cat > /tmp/feed.sh <<'EOF'
#!/bin/bash
sleep 1
while IFS= read -r line; do
  printf '%s\n' "$line"
  sleep 4.0
done < "$1"
sleep 600
EOF
chmod +x /tmp/feed.sh
cat > /tmp/cmd_R3d.txt <<'EOF'
cd /home/seed/lab13/remote/volumes
IFACE=$(ip -br addr | awk '/10\.9\.0\.1\//{print $1; exit}')
sudo docker exec local-dns-server-10.9.0.53 rndc flush
sudo docker exec user-10.9.0.5 dig example.com NS +short
sudo docker exec -d -w /volumes seed-attacker timeout 90 ./attack $IFACE
echo attack-running
echo attack-running
sudo docker exec local-dns-server-10.9.0.53 rndc dumpdb -cache
sudo docker exec local-dns-server-10.9.0.53 grep -n "example.com.*NS" /var/cache/bind/dump.db
sudo docker exec user-10.9.0.5 dig www.example.com +short
sudo docker exec user-10.9.0.5 dig mail.example.com +short
sudo docker exec user-10.9.0.5 dig @ns.attacker32.com www.example.com +short
EOF
pkill -f "L13R" 2>/dev/null
sleep 1
gnome-terminal --maximize --title="remote-kaminsky" -- bash -c "clear; script -q -c 'bash' /dev/null < <(/tmp/feed.sh /tmp/cmd_R3d.txt)" >/dev/null 2>&1 &
sleep 58
gnome-screenshot -f $SHOTS/R3d.png >/dev/null 2>&1
sleep 1
pkill -f "L13R" 2>/dev/null
pkill -f "timeout 90 ./attack" 2>/dev/null
sudo -n docker exec seed-attacker pkill -f attack 2>/dev/null