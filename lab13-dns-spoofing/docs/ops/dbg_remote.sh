#!/bin/bash
D="sudo -S"
c() { printf 'dees\n' | $D docker exec "$@" 2>&1; }

echo "=== 攻击程序在前台跑 3 秒，同时抓包"
c local-dns-server-10.9.0.53 pkill tcpdump
printf 'dees\n' | $D docker exec -d local-dns-server-10.9.0.53 tcpdump -i eth0 -n -s0 -w /tmp/cap2.pcap 'udp port 53'
sleep 1
printf 'dees\n' | $D docker exec -w /volumes seed-attacker timeout 3 ./attack > /tmp/atk.out 2>&1
sleep 1
c local-dns-server-10.9.0.53 pkill -INT tcpdump
sleep 1

echo "=== 攻击程序输出前 5 行"
head -5 /tmp/atk.out

echo "=== 抓到的包（前 40 条）"
c local-dns-server-10.9.0.53 tcpdump -r /tmp/cap2.pcap -nn 2>&1 | head -40

echo "=== 统计"
c local-dns-server-10.9.0.53 tcpdump -r /tmp/cap2.pcap -nn 2>&1 | awk '{print $3" -> "$5}' | sort | uniq -c | sort -rn | head -10
echo "=== DONE"
