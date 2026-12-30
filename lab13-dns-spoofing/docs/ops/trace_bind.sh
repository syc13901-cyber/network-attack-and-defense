#!/bin/bash
D="sudo -S"
c() { printf 'dees\n' | $D docker exec "$@" 2>&1; }

echo "=== 1. BIND 日志尾部"
c local-dns-server-10.9.0.53 tail -n 25 /var/log/syslog 2>/dev/null | tail -n 25

echo "=== 2. BIND 的配置里有没有 forwarders"
c local-dns-server-10.9.0.53 grep -n -i "forward" /etc/bind/named.conf /etc/bind/named.conf.options 2>/dev/null

echo "=== 3. 缓存里有什么"
c local-dns-server-10.9.0.53 rndc flush
c local-dns-server-10.9.0.53 rndc dumpdb -cache
c local-dns-server-10.9.0.53 grep -n "example.com" /var/cache/bind/dump.db | head -10

echo "=== 4. 抓包：BIND 出站查询"
c local-dns-server-10.9.0.53 pkill tcpdump
c -d local-dns-server-10.9.0.53 tcpdump -i eth0 -n -s0 -w /tmp/cap.pcap udp port 53
sleep 1
c user-10.9.0.5 dig www.example.com +short
sleep 2
c local-dns-server-10.9.0.53 pkill -INT tcpdump
sleep 1
c local-dns-server-10.9.0.53 tcpdump -r /tmp/cap.pcap -nn 2>&1 | head -20

echo "=== 5. 再查一次缓存"
c local-dns-server-10.9.0.53 rndc dumpdb -cache
c local-dns-server-10.9.0.53 grep -n -A2 "www.example.com" /var/cache/bind/dump.db | head -12
echo "=== DONE"
