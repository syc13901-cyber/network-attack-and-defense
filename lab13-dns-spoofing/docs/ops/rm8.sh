#!/bin/bash
D="sudo -S"
c() { printf 'dees\n' | $D docker exec "$@" 2>&1; }
c seed-attacker pkill -f attack 2>/dev/null
c seed-attacker pkill -f spoof_dns 2>/dev/null
IFACE=$(ip -br addr | awk '/10\.9\.0\.1\//{print $1; exit}')
echo "current IFACE=$IFACE"
sed -i "s/br-[0-9a-f]\{12\}/$IFACE/" /home/seed/lab13/remote/volumes/spoof_dns_task3.py
grep -h IFACE /home/seed/lab13/remote/volumes/spoof_dns_task3.py | head -1

c local-dns-server-10.9.0.53 rndc flush
c user-10.9.0.5 dig example.com NS +short
printf 'dees\n' | $D docker exec -d seed-attacker python3 -u /volumes/spoof_dns_task3.py
sleep 3
echo "--- trigger random name"
c user-10.9.0.5 dig qwert.example.com +short
sleep 2
echo "--- trigger www"
c user-10.9.0.5 dig www.example.com +short
sleep 1
c local-dns-server-10.9.0.53 rndc dumpdb -cache
echo "--- attacker hits"
c local-dns-server-10.9.0.53 grep -c attacker /var/cache/bind/dump.db
c local-dns-server-10.9.0.53 grep -n attacker /var/cache/bind/dump.db | head -4
c seed-attacker pkill -f spoof_dns 2>/dev/null
echo "=== DONE"