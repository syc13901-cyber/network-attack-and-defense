# 通用实验环境说明

本仓库的实验来自 **网络攻防技术（314006040）** 课程，主要基于 SEED Labs 的实验环境。不同实验使用的虚拟机/靶场如下。

## 1. SEED Ubuntu 20.04 虚拟机

用于：lab03、lab04、lab05、lab07、lab08、lab11、lab12。

- 虚拟机镜像：SEED Ubuntu 20.04（x86_64），登录用户 `seed`，默认口令 `dees`。
- 预装工具：`gcc`、`make`、`nasm`、`python3`、`scapy`、`docker`、`docker-compose`、`tcpdump`、`wireshark`、`nmap` 等。
- Docker 别名（SEED 镜像自带）：
  - `dcbuild`：构建当前目录的容器镜像
  - `dcup`：启动容器（前台运行）
  - `dcdown`：停止容器
  - `dockps`：列出容器
  - `docksh <id>`：进入容器
- 实验网络：Docker 在 VM 内部创建 `10.9.0.0/24` 网络，攻击机通常是宿主机在网桥上的 `10.9.0.1`，受害者/客户端为 `10.9.0.5`–`10.9.0.8`。该网络与宿主机所在局域网隔离。

### 常见问题：`10.9.0.0` 网段冲突

如果 `dcup` 报 `Address already in use`，通常是旧实验的容器或 Docker 网络仍占用该网段。处理顺序：

```bash
dcdown
docker rm -f $(docker ps -aq)
docker network ls | grep 10.9.0
docker network rm <旧网络名>
dcup
```

容器重建后，IP 与容器 ID 可能变化，需要重新用 `dockps` / `ip addr` 记录。

## 2. Kali + Windows 7 虚拟机（lab10）

用于：lab10 永恒之蓝。

- 攻击机：Kali Linux 2026.3，IP `192.168.141.137`。
- 靶机：Windows 7 SP1 x64 旗舰版，未安装 MS17-010 补丁，IP `192.168.141.138`。
- 网络：VMware Workstation NAT（VMnet8，`192.168.141.0/24`），两台虚拟机在同一虚拟子网，靶机防火墙关闭。
- 工具：Kali 自带 `nmap`、`msfconsole`。

> 靶机是专门用于实验的 disposable VM，不包含真实个人数据，也不接入生产网络。

## 3. Windows 本地隔离靶场（lab06）

用于：lab06 文件上传与 WebShell。

- 系统：Windows 11 宿主机。
- 中间件：Apache 2.2.25（Win32）+ PHP 5.2.17，phpStudy 2014 整合包，`mod_php` 方式。
- 靶场：upload-labs v0.1，部署在 `http://localhost/`，上传目录为 `WWW\upload\`。
- 代理/抓包：Burp Suite Pro 2025.9.5，监听 `127.0.0.1:8080`。
- 该靶场只监听本机回环，未对局域网或互联网开放；实验结束后靶场文件已清理。

## 4. Windows 11 + Ubuntu 20.04（lab02）

用于：lab02 端口扫描。

- 宿主机：Windows 11（25H2，Build 26200），Python 3.13，Scapy 2.7.0，Npcap 1.88（WinPcap API 兼容模式），Nmap 7.991。
- 虚拟机：Ubuntu 20.04（VMware Workstation 17.5.2，2 vCPU / 8 GB，NAT），Python 3.8，Scapy，Nmap。
- 扫描目标仅为 `127.0.0.1` 本机回环地址；开放/关闭端口用 `python -m http.server 8000` 的启停构造。
- 抓包网卡：Windows `\Device\NPF_Loopback`；Ubuntu `lo`。

## 5. 安全边界

- 所有攻击机、靶机、容器均由本人搭建，实验结束后可随时回滚/删除。
- 实验过程中使用的 IP、端口、主机名、账号均为实验环境专用，不对应任何生产系统。
- 未对课程范围之外的网站、主机或网络进行扫描或攻击。
- 实验报告中出现的截图仅用于证明实验结果，未包含真实个人隐私数据。
