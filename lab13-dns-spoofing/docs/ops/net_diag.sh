#!/bin/bash
# Lab13 网络诊断：只读，不改任何配置
echo "=== 1. netplan 文件"
ls -l /etc/netplan/ 2>&1
for f in /etc/netplan/*.yaml; do
  echo "--- $f"
  cat "$f" 2>&1
done

echo "=== 2. NetworkManager.conf"
cat /etc/NetworkManager/NetworkManager.conf 2>&1

echo "=== 3. /etc/network/interfaces"
cat /etc/network/interfaces 2>&1

echo "=== 4. 网络相关服务状态"
for s in NetworkManager systemd-networkd networking systemd-resolved; do
  printf '%-20s active=%-10s enabled=%s\n' "$s" "$(systemctl is-active $s 2>&1)" "$(systemctl is-enabled $s 2>&1)"
done

echo "=== 5. 接口与地址"
ip -br addr

echo "=== 6. 路由"
ip route

echo "=== 7. resolv.conf"
ls -l /etc/resolv.conf
cat /etc/resolv.conf

echo "=== 8. resolvectl"
resolvectl status 2>&1 | head -25

echo "=== 9. dhclient 进程"
ps -ef | grep -v grep | grep dhclient

echo "=== 10. 域名解析实测"
timeout 5 dig www.example.com +short 2>&1
timeout 5 dig @192.168.141.2 www.baidu.com +short 2>&1

echo "=== DONE"
