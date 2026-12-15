# {PROJECT_NAME}

{PROJECT_SUMMARY}。

## 项目背景

- 领域：`{DOMAIN}`
- 主要用户：`{PRIMARY_USER}`
- 当前 MVP 重点：`{MVP_FOCUS}`

## 开发流程

本项目采用 PRD 优先、基于小任务的 AI 辅助开发流程。

1. 阅读 `AGENTS.md` 和相关项目规则。
2. 确认 PRD 与任务范围。
3. 一次完成一个小而完整的任务。
4. 运行验证。
5. 审查差异并准备人工交接。

## 恢复与复盘

在生成项目中使用 Python 3.9+（macOS 或 Linux）。每次修复沿用同一个编号。
用 `python3 scripts/agent-loop.py --resume fix-01` 只读检查上次结果，
用 `python3 scripts/agent-loop.py --retrospective` 汇总重复失败。
恢复不会自动执行命令。Git 根目录以外的项目需手动核对文件。
具名验证期间工作区变化会阻止通过，请将测试产物写入 HW_EVIDENCE_DIR。
本地日志可能包含敏感信息，请勿提交。项目测试工具可能要求更高版本的 Python。

## 验证

在 `config/harness.json` 中配置可信命令，按 `docs/meta/ITERATION_LOOP_GUIDE.md` 执行验证循环。
使用 `bash scripts/verify.sh --project` 验证产品功能。以下命令仅检查项目初始化情况。

```bash
bash scripts/verify.sh --instance
bash scripts/verify.sh --strict-instance
```

就绪检查请参考 `docs/harness/06-strict-readiness.md`。
