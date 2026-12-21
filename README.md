# Network Attack and Defense (网络攻防)

课程 **网络攻防技术（314006040）** 的实验代码与实验说明整理。

本仓库按课程实验完成顺序收录了 12 个实验，内容覆盖信息收集、端口扫描、密码学攻击、Web 注入、XSS、文件上传与 WebShell、缓冲区溢出、Shellcode 编写、SMB 远程代码执行、竞态条件提权、TCP/IP 协议攻击和 DNS 欺骗。每个实验目录下都有独立的 `README.md`，说明实验目标、环境、步骤、关键代码与结果。

> **安全声明**：本仓库中的攻击代码、Payload 与操作步骤仅用于课程学习、防御研究和授权测试。所有攻击实验均在本人搭建的**隔离虚拟机或本地隔离靶场**中完成，未对任何未授权的第三方系统、网站或网络发起扫描、攻击或数据获取。请勿将相关技术用于违法用途。

---

## 实验一览

| # | 实验 | 主题 | 关键技术 | 环境 | 目录 |
|---|------|------|----------|------|------|
| 01 | 子域名收集 | 被动信息收集 | Bing/Baidu `site:` 查询、HTML 解析、域名校验、去重排序 | Windows + Python | [`lab01-subdomain-collection`](lab01-subdomain-collection/) |
| 02 | 端口扫描 | TCP 扫描原理 | Scapy SYN/FIN/Xmas/NULL 扫描、Nmap 对照 | Windows 11 + Ubuntu 20.04 VM | [`lab02-port-scanning`](lab02-port-scanning/) |
| 03 | MD5 碰撞 | 密码学哈希攻击 | `md5collgen`、碰撞块注入、相同 MD5 不同行为 | SEED Ubuntu 20.04 VM | [`lab03-md5-collision`](lab03-md5-collision/) |
| 04 | SQL 注入 | Web 注入 | 登录绕过、UPDATE 注入、多语句限制、Prepared Statement | SEED Ubuntu 20.04 VM + Docker | [`lab04-sql-injection`](lab04-sql-injection/) |
| 05 | XSS 攻击 | 跨站脚本 | Elgg 靶场、Cookie 窃取、Samy 蠕虫、CSP | SEED Ubuntu 20.04 VM + Docker | [`lab05-xss-attack`](lab05-xss-attack/) |
| 06 | 文件上传与 WebShell | 上传漏洞 | upload-labs 七关、MIME/扩展名/`.htaccess` 绕过、PHP WebShell | Windows + phpStudy 本地靶场 | [`lab06-file-upload-webshell`](lab06-file-upload-webshell/) |
| 07 | 缓冲区溢出 | 栈溢出利用 | L1–L4、返回地址覆盖、NOP sled、ASLR 暴力破解、StackGuard/NX | SEED Ubuntu 20.04 VM + Docker | [`lab07-buffer-overflow`](lab07-buffer-overflow/) |
| 08 | Shellcode 编写 | 汇编与 Shellcode | 无 `0x00` 编码、栈寻址、`call`/`pop` 寻址、32/64 位 `execve` | SEED Ubuntu 20.04 VM | [`lab08-shellcode`](lab08-shellcode/) |
| 10 | 永恒之蓝 | SMB 远程代码执行 | MS17-010、Nmap NSE、Metasploit、Meterpreter | Kali VM + Windows 7 VM | [`lab10-eternalblue`](lab10-eternalblue/) |
| 11 | 竞态条件 | TOCTOU 提权 | `access()`/`fopen()` 时间窗口、符号链接、`renameat2`、`protected_symlinks` | SEED Ubuntu 20.04 VM | [`lab11-race-condition`](lab11-race-condition/) |
| 12 | TCP/IP 攻击 | 协议攻击 | SYN 泛洪、SYN cookie、TCP RST、会话劫持、反向 Shell | SEED Ubuntu 20.04 VM + Docker | [`lab12-tcp-ip-attacks`](lab12-tcp-ip-attacks/) |
| 13 | DNS 欺骗 | DNS 缓存投毒/伪造应答 | 本地 DNS 欺骗、Kaminsky 攻击、referral 应答、Bailiwick、Scapy/raw socket | SEED Ubuntu 20.04 VM + Docker | [`lab13-dns-spoofing`](lab13-dns-spoofing/) |

> 课程实验编号中 **lab09 没有留下提交物**，因此仓库中不包含该编号；其余编号与课程实验序号一致。

---

## 仓库结构

```text
network-attack-and-defense/
├── README.md                 # 本文件：总览、实验索引、安全声明
├── LICENSE                   # 原创代码：MIT License
├── NOTICE.md                 # 第三方资料（SEED Labs、课程讲义）版权说明
├── SECURITY.md               # 负责任使用与漏洞报告说明
├── .gitignore
├── .gitattributes
├── docs/
│   ├── README.md             # 官方实验手册索引与来源
│   └── environment.md        # 通用虚拟机/靶场环境说明
├── lab01-subdomain-collection/
│   ├── README.md
│   └── docs/assignment.md
├── lab02-port-scanning/
│   ├── README.md
│   ├── code/                 # Scapy 扫描脚本
│   └── docs/assignment.md
├── ...
└── lab12-tcp-ip-attacks/
    ├── README.md
    ├── code/                 # Scapy 攻击脚本
    └── docs/                 # 官方手册、课程要求、环境包、逐步指南
```

每个实验目录的通用约定：

- `README.md`：实验说明（目标、环境、步骤、结果、防御思考）。
- `code/`：本人编写或补全的代码；官方提供的环境包放在 `docs/` 或 `docs/setup/`。
- `docs/`：课程下发的实验要求、SEED 官方实验手册、逐步操作指南等参考资料。

---

## 实验环境

所有需要攻击机/靶机的实验都在**隔离的虚拟机或本地回环靶场**中完成：

- **SEED Ubuntu 20.04 VM**（x86）：用于 lab03、lab04、lab05、lab07、lab08、lab11、lab12。实验网络由 Docker 在 VM 内部搭建（如 `10.9.0.0/24`），不接触宿主机所在局域网。
- **Kali Linux VM + Windows 7 SP1 VM**：用于 lab10。两台虚拟机通过 VMware NAT（VMnet8）组成独立子网，靶机为未打 MS17-010 补丁的测试系统。
- **Windows 本地隔离靶场**：lab06 使用 phpStudy + upload-labs，仅监听 `localhost`，未对局域网或互联网开放。
- **Windows 11 宿主机 + Ubuntu 20.04 VM**：lab02 仅扫描 `127.0.0.1` 本机回环端口。

详细说明见 [`docs/environment.md`](docs/environment.md)。

---

## 关于实验报告

按提交要求，本仓库**不包含实验报告**（`labXX_doc_*.pdf/.docx`）。仓库只保留：

1. 本人编写的实验代码；
2. 课程下发的官方实验要求与 SEED 实验手册；
3. 为每个实验重新撰写的 `README.md`。

实验过程中的截图、报告排版文件与虚拟机磁盘镜像未纳入版本控制。

### 未纳入版本控制的其它文件

整理仓库时检查了工作区内的全部文件，以下内容**有意排除**：

| 文件/目录 | 原因 |
|-----------|------|
| `homework/labXX_doc_*`、`labXX_doc_*` | 实验报告，按要求不提交 |
| `实验-TCP攻击实验/pic/` | 报告用截图，属于报告素材 |
| `SEED-Ubuntu20.04/`、`ubuntu/`、`ubuntu.zip` | 虚拟机磁盘与配置，体积过大且含本机环境信息 |
| `网络攻防技术-第2版.pdf`、`黑客攻防技术宝典*.pdf` | 正式出版的教材，版权限制 |
| `i4Tools_*_Setup_x64.exe` | 与课程无关的安装包 |
| `burp-edge-profile/` | 浏览器配置与缓存，可能含 Cookie/历史记录 |
| `_build/` | 本地整理仓库时的临时解压/转换目录 |


---

## 官方资料与许可

- 原创代码与文档：**MIT License**，见 [`LICENSE`](LICENSE)。
- SEED Labs 官方实验手册：Copyright © Wenliang Du，采用 **CC BY-NC-SA 4.0** 许可，仅用于非商业教学目的。原文与许可见 <https://seedsecuritylabs.org/>。
- 课程下发的实验要求（`实验要求-*.docx`）：版权归课程授课教师/所在单位所有，仅作为个人学习资料归档，不得用于商业用途。

详见 [`NOTICE.md`](NOTICE.md) 与 [`docs/README.md`](docs/README.md)。

---

## 使用建议

- 先阅读对应实验目录的 `README.md` 和 `docs/` 中的官方手册，再运行代码。
- 需要 Docker 的实验请先准备对应的 `Labsetup.zip`，并在**独立目录**中解压、启动，避免与其它实验的 `10.9.0.0/24` 网络冲突。
- 所有脚本中的 IP、端口、容器 ID、返回地址都是实验时的实测值，换环境后需要重新获取。
- 攻击脚本仅限在本人搭建的隔离环境中运行。

---

## 免责声明

本仓库内容仅供网络安全课程学习与防御技术研究使用。使用者应遵守《中华人民共和国网络安全法》《中华人民共和国刑法》等法律法规，以及所在学校/单位的网络安全规定。任何未经授权对第三方系统进行扫描、攻击、入侵或数据获取的行为均与本仓库作者无关，由使用者自行承担全部法律责任。
