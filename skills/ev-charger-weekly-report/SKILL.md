---
name: ev-charger-weekly-report
description: >
  宁波富瓦新能源（Fullwatt）欧洲EV充电桩行业情报周报自动生成技能。

  本技能在每周一触发时使用（无论是手动请求还是自动执行），用于：
  - 搜集近7天内的5大维度情报（政府补贴、进口关税、展会信息、品牌动态、市场数据）
  - 对比上一期周报内容，去重并移除过时信息，保留最新数据
  - 生成结构化Markdown报告 + Excel附件
  - 输出至 E:\Workbuddy数据\充电桩每周行业数据\weekly-report\

  ⚠️ 核心规则：只收录近7天内的信息；与上周重复的条目需对比日期，保留最新版本。
agent_created: true
---

# EV充电桩行业周报生成技能

## 技能用途

为 Fullwatt（宁波富瓦新能源）自动生成欧洲EV充电桩行业情报周报，覆盖5大维度，并输出为Markdown + Excel双格式。

## 触发时机

- 用户手动请求："生成周报"、"执行行业情报搜集"、"更新充电桩周报"
- 自动化触发：每周一早上9:00自动执行

## 执行流程

### 第一步：对比上周数据（关键去重逻辑）

1. 读取 `weekly-report/` 目录下最近一期周报（如 `EV-Charger-Weekly-YYYY-MM-DD.md`）
2. 对于每条已记录的信息，检查是否在近7天内有更新：
   - **若有新版本** → 保留新版本，注明"更新自 X月X日"
   - **若无更新且超过7天** → 从本期报告中移除
   - **全新事件** → 直接新增
3. 信息来源若有多个，取发布日期最新者

### 第二步：搜集本周情报（近7天）

使用 WebSearch + WebFetch 搜集以下5大维度：

| 维度 | 重点国家/地区 | 关键信息类型 |
|------|-------------|------------|
| 政府补贴政策 | 英国、德国、法国、挪威、欧盟 | 新补贴政策、补贴金额调整、申请条件变化 |
| 进口关税 | 美国、欧盟、英国 | 关税税率变化、CBAM进展、贸易协定 |
| 展会信息 | 德国、美国、中国 | 展会动态、展位预订、行业会议 |
| 品牌动态 | Wallbox、ABB、Kempower、Tesla、ChargePoint、EVBox | 新品发布、财报数据、战略调整、融资/重组 |
| 市场数据 | 欧洲、北美 | EV销量、充电桩数量、价格趋势 |

**搜索关键词模板（每周更新日期范围）：**
```
EV charger subsidy Europe May 2026
EV charging policy UK Germany France 2026
EV charger tariff US China 2026
EV charger trade show June 2026
Wallbox ABB Kempower Tesla EV charging May 2026
European EV market data Q1 2026
```

### 第三步：生成Markdown报告

报告结构（参照 `references/report-template.md`）：
- 封面：报告期（周一至周日）、出品方、报告编号（W##）
- 5大维度：每个维度含3-8条情报，每条含标题/摘要/国家/日期/来源
- Top 5重点摘要：本周最重要的5件事
- 3条行动建议：结合情报给出具体可执行建议

**标注规范：**
- ✅ 已确认：有具体来源URL和发布日期
- ⚠️ 综合研判：多源推断，无精确日期

### 第四步：转换为Excel

调用 `scripts/gen_excel_weekly.py` 转换为Excel：
- 5个Sheet对应5大维度
- 6列：信息类别 / 标题 / 摘要 / 国家/地区 / 发布日期 / 来源链接
- 样式：深蓝表头(#1F4E79)、隔行浅蓝(#EBF3FB)、Microsoft YaHei字体

### 第五步：更新记忆文件

将本期关键发现追加至：
- `E:\Workbuddy数据\充电桩每周行业数据\.workbuddy\memory\YYYY-MM-DD.md`
- `E:\Workbuddy数据\充电桩每周行业数据\.workbuddy\memory\MEMORY.md`（长期事项）

## 文件路径规范

| 文件 | 路径 |
|------|------|
| 周报Markdown | `E:\Workbuddy数据\充电桩每周行业数据\weekly-report\EV-Charger-Weekly-YYYY-MM-DD.md` |
| 周报Excel | `E:\Workbuddy数据\充电桩每周行业数据\weekly-report\EV-Charger-Weekly-YYYY-MM-DD.xlsx` |
| Excel生成脚本 | `E:\Workbuddy数据\充电桩每周行业数据\weekly-report\gen_excel_weekly.py` |
| 本期记忆 | `E:\Workbuddy数据\充电桩每周行业数据\.workbuddy\memory\YYYY-MM-DD.md` |

## 重要规则

1. **7天时效红线**：所有纳入报告的信息，发布日期必须在近7天内；超期信息不得出现在报告中（背景说明除外）
2. **去重优先**：对比上周报告，同一事件保留最新日期的版本，不重复列出
3. **信息标注**：每个条目必须标注 ✅已确认 或 ⚠️综合研判，不可含糊
4. **行动建议**：必须结合情报给出3条具体可执行建议，而非泛泛而谈
5. **数据来源**：每个条目必须附来源URL，便于追溯核查
