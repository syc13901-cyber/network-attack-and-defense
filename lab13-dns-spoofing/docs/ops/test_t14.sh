#!/bin/bash
D="sudo -S"
c() { printf 'dees\n' | $D docker exec "$@" 2>&1; }
d() { printf 'dees\n' | $D docker exec -d "$@" 2>&1; }
c seed-attacker pkill -f spoof_dns_task || true

echo "=== Task1：直接骗用户机"
c local-dns-server-10.9.0.53 rndc flush
d seed-attacker python3 /volumes/spoof_dns_task1.py
sleep 2
echo "--- dig（应 1.2.3.4，flags 有 aa、无 ra，0ms）"
c user-10.9.0.5 dig www.example.com | grep -E 'flags:|ANSWER SECTION|IN\s+A|Query time' -A1 | head -10
echo "--- 缓存应为空（Task1 不投毒）"
c local-dns-server-10.9.0.53 rndc dumpdb -cache
c local-dns-server-10.9.0.53 grep -c "1.2.3.4" /var/cache/bind/dump.db
c seed-attacker pkill -f spoof_dns_task1 || true

echo ""
echo "=== Task4：example.com + google.com 两条 NS"
c local-dns-server-10.9.0.53 rndc flush
d seed-attacker python3 /volumes/spoof_dns_task4.py
sleep 2
c user-10.9.0.5 dig www.example.com +short
sleep 1
c local-dns-server-10.9.0.53 rndc dumpdb -cache
echo "--- attacker32 命中数"
c local-dns-server-10.9.0.53 grep -c "attacker32" /var/cache/bind/dump.db
echo "--- google 命中数（应为 0）"
c local-dns-server-10.9.0.53 grep -c "google" /var/cache/bind/dump.db

echo ""
echo "=== TTL 实测（重新投毒后看完整应答）"
c local-dns-server-10.9.0.53 rndc flush
d seed-attacker python3 /volumes/spoof_dns_task2.py
sleep 2
c user-10.9.0.5 dig www.example.com | sed -n '/ANSWER SECTION/,/^$/p'
c user-10.9.0.5 dig www.example.com | grep 'Query time'
c seed-attacker pkill -f spoof_dns_task || true
echo "=== DONE"
