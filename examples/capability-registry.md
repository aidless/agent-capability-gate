# 能力状态机：四字段登记表（示例）

verifier: `python3 scripts/capability_registry_check.py examples/capability-registry.md` PASS；`python3 scripts/capability_registry_check.py examples/capability-registry.md --selftest` 绿；测试见 `tests/test_repo.py`。

> 依据：OpenXSys 的能力定义与候选→能力五级状态（概念来源见 README）。本表只保留可迁移机制，不复制其术语体系。
> 状态词只取五档：设计 / 候选或草稿 / 已测试实现 / 已验证能力 / 可复用能力。

## 为什么独立成表

- 2026-12-02｜共享追加脚本的历史块字段齐备率只有 29.8%；硬加字段会让脚本比纪律更严格并被绕过。
- 2026-12-02｜独立表 + 检查器：共享脚本零改动，四字段可机检；代价是需单独维护本表与检查器。

## 能力登记表

| 能力ID | 状态 | 让谁做到什么 | 适用条件 | 输入→输出 | 最后验证（锚点） | 失败/切换信号 |
|---|---|---|---|---|---|---|
| CAP-01 | 可复用能力 | 用户能从落盘证据重算数字 | 涉及百分数、样本量或评测数字的稿件 | 原始证据 + 稿件数字 → 一致或阻塞判决 | 2026-12-02；examples/capability-registry.md:16 | 数字无法从证据重算 → 阻塞并标注缺口 |
| CAP-02 | 已验证能力 | 用户造的校验门能被反证证明会红 | 新增或修改校验门、扫描器、判据脚本 | 违规样本 + 正样本 → 违规 exit≠0 的反证报告 | 2026-12-02；tests/test_repo.py:27 | 注入违规仍 exit=0 → 门降级为装饰 |
| CAP-03 | 已验证能力 | 用户离线读到本地知识镜像的答案 | 无外网或源站限流 | 本地镜像 + manifest → 语义命中与完整性判决 | 2026-12-02；tests/test_repo.py:56 | OK 数 ≠ 实际 md 数 → 重新抓取缺失文件 |
| CAP-04 | 设计 | 新会话只读一份入口就能接续 | 换会话或换 Agent | 自然语言入口 → 权威文件指针与接续顺序 | 2026-12-02；docs/portable-entry-template.md:1 | 入口与权威文件冲突 → 以权威文件为准并更新入口 |

## 复现

```bash
python3 scripts/capability_registry_check.py
python3 scripts/capability_registry_check.py --selftest
python3 -m unittest discover -s tests -v
```
