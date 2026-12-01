# Lab 02 — TCP Port Scanning (端口扫描)

> 课程实验 02 · TCP 扫描原理与 Scapy 编程
> 环境：Windows 11 宿主机 + Ubuntu 20.04 虚拟机；仅扫描 `127.0.0.1` 本机回环地址。

## 实验目标

- 理解 TCP 首部标志位与端口状态判定之间的关系；
- 用 Scapy 手工构造 SYN、FIN、Xmas、NULL 四类扫描报文；
- 在同一台机器上构造“同一端口、开/停服务”的对照实验；
- 用 Nmap 的对应扫描方式做交叉验证，分析不同操作系统协议栈的差异。

## 实验环境

| 项目 | Windows 宿主机 | Ubuntu 虚拟机 |
|------|----------------|----------------|
| 操作系统 | Windows 11（25H2，Build 26200） | Ubuntu 20.04 |
| Python | 3.13.14 | 3.8 |
| Scapy | 2.7.0 | apt/pip 安装版本 |
| Npcap | 1.88（WinPcap API 兼容） | — |
| Nmap | 7.991 | apt 版本 |
| 抓包网卡 | `\Device\NPF_Loopback` | `lo` |
| 权限 | 管理员 PowerShell | `sudo` |

测试端口构造：

```bash
# 开放端口
python -m http.server 8000

# 关闭端口：Ctrl+C 停止上面的服务，再扫描同一端口
```

这样“开放”和“关闭”除监听进程外没有其它差异，排除了端口号、源端口等变量。

## 四类扫描原理

| 扫描类型 | 发送标志位 | Scapy 写法 | 开放端口 | 关闭端口 | 能否确定开放 |
|----------|------------|------------|----------|----------|--------------|
| SYN | SYN | `flags="S"` | SYN+ACK → Open | RST+ACK → Closed | 能 |
| FIN | FIN | `flags="F"` | 无响应 → Open\|Filtered | RST+ACK → Closed | 不能 |
| Xmas | FIN+PSH+URG | `flags="FPU"` | 无响应 → Open\|Filtered | RST+ACK → Closed | 不能 |
| NULL | 全 0 | `flags=""` | 无响应 → Open\|Filtered | RST+ACK → Closed | 不能 |

关键点：

- SYN 扫描收到 SYN+ACK 后主动发 RST，不完成三次握手，因此叫“半开扫描”；
- FIN/Xmas/NULL 依赖 RFC 793 对 CLOSED 状态回 RST 的规则；“无响应”既可能是开放，也可能是被防火墙静默丢弃，所以只能给出 `Open|Filtered`；
- Scapy 的 `TCP()` 默认 `flags="S"`。写 NULL 扫描时必须显式写 `flags=""`，否则会静默发出 SYN，结果完全错误。

## 关键文件

| 文件 | 说明 |
|------|------|
| [`code/01-S.py`](code/01-S.py) | TCP SYN 半开扫描；自动识别 Windows / WSL / Linux，处理回环网卡与 L3RawSocket |
| [`code/02-F.py`](code/02-F.py) | TCP FIN 扫描；学生补全 `build_fin_packet()` 的标志位 |
| [`docs/assignment.md`](docs/assignment.md) | 课程作业题目与验收要点 |

> 说明：实验报告中对 Xmas 扫描（`03-X.py`）与 NULL 扫描（`04-N.py`）有原理分析和 Nmap 对照，但这两个脚本没有随课程代码包提交，仓库中只保留实际提交的 `01-S.py` 与 `02-F.py`。

运行示例：

```bash
# Linux / WSL
sudo python3 01-S.py
sudo python3 02-F.py

# Windows（管理员 PowerShell，需 Npcap）
python 01-S.py
python 02-F.py
```

脚本默认扫描 `127.0.0.1:8000`，先启动 `python -m http.server 8000` 构造开放端口，停止服务后扫描同一端口构造关闭端口。

## 实验结果

### SYN 扫描

Scapy 与 Nmap 结论一致：

- `8000` 开放：收到 SYN+ACK，判定 Open；
- `8001` 关闭：收到 RST+ACK，判定 Closed。

### FIN 扫描：操作系统差异

同一份 `02-F.py`、同一个目标端口，在两个系统上得到不同结论：

| 目标 | Windows 11 宿主机 | Ubuntu 20.04 虚拟机 | 符合 RFC 793 的是 |
|------|-------------------|---------------------|-------------------|
| `8000`（开放） | RST+ACK → Closed | 无响应 → Open\|Filtered | Linux |
| `8001`（关闭） | RST+ACK → Closed | RST+ACK → Closed | 两者一致 |

原因：Windows 协议栈对 FIN 探测无论端口开闭都回 RST，不遵循 RFC 793；Linux 只对关闭端口回 RST。

### 观察与教训

1. **扫描结果不是“端口开没开”的客观事实**，而是目标协议栈对特制报文的一次侧写。同一个端口在 Windows 上被判 Closed，在 Linux 上被判 Open|Filtered。
2. **“无响应”比“有响应”更难解释**：可能是端口开放、被防火墙静默丢弃，或探测包根本没送到。实验中通过停掉 `http.server` 再扫一次得到 RST，反证了此前的“沉默”是真实 RFC 行为，而不是抓包失败。
3. **两个工具一致也可能一起错**：Windows 上 Scapy 与 Nmap 都判 Closed，但它们共享同一个不遵循 RFC 的协议栈前提。
4. **默认值陷阱**：Scapy `TCP()` 默认 `flags="S"`，写 NULL 扫描时容易误发 SYN。

## 防御与思考

- 对边界设备使用状态化检测，识别异常的 FIN/Xmas/NULL 组合；
- 对关键主机限制不必要的端口暴露，使用默认拒绝的防火墙策略；
- 端口扫描难以完全阻止，但可以通过 IDS/IPS、流量基线、失败连接告警提高发现概率；
- 扫描行为应严格限制在授权范围内。本实验只扫描本机回环地址。

## 安全说明

本实验仅在 Windows 宿主机与 Ubuntu 虚拟机的 `127.0.0.1` 上进行，未扫描任何外部主机或局域网设备。
