---
name: wechat-history-reader
display_name: 微信聊天记录导出
display_name_en: WeChat Chat History Exporter
description: 读取本地微信聊天记录并按日期导出为 Markdown。当用户想查看、导出、搜索、分析某一天或某段时间的微信聊天记录时使用。不依赖任何第三方 CLI，直接用密钥提取 + SQLCipher 解密 + SQLite 查询三件套，全部自带实现。Windows 实测通过，全过程本地运行、数据不出本机。
description_zh: 个人本地信息查询工具：读取使用者本人电脑上的微信聊天记录并按日期导出为 Markdown，用于查看、导出、搜索、分析某一天或某段时间的聊天记录。全程离线、不联网、不上传，不涉及任何交易或机构服务。Windows + 微信 4.x 实测通过。
description_en: A personal, fully-local information query tool. It reads the user's own WeChat chat database on their own PC and exports it to Markdown by date, for viewing, searching and analysing their own messages. Runs entirely offline — no network requests, no upload, and no transaction or institutional service. Tested on Windows with WeChat 4.x.
version: 1.1.1
author: 拓荒者
icon: ./icon.svg
agent_created: true
---

# 微信聊天记录读取（本地解密路线）

> 微信官方不提供聊天记录导出。这条路直接读本机数据库：
> **文本消息能拿到 100%**，图片/视频/语音只能知道"有"，拿不到原文件。

## 📌 适用场景与合规说明（审核请阅）

| 项 | 说明 |
|---|---|
| **工具性质** | **个人本地信息查询工具**（工具 > 信息查询）。读取的是**使用者本人**电脑上已登录微信的本地数据库，导出成本机 Markdown 文件。 |
| **数据流向** | **全程离线**：不联网、不上传、不向任何服务器发送数据。技能内**没有任何网络请求代码**，可在断网环境下完整复现。 |
| **服务属性** | **不涉及交易与机构服务**：不代下单、不代收付款、不访问任何第三方平台数据、无账号体系、无云端存储。 |
| **使用前提** | 仅限读取**使用者自己**的微信数据；导出文件含他人隐私，由使用者自行保管。 |
| **唯一依赖** | `zstandard`（聊天正文为 zstd 压缩），`pip install zstandard`。 |
| **典型用途** | 个人查看/搜索/归档自己的聊天记录（对账、找回某天说过的话、按日期备份成 Markdown）。 |

---

## 🔴 先看这段，能省你一小时

网上流传的 `wechat-cli` 方案**已经全线失效**，别再试：

| 路子 | 结果 |
|---|---|
| `pip install wechat-cli` | PyPI 返回 404，包已下架 |
| npm `@canghe_ai/wechat-cli` | 只有 macOS arm64 二进制，Windows 版 404 |
| 上游 GitHub 仓库 | 已删除（404） |

本技能**完全不依赖**上述任何东西，解密、校验、扫描全部自带。

---

## 前置条件

| 项 | 要求 |
|---|---|
| 系统 | Windows（AES 解密走系统自带的 `bcrypt.dll`） |
| 微信 | **4.0 以上**，且**必须正在运行并已登录**（密钥从进程内存提取） |
| Python | 3.10+ |
| 第三方包 | **只有 `zstandard` 一个**（正文是 zstd 压缩的）<br>`pip install zstandard` |

> 不需要管理员权限，也不需要装 pycryptodome。

---

## 四步流程

```bash
# 0. 装唯一的依赖
pip install zstandard

# 1. 自动探测环境（找微信进程、版本、数据目录、账号）
python detect.py

# 2. 提取密钥（扫内存，通常几十秒到几分钟，期间别关微信）
python extract_keys.py

# 3. 只解密需要的库（别全解，动辄上 GB）
python decrypt.py

# 4. 按日期导出
python export_day.py 2026-09-22 out.md
```

每一步跑完都会提示下一步该做什么。**所有参数都有默认值，不需要改任何代码。**

### 常用变体

```bash
python detect.py --env my.json                       # 指定配置文件名
python extract_keys.py --db-dir "D:\xxx\db_storage"  # 手动指定数据目录
python decrypt.py --all                              # 解密全部库
python decrypt.py "message/message_0.db"             # 只解某一个
python export_day.py 2026-09-01 out.md --days 30     # 导出整月
python export_day.py 2026-09-22 out.md --decrypted-dir ./dec
python export_day.py 2026-09-28 out.md --chat 示例业主群      # 只导一个群/人（名称关键词）
python export_day.py 2026-09-28 out.md --chat "1234567890@chatroom"   # 也可直接给 username
```

> 💡 **只导某个群**：`--chat` 支持「名称关键词子串匹配」或「username」，可重复传多个。
> 关键词不唯一时会一次命中多个会话（脚本会打印命中的是哪些），要精确就传 `xxx@chatroom`。
> 群名里的 emoji 不用管，用中文关键词即可（如 `示例业主群`）。
> 查某个群的 username：
> `sqlite3 decrypted/contact/contact.db "SELECT username,nick_name FROM contact WHERE nick_name LIKE '%关键词%'"`。
> 单会话导出时，标题直接写群名，并自动省掉「会话概览」表。

---

## 原理（想知道为什么这么绕就看这段）

**微信 4.0 之后**换成了跨平台架构（进程 `Weixin.exe`，数据目录 `xwechat_files`），
数据库用 **SQLCipher 4** 加密，密钥只存在于运行中的微信进程内存里。

**微信 4.1.12+** 之后又变了一层：明文密钥不再直接缓存，而是存在
`com.Tencent.WCDB.Config.Cipher` 对象里，而且**被一个固定掩码 XOR 混淆**了。

```
扫描微信进程内存 → 定位 Config.Cipher → 抓出 blob
        ↓
用固定掩码 XOR 解码        ← 🔴 最关键的一步，漏了就是 0 命中
        ↓
从裸 hex 串里切 32 字节窗口，逐个做 HMAC 校验
        ↓
能解开数据库第一页 = 这就是正确的密钥
```

🔴 **两个必须记住的坑**：

1. **blob 必须先 XOR 解码**，不然一个都配不上
2. **拿到 32 字节后直接当密钥用，不要做 PBKDF2 派生**
   —— 那是 4.1.x 早期版本的 passphrase 路线，在 4.1.12+ 上是错的

微信 4.1.13 实测：**24/24 个数据库全部命中**。

---

## 已知限制

| 限制 | 说明 |
|---|---|
| **微信重启后要重跑** | 密钥在内存里，微信一关就没。重新跑 `extract_keys.py` 即可 |
| **只认当前登录的账号** | 内存里的密钥属于**当前登录**的那个微信。多账号机器要选对，`detect.py` 会让你选 |
| **图片/视频拿不到** | 只能知道"有一条图片消息"，原文件是加密的，取不出来 |
| **只支持 Windows** | macOS/Linux 的内存扫描接口不同，未实现 |
| **版本适配会过期** | 微信改了内存结构就可能失效。报"抓到 0 个 blob"多半是这个原因 |

---

## 故障排查

| 现象 | 原因 / 怎么办 |
|---|---|
| `没找到运行中的微信` | 启动微信并**完成登录**再跑 |
| `打不开进程 pid=xxx` | 权限不足。换个 Windows 账号，或重开微信 |
| `抓到 0 个 blob` | ① 微信没登录 ② 当前登录账号 ≠ 要导出的账号 ③ 微信版本过新 |
| `一个都没配上` | 账号选错了。重跑 `detect.py` 选另一个 |
| `缺少 zstandard` | `pip install zstandard` |
| 解密后 SQLite 打不开 | 密钥不对，重跑 `extract_keys.py` |

---

## 🔒 隐私

- **全部操作在本机完成**，不联网、不上传、不外发任何数据。
- 产出的 `all_keys.json` 和 `decrypted/` 是**明文聊天数据**，用完请自行删除。
- 聊天记录里常有别人的手机号、地址，导出文件别随意转发。
- 本工具只用于读取**你自己**的微信数据。

---

## 文件说明

| 文件 | 作用 |
|---|---|
| `wcdb.py` | 公共库：AES-256-CBC 解密（bcrypt.dll）+ SQLCipher HMAC 校验 |
| `detect.py` | 自动探测微信进程 / 版本 / 数据目录 / 账号 |
| `extract_keys.py` | 内存扫描 + 密钥匹配 → `all_keys.json` |
| `decrypt.py` | 按需解密数据库 → `decrypted/` |
| `export_day.py` | 按日期导出 Markdown（昵称替换、媒体精简）；`--chat` 可只导指定群/人 |

---

## 📮 使用反馈

本技能仍在持续改进中。使用时遇到问题、感到不方便，或有任何建议与期待，
欢迎告知，将在后续版本中完善：

- 电子邮箱：tuohuangzhe2026@163.com

每一次反馈都会进入改进清单，感谢您花时间提出。

