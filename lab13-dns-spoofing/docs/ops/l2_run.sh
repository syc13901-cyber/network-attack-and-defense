#!/bin/bash
D="sudo -S"
c() { printf 'dees\n' | $D docker exec "$@" 2>&1; }
c seed-attacker pkill -f attack 2>/dev/null
c seed-attacker pkill -f spoof_ 2>/dev/null
IFACE=$(ip -br addr | awk '/10\.9\.0\.1\//{print $1; exit}')
echo "IFACE=$IFACE"
c local-dns-server-10.9.0.53 rndc flush
c user-10.9.0.5 dig example.com NS +short > /dev/null
printf 'dees\n' | $D docker exec -d seed-attacker python3 -u /tmp/l2_test.py $IFACE
sleep 6
c user-10.9.0.5 dig qwert.example.com +short
sleep 3
c local-dns-server-10.9.0.53 rndc dumpdb -cache
echo "--- hits"
c local-dns-server-10.9.0.53 grep -c "ns.attacker32.com" /var/cache/bind/dump.db
c local-dns-server-10.9.0.53 grep -n "example.com.*NS" /var/cache/bind/dump.db | head -2
c seed-attacker pkill -f l2_test 2>/dev/null
echo "=== DONE"