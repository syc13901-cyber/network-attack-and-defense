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

mk 03_task1 <<'EOF'
sudo docker exec seed-attacker timeout 30 python3 -u /volumes/spoof_dns_task1.py &
sudo docker exec local-dns-server-10.9.0.53 rndc flush
sudo docker exec user-10.9.0.5 dig www.example.com
sudo docker exec local-dns-server-10.9.0.53 rndc dumpdb -cache
sudo docker exec local-dns-server-10.9.0.53 grep -c 1.2.3.4 /var/cache/bind/dump.db
wait
EOF

mk 04_task2 <<'EOF'
sudo docker exec seed-attacker timeout 30 python3 -u /volumes/spoof_dns_task2.py &
sudo docker exec local-dns-server-10.9.0.53 rndc flush
sudo docker exec user-10.9.0.5 dig www.example.com
sudo docker exec local-dns-server-10.9.0.53 rndc dumpdb -cache
sudo docker exec local-dns-server-10.9.0.53 grep -n 1.2.3.4 /var/cache/bind/dump.db
wait
EOF

mk 05_task3 <<'EOF'
sudo docker exec seed-attacker timeout 30 python3 -u /volumes/spoof_dns_task3.py &
sudo docker exec local-dns-server-10.9.0.53 rndc flush
sudo docker exec user-10.9.0.5 dig www.example.com +short
sudo docker exec user-10.9.0.5 dig mail.example.com +short
sudo docker exec user-10.9.0.5 dig ftp.example.com +short
sudo docker exec local-dns-server-10.9.0.53 rndc dumpdb -cache
sudo docker exec local-dns-server-10.9.0.53 grep -n attacker32 /var/cache/bind/dump.db
wait
EOF

mk 06_task4 <<'EOF'
sudo docker exec seed-attacker timeout 30 python3 -u /volumes/spoof_dns_task4.py &
sudo docker exec local-dns-server-10.9.0.53 rndc flush
sudo docker exec user-10.9.0.5 dig www.example.com +short
sudo docker exec local-dns-server-10.9.0.53 rndc dumpdb -cache
sudo docker exec local-dns-server-10.9.0.53 grep -c attacker32 /var/cache/bind/dump.db
sudo docker exec local-dns-server-10.9.0.53 grep -c google /var/cache/bind/dump.db
wait
EOF

mk 07_task5 <<'EOF'
sudo docker exec seed-attacker timeout 30 python3 -u /volumes/spoof_dns_task5.py &
sudo docker exec local-dns-server-10.9.0.53 rndc flush
sudo docker exec user-10.9.0.5 dig www.example.com +short
sudo docker exec local-dns-server-10.9.0.53 rndc dumpdb -cache
sudo docker exec local-dns-server-10.9.0.53 grep -n "1.2.3.4" /var/cache/bind/dump.db
sudo docker exec local-dns-server-10.9.0.53 grep -c "ns.example.net" /var/cache/bind/dump.db
sudo docker exec local-dns-server-10.9.0.53 grep -c facebook /var/cache/bind/dump.db
wait
EOF

shot() {
  local name="$1"
  pkill -f "L13SHOT" 2>/dev/null
  sleep 1
  gnome-terminal --maximize --title="$name" -- bash -c "clear; script -q -c 'bash' /dev/null < <(/tmp/feed.sh /tmp/cmd_$name.txt)" >/dev/null 2>&1 &
  sleep 34
  gnome-screenshot -f $SHOTS/$name.png >/dev/null 2>&1
  sleep 1
}
for s in 03_task1 04_task2 05_task3 06_task4 07_task5; do shot $s; echo "$s $(date +%T)"; done
pkill -f "L13SHOT" 2>/dev/null
pkill -f spoof_dns_task 2>/dev/null