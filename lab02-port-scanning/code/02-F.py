#!/usr/bin/env python3
"""
02-F.py  TCP FIN 扫描（学生补全版）

原理简述：
  1. 向目标端口发送带 FIN 标志的 TCP 包
  2. 根据响应判断端口状态（RFC 793）：
       - 收到 RST+ACK  => 端口关闭 (Closed)
       - 没有任何响应 => 开放或被过滤 (Open|Filtered)
  3. 注意：不能把“无响应”直接判定为 Open
  4. Windows 等系统不一定严格遵循该规则，结果可能与 Linux 不同

学生任务：
  - 在 build_fin_packet() 中补全 TCP 标志位设置
  - 其他收发与环境适配代码已给出，可直接参考 01-S.py

运行提示：
  - Windows:  管理员权限 + Npcap
  - Linux/WSL: sudo python 02-F.py
  - 仅扫描已授权目标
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
DST_IP = "127.0.0.1"
DST_PORT = 8000
TIMEOUT = 3


def detect_environment() -> str:
    """识别当前运行环境，返回: windows / wsl / linux"""
    system = platform.system().lower()
    if system.startswith("win"):
        return "windows"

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
    """统一本机地址写法。"""
    if ip == "localhost":
        return "127.0.0.1"
    return ip


def prepare_scapy(env: str, dst_ip: str) -> None:
    """按环境做 Scapy 初始化。"""
    conf.verb = 0

    if env in ("linux", "wsl") and is_loopback(dst_ip):
        try:
            conf.L3socket = L3RawSocket
            print("[*] 已切换 L3RawSocket（本机回环更稳定）")
        except Exception as exc:
            print(f"[!] 切换 L3RawSocket 失败: {exc}")


def resolve_iface(env: str, target_ip: str):
    """根据目标 IP 选择抓包网卡。"""
    ifaces = []
    try:
        ifaces = list(get_if_list())
    except Exception:
        ifaces = []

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

    try:
        return conf.route.route(target_ip)[0]
    except Exception:
        return conf.iface


def build_fin_packet(dst_ip: str, dst_port: int, src_port: int):
    # 只置 FIN 标志位
    flags = "F"

    return IP(dst=dst_ip) / TCP(
        sport=src_port,
        dport=dst_port,
        flags=flags,
    )


def recv_by_sr1(pkt, timeout: int):
    """方式一：经典 sr1（一发一收）。"""
    try:
        return sr1(pkt, timeout=timeout, verbose=0)
    except PermissionError:
        raise
    except Exception as exc:
        print(f"[!] sr1 失败: {exc}")
        return None


def recv_by_sniff(pkt, dst_ip: str, dst_port: int, src_port: int, iface, timeout: int):
    """方式二：先抓包，再发送（适配 WSL/部分回环场景）。"""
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
        send(pkt, verbose=0)
        time.sleep(timeout)
        try:
            sniffer.stop()
        except Exception:
            pass

        for item in sniffer.results:
            if item.haslayer(TCP):
                return item
        return None
    except PermissionError:
        raise
    except Exception as exc:
        print(f"[!] sniff+send 失败: {exc}")
        return None


def fin_scan(dst_ip: str, dst_port: int, timeout: int = 3):
    """执行一次 FIN 扫描，自动选择更适合当前环境的收发方式。"""
    env = detect_environment()
    dst_ip = normalize_ip(dst_ip)
    prepare_scapy(env, dst_ip)

    src_port = int(RandShort())
    iface = resolve_iface(env, dst_ip)
    fin_pkt = build_fin_packet(dst_ip, dst_port, src_port)

    print(f"[*] 运行环境 : {env}")
    print(f"[*] 扫描方式 : FIN")
    print(f"[*] 目标地址 : {dst_ip}:{dst_port}")
    print(f"[*] 源端口   : {src_port}")
    print(f"[*] 抓包网卡 : {iface}")

    if env == "wsl" and is_loopback(dst_ip):
        print("[*] 收发策略 : sniff+send（WSL 本机）")
        resp = recv_by_sniff(fin_pkt, dst_ip, dst_port, src_port, iface, timeout)
    else:
        print("[*] 收发策略 : sr1")
        resp = recv_by_sr1(fin_pkt, timeout)
        if resp is None:
            print("[*] sr1 无响应，尝试 sniff+send 兜底")
            resp = recv_by_sniff(fin_pkt, dst_ip, dst_port, src_port, iface, timeout)

    return resp, src_port, env


def is_rst_ack(flags) -> bool:
    """
    判断响应是否为 RST（含 RST+ACK）。

    RFC 793 规定：FIN 探测收到 RST 即说明端口关闭。
    Windows 对关闭端口通常回 RST+ACK（显示为 "RA"），但也可能只回 RST（"R"），
    因此这里按 RST 标志位（0x04）判断，比只匹配 "RA" 更稳妥。
    """
    return bool(int(flags) & 0x04)


def judge_result(resp) -> str:
    """
    FIN 扫描结果判断：
      - 无响应     => Open|Filtered
      - RST/ACK    => Closed
    """
    if resp is None:
        return "Open|Filtered"

    if not resp.haslayer(TCP):
        print(f"[*] 非 TCP 响应 : {resp.summary()}")
        return "Filtered"

    flags = resp.getlayer(TCP).flags
    print(f"[*] 响应标志 : {flags}")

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
        print("    1) 使用 sudo 运行：sudo python 02-F.py")
        print("    2) 确认当前用户具备 CAP_NET_RAW 权限")


def main():
    env = detect_environment()
    dst_ip = normalize_ip(DST_IP)

    try:
        resp, _src_port, env = fin_scan(dst_ip, DST_PORT, TIMEOUT)
    except NotImplementedError as exc:
        print(f"[!] 尚未完成学生任务: {exc}")
        return
    except PermissionError:
        print_hint(env)
        return
    except OSError as exc:
        print(f"[!] 系统错误: {exc}")
        print_hint(env)
        return

    result = judge_result(resp)
    print(f"[+] 扫描结果 : {result}")


if __name__ == "__main__":
    main()
