# Build status

版本 `0.1.0`。状态：从移交在制品接续，完成包内资源、启动/迁移、主张/来源/行号引用、人工结论、候选冲突矩阵、BYOK 四项能力、可恢复任务、成果编辑与三格式导出、20 个行为测试、72 页四档 UI 证据和 GitHub Actions。不是整款完成或验收通过。

## 当前实现

- 主张 `C-001` 起编号；来源 `S-xxxxxxxx`，保留标题、URL 元数据、发布日期、正文 SHA-256、行数。
- 来源正文 1—80000 字符、最多 2000 行；每个调查最多 15 份来源；同样正文拒绝重复。
- 引用格式 `S-xxxx:start-end`，校验来源、起止行范围和单次不超过 100 行；引用保存原文。
- 人工结论 supported / contradicted / mixed / unknown；非 unknown 必须至少一段真实来源引用。
- 词面候选只排序线索，不认证事实；冲突矩阵按主张 × 来源展示引用状态。
- 四项能力：判断、解释、生成、规划；规划工具为 `inspect_claims`、`read_sources`、`find_conflicts`。
- 任务：8 次模型调用预算、600 秒截止、120 秒租约、最多 4 次执行尝试；来源版本/配置变化停任务；取消、恢复、重新确认、检查点、唯一结果。
- 成果编辑保留引用与待核实项；AI 成果导出 JSON/Markdown，Markdown 逐条输出 normalized 状态、来源版本与行号；主张核对 CSV 单独导出，二者不混用。

## 边界

- 只支持 OpenAI Chat Completions 兼容协议；无真实供应商 Key、真实模型质量、跨供应商路由。
- 本机单人工作区，默认 localhost；没有公网账户、租户隔离、生产鉴权。
- URL 仅元数据，不自动抓取；只读 UTF-8 文本/Markdown，不解析 PDF。
- 候选匹配不等于事实核验；人工结论与模型建议分别保存。
- 无 tag/Release、无真实用户试用、无整款验收。

## 验证

- 本地只做静态检查、空库迁移、TestClient 冒烟和真实浏览器截图；项目 pytest 正式以 GitHub Actions 为准。
- 本地空库 `upgrade → downgrade → upgrade` 通过；`uv build` 的 wheel 含模板、CSS、迁移和版本脚本。
- 本地 seed：case `case_439909ecba2d42`、task `task_04ec180335f84b`、result `result_task_04ec180335f84b`、pending confirmation `confirmation_4aa193ae2abb41`；task done、5 次模型调用。
- 本地真实 Uvicorn + 合成 OpenAI-compatible 服务 + Playwright 抓 18 页 × 四档 = 72 张；`artifacts/ui-flow.json` 72 条，bad 0。
- 远端 `wushiyi105-jpg/source-ledger`，分支 `codex/initial-build`，证据提交 `a20d9060b0a950025574bf6f7be795b4d1d01c7a`；该提交的 CI `47314568570` 三 job success：Python 3.10/3.12 各 19 passed，UI 72 页 bad 0。代码提交 `837550fa502a8206e46ece4f4b5925fc10a3e425` 的 CI `47313951259` 亦三 job success。
- 首次 CI `47313606474` 因两处测试夹具失败：候选矩阵测试把共同词 `policy` 当作不匹配、重复来源测试漏传 URL/发布日期；修正提交 `837550f` 后第二次 CI 通过。

## 历史

- 交接时只有 Python AST 语法层检查；无 README、uv.lock、tests、CI、Git 初始化或远端。

