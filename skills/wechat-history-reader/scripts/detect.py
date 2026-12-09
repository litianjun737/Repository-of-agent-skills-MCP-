"""自动探测本机微信环境：进程、版本、数据目录、账号列表。

产出 env.json，供后续步骤使用。任何一台 Windows 上都能跑，不需要改代码。

用法:
    python detect.py                      # 自动探测，写入 env.json
    python detect.py --env my_env.json    # 指定输出文件
"""
import argparse
import ctypes
import ctypes.wintypes as wt
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wcdb import PAGE_SZ  # noqa: E402


def _utf8():
    try:
        if (sys.stdout.encoding or "").lower().replace("-", "") != "utf8":
            sys.stdout.reconfigure(encoding="utf-8")
            sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass


def wechat_pids():
    """返回 [(pid, 内存KB), ...]，按内存占用降序（最大的通常是主进程）。"""
    if sys.platform != "win32":
        return []
    r = subprocess.run(
        ["tasklist", "/FI", "IMAGENAME eq Weixin.exe", "/FO", "CSV", "/NH"],
        capture_output=True, text=True, errors="replace", encoding="mbcs")
    out = []
    for line in r.stdout.strip().split("\n"):
        if not line.strip():
            continue
        p = line.strip('"').split('","')
        if len(p) >= 5:
            try:
                mem = int(p[4].replace(",", "").replace(" K", "").strip() or "0")
                out.append((int(p[1]), mem))
            except ValueError:
                continue
    out.sort(key=lambda x: x[1], reverse=True)
    return out


def wechat_version(pid):
    """读取微信进程主程序的文件版本。失败返回 None。"""
    if sys.platform != "win32" or not pid:
        return None
    psapi = ctypes.WinDLL("psapi")
    kernel32 = ctypes.WinDLL("kernel32")
    h = kernel32.OpenProcess(0x1000, False, pid)
    if not h:
        return None
    try:
        buf = ctypes.create_unicode_buffer(1024)
        if not psapi.GetModuleFileNameExW(h, None, buf, 1024):
            return None
        exe = buf.value
    finally:
        kernel32.CloseHandle(h)
    if not exe or not os.path.exists(exe):
        return exe or None
    ver = ctypes.WinDLL("version")
    size = ver.GetFileVersionInfoSizeW(exe, None)
    if not size:
        return exe
    blob = ctypes.create_string_buffer(size)
    if not ver.GetFileVersionInfoW(exe, None, size, blob):
        return exe
    lpv = ctypes.c_void_p()
    lpc = ctypes.c_uint()

    class VS(ctypes.Structure):
        _fields_ = [("wVL", wt.WORD), ("wPL", wt.WORD), ("pd", wt.DWORD),
                    ("fvms", wt.DWORD), ("fvls", wt.DWORD), ("d1", wt.DWORD),
                    ("d2", wt.DWORD), ("pvms", wt.DWORD), ("pvls", wt.DWORD)]

    if ver.VerQueryValueW(blob, "\\", ctypes.byref(lpv), ctypes.byref(lpc)):
        v = ctypes.cast(lpv, ctypes.POINTER(VS)).contents
        nums = (v.fvms >> 16, v.fvms & 0xFFFF, v.fvls >> 16, v.fvls & 0xFFFF)
        return {"exe": exe, "version": ".".join(map(str, nums))}
    return {"exe": exe, "version": None}


def candidate_roots():
    """微信数据目录的可能位置，按可能性排序。"""
    roots = []
    home = os.path.expanduser("~")
    appdata = os.environ.get("APPDATA", "")
    # 1) 用户文档 / 常见默认位置
    for p in [
        os.path.join(home, "Documents", "xwechat_files"),
        os.path.join(home, "xwechat_files"),
        os.path.join(appdata, "Tencent", "xwechat", "xwechat_files"),
        os.path.join(home, "WeChat Files"),
    ]:
        roots.append(p)
    # 2) 各盘符根目录（微信常把数据放在 D:\xwechat_files 这类位置）
    if sys.platform == "win32":
        for d in "CDEFGHIJKLMNOPQRSTUVWXYZ":
            roots.append(f"{d}:\\xwechat_files")
            roots.append(f"{d}:\\WeChat\\xwechat_files")
            roots.append(f"{d}:\\微信\\xwechat_files")
    # 3) 配置文件里指定的位置
    cfg_dir = os.path.join(appdata, "Tencent", "xwechat", "config")
    if os.path.isdir(cfg_dir):
        import glob
        for ini in glob.glob(os.path.join(cfg_dir, "*.ini")):
            try:
                with open(ini, "r", encoding="utf-8", errors="replace") as f:
                    for line in f:
                        line = line.strip()
                        if "=" in line and ("path" in line.lower() or "dir" in line.lower()):
                            roots.append(line.split("=", 1)[1].strip())
            except Exception:
                pass
    seen = set()
    return [r for r in roots if r and not (r in seen or seen.add(r))]


def scan_accounts(root):
    """返回 [(wxid, db_storage路径, 库数量, 总MB), ...]"""
    if not root or not os.path.isdir(root):
        return []
    out = []
    try:
        entries = sorted(os.listdir(root))
    except Exception:
        return out
    for name in entries:
        d = os.path.join(root, name, "db_storage")
        if not os.path.isdir(d):
            continue
        n = tot = 0
        for _r, _d, files in os.walk(d):
            for fn in files:
                if fn.endswith(".db") and not fn.endswith(("-wal", "-shm")):
                    try:
                        tot += os.path.getsize(os.path.join(_r, fn))
                        n += 1
                    except OSError:
                        pass
        out.append((name, d, n, round(tot / 1024 / 1024, 1)))
    return out


def main():
    _utf8()
    ap = argparse.ArgumentParser(description="探测本机微信环境")
    ap.add_argument("--env", default="env.json", help="输出的配置文件路径")
    args = ap.parse_args()

    print("=" * 62)
    print("  微信环境探测")
    print("=" * 62)

    pids = wechat_pids()
    if not pids:
        print("\n[!] 没找到运行中的微信（Weixin.exe）。")
        print("    请先启动微信并完成登录，再重新运行本脚本。")
        print("    注意：密钥是从微信进程内存里提取的，微信必须开着。")
        env = {"running": False, "pids": [], "accounts": []}
        with open(args.env, "w", encoding="utf-8") as f:
            json.dump(env, f, indent=2, ensure_ascii=False)
        return 1

    ver = wechat_version(pids[0][0])
    print(f"\n[+] 微信运行中：{len(pids)} 个进程，主进程 PID={pids[0][0]}")
    if isinstance(ver, dict):
        print(f"    程序：{ver.get('exe')}")
        print(f"    版本：{ver.get('version')}")
        vstr = ver.get("version") or ""
        try:
            major, minor = int(vstr.split(".")[0]), int(vstr.split(".")[1])
            if major < 4:
                print("    [!] 微信 3.x 及更早版本不支持，请升级到 4.0 以上。")
        except (ValueError, IndexError):
            pass

    print("\n[*] 扫描数据目录...")
    found = []
    for root in candidate_roots():
        for acc in scan_accounts(root):
            if acc not in found:
                found.append(acc)
    if not found:
        print("\n[!] 没扫描到任何账号数据目录。")
        print("    如果你的微信数据放在别的位置，直接用 --db-dir 手动指定，例如：")
        print(r'    python extract_keys.py --db-dir "D:\xwechat_files\wxid_xxxx\db_storage"')
        env = {"running": True, "pids": [p[0] for p in pids],
               "version": ver.get("version") if isinstance(ver, dict) else None,
               "accounts": []}
        with open(args.env, "w", encoding="utf-8") as f:
            json.dump(env, f, indent=2, ensure_ascii=False)
        return 1

    print(f"\n[+] 找到 {len(found)} 个账号：\n")
    print(f"    {'#':<3}{'账号':<28}{'库':>5}{'大小':>10}")
    print("    " + "-" * 46)
    for i, (name, d, n, mb) in enumerate(found, 1):
        print(f"    {i:<3}{name:<28}{n:>5}{mb:>9.1f}M")

    chosen = found[0]
    if len(found) > 1:
        print("\n[?] 检测到多个账号。密钥只属于【当前微信里登录的那个账号】。")
        try:
            sel = input("    请输入序号选择（直接回车 = 选第 1 个）：").strip()
            if sel:
                chosen = found[int(sel) - 1]
        except (EOFError, ValueError, IndexError):
            print("    输入无效，使用第 1 个。")

    env = {
        "running": True,
        "pids": [p[0] for p in pids],
        "version": ver.get("version") if isinstance(ver, dict) else None,
        "wechat_exe": ver.get("exe") if isinstance(ver, dict) else None,
        "db_dir": chosen[1],
        "account": chosen[0],
        "accounts": [{"name": a[0], "db_dir": a[1], "dbs": a[2], "mb": a[3]} for a in found],
    }
    with open(args.env, "w", encoding="utf-8") as f:
        json.dump(env, f, indent=2, ensure_ascii=False)

    print(f"\n[+] 已选择：{chosen[0]}")
    print(f"    数据目录：{chosen[1]}")
    print(f"\n[+] 配置写入 {os.path.abspath(args.env)}")
    print("    下一步：python extract_keys.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
