#!/bin/bash
echo "=== nat ???"
sudo -n iptables -t nat -S 2>/dev/null | head -30
echo "=== mangle ?????? TPROXY/?????"
sudo -n iptables -t mangle -S 2>/dev/null | head -20
echo "=== ??? conntrack ????"
sudo -n conntrack -L 2>/dev/null | grep "33333" | head -5
echo "=== rp_filter ??"
sysctl net.ipv4.conf.all.rp_filter net.ipv4.conf.br-91c1b7005d93.rp_filter 2>/dev/null
echo "=== DONE"