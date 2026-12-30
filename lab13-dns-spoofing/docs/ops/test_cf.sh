#!/bin/bash
echo "=== www.example.com 的 CNAME 目标"
timeout 10 dig @199.43.133.53 www.example.com A +short 2>&1

echo "=== cdn.cloudflare.net 的 NS 及胶水 IP"
timeout 10 dig @192.5.6.30 cdn.cloudflare.net NS +noall +answer +additional 2>&1

echo "=== 直接问 Cloudflare NS 要 A 记录（看能不能通）"
timeout 10 dig +short cdn.cloudflare.net NS 2>&1 | head -4

echo "=== 用 ISP 递归解析器看最终 A"
timeout 8 dig @223.5.5.5 www.example.com A +short 2>&1

echo "=== 完整递归（本机解析器，含 TUN）"
timeout 8 dig www.example.com A 2>&1 | grep -E 'status:|ANSWER SECTION' -A4 | head -10

echo "=== DONE"
