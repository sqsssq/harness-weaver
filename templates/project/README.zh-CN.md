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

## 验证

在 `config/harness.json` 中配置可信命令，按 `docs/meta/ITERATION_LOOP_GUIDE.md` 执行验证循环。
使用 `bash scripts/verify.sh --project` 验证产品功能。以下命令仅检查项目初始化情况。

```bash
bash scripts/verify.sh --instance
bash scripts/verify.sh --strict-instance
```

就绪检查请参考 `docs/harness/06-strict-readiness.md`。
