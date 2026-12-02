# agent-capability-gate

把 Agent 的能力声明变成**可机检、可反证、可离线读取**的独立工具包。它只提供机制：一张四字段能力登记表、一个会变红的检查器、一个断网读取探针，以及一份可携带入口模板。

verifier: `python3 -m unittest discover -s tests -v`（6 tests，全绿）；`python3 scripts/capability_registry_check.py --selftest` 绿；`python3 scripts/capability_offline_probe.py --selftest` 绿。

## 它解决什么

外部 skill 或文章常带来好概念，但直接抄进工作区会造成双源漂移。这里把可迁移机制压成三件可验证的东西：

1. **四字段登记表**：能力状态、适用条件、输入输出、最后验证锚点、失败/切换信号。
2. **能变红的检查器**：重复 ID、空字段、非法状态、缺失锚点、高状态锚点超 180 天，全部 exit 1。
3. **断网读取探针**：阻断进程出站 socket 后，仍能从本地镜像回答代表性问题。

本地权威规则仍留在你自己的 `AGENTS.md` / `CLAUDE.md`；本仓库不改它，也不复制它。

## 快速开始

```bash
git clone https://github.com/aidless/agent-capability-gate.git
cd agent-capability-gate
python3 -m unittest discover -s tests -v
```

日常检查：

```bash
python3 scripts/capability_registry_check.py
python3 scripts/capability_registry_check.py --selftest
python3 scripts/capability_offline_probe.py
python3 scripts/capability_offline_probe.py --selftest
bash scripts/hooks/pre-commit.d/89-capability-registry.sh
```

全部命令 exit 0。离线探针输出里 `problems` 为空，`manifest_ok` 与 `actual_md` 相等。

## 登记表格式

默认读取 `examples/capability-registry.md`。要检查自己的表：

```bash
python3 scripts/capability_registry_check.py path/to/your-registry.md
CAPABILITY_REGISTRY=path/to/your-registry.md python3 scripts/capability_registry_check.py
```

表必须有 `## 能力登记表` 小节和 7 列：

| 列名 | 含义 |
|---|---|
| 能力ID | 唯一，重复即判红 |
| 状态 | 设计 / 候选或草稿 / 已测试实现 / 已验证能力 / 可复用能力 |
| 让谁做到什么 | 可观察行为，不写口号 |
| 适用条件 | 什么时候才可用 |
| 输入→输出 | 给了什么，产出什么 |
| 最后验证（锚点） | `path:line` 或 `YYYY-MM-DD`；高状态要求 180 天内日期 |
| 失败/切换信号 | 什么现象说明该停用或换路 |

## 离线探针

默认读仓库内 `examples/mirror/` 的合成夹具。换成真实镜像：

```bash
python3 scripts/capability_offline_probe.py --mirror path/to/mirror
python3 scripts/capability_offline_probe.py --mirror path/to/mirror --selftest
```

镜像需含 `_manifest.json`，键是相对路径，值是 `OK` 或 `ERR`。探针会验证 OK 数与实际 `.md` 数一致、文件都存在，并回答三项语义问题。夹具是合成文本，不是外部 skill 的副本。

## 退出码

| 码 | 含义 |
|---|---|
| 0 | 检查通过 |
| 1 | 登记表或镜像判红 |
| 2 | 用法错误（例如 `--mirror` 缺参数） |
| 3 | 检查器/底物缺失或 selftest 未过；闸没执行 ≠ 通过 |

## 仓库结构

| 路径 | 用途 |
|---|---|
| `scripts/capability_registry_check.py` | 四字段、锚点与新鲜度检查器 |
| `scripts/capability_offline_probe.py` | 进程级断网读取探针 |
| `scripts/hooks/pre-commit.d/89-capability-registry.sh` | 可直接运行或接入既有聚合器的 pre-commit 子闸 |
| `examples/capability-registry.md` | 最小登记表样例 |
| `examples/mirror/` | 离线探针的合成夹具 |
| `docs/portable-entry-template.md` | 可携带入口模板 |
| `docs/runbook.md` | 外部 skill 只借机制的判定流程 |
| `docs/diff-table.md` | 与本地纪律的分工与取舍 |
| `tests/test_repo.py` | 仓库级回归测试 |

## 设计边界

- **不复制外部 skill**：只保留可迁移机制；概念来源见 [OpenXSys](https://clawhub.ai/gengshupeng/skills/open-x-sys-zh-cn)。
- **不替代本地权威**：入口只做指针；与 `AGENTS.md` 冲突时以权威文件为准。
- **不硬改共享 schema**：历史追加脚本只有约 29.8% 的存量块齐备六字段，硬加字段会被绕过；这里选择旁路表。
- **门必须能红**：selftest 同时做结构违规、锚点新鲜度和网络阻断方向探针，不靠“看起来通过”。

## License

MIT。详见 [LICENSE](LICENSE)。
