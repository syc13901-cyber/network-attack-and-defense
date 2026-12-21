# Lab13 代码说明（DNS 欺骗实验）

本目录是实验 13 用到的全部代码，可直接放进 Labsetup 的 `volumes/` 目录里运行。

## 文件与任务对应

| 文件 | 用途 | 对应任务 |
|---|---|---|
| `spoof_dns_task1.py` | 嗅探用户查询，直接伪造应答给用户机（不污染缓存） | 本地 Task 1 |
| `spoof_dns_task2.py` | 嗅探本地 DNS 出站查询，投毒 Answer 段 | 本地 Task 2 |
| `spoof_dns_task3.py` | 在 Authority 段投毒 `example.com` 的 NS 记录 | 本地 Task 3 |
| `spoof_dns_task4.py` | 同时塞 `example.com` 和 `google.com` 两条 NS，观察 bailiwick | 本地 Task 4 |
| `spoof_dns_task5.py` | 伪造 Authority + Additional 段 | 本地 Task 5 |
| `gen_dns_request.py` | Scapy 生成查询模板 `ip_req.bin` | 远程 Task 2 |
| `gen_dns_response.py` | Scapy 生成**推荐(referral)型**伪造应答模板 `ip_resp.bin` | 远程 Task 3 |
| `attack.c` | Kaminsky 攻击主程序（三层 raw socket / 二层 AF_PACKET 两种模式） | 远程 Task 4 |
| `spoof_referral.py` | 单发推荐型伪造应答（精确匹配事务 ID，用于验证报文结构） | 远程 Task 3/5 |
| `display_dns.py` | 把 `.bin` 里的 IP 包解析出来看 | 远程 Task 2/3 |
| `set_iface.sh` | 自动把 5 个本地脚本的 `IFACE` 换成真实网桥名 | 本地实验准备 |

## 本地实验

```bash
cd ~/lab13/local/volumes
bash set_iface.sh                 # 自动写入当前网桥名
sudo python3 spoof_dns_task1.py   # Task 1，以此类推
```

## 远程实验

```bash
cd ~/lab13/remote/volumes
python3 gen_dns_request.py        # 生成 ip_req.bin
python3 gen_dns_response.py       # 生成 ip_resp.bin（推荐型）
gcc -O2 -o attack attack.c
sudo ./attack                     # 三层发送
sudo ./attack br-xxxxxxxx         # 二层注入（绕开源端口改写）
```

知识点（本机实测得出，和讲义 2020 年的写法不同）：

1. **应答必须是推荐(referral)格式**：`ancount=0`、只带 Authority 的 NS、`aa=0`。
   BIND 9.16 会忽略正向应答里附带的 Authority 段，用"带答案"的写法投毒必然失败。
2. `gen_dns_response.py` 里 IP 层的 `chksum=0` 不能删：C 程序会改源 IP，校验和要留给内核重算。
3. 二层模式必须自己算 IP 和 UDP 校验和（内核不会替 AF_PACKET 发送的帧补校验和）。
4. 远端权威服务器已从 iana-servers 迁到 Cloudflare，`attack.c` 顶部的 `NS[]` 要先用
   `dig NS example.com` 核对再改；照抄讲义里的 `199.43.133.53` 会因源地址不匹配而失败。
