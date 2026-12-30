#!/bin/bash
# Generate real screenshots of the Lab13 tasks by actually running them.
export DISPLAY=:0
SHOTS=/tmp/shots
mkdir -p $SHOTS
rm -f $SHOTS/*.png

shot() {
  local name="$1"
  pkill -f "L13SHOT" 2>/dev/null
  sleep 1
  gnome-terminal --maximize --title="$name" -- \
     bash -c "clear; script -q -c 'bash' /dev/null < /tmp/cmd_$name.txt; sleep 300" >/dev/null 2>&1 &
  sleep 9
  gnome-screenshot -f $SHOTS/$name.png >/dev/null 2>&1
  sleep 1
}

cat > /tmp/cmd_01_env.txt <<'EOF'
ip -br addr | grep -v '^lo'
sudo docker ps --format 'table {{.Names}}\t{{.Status}}'
EOF

cat > /tmp/cmd_02_baseline.txt <<'EOF'
sudo docker exec local-dns-server-10.9.0.53 rndc flush
sudo docker exec user-10.9.0.5 dig ns.attacker32.com | tail -n 12
sudo docker exec user-10.9.0.5 dig www.example.com | tail -n 15
sudo docker exec user-10.9.0.5 dig @ns.attacker32.com www.example.com | tail -n 13
EOF

cat > /tmp/cmd_03_task1.txt <<'EOF'
sudo docker exec local-dns-server-10.9.0.53 rndc flush
sudo docker exec seed-attacker timeout 6 python3 /volumes/spoof_dns_task1.py &
sleep 2
sudo docker exec user-10.9.0.5 dig www.example.com | tail -n 14
sudo docker exec local-dns-server-10.9.0.53 rndc dumpdb -cache
sudo docker exec local-dns-server-10.9.0.53 grep -c 1.2.3.4 /var/cache/bind/dump.db
wait
EOF

cat > /tmp/cmd_04_task2.txt <<'EOF'
sudo docker exec local-dns-server-10.9.0.53 rndc flush
sudo docker exec seed-attacker timeout 8 python3 /volumes/spoof_dns_task2.py &
sleep 2
sudo docker exec user-10.9.0.5 dig www.example.com | tail -n 14
sudo docker exec local-dns-server-10.9.0.53 rndc dumpdb -cache
sudo docker exec local-dns-server-10.9.0.53 grep -n 1.2.3.4 /var/cache/bind/dump.db
wait
EOF

cat > /tmp/cmd_05_task3.txt <<'EOF'
sudo docker exec local-dns-server-10.9.0.53 rndc flush
sudo docker exec seed-attacker timeout 8 python3 /volumes/spoof_dns_task3.py &
sleep 2
sudo docker exec user-10.9.0.5 dig www.example.com +short
sudo docker exec user-10.9.0.5 dig mail.example.com +short
sudo docker exec user-10.9.0.5 dig ftp.example.com +short
sudo docker exec local-dns-server-10.9.0.53 rndc dumpdb -cache
sudo docker exec local-dns-server-10.9.0.53 grep -n "example.com" /var/cache/bind/dump.db | head -n 4
wait
EOF

cat > /tmp/cmd_06_task4.txt <<'EOF'
sudo docker exec local-dns-server-10.9.0.53 rndc flush
sudo docker exec seed-attacker timeout 8 python3 /volumes/spoof_dns_task4.py &
sleep 2
sudo docker exec user-10.9.0.5 dig www.example.com +short
sudo docker exec local-dns-server-10.9.0.53 rndc dumpdb -cache
echo "--- attacker32 (should exist)"
sudo docker exec local-dns-server-10.9.0.53 grep -c attacker32 /var/cache/bind/dump.db
echo "--- google (should be 0)"
sudo docker exec local-dns-server-10.9.0.53 grep -c google /var/cache/bind/dump.db
wait
EOF

cat > /tmp/cmd_07_task5.txt <<'EOF'
sudo docker exec local-dns-server-10.9.0.53 rndc flush
sudo docker exec seed-attacker timeout 8 python3 /volumes/spoof_dns_task5.py &
sleep 2
sudo docker exec user-10.9.0.5 dig www.example.com +short
sudo docker exec local-dns-server-10.9.0.53 rndc dumpdb -cache
echo "--- ns.attacker32.com"
sudo docker exec local-dns-server-10.9.0.53 grep -n "ns.attacker32.com" /var/cache/bind/dump.db | head -n 2
echo "--- ns.example.net (should be 0)"
sudo docker exec local-dns-server-10.9.0.53 grep -c "ns.example.net" /var/cache/bind/dump.db
echo "--- facebook (should be 0)"
sudo docker exec local-dns-server-10.9.0.53 grep -c facebook /var/cache/bind/dump.db
wait
EOF

for s in 01_env 02_baseline 03_task1 04_task2 05_task3 06_task4 07_task5; do
  shot $s
  echo "shot $s done"
done

pkill -f "L13SHOT" 2>/dev/null
pkill -f spoof_dns_task 2>/dev/null
ls -l $SHOTS
