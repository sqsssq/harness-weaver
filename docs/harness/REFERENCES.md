# Engineering references

Reviewed 2026-12-15. Upstream documentation can change. These design references
add no external service dependencies to generated projects.

| Reference | Mechanism | Application in HarnessWeaver |
| --- | --- | --- |
| [Copier](https://copier.readthedocs.io/en/stable/updating/) | Remember template inputs and reconcile updates | v1.2.1 records each module's baseline and restores it on rollback. |
| [Anthropic harness research](https://www.anthropic.com/research/harness-design-long-running-apps) | Agree on evidence before execution and evaluate independently | v1.3 defines required checks. v1.6 binds a separate review decision to high-risk evidence. |
| [Superpowers](https://github.com/obra/superpowers) | Test-first implementation and separate review | Require fresh test evidence and retain human approval. |
| [Beads](https://github.com/gastownhall/beads) | Use dependencies to expose available tasks | v1.4 recommends unblocked work from local task files. |
| [GitHub Spec Kit](https://github.com/github/spec-kit/blob/main/docs/reference/agentic-sdd.md) | Analyze alignment of tasks, plans and requirements | Task requirement IDs support traceability. Semantic analysis remains future work. |
| [OpenSpec](https://github.com/Fission-AI/OpenSpec/blob/main/docs/concepts.md) | Represent changes as deltas and archive decisions | v1.5 tracks added, modified and removed requirements in an ordered history. |
| [OpenAI Symphony](https://github.com/openai/symphony/blob/main/SPEC.md) | Reconcile issue state and isolate workspaces | Future orchestration. Local task recommendations do not dispatch agents. |
