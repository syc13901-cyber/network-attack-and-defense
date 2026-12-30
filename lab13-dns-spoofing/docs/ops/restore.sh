#!/bin/bash
D="sudo -S"
c() { printf 'dees\n' | $D docker exec "$@" 2>&1; }
c seed-attacker pkill -f attack
c seed-attacker pkill -f spoof_dns_task
cd /home/seed/lab13/remote && printf 'dees\n' | $D docker-compose down > /tmp/back.log 2>&1
cd /home/seed/lab13/local  && printf 'dees\n' | $D docker-compose up -d >> /tmp/back.log 2>&1
sleep 8
printf 'dees\n' | $D docker ps --format '{{.Names}}  {{.Status}}' 2>&1
echo "=== ??"
c user-10.9.0.5 dig www.example.com +short
c user-10.9.0.5 dig ns.attacker32.com +short
c user-10.9.0.5 dig @ns.attacker32.com www.example.com +short
echo "=== Task2 ??"
IFACE=$(ip -br addr | awk '/10\.9\.0\.1\//{print $1; exit}')
sed -i "s/br-[0-9a-f]\{12\}/$IFACE/" /home/seed/lab13/local/volumes/spoof_dns_task*.py 2>/dev/null
sed -i "s/br-xxxxxxxxxxxx/$IFACE/" /home/seed/lab13/local/volumes/spoof_dns_task*.py
c local-dns-server-10.9.0.53 rndc flush
printf 'dees\n' | $D docker exec -d seed-attacker python3 /volumes/spoof_dns_task2.py
sleep 2
c user-10.9.0.5 dig www.example.com +short
c local-dns-server-10.9.0.53 rndc dumpdb -cache
c local-dns-server-10.9.0.53 grep -c "1.2.3.4" /var/cache/bind/dump.db
c seed-attacker pkill -f spoof_dns_task2
echo "=== DONE"