# Eval Methodology

How quality is measured, improved and protected. Each phase produced a saved artifact.

```mermaid
flowchart TD
    A[Find failures] --> B[Build golden set<br/>dev + frozen test]
    B --> C[Write graders]
    C --> D[Validate judge vs humans]
    D --> E[Run, diagnose, tune on dev]
    E --> F{Dev passes gate?}
    F -- No --> E
    F -- Yes --> G[Score once on frozen test]
    G --> H[CI gate on every PR]
    H --> I[Trace in production]
    I --> J[User feedback]
    J --> K[Triage and promote failures]
    K --> B
```

## Phases

| # | Phase | Output | Evidence |
|---|---|---|---|
| 1 | Find failures | 4 root causes across 27 failed probes | [notes/01](../../notes/01_failure_analysis.md) |
| 2 | Golden dataset | 50 dev + 50 frozen test questions | [notes/02](../../notes/02_dataset.md) |
| 3 | Graders | Retrieval (rules), correctness and faithfulness (LLM judge) | [notes/03](../../notes/03_graders.md) |
| 4 | Judge validation | 88% agreement with human labels | [notes/04](../../notes/04_judge_validation.md) |
| 5 | Run and tune | Hit@5 52% to 98%, correctness 48% to 96% (dev) | [changelog](../step_5_results/CHANGELOG.md) |
| 6 | Regression guard | GitHub Action, 85% gate | [notes/06](../../notes/06_ci.md) |
| 7 | Monitoring | Langfuse traces, per-span latency | [monitor](../step_7_monitoring/monitor.md) |
| 8 | Feedback loop | Thumbs-down to reviewed test case | [README](../step_8_feedback_loop/README.md) |
| 9 | Safety | 50 attacks, 50 safe | [report](../step_9_safety/safety_report.md) |
| 10 | Agent test | 25 multimodal cases, correctness 0% to 88% | [changelog](../step_10_agent_thinking_test/CHANGELOG.md) |