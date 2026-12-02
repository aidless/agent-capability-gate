# 外部 skill 只借机制：runbook

> 结论：从外部 skill 只借可迁移机制，不复制词汇与整套流程；本地权威仍在 `AGENTS.md` / `CLAUDE.md`。

## 一、四步判定

1. **抽象机制**：问这条内容改变了什么可观察行为。可迁移机制通常形如「单一自然语言入口」或「能力候选→验证状态机」。
2. **量前提**：在现有载体上找对应物。例：共享追加脚本的历史块六字段齐备率只有 29.8%，说明共享 schema 上加硬字段会挡住存量写法。
3. **选最小可逆路径**：旁路新增登记表 + 检查器，不改共享脚本。
4. **真检 + 反证**：真检 PASS；selftest 造结构违规、锚点新鲜度方向探针与网络阻断方向探针。

## 二、复现命令

```bash
python3 scripts/capability_registry_check.py
python3 scripts/capability_registry_check.py --selftest
python3 scripts/capability_offline_probe.py
python3 scripts/capability_offline_probe.py --selftest
bash scripts/hooks/pre-commit.d/89-capability-registry.sh
python3 -m unittest discover -s tests -v
```

预期：全部 exit 0；离线探针 JSON 里 `problems` 为空且 `manifest_ok == actual_md`。

## 三、失败模式与处置

| 失败模式 | 判据 | 处置 |
|---|---|---|
| 只抄词汇 | 改动后没有新路径、新命令、新退出码 | 退回，重写成「谁在何时能做什么」 |
| 复制整套流程 | 本地权威文件被改或双源漂移 | 入口只做指针；冲突以权威文件为准 |
| 闸恒绿 | 注入违规仍 exit=0 | 改 selftest 打掉被测机制本身，不测旁支 |
| 锚点漂移 | 高状态行日期超过 180 天 | 重跑验证并更新锚点；低状态行不触发 |
| 离线镜像残缺 | OK 数 ≠ 实际 md 数或语义命中失败 | 按 `_manifest.json` 重新抓取缺失文件 |

## 四、取舍

- 得：陌生 Agent 有可携带入口；能力状态可机检；外部知识在无外网时可检索。
- 失：四字段未进 O_APPEND 硬校验；旁路表与检查器需要持续维护。
- 本地不可替换项：fail-closed 闸、并发纪律、研究三闸、收敛纪律。
