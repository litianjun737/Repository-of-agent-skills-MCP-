"""按需解密数据库（别全解，动辄上 GB）。

用法:
    python decrypt.py                                   # 解密导出聊天必需的那几个库
    python decrypt.py "message/message_0.db"            # 只解指定的
    python decrypt.py --all                             # 全部解（慢、占空间）
    python decrypt.py --keys my_keys.json --out-dir ./dec
"""
import argparse
import hashlib
import hmac as hmac_mod
import json
import os
import sqlite3
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wcdb import (PAGE_SZ, SALT_SZ, IV_SZ, RESERVE_SZ, HMAC_SZ,  # noqa: E402
                  SQLITE_HDR, aes_cbc_decrypt)

# 导出聊天记录真正需要的库（会话、联系人、个人消息、公众号消息）
DEFAULT_DBS = [
    "session/session.db",
    "contact/contact.db",
    "message/message_0.db", "message/message_1.db", "message/message_2.db",
    "message/biz_message_0.db", "message/biz_message_1.db",
]


def _utf8():
    try:
        if (sys.stdout.encoding or "").lower().replace("-", "") != "utf8":
            sys.stdout.reconfigure(encoding="utf-8")
            sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass


def decrypt_db(db_path, out_path, enc_key):
    total_pages = (os.path.getsize(db_path) + PAGE_SZ - 1) // PAGE_SZ
    with open(db_path, "rb") as f:
        page1 = f.read(PAGE_SZ)

    salt = page1[:SALT_SZ]
    mac_salt = bytes(b ^ 0x3A for b in salt)
    mac_key = hashlib.pbkdf2_hmac("sha512", enc_key, mac_salt, 2, dklen=32)
    hm = hmac_mod.new(mac_key, page1[SALT_SZ: PAGE_SZ - RESERVE_SZ + IV_SZ], hashlib.sha512)
    hm.update(struct.pack("<I", 1))
    if hm.digest() != page1[PAGE_SZ - HMAC_SZ: PAGE_SZ]:
        return False, "HMAC 校验失败（密钥不对）"

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(db_path, "rb") as fin, open(out_path, "wb") as fout:
        for pgno in range(1, total_pages + 1):
            page = fin.read(PAGE_SZ)
            if len(page) < PAGE_SZ:
                if not page:
                    break
                page += b"\x00" * (PAGE_SZ - len(page))
            iv = page[PAGE_SZ - RESERVE_SZ: PAGE_SZ - RESERVE_SZ + IV_SZ]
            if pgno == 1:
                dec = aes_cbc_decrypt(enc_key, iv, page[SALT_SZ: PAGE_SZ - RESERVE_SZ])
                out = SQLITE_HDR + dec + b"\x00" * RESERVE_SZ
            else:
                dec = aes_cbc_decrypt(enc_key, iv, page[: PAGE_SZ - RESERVE_SZ])
                out = dec + b"\x00" * RESERVE_SZ
            fout.write(out)
    return True, f"{total_pages} 页"


def main():
    _utf8()
    ap = argparse.ArgumentParser(description="解密微信数据库")
    ap.add_argument("dbs", nargs="*", help="要解的相对路径，不传则用默认组合")
    ap.add_argument("--all", action="store_true", help="解密全部库")
    ap.add_argument("--keys", default="all_keys.json")
    ap.add_argument("--db-dir", help="加密库目录，默认取 all_keys.json 里的记录")
    ap.add_argument("--out-dir", default="decrypted")
    args = ap.parse_args()

    if not os.path.exists(args.keys):
        print(f"[!] 找不到 {args.keys}，先运行 extract_keys.py。")
        return 1
    with open(args.keys, encoding="utf-8") as f:
        keys = json.load(f)
    db_dir = args.db_dir or keys.get("_db_dir")
    if not db_dir:
        print("[!] 不知道加密库在哪，用 --db-dir 指定。")
        return 1

    targets = list(keys.keys()) if args.all else (args.dbs or DEFAULT_DBS)
    targets = [t for t in targets if not t.startswith("_")]
    ok = 0
    for rel in targets:
        rel_n = rel.replace("/", os.sep)
        src = os.path.join(db_dir, rel_n)
        ki = keys.get(rel) or keys.get(rel_n)
        if not ki:
            print(f"SKIP {rel}：没有对应的密钥")
            continue
        if not os.path.exists(src):
            print(f"SKIP {rel}：文件不存在")
            continue
        dst = os.path.join(args.out_dir, rel_n)
        print(f"解密 {rel} ...", end=" ", flush=True)
        good, msg = decrypt_db(src, dst, bytes.fromhex(ki["enc_key"]))
        print(("OK  " if good else "FAIL ") + msg, flush=True)
        if good:
            ok += 1
            try:
                con = sqlite3.connect(dst)
                con.execute("SELECT name FROM sqlite_master LIMIT 1").fetchall()
                con.close()
            except Exception as e:
                print(f"      [WARN] SQLite 打不开：{e}")
    print(f"\n[+] 完成 {ok} 个，输出目录：{os.path.abspath(args.out_dir)}")
    if ok:
        print("    下一步：python export_day.py 2026-09-22 out.md")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
