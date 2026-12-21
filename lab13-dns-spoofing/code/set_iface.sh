#!/bin/bash
# 把本地实验 5 个脚本里的 IFACE 占位符换成真实的网桥接口名
# 用法：在 volumes/ 目录下执行  bash set_iface.sh
set -e

IFACE=$(ip -br addr | awk '/10\.9\.0\.1\//{print $1; exit}')

if [ -z "$IFACE" ]; then
    echo "[!] 没有找到 10.9.0.1 所在的网桥，请先确认容器已经 dcup 起来。"
    echo "    可以用 ip -br addr 自己看一眼。"
    exit 1
fi

echo "[+] 找到网桥接口: $IFACE"

for f in spoof_dns_task1.py spoof_dns_task2.py spoof_dns_task3.py \
         spoof_dns_task4.py spoof_dns_task5.py; do
    if [ -f "$f" ]; then
        sed -i "s/br-xxxxxxxxxxxx/$IFACE/" "$f"
        echo "    已写入 $f"
    else
        echo "    [!] 找不到 $f（请在本脚本所在目录执行）"
    fi
done

echo "[+] 完成。可以用下面的命令确认："
echo "    grep -n IFACE spoof_dns_task1.py"
