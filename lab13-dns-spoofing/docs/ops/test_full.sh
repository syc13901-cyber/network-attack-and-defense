#!/bin/bash
echo "=== 1. 直接问 Cloudflare NS（CNAME 的最后一跳）"
timeout 10 dig @108.162.198.250 www.example.com.cdn.cloudflare.net A +short 2>&1

echo "=== 2. 完整递归链（模拟 BIND 冷缓存）"
timeout 30 dig +trace www.example.com A +time=5 +tries=2 2>&1 | grep -E 'IN\s+(NS|A|CNAME)' | tail -12

echo "=== 3. 各跳耗时"
for s in 198.41.0.4 192.5.6.30 199.43.133.53 108.162.198.250; do
  t=$(timeout 10 dig @$s . NS +time=5 2>&1 | grep 'Query time' | awk '{print $4}')
  printf '%-18s %s ms\n' "$s" "$t"
done

echo "=== 4. 现在的本机解析（仍是 TUN，仅作对照）"
timeout 6 dig www.example.com A +short 2>&1

echo "=== DONE"
