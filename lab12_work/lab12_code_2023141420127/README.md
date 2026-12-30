# TCP/IP 攻击实验代码说明

姓名:陈思妍  学号:2023141420127

| 文件 | 对应任务 | 说明 |
| --- | --- | --- |
| synflood.py | 任务 1.1 | 补全后的 Python SYN 泛洪程序(随机源 IP/端口/序号) |
| rst.py | 任务 2.3 | 手工构造的 RST 报文(参数取自抓包) |
| rst_auto.py | 任务 2.4 | 嗅探后立即发送 RST,避免序号过期 |
| hijack.py | 任务 3 | 嗅探后注入命令,验证 /tmp/id.txt |
| reverseshell.py | 任务 4 | 注入反向 shell,回连 10.9.0.1:9090 |

说明:C 版 `synflood.c` 由实验 Labsetup 的 `volumes/` 目录提供,未做修改,故不重复收录。

## 使用方法

所有脚本放在 Labsetup 的 `volumes/` 目录(容器内为 `/volumes`),在 seed-attacker 容器中运行
(host 模式,可嗅探容器间流量);也可在 VM 上用 `sudo python3` 运行。

```bash
# 0) 环境约定
#    attacker = 10.9.0.1
#    victim   = 10.9.0.5(受害 telnet 服务器)
#    user1    = 10.9.0.6,user2 = 10.9.0.7(客户端)
#    容器内 seed 帐户口令 dees

# 1) SYN 泛洪
# victim:
sysctl -w net.ipv4.tcp_syncookies=0
sysctl -w net.ipv4.tcp_max_syn_backlog=80
ip tcp_metrics flush
# attacker(可开多个实例):
python3 /volumes/synflood.py

# 2) RST(先建立 user2 -> victim 的 telnet 会话)
python3 /volumes/rst_auto.py     # 看到 listening 后在 telnet 里按回车

# 3) 会话劫持
python3 /volumes/hijack.py       # 在 victim 上查看 /tmp/id.txt

# 4) 反向 shell
# attacker:
nc -lnv 9090
# 另一个终端:
python3 /volumes/reverseshell.py # 在 telnet 里按回车
```

## 注意事项

1. 每次测试前确认 victim 上只有一条 telnet 会话:
   `ss -H -tn state established '( sport = :23 )'`,多余会话用 Ctrl-] quit 或 kill 掉对应 telnetd PID。
2. 抓包/注入类脚本要在 `listening on ...` 出现后,到 **telnet 窗口**按回车触发;只敲字符不回车时,
   行模式不会发送数据。
3. RST/劫持的 seq 必须是"服务器期望的下一个字节";抓包与发送之间不要隔太久,否则序号会前进。
4. 做完 SYN 泛洪后记得 `pkill -f synflood.py`,否则会干扰后面的抓包和注入。
