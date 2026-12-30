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
  sleep 3.5
done < "$1"
sleep 600
EOF
chmod +x /tmp/feed.sh
mk() { cat > /tmp/cmd_$1.txt; }

mk R1_env <<'EOF'
sudo docker ps --format 'table {{.Names}}\t{{.Status}}'
sudo docker exec user-10.9.0.5 dig www.example.com +short
sudo docker exec user-10.9.0.5 dig ns.attacker32.com +short
sudo docker exec user-10.9.0.5 dig @ns.attacker32.com www.example.com +short
EOF

mk R2_tpl <<'EOF'
cd /home/seed/lab13/remote/volumes
ls -l ip_req.bin ip_resp.bin
xxd -s 20 -l 8 ip_req.bin
python3 display_dns.py ip_resp.bin | head -24
EOF

mk R3_run <<'EOF'
cd /home/seed/lab13/remote/volumes
IFACE=$(ip -br addr | awk '/10\.9\.0\.1\//{print $1; exit}')
sudo docker exec local-dns-server-10.9.0.53 rndc flush
sudo docker exec user-10.9.0.5 dig example.com NS +short
sudo docker exec -d seed-attacker python3 -u /volumes/spoof_referral.py $IFACE
sleep 8
sudo docker exec user-10.9.0.5 dig qwert.example.com +short
sudo docker exec user-10.9.0.5 dig mail.example.com +short
sudo docker exec local-dns-server-10.9.0.53 rndc dumpdb -cache
sudo docker exec local-dns-server-10.9.0.53 grep -n "example.com.*NS" /var/cache/bind/dump.db
sudo docker exec user-10.9.0.5 dig @ns.attacker32.com www.example.com +short
EOF

shot() {
  local name="$1"
  pkill -f "L13R" 2>/dev/null
  sleep 1
  gnome-terminal --maximize --title="$name" -- bash -c "clear; script -q -c 'bash' /dev/null < <(/tmp/feed.sh /tmp/cmd_$name.txt)" >/dev/null 2>&1 &
  sleep 34
  gnome-screenshot -f $SHOTS/$name.png >/dev/null 2>&1
  sleep 1
}
for s in R1_env R2_tpl R3_run; do shot $s; echo "$s $(date +%T)"; done
pkill -f "L13R" 2>/dev/null
pkill -f spoof_referral 2>/dev/null
ls -l $SHOTS/R*.png