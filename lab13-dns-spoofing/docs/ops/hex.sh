#!/bin/bash
printf 'dees\n' | sudo -S docker exec local-dns-server-10.9.0.53 \
  tcpdump -r /tmp/cap3.pcap -nn -XX -c 4 'host 172.64.32.162' 2>&1 | head -50
echo "=== 对比：正常的那台"
printf 'dees\n' | sudo -S docker exec local-dns-server-10.9.0.53 \
  tcpdump -r /tmp/cap3.pcap -nn -XX -c 2 'host 173.245.58.162' 2>&1 | head -30
