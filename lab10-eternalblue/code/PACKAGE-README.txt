实验10 永恒之蓝（MS17-010）代码/脚本包
学号：2023141420127
============================================================

本包内容：
  lab10_commands.sh  —— 实验完整操作命令脚本（按阶段组织，逐条注释参数含义）
  msf_config.txt     —— MSF 模块实际配置记录与 exploit 执行输出、后渗透操作输出
  说明.txt           —— 本文件

实验说明：
  本实验为工具操作类实验，无自编程序。本包提交整理后的操作命令脚本与
  MSF 配置记录；实验过程截图已随实验报告（Lab10_doc_学号_姓名.pdf）提交。

环境：
  攻击机 Kali Linux 2026.3  IP 192.168.141.137
  靶机   Windows 7 SP1 x64 IP 192.168.141.138（VMware NAT，VMnet8 192.168.141.0/24）

执行顺序：
  1. 靶机关防火墙、确认 IP（Windows 侧命令见脚本第一部分）
  2. Kali 上 nmap 扫描 445 端口并验证 MS17-010
  3. msfconsole 加载 ms17_010_eternalblue，配置 RHOSTS/LHOST 后 exploit
  4. Meterpreter 会话内完成 sysinfo/getuid/hashdump/screenshot 等后渗透操作

注意：所有操作仅限本人自建的隔离虚拟机环境，严禁用于未授权目标。
