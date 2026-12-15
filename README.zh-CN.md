<div align="center">

# HarnessWeaver

[🇺🇸 English](README.md) | 🇨🇳 中文

![HarnessWeaver workflow hero](docs/assets/harnessweaver-hero.png)

**为 AI 辅助开发启动一套结构化 harness。**

可复用的 Codex harness engineering 模板，用于在新项目开始前建立 PRD-first、task-based 的 AI 辅助开发流程。

</div>

它帮助项目从一开始就具备：

- 稳定的 `AGENTS.md` Codex 入口；
- PRD-first 的产品规划方式；
- 小任务拆分和执行流程；
- handoff 前验证；
- commit 前人工 review；
- harness maturity stages；
- failure patterns 和 stage gates；
- 可替换的项目领域规则。

HarnessWeaver 不是应用框架。它不会替你选择前端、后端、数据库、部署方式或 AI provider。它提供的是一套可复用的“项目操作系统”，帮助人和 Codex 更稳地做这些决策。

## 你会得到什么

- 一套可复用的 `AGENTS.md` Codex 项目工作流；
- PRD、任务拆分、验证、handoff 和 commit 指南；
- 基于配置文件的新项目初始化流程；
- template、instance 和 strict-instance 三种验证模式；
- 从 framework checks 到 continuous checks 的 harness maturity stages；
- 可选的本地 Codex skill，用于 HarnessWeaver 初始化和验证。

## 适合谁？

HarnessWeaver 面向使用 Codex 等 AI coding agents 的开发者、研究者和构建者，适合想用 PRD、小任务、验证和人工 review 建立可重复项目 workflow 的人。

## 推荐使用场景

HarnessWeaver 适合：

- AI-assisted software prototypes；
- research software projects；
- education technology demos；
- product MVPs；
- 需要 PRD-first Codex workflow 的已有仓库。

不太适合：

- 一次性脚本；
- 不需要 PRD 或任务跟踪的小仓库；
- 已经有成熟工程流程的项目。

## 快速开始

```bash
cp config/init-project.example.env init-project.env
# 编辑 init-project.env，然后选择一个空的目标路径。
bash scripts/init-project.sh --target ../my-project --config init-project.env --dry-run
bash scripts/init-project.sh --target ../my-project --config init-project.env
cd ../my-project
bash scripts/verify.sh --instance
bash scripts/verify.sh --strict-instance
```

## Agent 验证循环

中高风险任务需要逐条验收并核对最新验证证据。高风险任务还需要已归档的需求和独立审查者。
详见[风险分级与审查流程](templates/project/docs/tasks/ENGINE.md#review-by-risk)。
本地署名无法验证真实身份，最终批准仍由人决定。

在生成项目中，用 `python3 scripts/specs.py preview proposal.json` 预览增量需求，
用 `analyze` 检查任务覆盖与必需验证项。变更获批后再用 `archive` 归档。

按[任务指南](templates/project/docs/tasks/ENGINE.md)给任务添加依赖、优先级和必需检查。
在生成的项目中运行 `python3 scripts/tasks.py next` 查看下一项建议，再使用自己的任务和运行编号执行
`python3 scripts/agent-loop.py --task EXPORT --run export-01`。
[验证指南](templates/project/docs/meta/ITERATION_LOOP_GUIDE.md)介绍了验收契约和 JUnit 进度判断。
推荐命令只读取状态，不会自动启动任务。

参见[工程参考资料](docs/harness/REFERENCES.md)，了解各项设计的来源与适用范围。

深度定制项目可以预览 `python3 scripts/migrate-project.py --target ../my-project --modules loop guides`。
模块接入保留项目版本和原验证脚本。无版本项目可加 `--adopt`，完整升级可加 `--preserve-policy` 保留原有代理和提交规则。
确认原脚本参数后，可通过 `--connect-verifier default` 将原验证入口接入新配置，随后单独运行 `python3 scripts/agent-loop.py`。

升级已有项目时，在解压后的源码 ZIP 或源仓库中运行
`python3 scripts/migrate-project.py --target ../my-project --dry-run`。
保留内置的 `migration/baselines.zip`，无需联网或完整 Git 历史。三方合并仍需本机 Git。
独立的文档修改和新增忽略规则可自动合并。遇到 Markdown 冲突时，可改用 `--explain` 在本地查看三方差异。
确认预览后将 `--dry-run` 换成 `--apply`。保留输出的 BACKUP 路径，
需要撤销时换成 `--rollback "备份文件路径"`。升级只备份受影响的工作流文件，
业务数据请单独备份。详见[迁移与恢复指南](docs/meta/UPGRADE_GUIDE.md)。

在生成项目的 `config/harness.json` 配置可信的测试命令。项目验证需要 macOS 或 Linux 和 Python 3.9+。
CI 单次验证使用 `bash scripts/verify.sh --project`。Agent 每次修复后使用同一个编号运行
`python3 scripts/agent-loop.py --run fix-01`，根据结果继续修复或交给人工审查。
未配置测试时会阻止项目验证通过。详见[循环指南](templates/project/docs/meta/ITERATION_LOOP_GUIDE.md)。

## 恢复与复盘

在生成项目中使用 Python 3.9+（macOS 或 Linux）。每次修复沿用同一个编号。
用 `python3 scripts/agent-loop.py --resume fix-01` 只读检查上次结果，
用 `python3 scripts/agent-loop.py --retrospective` 汇总重复失败。
恢复不会自动执行命令。Git 根目录以外的项目需手动核对文件。
具名验证期间工作区变化会阻止通过，请将测试产物写入 HW_EVIDENCE_DIR。
本地日志可能包含敏感信息，请勿提交。项目测试工具可能要求更高版本的 Python。

## 如何使用

1. Clone 或下载 HarnessWeaver。
2. 运行模板验证：

```bash
bash scripts/verify.sh --template
```

3. 创建并编辑本地初始化配置：

```bash
cp config/init-project.example.env init-project.env
# 编辑 init-project.env 后，从 HarnessWeaver 仓库运行：
bash scripts/init-project.sh --target ../my-project --config init-project.env --dry-run
bash scripts/init-project.sh --target ../my-project --config init-project.env
```

也可以直接通过命令行传入核心字段：

```bash
bash scripts/init-project.sh \
  --target ../my-project \
  --project-name "My Project" \
  --domain "local productivity tool" \
  --primary-user "solo operators" \
  --mvp-focus "capture and review daily notes"
```

4. 进入生成项目并运行实例验证：

```bash
cd ../my-project
bash scripts/verify.sh --instance
```

5. 处理剩余的就绪项，然后在开始任务执行前运行严格实例验证：

```bash
bash scripts/verify.sh --strict-instance
```

推荐编辑顺序见 `docs/harness/06-strict-readiness.md`。
如果项目会包含 UI 或体验设计，请在产品 UI 工作前填写 `docs/design.md`。

## 推荐先改哪些文件

- `AGENTS.md`
- `docs/domain/PROJECT_RULES.md`
- `docs/prd/00-product-brief.md`
- `docs/prd/01-mvp-scope.md`
- `docs/harness/stages/`
- `docs/design.md`
- `docs/harness/06-strict-readiness.md`

## Harness 阶段

HarnessWeaver 把 harness 分成 5 个阶段。项目不需要一开始完成所有阶段。

- Stage 0: Framework Harness。开发前即可完成，用来建立文档、流程、验证入口和项目边界。
- Stage 1: Fixture or Schema Harness。有结构化内容、数据或工作流 fixture 后触发。
- Stage 2: Logic Harness。有状态转移、路径、规则或可模拟逻辑后触发。
- Stage 3: Product UI Harness。有产品 UI 后触发。
- Stage 4: Continuous Harness。有项目工具链和 CI 后触发。

详细 gate 条件见：

- `docs/harness/stages/stage-0-framework.md`
- `docs/harness/stages/stage-1-fixture-schema.md`
- `docs/harness/stages/stage-2-logic.md`
- `docs/harness/stages/stage-3-product-ui.md`
- `docs/harness/stages/stage-4-continuous.md`

## 模板原则

把通用流程和项目专属规则分开：

- `AGENTS.md`：HarnessWeaver 仓库自身维护规则；
- `templates/project/`：干净的目标项目模板；
- `docs/meta/`：通用 Codex workflow；
- `docs/harness/`：通用 harness engineering 结构；
- `docs/domain/`：项目专属 guardrails；
- `docs/design.md`：项目专属设计标准；
- `docs/prd/`：项目专属产品方向；
- `config/`：可复用初始化配置示例。

模板变更记录在 `CHANGELOG.md`。已有项目如果要吸收新版 HarnessWeaver 改进，可以参考 `docs/meta/UPGRADE_GUIDE.md`。
当前模板版本记录在 `VERSION`；生成项目会把来源版本记录到 `.harnessweaver-version`。

## 可选 Codex Skill

本仓库包含一个可选 Codex skill：`skills/harness-weaver/`。Codex 会通过 `.agents/skills/harness-weaver` 在当前仓库中自动发现同一个 skill；生成项目默认不包含它。

## 验证模式

HarnessWeaver 区分模板验证和实例验证：

- `bash scripts/verify.sh --template` 允许 `{PROJECT_NAME}` 这类占位符存在。
- `bash scripts/verify.sh --instance` 如果发现占位符残留就会失败。
- `bash scripts/verify.sh --strict-instance` 如果发现占位符或未解决的 TODO 标记残留就会失败。

所有模式都会检查必需文件、源项目专属词残留、脚本可执行权限和 Markdown 路径引用。

运行 `bash scripts/test-template.sh` 可以完成一次临时项目生成、实例验证、严格验证和安全配置回归测试。

## 什么时候适合使用

适合在这些场景使用：

- 新项目开始前；
- 想让 Codex 按 PRD-first 和 task-based 方式工作；
- 想避免项目变成过度泛化的 app；
- 想让未来的验证、fixture、UI test、CI 有清晰演进路线；
- 想把一套 AI-assisted development workflow 复用到多个项目。
