# 实验 13：DNS 欺骗实验 · 逐步操作手册

> **适用环境**：你机器上的 SEED Ubuntu 20.04 虚拟机（VMware 里显示名为 `network_class`，
> 配置文件 `D:\forcollege\wlgfjs\ubuntu\Ubuntu 64 位 (2).vmx`，磁盘是
> `D:\forcollege\wlgfjs\SEED-Ubuntu20.04\SEED-Ubuntu20.04.vmdk`）。
>
> 本手册按 **「在哪台机器 → 输入什么 → 应该看到什么」** 三件事来写。所有命令都可以直接复制，
> 但**带 `br-xxxxxxxxxxxx` 的地方必须换成你机器上的真实网桥名**（第 1.4 节教你怎么查）。

---

## ★ 当前环境状态（2026-12-07 19:45，已替你验证）

| 项目 | 状态 |
|---|---|
| 虚拟机网络 | ✅ 已修复（根因：NetworkManager 全局被关，见 0.3.2） |
| 代理 TUN 的 DNS 劫持 | ✅ 已绕过（49 条 /32 路由，见 0.3.2） |
| 本地实验容器 | ✅ **5 个容器正在运行**，`~lab13/local` |
| 本地实验 5 个任务 | ✅ **全部实测通过**（基线、Task1~5 的现象与 SEED 文档一致，Task 5 见下方版本差异说明） |
| 截图 | ✅ 已生成 10 张（本地 7 + 远程 3），在 `pic/` 目录，真实运行、真实屏幕 |
| 远程实验 | ✅ **已打通**：应答必须是“推荐(referral)”格式（`ancount=0`、只带 Authority 的 NS、`aa=0`），二层注入还需自己算 IP/UDP 校验和；缓存出现 `example.com NS ns.attacker32.com` 即成功 |
| 交付物 | ✅ `homework\lab13_doc_2023141420127.pdf`（11 页 10 图）、`homework\Lab13_code_2023141420127.zip`（12 个文件） |

**现在你可以直接开始截图**：容器已经跑着，脚本里的网桥名已改成当前值 `br-b764eb10e38c`。
如果要重来一遍，从 1.3 节开始照做即可；容器重建后网桥名会变，重跑一次 `bash set_iface.sh`。

---

## 0 开实验之前：环境配置（约 30 分钟）

### 0.0 先搞清楚这次要做两个子实验

| 子实验 | 说明书 | 攻击者能否嗅探 | 目标 | 难度 |
|---|---|---|---|---|
| 本地 DNS 欺骗 | `DNS_Local.pdf` | 能（同一 LAN） | 本地 DNS 缓存 + 用户机 | 中 |
| 远程 DNS 攻击（Kaminsky） | `DNS_Remote.pdf` | **不能**，只能盲猜事务 ID | 本地 DNS 缓存 | 难 |

两个子实验各有一个 **Labsetup**（在 `DNS_Local_Files.zip`、`DNS_Remote_Files.zip` 里），
**不能混用**；而且两者都使用 `10.9.0.0/24` 网段，**同一时间只能启动一个**。

### 0.1 本次要交什么

| 项目 | 命名 | 内容 |
|---|---|---|
| 代码 | `Lab13_code_2023141420127.zip` | 你写的所有 `.py` / `.c` |
| 文档 | `Lab13_doc_2023141420127.pdf` | 实验报告（含截图 + 解释） |

评分：功能完成 60% + 代码规范 20% + 报告质量 20%。
**报告里只贴代码不作解释 = 不得分**，所以每个任务下面「报告怎么写」的要点一定要写进去。

建议的时间安排（照本手册一次做完大概 5~6 小时，可拆成两次）：

| 阶段 | 内容 | 预估 |
|---|---|---|
| 0 | 启动 VM、装好环境、把文件传进去 | 30 min |
| 1 | 本地 DNS 欺骗：5 个任务 + 截图 | 100 min |
| 2 | 远程 DNS 攻击：5 个任务 + 截图 | 120 min |
| 3 | 写报告、导出 PDF、打包 | 90 min |

### 0.2 启动虚拟机

1. 打开 VMware Workstation → **文件 → 打开** → 选
   `D:\forcollege\wlgfjs\ubuntu\Ubuntu 64 位 (2).vmx`。
2. 如果 VMware 问「此虚拟机可能已被移动或复制」→ 选 **「我已移动该虚拟机 (I Moved It)」**
   （避免换 MAC 地址）。
3. 开机，登录：用户名 `seed`，口令 `dees`。
4. 看到桌面后，按 `Ctrl+Alt+T` 打开终端——下文所有 **【VM】** 操作都在这个终端里做。

> ⚠️ 不要移动/重命名 `SEED-Ubuntu20.04.vmdk`，`.vmx` 里写的是绝对路径，挪了虚拟机就起不来。

### 0.3 五分钟自检（4 项，缺一不可）

**【VM】** 逐条执行：

```bash
# 1) 联网：必须能出去，本实验的 DNS 查询要走到真实互联网
ping -c 3 223.5.5.5
ping -c 3 www.baidu.com

# 2) Docker 是否装好并在运行
docker --version
docker-compose --version
sudo docker ps

# 3) SEED 的快捷别名是否存在
type dcbuild dcup dcdown dockps docksh

# 4) Scapy / gcc / Wireshark 是否可用
python3 -c "import scapy; print('scapy', scapy.__version__)"
gcc --version | head -1
which wireshark tcpdump
```

**预期结果**：

- `ping` 有 `3 packets transmitted, 3 received`；
- Docker 显示 `Docker version 20.10.x`、`docker-compose version 1.2x.x`，`docker ps` 输出表头不报错；
- `type` 每个别名都输出 `dcbuild is aliased to ...`（若某个不存在，直接用 `docker-compose build` 等原命令，本手册后续命令都同时给了原命令）；
- `scapy 2.4.x`，`gcc (Ubuntu ...) 9.x`，`/usr/bin/wireshark`、`/usr/bin/tcpdump` 都存在。

**出问题怎么办**：

```bash
# Docker 没启动
sudo systemctl start docker && sudo systemctl enable docker

# 每次都要 sudo 很烦（执行后注销重登，或直接 reboot）
sudo usermod -aG docker $USER

# Scapy 没装
sudo apt update && sudo apt install -y python3-scapy
```

> 🔴 **联网是本实验的硬前提**：本地实验中本地 DNS 服务器必须真的去问 `example.com` 的权威服务器，
> 远程实验里它也要走完整解析流程，我们才有「攻击窗口」。如果 `ping www.baidu.com` 不通，
> 先在 VMware「虚拟机 → 设置 → 网络适配器」里确认是 **NAT**，再重启 VM 的网卡：
> `sudo systemctl restart systemd-networkd`（或点桌面右上角网络图标重连）。

### 0.3.1 虚拟机连不上网怎么修（本机已确认的两个捣乱者）

**先说结论**：你这台主机上除了 VMware 的 NAT，还开着 **mihomo 的 TUN 模式**（网卡名 `Meta Tunnel`，
地址 198.18.0.1，默认路由 metric 0 抢在 Wi-Fi 前面）和 **Tailscale**（100.101.217.2）。
VM 的包从 `VMnet8 → vmnat.exe → 主机路由表` 出来后，被塞进了 TUN 隧道；
而且 TUN 的 **fake-IP**（DNS 返回 `198.18.x.x` 这种假地址）会污染本实验的**每一个** `dig` 结果 ——
所以这个实验期间必须关掉 TUN，这不是可选项。

#### 第一步：在 VM 里做 5 条判断（2 分钟）

**【VM】**：

```bash
ip -br addr                 # ① 有没有 192.168.141.x
ip route                    # ② 有没有 default via 192.168.141.2
ping -c 3 192.168.141.2     # ③ 网关通不通
ping -c 3 223.5.5.5         # ④ 出外网通不通（不走 DNS）
dig www.baidu.com +short    # ⑤ 域名解析出什么
```

对照下表定位：

| 现象 | 结论 | 跳到 |
|---|---|---|
| ① 只有 `ens33 DOWN` 或没有 IPv4 | 没拿到 DHCP 地址 | **A** |
| ② 没有 default 路由 | 路由缺失 | **A** |
| ③ 网关不通 | 宿主机 NAT/适配器问题 | **B** |
| ③ 通、④ 不通 | 宿主机 NAT 服务或代理 TUN | **B** |
| ④ 通、⑤ 解析失败 | 只是 DNS 问题 | **C** |
| ⑤ 返回 `198.18.x.x` | 代理 TUN 的 fake-IP 在劫持 | **D（必做）** |

#### A. 网卡 DOWN / 没有 IP / 没有路由

**先分清是"网卡没插上"还是"系统把它关了"**：

```bash
ip link show ens33
```

| 输出里看到的 | 含义 | 做哪一步 |
|---|---|---|
| `state DOWN` + `NO-CARRIER` | 虚拟机网卡没连接（VMware 侧断开） | **A-1** |
| `state DOWN`，没有 `NO-CARRIER` | 被系统/NetworkManager 关了 | **A-2** |
| `state UP` 但没有 IPv4 | 链路正常，只是没拿到地址 | **A-3** |

**A-1（VMware 侧把网卡接上）**

- 虚拟机**正在运行**：菜单栏 **虚拟机 → 可移动设备 → 网络适配器 → 连接**
  （勾上后，VM 里几秒内 `ip link` 就会变成 `state UP` + `LOWER_UP`）。
- 或者**关机后**改配置：虚拟机设置 → 硬件 → 网络适配器 → 勾选 **已连接** 和 **启动时连接**，
  模式选 **NAT** → 确定 → 开机。

**A-2（系统侧把网卡拉起来）**

```bash
sudo ip link set ens33 up
sleep 3
ip link show ens33          # 要变成 state UP, LOWER_UP
sudo nmcli device status    # ens33 应为 connected；是 unmanaged 就先 sudo nmcli device set ens33 managed yes
sudo nmcli device connect ens33
ip -br addr                 # 出现 192.168.141.13x/24 就成了
```

> 如果 `nmcli networking` 是 disabled（`nmcli networking` 查看），先 `sudo nmcli networking on`。

**A-3（链路正常但没地址）**

```bash
sudo netplan apply
sudo nmcli device status                 # ens33 应该是 connected
sudo nmcli device connect ens33
ip -br addr                              # 再看一次
```

还没有地址就强制重来一次 DHCP：

```bash
sudo dhclient -r ens33 2>/dev/null; sudo dhclient -v ens33
```

**预期**：最后能看到 `bound to 192.168.141.13x`，`ip -br addr` 出现 `192.168.141.13x/24`。

> 还是不行 → 说明宿主机根本没在发 DHCP，去做 **B** 的第 1 步。
> 另外确认 VMware「虚拟机 → 设置 → 网络适配器」里：**已连接**、**启动时连接** 都勾上，模式是 **NAT**。

#### B. 有 IP、网关通、但出不了外网

**B-1（管理员 PowerShell，宿主机）**：重启 VMware 的两个网络服务。
主机从有线换到 Wi-Fi 之后，NAT 服务经常还绑在旧网卡上，这是「NAT 突然不通」最常见的原因：

```powershell
Restart-Service VMnetDHCP -Force
Restart-Service "VMware NAT Service" -Force
Get-Service VMnetDHCP,"VMware NAT Service" | Select-Object Name,Status
```

**预期**：两个都是 `Running`。然后回 VM 再 `ping -c 3 223.5.5.5`。

**B-2：关掉代理的 TUN 模式**（这一步同时解决 A/B/D 的大部分情况）：

- 打开你的代理客户端（mihomo / Clash Verge / Mihomo Party 之类），把 **TUN 模式（虚拟网卡）关掉**；
  如果只是想临时验证，直接**完全退出**客户端最干净。
- 退出后宿主机 `route print -4` 里那条 `0.0.0.0 0.0.0.0 198.18.0.2 ... 0` 应该消失，
  只剩 `192.168.31.1` 那条。
- 回 VM：

```bash
ping -c 3 223.5.5.5
ping -c 3 www.baidu.com
```

**预期**：两条都 0% 丢失。

**B-3**：还不行就让 VMware 重建虚拟网络（会重置 VMnet8 的地址，VM 里重新 DHCP 即可）：

> VMware Workstation → **编辑 → 虚拟网络编辑器 → 更改设置（提权）→ 还原默认设置** →
> 确认 VMnet8 是「NAT 模式」、子网 `192.168.141.0`、NAT 设置里网关 `192.168.141.2` → 确定。
> 然后 VM 里 `sudo dhclient -r ens33; sudo dhclient ens33`。

#### C. 只有 DNS 不工作

先确认是不是只有域名解析坏：

```bash
dig @192.168.141.2 www.baidu.com +short     # 走 VMware NAT 的 DNS
dig @223.5.5.5     www.baidu.com +short     # 走公共 DNS
```

- 第一条失败、第二条成功 → 换掉 VM 的上游 DNS：

```bash
sudo resolvectl dns ens33 223.5.5.5 119.29.29.29
sudo resolvectl flush-caches
dig www.baidu.com +short
```

（要永久生效就写 `/etc/systemd/resolved.conf` 里的 `DNS=`，然后 `sudo systemctl restart systemd-resolved`。）

- 两条都超时 → 是 NAT 转发问题，回 **B**。

#### D. 返回 198.18.x.x（必须处理，否则实验结果全错）

`198.18.0.0/15` 是 mihomo 的 fake-IP 段。只要 `dig www.example.com` 返回这个段的地址，
就说明**你看到的"真实地址"是代理伪造的**，本实验的「真实 vs 伪造」对比、缓存投毒演示全部失效。

处理：关掉 TUN（见 B-2），然后：

```bash
sudo resolvectl flush-caches
dig www.example.com +short        # 必须是真实公网地址（当前是 104.20.x.x 这类 Cloudflare 地址）
```

#### 关掉 TUN 之后怎么拉 Docker 镜像？

TUN 是本实验的"污染源"，但 `dcbuild` 要拉 `handsonsecurity/seed-*` 镜像，国内直连 Docker Hub 常常很慢。
两种兼顾办法，任选：

1. **只在构建时开**：先开 TUN → `dcbuild` 拉完镜像 → **关掉 TUN** → `docker-compose up -d` → 开始做实验。
   镜像拉到本地后就不再需要网络了（本实验的 DNS 流量只走 10.9.0.0/24 和真实互联网）。
2. **给 Docker 配镜像加速**（见 1.2 节的 `daemon.json`），全程不开 TUN。

> 判断标准：实验过程中 `dig @ns.attacker32.com www.example.com` 返回 `1.2.3.5`、
> `dig www.example.com` 返回 `104.20.23.154` 这类真实公网地址，两者都是"正常地址"，就说明 TUN 没有在捣乱。

#### E. 必须保留 TUN（不能全局关闭）时怎么办

**先纠正一个常见误区**：分流控制台里写 `IP-CIDR,192.168.141.0/24,DIRECT` **不等于"VMware 直连"**。
VM 上网的包是 `vmnat.exe` **以主机身份**发起的新连接，源地址是主机网卡、目的地址是公网 IP，
根本不匹配 `192.168.141.0/24`。那条规则只覆盖"主机 → VM"这个方向。

要真正让 VM 的流量直连，必须**按进程**匹配：

```yaml
rules:
  - PROCESS-NAME,vmnat.exe,DIRECT          # VMware NAT 的出站全由它发起
  - PROCESS-NAME,vmware-vmx.exe,DIRECT     # 桥接/仅主机模式时是它
  - IP-CIDR,192.168.141.0/24,DIRECT        # 主机到 VM（NAT 网关/DNS），配合用
```

> 有的客户端用 `PROCESS-PATH,C:\Windows\System32\vmnat.exe,DIRECT`；若规则不生效，
> 检查内核是否以管理员权限运行（查系统服务的进程信息需要权限）。

**但只配进程直连还不够**：mihomo 的 TUN 默认 `dns-hijack: any:53`，
连"VM → 权威服务器:53"这种查询也会被劫持到它自己的 DNS，于是：

- VM 里 `dig www.example.com` 返回 `198.18.x.x`（fake-IP），"真实 vs 伪造"的对比失去意义；
- 远程实验 Task 2 要截"本地 DNS 去问权威服务器"的包 —— 这条查询被劫持后压根没真的发出去，
  证据链断掉。

所以保留 TUN 时，还要把 DNS 劫持关掉：

```yaml
tun:
  enable: true
  dns-hijack: []        # 关键：不再劫持 53 端口，DNS 查询按规则走
```

改完重启内核，然后在 **VM 里**验收三条（缺一不可）：

```bash
dig www.example.com +short            # 必须是真实公网地址（当前是 104.20.x.x 这类 Cloudflare 地址）
dig NS example.com +short             # 应返回 hera/elliott.ns.cloudflare.com
dig ns.attacker32.com +short          # 容器起来后应为 10.9.0.153
```

**两个阶段的规则要分开用**（同一条 `vmnat.exe` 规则，值不同）：

| 阶段 | `vmnat.exe` 走 | TUN | dns-hijack | 目的 |
|---|---|---|---|---|
| `dcbuild` 拉镜像 | 代理节点 | 开 | 开不开都行 | 国内直连 Docker Hub 太慢 |
| 做攻击任务 | **DIRECT** | 开（或关） | **空** | 保证 DNS 是真实、可观测的 |

如果嫌改 YAML 麻烦，就在拉完镜像后**直接关 TUN 做实验**，做完再开回来 —— 效果一样，最不容易出错。

### 0.3.2 本机已完成的修复（2026-12-07，可直接开工）

这两件事已经在你机器上做完了，实验环境**已端到端验证通过**，你只需要按第 1 章截图即可。

**修复一：虚拟机网络（根因不是代理，是 NetworkManager 被全局关了）**

- 现象：`ens33` 是 `DOWN`，`nmcli` 里所有设备都是 `unmanaged`，
  `/var/lib/NetworkManager/NetworkManager.state` 里写着 `NetworkingEnabled=false`。
- 原因：某次操作（或桌面右上角"启用网络"被取消）把 NM 的全局开关关了，开机时没人去申请 DHCP，
  所以租约停在 11/30。
- 处理：`sudo nmcli networking on` → NM 立刻用 `Wired connection 1` 连上，
  拿到 `192.168.141.132/24`，默认路由 `192.168.141.2`，且 `AUTOCONNECT=yes`，**重启后自动恢复**。

**修复二：让实验的 DNS 绕开代理的 TUN（49 条 /32 路由）**

代理的 `tun.dns-hijack: [any:53]` 会把 VM 发往任何 DNS 服务器的包都劫持成 fake-IP，
所以给下列 49 个"实验必须真问"的地址各加了一条指向 Wi-Fi 网关的 /32 路由，让它们不经过 TUN：

| 类别 | 数量 | 地址 |
|---|---|---|
| 根服务器 | 13 | `198.41.0.4` `199.9.14.201` `192.33.4.12` `199.7.91.13` `192.203.230.10` `192.5.5.241` `192.112.36.4` `198.97.190.53` `192.36.148.17` `192.58.128.30` `193.0.14.129` `199.7.83.42` `202.12.27.33` |
| .com / .net 顶级域 | 13 | `192.5.6.30` `192.33.14.30` `192.26.92.30` `192.31.80.30` `192.12.94.30` `192.35.51.30` `192.42.93.30` `192.54.112.30` `192.43.172.30` `192.48.79.30` `192.52.178.30` `192.41.162.30` `192.55.83.30` |
| example.com 权威（Cloudflare） | 6 | `108.162.192.162` `172.64.32.162` `173.245.58.162` `108.162.195.228` `162.159.44.228` `172.64.35.228` |
| cdn.cloudflare.net 权威 | 15 | `108.162.198.25{0..4}` `162.159.60.25{0..4}` `172.64.40.25{0..4}` |
| 老权威（iana，仍会应答） | 2 | `199.43.133.53` `199.43.135.53` |

验证（VM 里执行，三条都应返回真实数据）：

```bash
dig @173.245.58.162 www.example.com +short   # 104.20.23.154 之类的真实地址
dig @198.41.0.4 . NS +short                  # 一串 root-servers.net
dig @192.5.6.30 example.com NS +short        # hera/elliott.ns.cloudflare.com
```

- 这些路由**不是持久的**：主机重启后自动消失，实验做完什么都不用清理。
- 想立刻撤销：管理员 PowerShell 执行
  `route delete 173.245.58.162`（其余同理），或重启主机。

> ⚠️ 副作用范围：只有"本机访问这 49 个 DNS 服务器"改走直连，其它应用的 TUN 分流完全不受影响。
> 这 49 个地址全是 DNS 服务器，不是网站，所以不会影响你日常上网。

### 0.4 把实验文件送进虚拟机
实验包在本机：`D:\forcollege\wlgfjs\实验13-DNS欺骗实验\`。
**中文路径在 scp 下容易乱码**，所以先在本机 Windows 上复制一份到纯英文目录。

**① 在 Windows PowerShell 里执行**（不是 VM）：

```powershell
New-Item -ItemType Directory -Force D:\lab13 | Out-Null
Copy-Item -Recurse -Force 'D:\forcollege\wlgfjs\实验13-DNS欺骗实验\DNS_Local_Files\Labsetup\Labsetup'  D:\lab13\local
Copy-Item -Recurse -Force 'D:\forcollege\wlgfjs\实验13-DNS欺骗实验\DNS_Remote_Files\Labsetup\Labsetup' D:\lab13\remote
Copy-Item -Recurse -Force 'D:\forcollege\wlgfjs\实验13-DNS欺骗实验\lab13_code' D:\lab13\code
dir D:\lab13
```

预期：`local`、`remote`、`code` 三个目录，`dir D:\lab13\local` 能看到 `docker-compose.yml`、
`image_user`、`image_attacker_ns`、`image_local_dns_server`、`volumes`。

**② 在【VM】里查 IP，并在 Windows 里 scp 上传**

**【VM】**：

```bash
ip -br addr | grep -v '^lo'      # 记下 ens33 / eth0 那行的 192.168.x.x
sudo systemctl status ssh --no-pager | head -3
```

**预期**：能看到形如 `ens33  UP  192.168.182.130/24 ...`；ssh 状态是 `active (running)`。

**Windows PowerShell**（把 `<VM_IP>` 换成上面查到的地址，输入 `seed` 的口令 `dees`）：

```powershell
scp -r D:\lab13\local  seed@<VM_IP>:~/lab13_local
scp -r D:\lab13\remote seed@<VM_IP>:~/lab13_remote
scp -r D:\lab13\code   seed@<VM_IP>:~/lab13_code
```

**预期**：三个目录都显示 100%（`volumes/dns_sniff_spoof.py` 等文件也在其中）。

> 如果 ssh 没开或 scp 报 `Connection refused`，用 **VMware 共享文件夹** 兜底：
> VMware「虚拟机 → 设置 → 选项 → 共享文件夹 → 总是启用 → 添加」选 `D:\forcollege\wlgfjs`，名称填 `wlgfjs`；
> 然后**【VM】**里执行：
> ```bash
> sudo mkdir -p /mnt/hgfs
> sudo vmhgfs-fuse .host:/ /mnt/hgfs -o allow_other
> ls /mnt/hgfs/wlgfjs
> ```
> 能看到 `实验13-DNS欺骗实验` 就成功了，之后用 `cp -r` 把三个目录复制到 `~` 下即可。

### 0.5 整理工作目录

**【VM】**：

```bash
cd ~
mkdir -p ~/lab13
mv lab13_local  ~/lab13/local
mv lab13_remote ~/lab13/remote
mv lab13_code   ~/lab13/code
ls ~/lab13
```

预期：

```
code  local  remote
```

把代码放进两个 Labsetup 的 `volumes/`（VM 与攻击容器共享这个目录）：

```bash
cp ~/lab13/code/*.py ~/lab13/code/set_iface.sh ~/lab13/local/volumes/
cp ~/lab13/code/*.py ~/lab13/code/*.c ~/lab13/remote/volumes/
ls ~/lab13/local/volumes
```

预期：`dns_sniff_spoof.py  spoof_dns_task1.py ... spoof_dns_task5.py`。

---

## 1 本地 DNS 欺骗实验（DNS_Local）

### 1.1 拓扑先记住

| 角色 | 容器名（`dockps` 里显示） | IP | 说明 |
|---|---|---|---|
| 用户机 | `user-10.9.0.5` | 10.9.0.5 | 受害者，`resolv.conf` 指向 10.9.0.53 |
| 本地 DNS 服务器 | `local-dns-server-10.9.0.53` | 10.9.0.53 | **靶子**，BIND9，源端口固定 33333 |
| 攻击者权威服务器 | `attacker-ns-10.9.0.153` | 10.9.0.153 | 托管 `attacker32.com` 和伪造的 `example.com` 区 |
| 攻击机 | `seed-attacker` | 10.9.0.1（就是 VM 网桥地址） | host 模式，能嗅探全部流量 |
| 路由器 | `seed-router` | 10.9.0.11 / 10.8.0.11 | 出网网关，需要人为加延时的时候用 |

### 1.2 构建并启动（第一次 5~10 分钟）

**【VM】**（这个窗口之后要一直留着）：

```bash
cd ~/lab13/local
docker-compose down          # 第一次会报 "no such" 之类的错，忽略
dcbuild                      # 原命令：docker-compose build
```

**预期**（末尾几行）：

```
Successfully built 8f3c1e2a9b41
Successfully tagged seed-local-dns-server:latest
Successfully built 5d7e0c4a1f22
Successfully tagged seed-attacker-ns:latest
Successfully built 2a9b3c4d5e6f
Successfully tagged seed-user:latest
```

> 若卡在 `Pulling handsonsecurity/seed-server:bind`：先看本机是否已有
> `sudo docker images | grep -E 'seed-ubuntu|seed-server'`。
> 完全拉不动就配镜像加速（可用性会变，能连通就别改）：
> ```bash
> sudo mkdir -p /etc/docker
> sudo tee /etc/docker/daemon.json >/dev/null <<'EOF'
> { "registry-mirrors": ["https://docker.m.daocloud.io", "https://dockerproxy.com"] }
> EOF
> sudo systemctl daemon-reload && sudo systemctl restart docker
> ```

启动：

```bash
docker-compose up -d     # 后台启动；等价于 dcup，但 dcup 是前台运行、窗口不能关
docker ps                # 确认 5 个容器都是 Up
```

**预期**：

```
CONTAINER ID   IMAGE                       ...   STATUS         NAMES
...            seed-local-dns-server       ...   Up 5 seconds   local-dns-server-10.9.0.53
...            seed-user                   ...   Up 5 seconds   user-10.9.0.5
...            seed-attacker-ns            ...   Up 5 seconds   attacker-ns-10.9.0.153
...            handsonsecurity/seed-ubuntu:large ... Up 5 seconds seed-attacker
...            handsonsecurity/seed-ubuntu:large ... Up 5 seconds seed-router
```

> 如果你用 `dcup`（前台）启动的，那个窗口要一直留着；改用 `docker-compose up -d` 就没这个烦恼。
> 停掉用 `docker-compose down`（`dcdown`）。

**【VM】**确认容器名（后面进容器要用 ID 前几位）：

```bash
dockps
```

**预期**（ID 每次不同，名字固定 5 个）：

```
1a2b3c4d5e6f  seed-router
0af4ea7a3e2e  local-dns-server-10.9.0.53
9652715c8e0a  user-10.9.0.5
b1004832e275  seed-attacker
7c9d8e1f2a3b  attacker-ns-10.9.0.153
```

> `dockps` 不存在就用：`docker ps --format "{{.ID}}\t{{.Names}}"`。
> 进入容器用 ID 前 4 位即可：`docksh 0af4`（原命令 `docker exec -it 0af4 /bin/bash`）。

**【截图 1】**：`dcbuild` 成功的输出 + `dockps` 的 5 个容器。

### 1.3 基线验证：三条 dig（这一步的截图是报告必用材料）

**【user 容器】**（`docksh 9652` 进 10.9.0.5）：

```bash
dig ns.attacker32.com
```

**预期**：

```
;; ->>HEADER<<- opcode: QUERY, status: NOERROR, id: 35702
;; flags: qr rd ra; QUERY: 1, ANSWER: 1, AUTHORITY: 0, ADDITIONAL: 0

;; ANSWER SECTION:
ns.attacker32.com.	259200	IN	A	10.9.0.153

;; Query time: 1 msec
;; SERVER: 10.9.0.53#53(10.9.0.53)
```

> 说明：本地 DNS 里有一条 `zone "attacker32.com" { type forward; forwarders { 10.9.0.153; }; }`，
> 所以这个查询被**转发**给攻击者的权威服务器 —— 能拿到 `10.9.0.153` 就说明转发配置是对的。

```bash
dig www.example.com              # 走互联网，问 example.com 的正式权威服务器
dig @ns.attacker32.com www.example.com   # 直接问攻击者的假 example.com 区
```

**预期**：

```
;; ANSWER SECTION:
www.example.com.	300	IN	A	104.20.23.154      ← 真实地址（Cloudflare）
www.example.com.	300	IN	A	172.66.147.243
;; Query time: 1000~1200 msec                        ← 冷缓存，走完整解析链，所以慢
```
```
;; ANSWER SECTION:
www.example.com.	259200	IN	A	1.2.3.5                 ← 攻击者区文件里的假地址
;; flags: qr aa rd; ...                                     ← 注意这里有 aa（权威应答）
;; SERVER: 10.9.0.153#53(10.9.0.153)
```

> 📌 **不要照抄 SEED 文档里的 `93.184.216.34`**。那是 2018 年写的，现在 `example.com` 的
> 权威服务器已经迁到 Cloudflare（`hera/elliott.ns.cloudflare.com`），真实地址是 `104.20.23.154`
> 这类 Cloudflare 地址，而且会变化。报告里写"实测值"即可，别写死一个数字。

**【截图 2】**：这两条 dig 的对比（真实 `104.20.23.154` 这类地址 vs 伪造 `1.2.3.5`）。
**这个对比就是本实验的「靶心」**：攻击成功 = 第一条命令也返回 `1.2.3.5`。

> 如果 `dig www.example.com` 超时：说明这台 VM 出不了外网 DNS，本实验做不了。
> 先修网络（见 0.3.1 节），再往下走。
>
> 如果 `dig www.example.com` 返回 **`198.18.x.x`**：这是宿主机代理 TUN 的 fake-IP，
> 不是真实地址，会让后面所有任务的对比全部失真 —— 先按 0.3.1 的 **D** 关掉 TUN。

### 1.4 攻击前的四件准备

**① 查网桥接口名（最容易出错的一步）**

**【VM】**：

```bash
ip -br addr | grep 10.9.0.1
```

**预期**（名字形如 `br-9f0c2a7b1d34`）：

```
br-9f0c2a7b1d34  UP  10.9.0.1/24
```

把它记下来，后面所有脚本里的 `IFACE = "br-xxxxxxxxxxxx"` 都要换成它。
**换个终端窗口这个命令也行，但重建容器后网桥名会变，重建了就要重查。**

**② 清空本地 DNS 缓存（每次攻击前必做）**

**【local-dns-server 容器】**（`docksh 0af4`）：

```bash
rndc flush
rndc status | grep -i 'number of zones'
```

**预期**：`rndc flush` 没有任何输出（成功即静默）；status 能打印出来。
缓存没清的话，DNS 服务器 1 毫秒就回答了，你的伪造包永远抢不过它 —— 这是新手最常见的失败原因。

**③ 开一个抓包窗口（可选但强烈建议）**

**【VM】**（新终端）：

```bash
sudo tcpdump -i br-9f0c2a7b1d34 -n -e udp port 53
```

**预期**：能看到 `10.9.0.5.xxxxx > 10.9.0.53.53`（用户查询）、
`10.9.0.53.33333 > 173.245.58.162.53`（DNS 服务器去问 Cloudflare 权威）和回来的应答。
排查问题时，先看这里有没有包。

**④（本地实验专用，可选）给外网流量加 100ms 延时**

容器里嗅探/发包偶尔比真实应答慢，加延时能稳定提高成功率。**【router 容器】**（`docksh 1a2b`）：

```bash
ip -br addr          # 确认哪个接口是 10.8.0.11（出外网那个，通常是 eth0）
tc qdisc add dev eth0 root netem delay 100ms
tc qdisc show dev eth0
```

**预期**：`qdisc netem 8001: root refcnt 2 limit 1000 delay 100.0ms`。
取消：`tc qdisc del dev eth0 root netem`。

> 只有「伪造包总是慢半拍、dig 一直拿到真实地址」时才需要这一步，能正常成功就不用加。

### 1.5 Task 1：直接把伪造应答发给用户机

**目标**：用户机 `dig www.example.com` 时，攻击机嗅到它发给 10.9.0.53 的查询，
立刻伪造一个「来自 10.9.0.53」的应答抢答。**只骗用户机，不污染缓存。**

**① 改脚本里的接口名**

**先查网桥名**（见 1.4 ①），然后**【VM】**：

```bash
cd ~/lab13/local/volumes
bash set_iface.sh                          # 自动把 5 个脚本里的占位符替换成真实网桥名
grep -h IFACE spoof_dns_task*.py | sort -u # 确认 5 个脚本现在只剩一种写法
```

**预期**：

```
[+] 找到网桥接口: br-9f0c2a7b1d34
    已写入 spoof_dns_task1.py
    已写入 spoof_dns_task2.py
    已写入 spoof_dns_task3.py
    已写入 spoof_dns_task4.py
    已写入 spoof_dns_task5.py
[+] 完成。可以用下面的命令确认：
    grep -n IFACE spoof_dns_task1.py
```
```
IFACE   = "br-9f0c2a7b1d34"   # 10.9.0.0/24 网桥接口名（用 ip -br addr 查）
```

（`sort -u` 只输出一行，说明 5 个文件改的是同一个名字；如果输出两行，说明还有文件没改到。）

> 不想用脚本就手工改：`nano spoof_dns_task1.py`，把 `IFACE = "br-xxxxxxxxxxxx"`
> 改成你查到的名字，`Ctrl+O` 保存、`Ctrl+X` 退出。5 个脚本都要改（Task 2~5 同理）。

**② 运行攻击（要 root，因为要嗅探和发原始包）**

**【VM】**：

```bash
sudo python3 spoof_dns_task1.py
```

**预期**：先什么都不显示，停在嗅探状态（没有输出是正常的）。

**③ 触发攻击：让用户机发查询**

**【user 容器】**：

```bash
dig www.example.com
```

**预期（攻击机窗口）**：

```
[+] 嗅到查询: id=35702  10.9.0.5:54321 -> 10.9.0.53:53
[+] 已伪造应答 -> 10.9.0.5:54321  答案 1.2.3.4
```

**预期（用户机窗口）**：

```
;; ->>HEADER<<- opcode: QUERY, status: NOERROR, id: 35702
;; flags: qr aa; QUERY: 1, ANSWER: 1, AUTHORITY: 0, ADDITIONAL: 0
                                       ↑↑ 没有 rd/ra，是我们自己拼的头

;; ANSWER SECTION:
www.example.com.	259200	IN	A	1.2.3.4

;; Query time: 0~60 msec          ← 我们伪造的应答，比真实解析（约 1 秒）快一个数量级
;; SERVER: 10.9.0.53#53(10.9.0.53)
```

**【截图 3】**：攻击机窗口的两行 `[+]` + 用户机拿到 `1.2.3.4` 的 dig 输出。

**报告怎么写（Task 1）**：

- 现象：dig 返回 1.2.3.4、`Query time: 0 msec`、TTL 是 259200（我们写的）、flags 里没有 `ra`。
- 解释：dig 只校验「源 IP + 源端口 + 事务 ID + 问题名」四元组，**谁先到信谁**；
  我们从看见查询到发包只用了微秒级，真实应答要绕外网几十毫秒，所以必输给我们。
- 局限：只影响这一台用户机这一次查询，缓存里没有东西，用户下次问还得再骗一次。

### 1.6 Task 2：缓存投毒（伪造 Answer 段）

**目标**：把假答案写进本地 DNS 的缓存，一次投毒长期有效。

**① 确认接口名已改好**

```bash
grep -n IFACE ~/lab13/local/volumes/spoof_dns_task*.py
```

**预期**：5 行都是真实网桥名（`br-9f0c2a7b1d34` 这种）。若还有 `br-xxxxxxxxxxxx`，
回 1.5 ① 跑一次 `bash set_iface.sh`。

**② 先清缓存，再跑攻击**

**【local-dns-server】**：`rndc flush`

**【VM】**：`sudo python3 ~/lab13/local/volumes/spoof_dns_task2.py`

**③ 用户机触发**

**【user 容器】**：`dig www.example.com`

**预期**（用户机）：

```
;; ANSWER SECTION:
www.example.com.	259200	IN	A	1.2.3.4
;; flags: qr rd ra; ...
;; Query time: 0 msec
```

**④ 到 DNS 服务器上验货（关键证据）**

**【local-dns-server】**：

```bash
rndc dumpdb -cache
grep -n -B2 -A2 "1.2.3.4" /var/cache/bind/dump.db
```

**预期**：能看到类似

```
;www.example.com.
www.example.com.	259200	IN	A	1.2.3.4
```

**【截图 4】**：用户机 dig 返回 1.2.3.4 + `dump.db` 里的那条缓存记录。

**报告怎么写（Task 2）**：

- 现象：用户机拿到假 IP，而且**再 dig 一次 TTL 在减少、Query time 仍是 0ms** → 说明是从缓存答的。
- 解释：本地 DNS 缓存里没有 `www.example.com`，它必须出站去问权威服务器（源端口被配置成固定 33333，
  这是本实验为简化而留下的口子）；我们嗅到这个出站查询，冒充权威服务器抢先回包。
  DNS 服务器校验「源 IP=它问的那台、txid 一致、问题名一致」后接受并缓存 259200 秒。
- 危害：一次投毒，全楼所有用户 3 天内访问 `www.example.com` 都去攻击者的机器。

### 1.7 Task 3：投毒 NS 记录（一次杀一个域）

**目标**：在 Authority 段塞一条 `example.com. NS ns.attacker32.com.`，
让整个 `example.com` 域的解析都交给攻击者。

**① 确认接口名 + 跑攻击 + 清缓存**

```bash
grep -n IFACE ~/lab13/local/volumes/spoof_dns_task3.py   # 确认不是 br-xxxxxxxxxxxx
```

**【local-dns-server】**：`rndc flush`
**【VM】**：`sudo python3 ~/lab13/local/volumes/spoof_dns_task3.py`

**② 用户机触发 + 验证**

**【user 容器】**：

```bash
dig www.example.com        # 命中缓存里的假 A 记录 -> 1.2.3.4
dig mail.example.com       # 缓存里没有 mail，但 NS 已经被换 -> 去问 10.9.0.153
dig ftp.example.com
```

**预期**：

```
www.example.com.   259200  IN  A  1.2.3.4          ← Task 2/3 的 Answer 段
mail.example.com.  259200  IN  A  1.2.3.6          ← 攻击者区文件的通配符 *
ftp.example.com.   259200  IN  A  1.2.3.6
```

**③ 查缓存（关键证据）**

**【local-dns-server】**：

```bash
rndc dumpdb -cache && grep -n -A3 "example.com" /var/cache/bind/dump.db | head -30
```

**预期**：里面有

```
;example.com.
example.com.	259200	IN	NS	ns.attacker32.com.
```

**【截图 5】**：`dig mail.example.com` 返回 1.2.3.6 + 缓存里的那条 NS 记录。

**报告怎么写（Task 3）**：

- 现象：`www`、`mail`、`ftp` 全都解析到攻击者指定的地址。
- 解释：Authority 段的 NS 记录被一起缓存后，本地 DNS 认为 `example.com` 的权威服务器是
  `ns.attacker32.com`；**以后这个域下任何名字它都去问 10.9.0.153**，而对方是攻击者的服务器，
  想返回什么就返回什么（区文件里 `*` 通配符给了 1.2.3.6）。
- 与 Task 2 的区别：Task 2 只毒一个名字，Task 3 毒一个「域」。

### 1.8 Task 4：给另一个域（google.com）也塞 NS

**目标**：查询还是 `www.example.com`，但 Authority 段同时写 `example.com` 和 `google.com` 的 NS，
**观察 BIND 会不会都缓存**。

**① 确认接口名 + 跑攻击 + 清缓存**

```bash
grep -n IFACE ~/lab13/local/volumes/spoof_dns_task4.py   # 确认不是 br-xxxxxxxxxxxx
```

**【local-dns-server】**：`rndc flush`
**【VM】**：`sudo python3 ~/lab13/local/volumes/spoof_dns_task4.py`

**② 用户机触发，然后查缓存**

**【user 容器】**：`dig www.example.com`

**【local-dns-server】**：

```bash
rndc dumpdb -cache
grep -n "attacker32" /var/cache/bind/dump.db
grep -n "google"     /var/cache/bind/dump.db
```

**预期**：

- `grep attacker32` → 有 `example.com. 259200 IN NS ns.attacker32.com.`
- `grep google` → **一条都没有**（空输出）

**【截图 6】**：两条 grep 的结果对比（一条有、一条空）。

**报告怎么写（Task 4）**：

- 现象：`example.com` 的 NS 进了缓存，`google.com` 的 NS **没有**进缓存。
- 解释：BIND 会做「域内（bailiwick）检查」——只接受与本次查询相关（是查询名的祖先域）的
  Authority 记录；`google.com` 跟 `www.example.com` 毫无关系，属于「越权数据」，直接丢弃。
- 结论：想靠一次投毒通吃所有域是行不通的，每毒一个域都要针对那个域做一次攻击。
  （如果你的 dump 里居然出现了 google，把实测结果照实写，并说明是 BIND 版本差异。）

### 1.9 Task 5：伪造 Additional 段

**目标**：在 Additional 段放三条 A 记录，看哪些会被缓存。

**① 确认接口名 + 跑攻击 + 清缓存**

```bash
grep -n IFACE ~/lab13/local/volumes/spoof_dns_task5.py   # 确认不是 br-xxxxxxxxxxxx
```

**【local-dns-server】**：`rndc flush`
**【VM】**：`sudo python3 ~/lab13/local/volumes/spoof_dns_task5.py`

**② 用户机触发，然后逐条查**

**【user 容器】**：`dig www.example.com`

**【local-dns-server】**：

```bash
rndc dumpdb -cache
grep -n "ns.attacker32.com"  /var/cache/bind/dump.db
grep -n "ns.example.net"     /var/cache/bind/dump.db
grep -n "facebook"           /var/cache/bind/dump.db
```

**预期**（**这台机器上实测的结果**，三条 grep 分别对应三条 Additional 记录）：

| 记录 | 实测是否入缓存 | 原因 |
|---|---|---|
| `ns.attacker32.com A 1.2.3.4` | **否**（`grep 1.2.3.4` 无输出） | 现代 BIND 9.16 不再采信应答里 Additional 段的地址，它会自己去查 |
| `ns.example.net A 5.6.7.8` | 否（返回 0） | 名字跟 Authority 里的 `ns.example.com` 对不上 |
| `www.facebook.com A 3.4.5.6` | 否（返回 0） | 完全无关 |

> 📌 **不要把这里写成"胶水记录会被缓存"**。SEED 文档 2020 年写作时（BIND 9.11）确实会缓存
> `ns.attacker32.com A 1.2.3.4`，但 20.04 自带的 BIND 9.16 对 Additional 段更严格：
> 三条全部丢弃。**照实写实测结果并解释**（"BIND 认为 Additional 段是可选的附加信息，
> 只在自己需要时重新查询，不直接写入缓存"），比硬套旧文档得分高 —— 这正好是报告里
> "对观察结果的解释"那一栏想看到的。

**【截图 7】**：三条 grep 的输出（一条有、两条空）。

**报告怎么写（Task 5）**：

- 现象：三条 Additional 记录**都没进缓存**（`grep 1.2.3.4`、`grep ns.example.net`、`grep facebook` 全为空），
  但 `dig www.example.com` 仍然返回了我们注入的 `1.2.3.5` —— 说明**只有 Answer 段生效**。
- 解释：Answer 段是"回答本身"，BIND 必须接受才能解析；Authority/Additional 属于辅助信息，
  BIND 9.16 会按 bailiwick 检查后决定要不要用，Additional 段基本不采信（它宁可自己再查一次）。
  这就是为什么现实中"一次投毒通吃"很难，攻击者只能一个一个域、一个一个名字地打。
- 对比：Task 3 里 Authority 段的 NS **确实**进了缓存（`example.com NS ns.attacker32.com`），
  说明 Authority 段的处理比 Additional 段宽松 —— 两者一对比，结论就很清楚。

### 1.10 本地部分收尾

**【VM】**（在 `~/lab13/local` 下）：

```bash
dcdown          # 原命令：docker-compose down
docker ps       # 应该一个容器都不剩
```

> 必须 `dcdown` 才能做第 2 部分，因为两个 Labsetup 都占 `10.9.0.0/24`。

**【截图 8】**：`dcdown` 之后 `docker ps` 为空。

---

## 2 远程 DNS 攻击实验（Kaminsky）

### 2.1 换环境

**【VM】**：

```bash
cd ~/lab13/remote
dcbuild                      # 已经构建过同名镜像的话，这一步几秒就结束
docker-compose up -d
dockps
```

**预期**（**注意：没有 router，只有 4 个**）：

```
...  local-dns-server-10.9.0.53
...  user-10.9.0.5
...  seed-attacker
...  attacker-ns-10.9.0.153
```

**基线验证**（和 1.3 完全一样，**【user 容器】**）：

```bash
dig ns.attacker32.com              # -> 10.9.0.153
dig www.example.com                # -> 真实地址（当前是 104.20.x.x 这类 Cloudflare 地址）
dig @ns.attacker32.com www.example.com   # -> 1.2.3.5
```

**预期**与 1.3 相同。**这一步不过，后面全白搭。**

**查网桥名**（远程实验的网络叫 `seed-net`，网桥名跟本地不同）：

```bash
ip -br addr | grep 10.9.0.1        # 例如 br-7d1e0a9c2b55
```

**【截图 9】**：远程实验 `dockps` 的 4 个容器 + 三条 dig 基线。

> 远程实验与本地实验的关键区别：**攻击者不许嗅探**。所以攻击脚本里不再用 `sniff()`，
> 而是「主动发查询 + 盲猜 txid 狂发伪造应答」。

### 2.2 Task 2：构造 DNS 请求（`ip_req.bin`）

**① 生成模板**

**【VM】**：

```bash
cd ~/lab13/remote/volumes
python3 gen_dns_request.py
```

**预期**：

```
[+] ip_req.bin 已生成，共 63 字节
###[ IP ]###
  src = 10.9.0.1
  dst = 10.9.0.53
###[ UDP ]###
  sport = 50945
  dport = 53
###[ DNS ]###
  id = 43690
  qr = 0
  qd = <DNSQR qname='aaaaa.example.com' qtype='A' ...>
```

**② 用 Wireshark 证明「请求能触发 DNS 服务器外出查询」**

**【VM】**另开终端，先开抓包（直接运行 `wireshark`，在界面里双击 `br-7d1e0a9c2b55` 这个接口开始抓；
如果提示没有权限，就用 `sudo wireshark`，启动时的 root 警告点 OK 即可）：

（不想开图形界面就用 `sudo tcpdump -i br-7d1e0a9c2b55 -n udp port 53`。）

**【VM】**发一次：

```bash
sudo python3 -c "from scapy.all import *; send(IP(open('ip_req.bin','rb').read()), verbose=0)"
```

**Wireshark 预期看到两条**：

1. `10.9.0.1 → 10.9.0.53` DNS query `aaaaa.example.com`（我们发的）；
2. `10.9.0.53 → 173.245.58.162`（或另外几台 Cloudflare 权威）DNS query `aaaaa.example.com`
   —— **这就是「攻击窗口」**：DNS 服务器正在等权威服务器的回答。

**【截图 10】**：Wireshark 里这两条包（过滤器 `dns.qry.name contains "aaaaa"`）。

**报告怎么写（Task 2）**：

- 现象：一条我们自己发的查询，触发本地 DNS 向 `173.245.58.162` 这类 Cloudflare 权威发出同名查询。
- 解释：源 IP 写成 `10.9.0.1`（攻击机在 10.9.0.0/24 上的地址），源端口随意；
  因为服务器 `allow-query { any; }`，任何源都能问。txid 我们固定 0xAAAA 只为看包方便，真正攻击时每包不同。

### 2.3 Task 3：构造伪造应答（`ip_resp.bin`）

**① 生成模板**

**【VM】**：

```bash
cd ~/lab13/remote/volumes
python3 gen_dns_response.py
python3 display_dns.py ip_resp.bin
```

**预期**：`display_dns.py` 打印出

```
###[ IP ]###  src = 1.2.3.4   dst = 10.9.0.53   chksum = 0x0
###[ UDP ]### sport = 53      dport = 33333     chksum = 0x0
###[ DNS ]### id = 43690  qr = 1  aa = 1  rd = 1
             qd = aaaaa.example.com
             an = aaaaa.example.com A 1.1.1.1
             ns = example.com NS ns.attacker32.com
```

**② 亲手确认四个偏移量（报告里要写这一段）**

**【VM】**：

```bash
xxd -g1 -c16 ip_resp.bin | head -10      # 没有 xxd 就用：hexdump -C ip_resp.bin | head
```

`xxd` 每行 16 字节，左列第一个数字是这一行的起始偏移（十六进制）。你要在输出里核对四个位置：

| 偏移（十进制） | 十六进制 | 应该看到 | 含义 |
|---|---|---|---|
| 28 | `0x1c` | `aa aa` | DNS 事务 ID（`id=0xAAAA`） |
| 41 | `0x29` | `61 61 61 61 61`（即 `"aaaaa"`） | Question 段 qname 的第一个标签 |
| 64 | `0x40` | `61 61 61 61 61`（即 `"aaaaa"`） | Answer 段 rrname 的第一个标签 |
| 12 | `0x0c` | `01 02 03 04` | 源 IP（1.2.3.4），C 程序要改这里 |

**偏移是这样算出来的（报告里可以画这个图）**：

```
IP 头            0  ~ 19     (20 字节)
UDP 头          20  ~ 27     ( 8 字节)
DNS 头          28  ~ 39     (12 字节)  -> id 在 28
Question qname  40  ~ 58     (19 字节)  -> 40 是长度字节 0x05，41 起是 "aaaaa"
Question type/class 59 ~ 62  ( 4 字节)
Answer  rrname  63  ~ 81     (19 字节)  -> 63 是长度字节 0x05，64 起是 "aaaaa"
Answer  type/class/ttl/rdlen/rdata ...
Authority rrname ...
```

> **这是整个远程实验最容易翻车的地方**：`attack.c` 里改的是固定偏移
> `12 / 28 / 41 / 64`。它们成立的前提是
> ① qname 的前缀**恰好 5 个字母**；② 名字在包里是**完整写出、没有被压缩**（Scapy 生成时不压缩）。
> 你换了名字长度、或者手工改过模板，偏移就全错了，攻击永远不成功。

**③ 用 Wireshark 证明伪造包是「合法」的**

**【VM】**：

```bash
sudo python3 -c "from scapy.all import *; send(IP(open('ip_resp.bin','rb').read()), verbose=0)"
```

**Wireshark 预期**（过滤器 `dns`）：一条 `1.2.3.4 → 10.9.0.53` 的 **Response**，
展开后 `Answers` 里是 `aaaaa.example.com A 1.1.1.1`，
`Authoritative nameservers` 里是 `example.com NS ns.attacker32.com`，**没有 `[Malformed]` 标记**。

**【截图 11】**：Wireshark 展开的伪造应答 + `xxd` 的偏移图。

**报告怎么写（Task 3）**：

- 为什么源 IP 是 `1.2.3.4`：真正攻击时 C 程序会把它改成 example.com 的真实权威服务器地址；
  模板里随便写，只要 chksum 置 0。
- 为什么 `dport=33333`：本地 DNS 的 `query-source port 33333`，它出去问的时候源端口就是 33333。
- 为什么 `chksum=0`：UDP 校验和置 0 = 不校验；**IP 校验和置 0 = 让内核发送时重算**，
  因为 C 程序要改源 IP，若带着旧的校验和发出去，对方内核会直接丢掉。
- `aa=1`：冒充权威应答。

### 2.4 Task 4：把攻击跑起来

**① 核对 example.com 的真实权威服务器地址（这一步已被 2018 年后的迁移坑过）**

**【user 容器】**（也可以直接在 VM）：

```bash
dig +short NS example.com
dig +short hera.ns.cloudflare.com
dig +short elliott.ns.cloudflare.com
```

**预期**：

```
hera.ns.cloudflare.com.
elliott.ns.cloudflare.com.
108.162.192.162
172.64.32.162
173.245.58.162
108.162.195.228
162.159.44.228
172.64.35.228
```

> 📌 SEED 文档写的是 `199.43.133.53 / 199.43.135.53`（iana-servers），**那是 2018 年的值**。
> 现在 `.com` 把 example.com 委派给了 Cloudflare，BIND 实际会去问上面这 6 个地址。
> 这 6 个已经写进 `attack.c` 顶部的 `NS[]` 数组；如果你实测和这里不同，按实测值改数组。

**② 编译**

**【VM】**：

```bash
cd ~/lab13/remote/volumes
gcc -o attack attack.c
ls -l attack
```

**预期**：没有报错，生成 `attack` 可执行文件（几 KB）。
若报 `warning: implicit declaration`，不影响运行；只有 `error` 才需要改。

**③ 清缓存**

**【local-dns-server 容器】**：`rndc flush`

**④ 开两个窗口，一边跑攻击一边盯缓存**

**【VM】窗口 A**：

```bash
cd ~/lab13/remote/volumes
sudo ./attack
```

**预期**：刷屏

```
[*] ip_req.bin 63 bytes, ip_resp.bin 138 bytes, 6 nameservers
attempt #1. request is [qwert.example.com], txid starts at [0]
attempt #2. request is [asdfg.example.com], txid starts at [1200]
attempt #3. request is [zxcvb.example.com], txid starts at [2400]
...
```

**【local-dns-server 容器】窗口 B**（每 2~3 秒敲一次）：

```bash
rndc dumpdb -cache && grep attacker /var/cache/bind/dump.db
```

**预期（成功那一刻）**：

```
example.com.		259200	IN	NS	ns.attacker32.com.
```

看到这一行 = **投毒成功**。一般 10~60 秒内出现；慢的话继续等，或把
`SPOOF_PER_REQUEST` 从 200 改大到 500 再重编重跑。

**⑤ 停掉攻击**

攻击是死循环，按 `Ctrl-C` 结束（在窗口 A）。

**【截图 12】**：攻击窗口的 `attempt #N` 刷屏 + DNS 服务器里 grep 到 `ns.attacker32.com`。

**报告怎么写（Task 4）**：

- 讲清楚「为什么换名字就能反复攻击」：每换一个不存在的名字，DNS 服务器都必须外出查询，
  于是每次都有新的 16 位 txid 可以猜，**不用等缓存过期**——这就是 Kaminsky 的精髓。
- 算一笔账：每次窗口内发 K 个猜包，命中概率 K/65536；我们每轮 200×2=400 个包，
  几百轮就能中。这就是为什么必须用 C 而不是 Scapy（Scapy 每秒几十个包，来不及）。
- 讲清楚「为什么用 C + 模板」：Scapy 拼包慢，C 改字节快；包里只有 4 个字段需要变，
  其余（IP 头、UDP 头、DNS 头、问题名结构、Authority 段）全不变。

> 🔧 **三个决定成败的细节**（都是实测出来的，照讲义写会失败）：
> ① 应答必须是**推荐(referral)格式**：`ancount=0`、只带 Authority 的 NS、`aa=0`。BIND 9.16 会忽略正向应答里附带的 Authority 段，用“带答案”的写法永远投毒不成；
> ② 二层注入必须自己算 **IP 头和 UDP 校验和**，漏算任何一个，包在抓包里看得见、BIND 一个都不处理；
> ③ 三层路径高频发送时，内核会把**源端口改成随机值**（53→18/258/362），所以要用 `sudo ./attack br-xxxx` 走二层。
>
> 成功判据：`rndc dumpdb -cache` 后缓存里出现 `example.com. ... NS ns.attacker32.com.`，
> 且 `dig www.example.com` 返回 1.2.3.5、`dig mail.example.com` 返回 1.2.3.6。

### 2.5 Task 5：验证攻击效果 + 抓包证明

**① 直接看结果**

**【user 容器】**：

```bash
dig www.example.com
dig @ns.attacker32.com www.example.com
```

**预期（两次结果必须一模一样，都是 1.2.3.5）**：

```
;; ANSWER SECTION:
www.example.com.	259200	IN	A	1.2.3.5
```

第一条是「问本地 DNS，本地 DNS 现在去问 ns.attacker32.com」；
第二条是「直接问 ns.attacker32.com」。**两者相同 = 缓存已被污染。**

**② 抓包证明「它真的去问了攻击者的服务器」**

**【VM】**开 Wireshark（过滤器 `dns` 或 `ip.addr == 10.9.0.153`），然后**【user 容器】**再 `dig www.example.com`。

**预期看到四条**：

1. `10.9.0.5 → 10.9.0.53`  query `www.example.com`（用户问本地 DNS）
2. `10.9.0.53 → 10.9.0.153` query `www.example.com`（**本地 DNS 去问攻击者**，这是铁证）
3. `10.9.0.153 → 10.9.0.53` response `A 1.2.3.5`
4. `10.9.0.53 → 10.9.0.5` response `A 1.2.3.5`

**【截图 13】**：Wireshark 里 `10.9.0.53 → 10.9.0.153` 那条。

> ⚠️ 如果第一条 dig 就返回了真实地址，说明**缓存里还留着 `www.example.com` 的旧 A 记录**
> （之前基线测试留下的）。这时不要 `rndc flush`（会把毒也冲掉），而是直接 `dig` 一个
> 之前没问过的名字，例如 `dig abc.example.com`，它必然走被污染的 NS。

**报告怎么写（Task 5）**：

- 现象：两条 dig 结果相同；抓包显示本地 DNS 把查询发给了 10.9.0.153。
- 解释：缓存里 `example.com` 的 NS 已被替换，BIND 认为这就是该域的权威服务器，
  于是把域内所有查询都送过去 —— 攻击者拿到了「域级」控制权。
- 防御：DNSSEC、源端口随机化（TxID + 端口一起随机，猜中概率降到 1/(65536×端口数)）、
  0x20 编码、以及对 Authority 段的严格 bailiwick 检查。

### 2.6 收尾

**【VM】**：

```bash
cd ~/lab13/remote
dcdown
docker ps
```

---

## 3 实验报告怎么写（对齐 60 / 20 / 20）

### 3.1 报告骨架（直接照抄标题）

```
1  实验环境与拓扑
   1.1 虚拟机与容器环境（截图：dockps）
   1.2 网络拓扑图（自己画，标注 5 个角色和 IP）
2  本地 DNS 欺骗实验
   2.1 实验环境搭建与 DNS 配置验证（3 条 dig 截图）
   2.2 Task 1 直接欺骗用户机
   2.3 Task 2 缓存投毒（Answer 段）
   2.4 Task 3 投毒 NS 记录
   2.5 Task 4 给其它域塞 NS 的观察
   2.6 Task 5 Additional 段的缓存行为
3  远程 DNS 攻击（Kaminsky）实验
   3.1 环境搭建与验证
   3.2 Task 2 构造请求
   3.3 Task 3 构造伪造应答（含偏移量推导）
   3.4 Task 4 攻击过程与成功时刻
   3.5 Task 5 结果验证（含抓包证据）
4  问题与总结
   4.1 遇到的问题及解决（诚实写，比如网桥名找错、tc 延时）
   4.2 防御思考（DNSSEC / 端口随机化 / bailiwick）
```

### 3.2 每个任务必须写到的「观察 + 解释」

| 任务 | 必须有的观察 | 必须有的解释 |
|---|---|---|
| 本地 Task 1 | dig 返回假 IP、`Query time: 0 msec`、flags 无 `ra` | 四元组匹配 + 抢时间差；不进缓存 |
| 本地 Task 2 | 缓存 dump 里有假 A 记录、TTL 259200 | 嗅探出站查询 + 冒充权威服务器 + 缓存持久化 |
| 本地 Task 3 | 域内其它名字也返回假 IP、缓存里有 NS | Authority 段 NS 被缓存 → 整个域被劫持 |
| 本地 Task 4 | `google` 的 grep 为空 | bailiwick 检查丢弃无关 NS |
| 本地 Task 5 | 只有 `ns.attacker32.com` 的 A 入缓存 | 只接受与 Authority 对应的胶水记录 |
| 远程 Task 2 | Wireshark 两条 query | 触发查询 = 制造攻击窗口 |
| 远程 Task 3 | Wireshark 里伪造应答无 Malformed | 各字段含义 + IP 校验和为什么要置 0 |
| 远程 Task 4 | `attempt #N` 刷屏 + 缓存出现 `ns.attacker32.com` | 16 位 txid 盲猜 + 换名字绕过缓存效应 |
| 远程 Task 5 | 两条 dig 同结果 + 抓包到 10.9.0.53→10.9.0.153 | 域级劫持成立 |

### 3.3 截图清单（按顺序截，一张都别漏）

| 编号 | 内容 |
|---|---|
| 1 | `dcbuild` 成功 + `dockps` 的 5 个容器 |
| 2 | 基线三条 dig（真实 93.x vs 伪造 1.2.3.5 对比） |
| 3 | Task 1：攻击窗口 `[+]` + 用户机 1.2.3.4 |
| 4 | Task 2：用户机假 IP + `dump.db` 里的缓存记录 |
| 5 | Task 3：`dig mail.example.com` + 缓存 NS 记录 |
| 6 | Task 4：`grep attacker32` 有、`grep google` 空 |
| 7 | Task 5：三条 grep（1 有 2 空） |
| 8 | `dcdown` 后 `docker ps` 为空 |
| 9 | 远程：4 个容器 + 三条 dig 基线 |
| 10 | 远程 Task 2：Wireshark 两条 query |
| 11 | 远程 Task 3：`xxd` 偏移 + 伪造应答展开 |
| 12 | 远程 Task 4：`attempt #N` + 缓存 `ns.attacker32.com` |
| 13 | 远程 Task 5：两条 dig + 抓包 `10.9.0.53 → 10.9.0.153` |

### 3.4 打包提交

**代码**（在 VM 里或 Windows 上都行）：

```bash
cd ~/lab13/code
zip -j ~/Lab13_code_2023141420127.zip *.py *.c README.md
unzip -l ~/Lab13_code_2023141420127.zip
```

**预期**：列出 10 个文件（本地 5 个 `spoof_dns_task*.py` + 远程 `gen_dns_request.py`、`gen_dns_response.py`、`display_dns.py`、`attack.c` + `README.md`）。
用 Windows 打包也可以：选中 `lab13_code` 里的文件 → 右键 → 压缩为 ZIP → 改名。

**文档**：用 Word/WPS 写完导出 PDF，命名 `Lab13_doc_2023141420127.pdf`。

---

## 4 故障排查速查表

| 症状 | 原因 | 处理 |
|---|---|---|
| `dcbuild` 卡在 Pulling / 超时 | Docker Hub 连不上 | 见 1.2 节的 daemon.json 镜像加速；或先在别的实验里拉过 `seed-server:bind` |
| 拉镜像报 `TLS handshake timeout` / `connection reset` | Docker Hub 被墙 | 用镜像站拉下来再改标签：<br>`docker pull docker.m.daocloud.io/handsonsecurity/seed-server:bind`<br>`docker tag docker.m.daocloud.io/handsonsecurity/seed-server:bind handsonsecurity/seed-server:bind`<br>对 `seed-ubuntu:large` 同样处理一遍 |
| `dcup` 报 `Pool overlaps with other one on this address space` | 旧实验的 10.9.0.0/24 网络还在 | 到旧实验目录 `dcdown`；`docker network ls` 删掉 `net-10.9.0.0`/`seed-net`；`docker network prune` |
| `docksh`/`dockps` 提示 command not found | 别名没生效（用了 sh 或非交互 shell） | 直接用 `docker ps --format "{{.ID}}\t{{.Names}}"`、`docker exec -it <id> bash` |
| 攻击脚本一跑就 `No such device` | `IFACE` 写错 / 网桥重建了 | `ip -br addr \| grep 10.9.0.1` 重查；容器重建后网桥名会变 |
| 脚本运行没反应，dig 还是真实 IP | 没清缓存 / 没加 sudo / 过滤条件错 | `rndc flush`；`sudo python3`；`tcpdump` 看有没有出站查询 |
| dig 偶尔成功偶尔失败 | 抢包时间差不够 | 加 tc 延时（1.4 ④）或重跑几次 |
| `rndc: command not found` | 在错误的位置执行 | `rndc` 必须在 **local-dns-server 容器**里跑 |
| 远程攻击跑了几分钟没成功 | ①`chksum` 没置 0 ②偏移错 ③NS1/NS2 过期 | 按 2.3、2.4 逐项核对；把 `SPOOF_PER_REQUEST` 调大 |
| Wireshark 抓不到包 | 选错接口 | 选 `br-xxxx`（10.9.0.1 那个），不是 `ens33` |
| `dig www.example.com` 一直超时 | VM 出不了外网 | 修网络（0.3.1 节）；本实验强依赖外网 |
| `dig` 返回 `198.18.x.x` 这类地址 | 主机代理的 TUN 在劫持 DNS（fake-IP） | 关掉 TUN 模式，见 0.3.1 的 **D** |

---

## 5 附录：命令速查

```bash
# —— 环境 ——
ip -br addr | grep 10.9.0.1        # 查网桥名
dockps                            # 列容器
docksh <id前4位>                  # 进容器
sudo tcpdump -i br-xxxx -n udp port 53

# —— 本地 DNS 服务器（容器内）——
rndc flush                        # 清缓存
rndc dumpdb -cache                # 导出缓存到 /var/cache/bind/dump.db
grep -n "example.com" /var/cache/bind/dump.db

# —— 攻击 ——
sudo python3 spoof_dns_taskN.py   # 本地实验（N=1..5）
gcc -o attack attack.c && sudo ./attack   # 远程实验

# —— 收尾 ——
dcdown
```

**代码文件一览**（`D:\forcollege\wlgfjs\实验13-DNS欺骗实验\lab13_code\`）：

| 文件 | 用途 | 对应任务 |
|---|---|---|
| `spoof_dns_task1.py` | 直接骗用户机 | 本地 Task 1 |
| `spoof_dns_task2.py` | 投毒 Answer 段 | 本地 Task 2 |
| `spoof_dns_task3.py` | 投毒 NS 记录 | 本地 Task 3 |
| `spoof_dns_task4.py` | 两条 NS（含 google.com） | 本地 Task 4 |
| `spoof_dns_task5.py` | 伪造 Additional 段 | 本地 Task 5 |
| `gen_dns_request.py` | 生成 `ip_req.bin` | 远程 Task 2 |
| `gen_dns_response.py` | 生成 `ip_resp.bin` | 远程 Task 3 |
| `attack.c` | Kaminsky 攻击主程序 | 远程 Task 4 |
| `display_dns.py` | 解析 bin 模板 | 远程 Task 2/3 |
| `set_iface.sh` | 一键把 5 个脚本的 `IFACE` 换成真实网桥名 | 本地实验准备 |
| `README.md` | 代码说明（打包提交时一并放进去更规范） | — |
