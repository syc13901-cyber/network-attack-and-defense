#!/bin/bash
echo "=== 1. VM 自身解析器（走 vmnat，仍可能是 fake-ip，不影响实验）"
timeout 6 dig www.example.com +short 2>&1

echo "=== 2. 直接问 example.com 权威服务器（这条才是实验真正的路径）"
timeout 10 dig @199.43.133.53 www.example.com +short 2>&1
echo "--- 完整应答头"
timeout 10 dig @199.43.133.53 www.example.com 2>&1 | sed -n '1,14p'

echo "=== 3. 根服务器查询（BIND 冷缓存时的第一跳）"
timeout 10 dig @198.41.0.4 com. NS +short 2>&1 | head -4

echo "=== 4. TCP 方式"
timeout 10 dig +tcp @199.43.133.53 www.example.com +short 2>&1

echo "=== 5. 耗时对比（真实往返应该是几十毫秒）"
timeout 10 dig @199.43.133.53 www.example.com 2>&1 | grep -i 'Query time'

echo "=== DONE"
