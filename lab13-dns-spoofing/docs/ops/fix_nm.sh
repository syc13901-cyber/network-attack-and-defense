#!/bin/bash
# 诊断 + 修复 NetworkManager 的"全局断网"状态
PW='dees'

echo "=== A. nmcli networking（全局开关）"
nmcli networking 2>&1
echo "=== B. nmcli general status"
nmcli general status 2>&1
echo "=== C. NetworkManager.state"
printf '%s\n' "$PW" | sudo -S cat /var/lib/NetworkManager/NetworkManager.state 2>&1 | grep -v '^\[sudo\]'
echo "=== D. 现有连接配置"
nmcli connection show 2>&1
echo "=== E. 设备状态"
nmcli device status 2>&1

echo "=== F. 尝试把全局网络打开"
printf '%s\n' "$PW" | sudo -S nmcli networking on 2>&1 | grep -v '^\[sudo\]'
sleep 6
echo "--- 打开后的 device status"
nmcli device status 2>&1
echo "--- 打开后的地址"
ip -br addr
echo "--- 打开后的路由"
ip route

echo "=== G. 如果没有自动连接，创建一个 DHCP 配置"
IFS=$'\n'
if ! nmcli -t -f DEVICE,STATE device status | grep -q '^ens33:connected'; then
  printf '%s\n' "$PW" | sudo -S nmcli connection add type ethernet ifname ens33 con-name lab13-ens33 ipv4.method auto 2>&1 | grep -v '^\[sudo\]'
  printf '%s\n' "$PW" | sudo -S nmcli connection up lab13-ens33 2>&1 | grep -v '^\[sudo\]'
  sleep 6
fi
echo "--- 最终地址"
ip -br addr
echo "--- 最终路由"
ip route
echo "=== H. 重启后能否自动生效（看连接是否 autoconnect）"
nmcli -f NAME,UUID,TYPE,DEVICE,AUTOCONNECT connection show 2>&1
echo "=== DONE"
