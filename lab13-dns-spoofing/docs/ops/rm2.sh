#!/bin/bash
D="sudo -S"
c() { printf 'dees\n' | $D docker exec "$@" 2>&1; }
c seed-attacker pkill -f attack 2>/dev/null
cd /home/seed/lab13/local && printf 'dees\n' | $D docker-compose down >> /tmp/sw.log 2>&1
cd /home/seed/lab13/remote && printf 'dees\n' | $D docker-compose up -d >> /tmp/sw.log 2>&1
sleep 8
echo "=== containers"
printf 'dees\n' | $D docker ps --format '{{.Names}}  {{.Status}}' 2>&1
echo "=== baseline"
c user-10.9.0.5 dig www.example.com +short
echo "=== BIND ????? NS"
printf 'dees\n' | $D docker exec -d local-dns-server-10.9.0.53 tcpdump -i eth0 -n -s0 -w /tmp/q.pcap 'udp and src port 33333'
sleep 1
c local-dns-server-10.9.0.53 rndc flush
c user-10.9.0.5 dig www.example.com +short
sleep 2
c local-dns-server-10.9.0.53 pkill -INT tcpdump
sleep 1
c local-dns-server-10.9.0.53 tcpdump -r /tmp/q.pcap -nn 2>&1 | awk '{print $5}' | sort | uniq -c | sort -rn | head -6