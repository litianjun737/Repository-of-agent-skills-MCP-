"""按日期导出微信聊天记录为 Markdown（昵称替换 + 媒体精简）。

用法:
    python export_day.py 2026-09-22 out.md
    python export_day.py 2026-09-22 out.md --decrypted-dir ./decrypted
    python export_day.py 2026-09-22 out.md --days 3        # 导出 3 天
    python export_day.py 2026-09-28 out.md --chat 示例业主群      # 只导一个群/人
    python export_day.py 2026-09-28 out.md --chat "xxx@chatroom"
"""
import argparse
import glob
import hashlib
import os
import re
import sqlite3
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone

try:
    import zstandard as zstd
except ImportError:
    print("[!] 缺少 zstandard（微信正文是 zstd 压缩的）。请先安装：")
    print("    pip install zstandard")
    sys.exit(1)


def _utf8():
    try:
        if (sys.stdout.encoding or "").lower().replace("-", "") != "utf8":
            sys.stdout.reconfigure(encoding="utf-8")
            sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass


TZ = timezone(timedelta(hours=8))        # 北京时间
_dctx = zstd.ZstdDecompressor()

TYPE_MAP = {
    1: "[文本]", 3: "[图片]", 34: "[语音]", 43: "[视频]", 47: "[表情]",
    49: "[小程序/链接]", 10000: "[系统消息]", 2448131359: "[引用消息]",
    318766771: "[转账]", 419430449: "[名片]", 436207665: "[红包]",
    872415421: "[视频号]", 974618163: "[聊天记录]", 1090519089: "[文件]",
}
# 这些类型的正文是加密 XML 元数据，只显示类型标签，别把正文淹了
OPAQUE_TYPES = {3, 34, 43, 47, 318766771, 419430449, 436207665, 1090519089}


def decode_content(blob):
    if blob is None:
        return None
    if isinstance(blob, str):
        return blob
    if not isinstance(blob, (bytes, bytearray)):
        return str(blob)
    data = bytes(blob)
    if not data:
        return None
    if data[:4] == b"\x28\xb5\x2f\xfd":
        try:
            return _dctx.decompress(data).decode("utf-8", "replace")
        except Exception:
            return None
    try:
        t = data.decode("utf-8")
        return t if t.strip() else None
    except Exception:
        return None


def build_name_map(base):
    """username -> 展示名（备注优先，其次昵称）"""
    m = {}
    path = os.path.join(base, "contact", "contact.db")
    if not os.path.exists(path):
        return m
    con = sqlite3.connect(path)
    try:
        for u, remark, nick in con.execute("SELECT username, remark, nick_name FROM contact"):
            if u:
                m[u] = (remark or "").strip() or (nick or "").strip() or u
    except sqlite3.Error:
        pass
    con.close()
    return m


def extract_sysmsg_text(text):
    """从系统消息的 XML 里抠出可读句子"""
    tmpl = re.search(r"<template><!\[CDATA\[(.+?)\]\]></template>", text, re.S)
    if not tmpl:
        return None
    t = tmpl.group(1)
    for n in re.findall(r"<nickname><!\[CDATA\[(.*?)\]\]></nickname>", text, re.S):
        t = re.sub(r"\$[a-z_]+\$", n, t, count=1)
    return re.sub(r"\$[a-z_]+\$", "", t).strip()


def find_msg_dbs(base):
    """自动发现解密后的消息库（message*.db / biz_message*.db）"""
    found = []
    for pat in ("message/message*.db", "message/biz_message*.db",
                "message_*.db", "biz_message_*.db", "*/message*.db"):
        for p in glob.glob(os.path.join(base, pat)):
            if p.endswith(("-wal", "-shm")):
                continue
            if not found.count(p):
                found.append(p)
    return sorted(set(found))


def main():
    _utf8()
    ap = argparse.ArgumentParser(description="导出指定日期的微信聊天记录")
    ap.add_argument("day", help="起始日期 YYYY-MM-DD")
    ap.add_argument("out", nargs="?", default=None, help="输出 Markdown 路径")
    ap.add_argument("--days", type=int, default=1, help="连续导出几天，默认 1")
    ap.add_argument("--decrypted-dir", default="decrypted")
    ap.add_argument("--chat", action="append", default=None,
                    help="只导出指定会话：可填 username（如 xxx@chatroom），"
                         "或名称关键词（子串匹配，如 示例业主群）。可重复指定多个。")
    args = ap.parse_args()

    out_path = args.out or f"微信聊天记录_{args.day}.md"
    start_dt = datetime.strptime(args.day, "%Y-%m-%d").replace(tzinfo=TZ)
    end_dt = start_dt + timedelta(days=args.days)
    ts_start, ts_end = int(start_dt.timestamp()), int(end_dt.timestamp())
    print(f"[*] 时间范围：{start_dt:%Y-%m-%d} ~ {end_dt:%Y-%m-%d}  [{ts_start}, {ts_end})")

    name_map = build_name_map(args.decrypted_dir)
    print(f"[*] 名字映射 {len(name_map)} 条")

    targets = None
    if args.chat:
        targets = set()
        for c in args.chat:
            if "@chatroom" in c or c.startswith("wxid_") or c in name_map:
                targets.add(c)
            hits = [u for u, n in name_map.items() if c in n]
            if not hits:                              # 名称子串没命中，再兜底查会话名
                print(f"    [!] 关键词「{c}」未匹配到任何会话")
            targets.update(hits)
        print(f"[*] 会话过滤：命中 {len(targets)} 个 -> "
              + ", ".join(name_map.get(t, t) for t in sorted(targets)))

    msg_dbs = find_msg_dbs(args.decrypted_dir)
    if not msg_dbs:
        print(f"[!] 在 {args.decrypted_dir} 下没找到消息库，先运行 decrypt.py。")
        return 1
    print(f"[*] 消息库 {len(msg_dbs)} 个")

    rows = []
    for path in msg_dbs:
        con = sqlite3.connect(path)
        try:
            tabs = [r[0] for r in con.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'Msg_%'")]
            local = {}
            try:
                for (uname,) in con.execute("SELECT user_name FROM Name2Id"):
                    if uname:
                        local["Msg_" + hashlib.md5(uname.encode()).hexdigest()] = uname
            except sqlite3.Error:
                pass
            cnt = 0
            for t in tabs:
                uname = local.get(t)
                if uname is None:
                    continue
                if targets is not None and uname not in targets:
                    continue
                try:
                    for ctime, ltype, content in con.execute(
                            f'SELECT create_time, local_type, message_content FROM "{t}" '
                            f"WHERE create_time >= ? AND create_time < ?", (ts_start, ts_end)):
                        rows.append((ctime, uname, ltype, content))
                        cnt += 1
                except sqlite3.Error:
                    pass
            print(f"    {os.path.basename(path)}: {len(tabs)} 表, 命中 {cnt}")
        finally:
            con.close()

    if not rows:
        print("[!] 这段时间没有消息。")
        return 1
    print(f"[*] 总计 {len(rows)} 条")

    by_chat = defaultdict(list)
    for ctime, uname, ltype, content in rows:
        by_chat[uname].append((ctime, ltype, content))
    ordered = sorted(by_chat.items(), key=lambda kv: len(kv[1]), reverse=True)

    period = f"{args.day}" if args.days == 1 else f"{args.day} 起 {args.days} 天"
    single = next(iter(targets)) if (targets and len(targets) == 1) else None
    title = (f"# {name_map.get(single, single)} · 聊天记录" if single
             else f"# 微信聊天记录 · {period}")
    out = [title, "",
           f"导出时间：{datetime.now(TZ):%Y-%m-%d %H:%M:%S}　|　"
           f"共 {len(rows)} 条消息，{len(by_chat)} 个会话", "", "---", ""]
    if not single:
        out += ["## 会话概览", "", "| # | 会话 | 消息数 |", "|---|---|---|"]
        for i, (uname, msgs) in enumerate(ordered, 1):
            out.append(f"| {i} | {name_map.get(uname, uname)} | {len(msgs)} |")
        out += ["", "---", ""]

    missing = set()
    for uname, msgs in ordered:
        disp = name_map.get(uname, uname)
        is_room = "@chatroom" in uname
        if not single:
            out += [f"## {'[群] ' if is_room else ''}{disp}", "", f"*{len(msgs)} 条消息*", ""]
        msgs.sort(key=lambda x: x[0])
        for ctime, ltype, content in msgs:
            tstr = datetime.fromtimestamp(ctime, TZ).strftime("%m-%d %H:%M:%S")
            text = decode_content(content)
            label = TYPE_MAP.get(ltype, f"[类型{ltype}]")
            if ltype in OPAQUE_TYPES or text is None or not text.strip():
                body = label
            elif ltype == 10000:
                body = extract_sysmsg_text(text) or "[系统消息]"
            else:
                clean = text
                if is_room:                      # 群聊正文带 "发送者wxid:" 前缀
                    m = re.match(r"^([a-zA-Z0-9_\-]{5,40}):\s*", clean)
                    if m:
                        wxid = m.group(1)
                        nick = name_map.get(wxid)
                        if nick and nick != wxid:
                            clean = nick + "：" + clean[m.end():]
                        elif nick is None:
                            missing.add(wxid)
                clean = re.sub(r"\s+", " ", clean).strip()
                body = clean if ltype == 1 else label + " " + clean[:300]
            out.append(f"- `{tstr}` {body}")
        out.append("")

    d = os.path.dirname(os.path.abspath(out_path))
    os.makedirs(d, exist_ok=True) if d else None
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(out))
    print(f"[+] 导出 -> {os.path.abspath(out_path)}")
    if missing:
        print(f"[i] {len(missing)} 个 wxid 没查到昵称（已保留原始 ID）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
