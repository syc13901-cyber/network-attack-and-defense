#!/bin/bash
D="sudo -S"
c() { printf 'dees\n' | $D docker exec "$@" 2>&1; }
cd /home/seed/lab13/remote/volumes || exit 1
c local-dns-server-10.9.0.53 pkill tcpdump 2>/dev/null
c local-dns-server-10.9.0.53 rndc flush
c user-10.9.0.5 dig example.com NS +short > /dev/null
printf 'dees\n' | $D docker exec -d local-dns-server-10.9.0.53 tcpdump -i eth0 -n -c 400 -w /tmp/pair.pcap 'udp port 33333'
sleep 1
printf 'dees\n' | $D docker exec -d -w /volumes seed-attacker timeout 3 ./attack $(ip -br addr | awk '/10\.9\.0\.1\//{print $1; exit}')
sleep 4
c local-dns-server-10.9.0.53 pkill -INT tcpdump
sleep 1
echo "=== ???BIND ???? 3 ?"
c local-dns-server-10.9.0.53 tcpdump -r /tmp/pair.pcap -nn 2>&1 | grep "33333 > " | head -3
echo "=== ?????? DNS ???? 3 ?"
c local-dns-server-10.9.0.53 tcpdump -r /tmp/pair.pcap -nn 2>&1 | grep "> 10.9.0.53.33333" | head -3
echo "=== ???? DNS ??-vv ? id/qname?"
c local-dns-server-10.9.0.53 tcpdump -r /tmp/pair.pcap -nn -vv 2>&1 | grep "> 10.9.0.53.33333" | head -3
echo "=== DONE"