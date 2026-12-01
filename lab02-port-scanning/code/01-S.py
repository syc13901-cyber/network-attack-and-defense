#!/usr/bin/env python3
"""
01-S.py  TCP SYN 扫描（半开扫描）示例

原理简述：
  1. 向目标端口发送只带 SYN 标志的 TCP 包
  2. 根据响应判断端口状态：
       - 收到 SYN+ACK  => 端口开放 (Open)
       - 收到 RST+ACK  => 端口关闭 (Closed)
       - 没有任何响应 => 开放或被过滤 (Open|Filtered)
  3. 若端口开放，主动发送 RST，不完成三次握手（因此叫“半开扫描”）

运行环境适配：
  - Windows：需安装 Npcap（勾选 WinPcap API 兼容），建议“以管理员身份”运行
  - WSL：访问 127.0.0.1 常走 loopback0，本脚本会自动识别
  - 原生 Linux：本机回环通常是 lo；远程目标直接走默认网卡

运行提示：
  - 需要管理员/root 权限（原始套接字）
  - 仅扫描已授权的实验目标
  - 可先启动：python -m http.server 8000
  - 再执行：
      Windows:  python 01-S.py
      Linux/WSL: sudo python 01-S.py
"""

from scapy.all import *
from scapy.layers.inet import IP, TCP
import os
import platform
import subprocess
import time


# =========================
# 1. 扫描参数（按实验环境修改）
# =========================
DST_IP = "127.0.0.1"   # 目标地址：建议先用本机验证
DST_PORT = 8000        # 目标端口：可改成未监听端口对比结果
TIMEOUT = 3            # 等待响应的超时时间（秒）


def detect_environment() -> str:
    """
    识别当前运行环境，返回: windows / wsl / linux

    学生机器常见三类环境，收发包路径不同，需要区别处理。
    """
    system = platform.system().lower()
    if system.startswith("win"):
        return "windows"

    # WSL 特征：内核名含 microsoft，或存在 WSLInterop
    release = platform.release().lower()
    if "microsoft" in release or "wsl" in release:
        return "wsl"
    if os.path.exists("/proc/sys/fs/binfmt_misc/WSLInterop"):
        return "wsl"

    return "linux"


def is_loopback(ip: str) -> bool:
    """判断是否为本机回环地址。"""
    return ip in ("127.0.0.1", "localhost", "::1")


def normalize_ip(ip: str) -> str:
    """统一本机地址写法，避免 localhost 在部分环境下解析异常。"""
    if ip == "localhost":
        return "127.0.0.1"
    return ip


def prepare_scapy(env: str, dst_ip: str) -> None:
    """
    按环境做 Scapy 初始化。

    Linux/WSL 扫描本机时，常需要 L3RawSocket，否则回环收发包不稳定。
    Windows 依赖 Npcap，一般使用 Scapy 默认配置即可。
    """
    conf.verb = 0

    if env in ("linux", "wsl") and is_loopback(dst_ip):
        try:
            conf.L3socket = L3RawSocket
            print("[*] 已切换 L3RawSocket（本机回环更稳定）")
        except Exception as exc:
            print(f"[!] 切换 L3RawSocket 失败: {exc}")


def resolve_iface(env: str, target_ip: str):
    """
    根据目标 IP 选择抓包网卡。

    - Windows: 使用 Scapy 路由表
    - WSL: 优先读系统路由（127.0.0.1 常为 loopback0）
    - Linux: 本机优先 lo，其余走 Scapy 路由
    """
    ifaces = []
    try:
        ifaces = list(get_if_list())
    except Exception:
        ifaces = []

    # Linux 系：优先用 `ip route get`
    if env in ("linux", "wsl"):
        try:
            output = subprocess.check_output(
                ["ip", "route", "get", target_ip],
                text=True,
                stderr=subprocess.DEVNULL,
            )
            parts = output.split()
            if "dev" in parts:
                return parts[parts.index("dev") + 1]
        except Exception:
            pass

        if is_loopback(target_ip):
            if env == "wsl" and "loopback0" in ifaces:
                return "loopback0"
            if "lo" in ifaces:
                return "lo"

    # Windows / 通用回退：Scapy 路由
    try:
        return conf.route.route(target_ip)[0]
    except Exception:
        return conf.iface


def build_syn_packet(dst_ip: str, dst_port: int, src_port: int):
    """
    构造 TCP SYN 探测包。

    flags="S" 表示只设置 SYN 标志。
    增加 MSS 选项可以让报文更接近真实扫描工具（如 Nmap）的行为。
    """
    return IP(dst=dst_ip) / TCP(
        sport=src_port,
        dport=dst_port,
        flags="S",
        seq=1000,
        window=1024,
        options=[("MSS", 1460)],
    )


def recv_by_sr1(syn_pkt, timeout: int):
    """
    方式一：经典 sr1（一发一收）。

    在原生 Linux / Windows 上通常更简单；
    在 WSL 回环上可能收不到应答，需要换方式二。
    """
    try:
        return sr1(syn_pkt, timeout=timeout, verbose=0)
    except PermissionError:
        raise
    except Exception as exc:
        print(f"[!] sr1 失败: {exc}")
        return None


def recv_by_sniff(syn_pkt, dst_ip: str, dst_port: int, src_port: int, iface, timeout: int):
    """
    方式二：先抓包，再发送（适配 WSL/部分回环场景）。

    思路：
      1. 在正确网卡上启动 AsyncSniffer
      2. 发送 SYN
      3. 从抓到的包里找 TCP 响应
    """
    bpf = (
        f"tcp and src host {dst_ip} "
        f"and src port {dst_port} "
        f"and dst port {src_port}"
    )

    try:
        sniffer = AsyncSniffer(
            iface=iface,
            filter=bpf,
            store=True,
            timeout=timeout + 1,
        )
        sniffer.start()
        time.sleep(0.2)
        send(syn_pkt, verbose=0)
        time.sleep(timeout)
        try:
            sniffer.stop()
        except Exception:
            pass

        for pkt in sniffer.results:
            if pkt.haslayer(TCP):
                return pkt
        return None
    except PermissionError:
        raise
    except Exception as exc:
        print(f"[!] sniff+send 失败: {exc}")
        return None


def syn_scan(dst_ip: str, dst_port: int, timeout: int = 3):
    """
    执行一次 SYN 扫描，自动选择更适合当前环境的收发方式。
    """
    env = detect_environment()
    dst_ip = normalize_ip(dst_ip)
    prepare_scapy(env, dst_ip)

    src_port = int(RandShort())
    iface = resolve_iface(env, dst_ip)
    syn_pkt = build_syn_packet(dst_ip, dst_port, src_port)

    print(f"[*] 运行环境 : {env}")
    print(f"[*] 扫描方式 : SYN")
    print(f"[*] 目标地址 : {dst_ip}:{dst_port}")
    print(f"[*] 源端口   : {src_port}")
    print(f"[*] 抓包网卡 : {iface}")

    resp = None

    # 策略：
    #   WSL 回环 -> 直接 sniff+send（sr1 在此场景常失败）
    #   其他环境 -> 先 sr1，失败再 fallback 到 sniff+send
    if env == "wsl" and is_loopback(dst_ip):
        print("[*] 收发策略 : sniff+send（WSL 本机）")
        resp = recv_by_sniff(syn_pkt, dst_ip, dst_port, src_port, iface, timeout)
    else:
        print("[*] 收发策略 : sr1")
        resp = recv_by_sr1(syn_pkt, timeout)
        if resp is None:
            print("[*] sr1 无响应，尝试 sniff+send 兜底")
            resp = recv_by_sniff(syn_pkt, dst_ip, dst_port, src_port, iface, timeout)

    return resp, src_port, env


def is_syn_ack(flags) -> bool:
    """判断是否为 SYN+ACK。"""
    return flags == 0x12 or str(flags) == "SA"


def is_rst_ack(flags) -> bool:
    """判断是否为 RST+ACK。"""
    return flags == 0x14 or str(flags) == "RA"


def judge_result(resp, dst_ip: str, dst_port: int, src_port: int) -> str:
    """
    根据响应标志位判断端口状态，并在开放时发送 RST。
    """
    if resp is None:
        return "Open|Filtered"

    if not resp.haslayer(TCP):
        print(f"[*] 非 TCP 响应 : {resp.summary()}")
        return "Filtered"

    flags = resp.getlayer(TCP).flags
    print(f"[*] 响应标志 : {flags}")

    if is_syn_ack(flags):
        # 半开扫描：确认开放后立刻 RST，不建立完整连接
        rst_pkt = IP(dst=dst_ip) / TCP(
            sport=src_port,
            dport=dst_port,
            flags="R",
        )
        send(rst_pkt, verbose=0)
        return "Open"

    if is_rst_ack(flags):
        return "Closed"

    return f"Unexpected({flags})"


def print_hint(env: str) -> None:
    """权限或驱动异常时给出环境相关提示。"""
    print("[!] 发送/抓包失败，请检查权限和驱动：")
    if env == "windows":
        print("    1) 以管理员身份运行终端")
        print("    2) 安装 Npcap，并启用 WinPcap API 兼容模式")
    else:
        print("    1) 使用 sudo 运行：sudo python 01-S.py")
        print("    2) 确认当前用户具备 CAP_NET_RAW 权限")


def main():
    env = detect_environment()
    dst_ip = normalize_ip(DST_IP)

    try:
        resp, src_port, env = syn_scan(dst_ip, DST_PORT, TIMEOUT)
    except PermissionError:
        print_hint(env)
        return
    except OSError as exc:
        # Windows 未装 Npcap、Linux 权限不足等常见情况
        print(f"[!] 系统错误: {exc}")
        print_hint(env)
        return

    result = judge_result(resp, dst_ip, DST_PORT, src_port)
    print(f"[+] 扫描结果 : {result}")


if __name__ == "__main__":
    main()
