---
name: pdf-pro-translator
description: 使用本地 DocCraft AI 引擎进行长篇 PDF 专业翻译与出版级排版（支持文字/多栏/表格/整页扫描 OCR/插图内文字擦除重绘、四重专业硬校验、原版面保真 PDF / 双语对照 PDF / Typst 精排 PDF / 可编辑 DOCX）。免配置 API Key：智能体只负责术语定稿与专业翻译，排版与质量校验完全由本地程序强约束执行。
---

# 长篇 PDF 专业翻译与排版技能（DocCraft AI Agent-in-the-Loop）

当用户要求翻译长篇 PDF、技术手册/规格书、学术论文、商务合同、或包含表格与带文字图片/扫描页的 PDF 文档，且要求**专业准确 + 排版美观**时，**必须调用本技能的本地引擎执行解析、OCR、硬校验与排版**，禁止由智能体自行用零散脚本拼凑 PDF 版式！

## 本地引擎路径

- 项目根目录：`e:\同步盘\宇兴\AI test work\PDF file translate`
- Python 解释器：`e:\同步盘\宇兴\AI test work\PDF file translate\backend\.venv\Scripts\python.exe`
- 工作目录：`e:\同步盘\宇兴\AI test work\PDF file translate\backend`
- 本地审校工作台：`http://127.0.0.1:8000`（未启动时可运行根目录 `start.bat`）

## 标准 4 步强约束执行流程（免 API Key）

### 第 1 步：解析 PDF、提取表格并执行扫描件/插图 OCR

```powershell
cd "e:\同步盘\宇兴\AI test work\PDF file translate\backend"
.\.venv\Scripts\python.exe -m app.agent_cli prepare "<源PDF绝对路径>" `
  --domain <engineering|academic|legal|general> `
  --target-lang zh-CN `
  --template <whitepaper|academic|contract> `
  --image-strategy auto
```

命令会输出 JSON 清单（含 `task_id`、`glossary_sample_file` 与有序分块 `chunks[].file`）。
> 若用户已在 Web 界面点击「免 API 解析」并提供了 `task_id`，可直接跳过第 1 步，从 `backend/data/tasks/<task_id>/agent_chunks/manifest.json` 读取分块清单。

### 第 2 步：全篇术语抽取与锁定（Glossary）

1. 读取 `glossary_sample_file`，提炼 10~35 条核心专有名词、产品型号、行业术语与缩写，写入 `agent_chunks/glossary.json`：
   ```json
   {
     "glossary": [
       {"source": "EV Charger", "target": "电动汽车充电桩", "category": "product", "notes": "全文统一", "locked": true}
     ]
   }
   ```
2. 执行锁定：
   ```powershell
   .\.venv\Scripts\python.exe -m app.agent_cli apply-glossary <task_id> "<glossary.json路径>"
   ```

### 第 3 步：逐块专业翻译与即时硬校验（严禁跳块或篡改数值）

按顺序逐个读取 `chunk_001.json`、`chunk_002.json` ...：
- 严格遵守 `style_guide` 与第 2 步锁定的术语表；
- `type == "table"` 时，译文必须保持与原文**完全一致的二维数组行列数**；
- `type == "image_boxes"` 时，为每个 `box_id` 提供精炼译文以便原位回填不溢出；
- `from_ocr == true` 时，如遇轻微 OCR 误识别字符（如 `Outpult`、`requiremeni`），结合上下文修复后再准确翻译；
- 严禁篡改任何数字、小数、百分比、物理单位与标准号（`IEC/ISO/EN/GB/UL`）。

将每块译文写入 `translated_001.json`（格式 `{"blocks": {"<block_id>": ...}, "image_boxes": {"<box_id>": ...}}`），并执行回填与即时硬校验：

```powershell
.\.venv\Scripts\python.exe -m app.agent_cli apply-translations <task_id> "<translated_001.json路径>"
```

**强约束规则**：若返回结果中 `qa_violations_count > 0`（尤其是 `critical` 告警：`NUMBER_MISMATCH`、`STANDARD_MISMATCH`、`TABLE_SHAPE_MISMATCH`、`EMPTY_TRANSLATION`、`GLOSSARY_VIOLATION`），必须立刻修正对应块并重新 `apply-translations`，直到消除所有严重告警！

### 第 4 步：全篇终检、插图重绘与双引擎排版出稿

```powershell
.\.venv\Scripts\python.exe -m app.agent_cli finalize <task_id>
```

引擎将自动完成：
1. 全文硬校验与质量评分（`qa_report.json`）；
2. 插图文字 OpenCV 擦除回填（复杂工程图自动降级为原图 + 图注对照表）；
3. 同步输出 4 种成品文件并返回绝对路径：
   - `translated_preserve.pdf`（原版面保真译文 PDF）
   - `translated_bilingual.pdf`（左右双语对照 PDF）
   - `translated_reflow.pdf`（Typst 出版级精排 PDF，含自动目录与附录术语表）
   - `translated.docx`（可编辑 Word 文档）

完成后向用户汇报输出文件路径、校验评分、Visual QA 提示，并告知可在 `http://127.0.0.1:8000` 打开左右审校台做最后微调与一键换模板重排。
