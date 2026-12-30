#!/bin/bash
D="sudo -S"
run() { printf 'dees\n' | $D docker exec user-10.9.0.5 "$@" 2>&1; }
echo "=== 1. dig www.example.com???? DNS?"
run dig www.example.com +short
echo "=== 2. dig ns.attacker32.com?????"
run dig ns.attacker32.com +short
echo "=== 3. dig @ns.attacker32.com www.example.com????????"
run dig @ns.attacker32.com www.example.com +short
echo "=== 4. ???????? IP ? CNAME?"
run dig www.example.com | sed -n '/ANSWER SECTION/,/^$/p'
echo "=== 5. ??"
run dig www.example.com | grep 'Query time'
echo "=== 6. ????"
printf 'dees\n' | $D docker ps --format '{{.Names}}  {{.Status}}' 2>&1
