"""一步提取全部数据库密钥：内存扫描 Config.Cipher → XOR 解码 → HMAC 校验。

产出 all_keys.json。耗时主要在内存扫描（几百 MB ~ 数 GB），通常 2~8 分钟。

用法:
    python extract_keys.py                              # 用 detect.py 探测到的账号
    python extract_keys.py --db-dir "D:\\...\\db_storage" # 手动指定
    python extract_keys.py --out my_keys.json
"""
import argparse
import ctypes
import ctypes.wintypes as wt
import hashlib
import json
import os
import re
import struct
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wcdb import PAGE_SZ, KEY_SZ, KNOWN_MASK, verify_enc_key, xor_repeat  # noqa: E402


def _utf8():
    try:
        if (sys.stdout.encoding or "").lower().replace("-", "") != "utf8":
            sys.stdout.reconfigure(encoding="utf-8")
            sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass


# ---------- 内存扫描 ----------
NEEDLE = b"com.Tencent.WCDB.Config.Cipher"
MAX_USER_ADDRESS = 0x0000_8000_0000_0000
BLOB_MAX = 1024
MEM_COMMIT = 0x1000
READABLE = {0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80}
kernel32 = ctypes.windll.kernel32


class MBI(ctypes.Structure):
    _fields_ = [
        ("BaseAddress", ctypes.c_uint64), ("AllocationBase", ctypes.c_uint64),
        ("AllocationProtect", wt.DWORD), ("_pad1", wt.DWORD),
        ("RegionSize", ctypes.c_uint64), ("State", wt.DWORD),
        ("Protect", wt.DWORD), ("Type", wt.DWORD), ("_pad2", wt.DWORD),
    ]


def _read_mem(h, addr, sz):
    buf = ctypes.create_string_buffer(sz)
    n = ctypes.c_size_t(0)
    if kernel32.ReadProcessMemory(h, ctypes.c_uint64(addr), buf, sz, ctypes.byref(n)):
        return buf.raw[: n.value]
    return None


def _enum_regions(h):
    regs, addr, mbi = [], 0, MBI()
    while addr < 0x7FFFFFFFFFFF:
        if kernel32.VirtualQueryEx(h, ctypes.c_uint64(addr), ctypes.byref(mbi),
                                   ctypes.sizeof(mbi)) == 0:
            break
        if (mbi.State == MEM_COMMIT and mbi.Protect in READABLE
                and 0 < mbi.RegionSize < 500 * 1024 * 1024):
            regs.append((mbi.BaseAddress, mbi.RegionSize))
        nxt = mbi.BaseAddress + mbi.RegionSize
        if nxt <= addr:
            break
        addr = nxt
    return regs


def _iter_chunks(regions, h, overlap=0, chunk_size=2 * 1024 * 1024):
    for base, size in regions:
        offset, tail, tail_base = 0, b"", base
        while offset < size:
            cur = min(chunk_size, size - offset)
            chunk = _read_mem(h, base + offset, cur) or b""
            data_base = tail_base if tail else base + offset
            data = tail + chunk
            if data:
                yield data_base, data
                tail = data[-overlap:] if overlap else b""
                tail_base = data_base + max(0, len(data) - len(tail)) if overlap else base + offset + cur
            else:
                tail, tail_base = b"", base + offset + cur
            offset += cur


def _u64(d, o):
    return struct.unpack_from("<Q", d, o)[0] if o >= 0 and o + 8 <= len(d) else 0


def _pids():
    import subprocess
    r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq Weixin.exe", "/FO", "CSV", "/NH"],
                       capture_output=True, text=True, errors="replace", encoding="mbcs")
    out = []
    for line in r.stdout.strip().split("\n"):
        if not line.strip():
            continue
        p = line.strip('"').split('","')
        if len(p) >= 5:
            try:
                out.append((int(p[1]), int(p[4].replace(",", "").replace(" K", "").strip() or "0")))
            except ValueError:
                pass
    out.sort(key=lambda x: x[1], reverse=True)
    return out


def dump_blobs(dump_dir):
    """扫描微信进程内存，把 Config.Cipher 里的 blob 落盘。这一步慢。"""
    blobs = []
    os.makedirs(dump_dir, exist_ok=True)
    for pid, _mem in _pids():
        h = kernel32.OpenProcess(0x0010 | 0x0400, False, pid)
        if not h:
            print(f"[WARN] 打不开进程 pid={pid}（权限不足？换个账号或重开微信试试）")
            continue
        try:
            regions = _enum_regions(h)
            needles = set()
            overlap = max(0, len(NEEDLE) - 1)
            for dbase, hay in _iter_chunks(regions, h, overlap=overlap):
                pos = hay.find(NEEDLE)
                while pos >= 0:
                    needles.add(dbase + pos)
                    pos = hay.find(NEEDLE, pos + 1)
            if not needles:
                continue
            pairs = [struct.pack("<Q", a) + struct.pack("<Q", len(NEEDLE)) for a in needles]
            for base, data in _iter_chunks(regions, h, overlap=0x80):
                for pat in pairs:
                    pos = data.find(pat)
                    while pos >= 0:
                        node = _read_mem(h, base + pos - 0x10, 0x50)
                        if node and len(node) >= 0x40 and _u64(node, 0x10) in needles \
                                and _u64(node, 0x18) == len(NEEDLE):
                            cptr = _u64(node, 0x28)
                            if 0x10000 <= cptr < MAX_USER_ADDRESS:
                                obj = _read_mem(h, cptr + 0x88, 0x28)
                                if obj and len(obj) >= 0x18:
                                    dptr, dlen = _u64(obj, 0x8), _u64(obj, 0x10)
                                    if 0 < dlen <= BLOB_MAX and 0x10000 <= dptr < MAX_USER_ADDRESS:
                                        blob = _read_mem(h, dptr, int(dlen))
                                        if blob and len(blob) == dlen:
                                            blobs.append(blob)
                        pos = data.find(pat, pos + 1)
        finally:
            kernel32.CloseHandle(h)
    for i, b in enumerate(blobs):
        with open(os.path.join(dump_dir, f"blob_{i:04d}.bin"), "wb") as f:
            f.write(b)
    return blobs


# ---------- 数据库与候选 ----------
def collect_db_files(db_dir):
    out = []
    for root, _d, files in os.walk(db_dir):
        for name in files:
            if not name.endswith(".db") or name.endswith(("-wal", "-shm")):
                continue
            path = os.path.join(root, name)
            if os.path.getsize(path) < PAGE_SZ:
                continue
            with open(path, "rb") as f:
                page1 = f.read(PAGE_SZ)
            out.append((os.path.relpath(path, db_dir), os.path.getsize(path),
                        page1[:16].hex(), page1))
    return out


def gen_candidates(blobs):
    """从 blob 里抽候选密钥：原样 + 用已知掩码 XOR 解码后，各取 32B 窗口。"""
    uniq, seen = [], set()
    for b in blobs:
        runs = []
        for m in re.finditer(rb"([0-9a-fA-F]{64,192})", b):
            runs.append(m.group(1).decode().lower())
        for m in re.finditer(rb"([0-9a-fA-F]{64,192})", xor_repeat(b, KNOWN_MASK)):
            runs.append(m.group(1).decode().lower())
        for run in runs:
            raw = bytes.fromhex(run)
            if len(raw) < KEY_SZ:
                continue
            pieces = {raw[:KEY_SZ], raw[-KEY_SZ:]}
            for s in range(0, len(raw) - KEY_SZ + 1):
                pieces.add(raw[s:s + KEY_SZ])
            for kb in pieces:
                if len(set(kb)) < 12:      # 过滤掉填充字节
                    continue
                h = kb.hex()
                if h not in seen:
                    seen.add(h)
                    uniq.append(kb)
    return uniq


def main():
    _utf8()
    if sys.platform != "win32":
        print("[!] 只支持 Windows。")
        return 1
    ap = argparse.ArgumentParser(description="提取微信数据库密钥")
    ap.add_argument("--db-dir", help="db_storage 目录，不传则读 env.json")
    ap.add_argument("--env", default="env.json")
    ap.add_argument("--out", default="all_keys.json")
    ap.add_argument("--dump-dir", default=os.path.join(tempfile.gettempdir(), "config_dump"))
    args = ap.parse_args()

    db_dir = args.db_dir
    if not db_dir and os.path.exists(args.env):
        with open(args.env, encoding="utf-8") as f:
            db_dir = json.load(f).get("db_dir")
    if not db_dir or not os.path.isdir(db_dir):
        print("[!] 找不到数据目录。先运行 detect.py，或用 --db-dir 手动指定。")
        return 1

    db_files = collect_db_files(db_dir)
    db_files.sort(key=lambda x: x[1])          # 小库先验证，快
    print(f"[*] 数据目录：{db_dir}")
    print(f"[*] 数据库：{len(db_files)} 个")

    print("\n[*] 扫描微信内存（这一步慢，通常 2~8 分钟，请别关微信）...")
    blobs = dump_blobs(args.dump_dir)
    print(f"[*] 抓到 {len(blobs)} 个 Config.Cipher blob")
    if not blobs:
        print("\n[!] 一个 blob 都没抓到。常见原因：")
        print("    1) 微信没在运行，或没登录 —— 必须登录状态")
        print("    2) 当前登录的账号跟你要导出的不是同一个 —— 密钥只属于登录中的账号")
        print("    3) 微信版本过新，内存结构变了")
        return 1

    cands = gen_candidates(blobs)
    print(f"[*] 候选密钥：{len(cands)} 个，开始逐库校验...")

    salt_to_db = {s: (rel, sz, p1) for rel, sz, s, p1 in db_files}
    found, remaining = {}, list(salt_to_db.keys())
    for k in cands:
        if not remaining:
            break
        hit = [s for s in remaining if verify_enc_key(k, salt_to_db[s][2])]
        for s in hit:
            found[s] = k.hex()
            remaining.remove(s)
        if hit:
            print(f"    [+] {k.hex()[:16]}...  命中 {len(hit)} 个库")

    print(f"\n[*] 结果：{len(found)}/{len(salt_to_db)} 个库拿到密钥")
    result = {}
    for rel, sz, s, _p1 in db_files:
        if s in found:
            result[rel] = {"enc_key": found[s], "salt": s, "size_mb": round(sz / 1024 / 1024, 1)}
            print(f"    OK      {rel}")
        else:
            print(f"    MISSING {rel}")
    if not result:
        print("\n[!] 一个都没配上。多半是账号选错了（内存里的密钥属于当前登录的账号）。")
        return 1

    result["_db_dir"] = db_dir
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    print(f"\n[+] 密钥写入 {os.path.abspath(args.out)}")
    print("    下一步：python decrypt.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
