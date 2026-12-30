#!/bin/bash
echo "=== A. 逐个根服务器（能不能问到 com. 的 NS）"
for r in 198.41.0.4 199.9.14.201 192.33.4.12 192.5.5.241 193.0.14.129 202.12.27.33; do
  printf '%-16s ' "$r"
  timeout 6 dig @$r com. NS +short 2>&1 | head -1
  echo "  (exit=$?)"
done

echo "=== B. .com 顶级域服务器"
printf '%-16s ' "192.5.6.30"
timeout 6 dig @192.5.6.30 example.com. NS +short 2>&1 | head -2

echo "=== C. example.com 权威服务器"
printf '%-16s ' "199.43.133.53"
timeout 6 dig @199.43.133.53 example.com. NS +short 2>&1 | head -4

echo "=== D. 完整递归链（+trace，模拟 BIND 的走法）"
timeout 25 dig +trace www.example.com 2>&1 | grep -E '^(\.|com\.|example\.com\.|www)' | head -20

echo "=== E. 真实 A 记录（Cloudflare 那边）"
timeout 8 dig @199.43.133.53 www.example.com A +short 2>&1
timeout 8 dig www.example.com A +short 2>&1 | head -3

echo "=== DONE"
