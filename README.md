# Source Ledger

Source Ledger 是一个本机运行的事实主张核对工作台：把主张、来源正文与元数据放进同一个调查，按行号引用原文，分别保存人工结论和模型建议，并把支持、反驳、混合、未知与冲突留在可追溯的报告里。

当前版本：`0.1.0`。这是可运行候选，不是整款商用验收；真实联网取证、PDF 解析和公网多用户鉴权未实现。

## 能做什么

- 新建调查项目，填写 1—30 条主张；每条主张保留 `C-001` 标识。
- 粘贴文本/Markdown 来源，保存标题、URL 元数据、发布日期、正文 SHA-256、行数；不自动抓取 URL。
- 每个调查最多 15 份来源；同样正文拒绝重复添加。
- 按行号引用 `S-xxxx:1-2`，校验来源存在、行号范围和单次引用不超过 100 行。
- 人工结论：supported / contradicted / mixed / unknown；非 unknown 必须至少一段真实来源引用。
- 候选匹配只按词面重叠排序，明确标注“不是事实认证”。
- 确认后执行判断、解释、生成、规划四项能力；规划只使用 `inspect_claims`、`read_sources`、`find_conflicts`。
- 任务有 8 次模型调用预算、600 秒截止、120 秒租约、最多 4 次执行尝试；支持失败/暂停恢复、取消、重新确认和检查点。
- 成果编辑保留引用和待核实项；AI 成果导出 JSON/Markdown（Markdown 逐条保留状态、行号与来源版本）；主张核对另导出 CSV。

## 启动

需要 Python 3.10+ 与 [uv](https://docs.astral.sh/uv/)。

```powershell
uv sync --extra dev
uv run source-ledger serve
```

打开 `http://127.0.0.1:8045`。首次使用先在 `/app/settings/ai` 填写自己的 OpenAI Chat Completions 兼容地址、模型名和 Key。

也可以直接启动 ASGI 应用：

```powershell
$env:SOURCE_LEDGER_DATA_DIR = "data"
uv run uvicorn source_ledger.iface.web:create_app --factory --host 127.0.0.1 --port 8045
```

## 命令

```powershell
uv run source-ledger doctor
uv run source-ledger serve --port 8045
uv run alembic upgrade head
uv run pytest -q
uv run ruff check source_ledger tests
```

## 数据与边界

- 默认数据目录 `./data`，SQLite 数据库 `source-ledger.db`，Fernet 密钥 `master.key`；可用 `SOURCE_LEDGER_DATA_DIR` 和 `SOURCE_LEDGER_DB_URL` 覆盖。
- 本机单人工作区，默认只监听 localhost；没有公网账户、租户隔离和生产鉴权。
- 只支持 OpenAI Chat Completions 兼容协议；不包含真实供应商 Key、跨供应商路由或真实模型质量认证。
- URL 只是元数据，不自动抓取；只读 UTF-8 文本/Markdown，不解析 PDF。
- 候选匹配只用于找资料，不能当事实核验结果；人工结论必须逐项确认。

## 开发

```powershell
uv sync --locked --extra dev
uv run ruff check source_ledger tests
uv run pytest -q
```

CI 在 Python 3.10/3.12 上跑 Ruff、Alembic 空库升级/回滚/再升级、pytest，以及独立 UI job：合成 OpenAI-compatible HTTP 服务 + 真实 Uvicorn + Playwright 四档截图。

## 作者

大钊 · 17382987315 · [wushiyi105-jpg](https://github.com/wushiyi105-jpg)

MIT License。
