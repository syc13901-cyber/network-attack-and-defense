# 官方实验手册索引

本目录汇总各实验使用的官方资料与课程要求。所有文件均按实验目录归档，便于对照阅读。

## SEED Labs 官方手册（英文/中文）

| 实验 | 文件 | 说明 |
|------|------|------|
| 05 XSS | [`lab05-xss-attack/docs/Web_XSS_Elgg.pdf`](../lab05-xss-attack/docs/Web_XSS_Elgg.pdf) | SEED Cross-Site Scripting Attack Lab（Elgg 靶场） |
| 07 缓冲区溢出 | [`lab07-buffer-overflow/docs/Buffer_Overflow_Server.pdf`](../lab07-buffer-overflow/docs/Buffer_Overflow_Server.pdf) | SEED Buffer Overflow Server Lab（英文） |
| 07 缓冲区溢出 | [`lab07-buffer-overflow/docs/缓冲区溢出攻击实验.pdf`](../lab07-buffer-overflow/docs/缓冲区溢出攻击实验.pdf) | SEED 缓冲区溢出实验（中文） |
| 11 竞态条件 | [`lab11-race-condition/docs/Race_Condition_cn.pdf`](../lab11-race-condition/docs/Race_Condition_cn.pdf) | SEED 竞态条件漏洞实验（中文） |
| 12 TCP/IP 攻击 | [`lab12-tcp-ip-attacks/docs/TCP_Attacks.pdf`](../lab12-tcp-ip-attacks/docs/TCP_Attacks.pdf) | SEED TCP/IP Attack Lab（英文） |

## 课程下发的实验要求

| 实验 | 文件 |
|------|------|
| 07 缓冲区溢出 | [`lab07-buffer-overflow/docs/实验要求-7--缓冲区溢出攻击实验.docx`](../lab07-buffer-overflow/docs/实验要求-7--缓冲区溢出攻击实验.docx) |
| 08 Shellcode | [`lab08-shellcode/docs/实验要求-8-shellcode编写实验.docx`](../lab08-shellcode/docs/实验要求-8-shellcode编写实验.docx) |
| 10 永恒之蓝 | [`lab10-eternalblue/docs/实验10-永恒之蓝漏洞利用实验（msf）.docx`](../lab10-eternalblue/docs/实验10-永恒之蓝漏洞利用实验（msf）.docx) |
| 11 竞态条件 | [`lab11-race-condition/docs/实验要求-11-竞态条件漏洞实验.docx`](../lab11-race-condition/docs/实验要求-11-竞态条件漏洞实验.docx) |
| 12 TCP/IP 攻击 | [`lab12-tcp-ip-attacks/docs/实验要求-12-TCP攻击实验.docx`](../lab12-tcp-ip-attacks/docs/实验要求-12-TCP攻击实验.docx) |

> lab01–lab06 的课程要求未以独立文件形式保留，相关任务说明已整理在各实验目录的
> `docs/assignment.md` 或 `README.md` 中。

## 实验环境包

| 实验 | 文件 | 用途 |
|------|------|------|
| 04 SQL 注入 | [`lab04-sql-injection/code/Labsetup`](../lab04-sql-injection/code/Labsetup) | Docker 版 SEED SQL 注入环境（www + mysql） |
| 07 缓冲区溢出 | [`lab07-buffer-overflow/docs/setup/Labsetup.zip`](../lab07-buffer-overflow/docs/setup/Labsetup.zip) | x86 版四台漏洞服务器容器 |
| 07 缓冲区溢出 | [`lab07-buffer-overflow/docs/setup/Labsetup-arm.zip`](../lab07-buffer-overflow/docs/setup/Labsetup-arm.zip) | ARM/Apple Silicon 版（本实验未使用） |
| 11 竞态条件 | [`lab11-race-condition/docs/Labsetup.zip`](../lab11-race-condition/docs/Labsetup.zip) | 竞态条件实验环境 |
| 12 TCP/IP 攻击 | [`lab12-tcp-ip-attacks/docs/Labsetup.zip`](../lab12-tcp-ip-attacks/docs/Labsetup.zip) | attacker/victim/user1/user2 四容器环境 |

## 版权与许可

- SEED Labs 手册：Copyright © Wenliang Du，CC BY-NC-SA 4.0，仅限非商业教学使用。
- 课程实验要求：版权归授课教师/所在单位所有，仅作个人学习归档。
- 原始代码：MIT License。

详见仓库根目录的 [`NOTICE.md`](../NOTICE.md)。
