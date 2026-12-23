# memo-field · 记忆场

面向本地 Agent 的长期记忆库。把项目事实、操作流程和踩坑记录写入 SQLite，跨会话检索原文，追踪事实变更，并用 MCP 接入开发工具。

[快速上手](#快速上手) · [Python 与 MCP](docs/usage.md) · [开发路线与 RC 选型](ROADMAP.md) · [评测与复现](benchmarks/README.md)

**main · 0.16.0.dev0**　[记忆问答](docs/usage.md#记忆问答) 已接入 Python、CLI 和 MCP。写入会话后，`Field.ask()` 自动完成 Graph 与向量检索、RRF 融合、重排、ARS 初答和 liteFTP 二读。LongMemEval-S [空库回归](benchmarks/results/v016/REPORT.md) **468/500（93.6%）**，复用了历史模型响应，逐题重算检索与问答流程。默认离线检索不变。

**预发行版 · [v0.14.0-rc.1 · liteFTP](docs/rc014.md)**　[GitCode 下载](https://gitcode.com/qq_37917228/memo-field/releases) · [跑分对比](#longmemeval-s-跑分对比) · [核心能力与整合计划](docs/integration-plan.md)

`main` 跟进最新开发，每个 RC 用独立 Git 标签固定。v0.14 RC 提供独立的 `memo_field.liteftp.refine`，接收外部排名和初答，执行按需补检、Top 30 二读与偏好阅读。默认检索不联网。

**最新研究进展 · v0.15**　已冻结 [BCD2](benchmarks/results/v015/candidates/BCD2.json) 和 [ABCD2](benchmarks/results/v015/candidates/ABCD2.json) 两个问答候选。默认安装提供离线 Graph 检索。完整问答实验与候选复现放在 `benchmarks/`，运行快速示例无需密钥。

## 快速上手

需要 Python 3.11+ 和支持 FTS5 的 SQLite。在仓库根目录运行示例，无需安装依赖。

```bash
python -X utf8 -m examples.quickstart
```

同一条项目配置发生变化时，先保留旧值，确认后再切换。下面的示例使用内存库，进程结束后不会留下记录。

```python
from memo_field import Field

memory = Field(":memory:", "demo", "project")
old = memory.remember("线上推理使用 vLLM 0.9", key="runtime", kind="dynamic")
new = memory.remember("线上推理使用 vLLM 0.17", key="runtime", kind="dynamic")

print(new["status"])  # pending
print(memory.recall("线上推理")["hits"][0]["body"])  # 线上推理使用 vLLM 0.9
memory.resolve(new["id"], accept=True)
print(memory.recall("线上推理")["hits"][0]["body"])  # 线上推理使用 vLLM 0.17
print(memory.recall("线上推理", as_of=old["start"])["hits"][0]["body"])  # 旧值
memory.db.close()
```

把 `:memory:` 换成 `memo.sqlite` 即可持久化。要在仓库外使用，可执行 `python -m pip install .` 安装 Python 包和 `memo-field` 命令。

## 适合哪些任务

| 任务 | 接口 | 需要知道的行为 |
|---|---|---|
| 跨会话找回工程上下文 | `remember`、`recall`、`episode` | 同一用户与空间内可跨会话搜索，命中返回原文和来源 |
| 管理配置、依赖和决策变更 | `conflicts`、`resolve`、`timeline` | 同键新值默认待确认，可用 `as_of` 查询历史版本 |
| 核对记忆为何被召回 | `explain`、`outcome` | 查看命中路径及反馈，关联路径本身不能证明事实 |
| 生成派生信息或删除记忆 | `profile`、`forget` | 可选规则或模型增强，删除会影响同键全部版本 |

```bash
python -m memo_field tools
python -m memo_field --db memo.sqlite --user demo --space project mcp
```

第二条命令启动 stdio 服务，等待客户端输入。[客户端配置与模型选项](docs/usage.md)包含绝对路径示例。原有 `python memo_field.py` 入口继续可用。用户与空间用于逻辑隔离，数据库文件需由调用方保护。

## LongMemEval-S 跑分对比

[35 个热门仓库与 19 组评测配置](docs/comparison.md) · [逐题差异](benchmarks/results/v016/systems.json) · [复算脚本](benchmarks/compare_systems.py)

### 同一批 500 题，使用本项目评分流程

| 系统与抽取配置 | 准确率 | 跨会话 / 133 | 时间 / 133 | 更新 / 78 | 无答案通过 / 30 |
|---|---:|---:|---:|---:|---:|
| **memo-field 0.16 · ARS + liteFTP** | **93.6%** | **118** | **127** | 74 | 29 |
| Mem0 OSS · GPT-5 | 91.6% | 111 | 126 | 71 | **30** |
| Mem0 OSS · GPT-OSS-120B | 89.8% | 103 | 119 | **75** | 28 |
| Mem0 OSS · Gemma 4 31B | 89.2% | 106 | 122 | 74 | 28 |
| Mem0 OSS · Llama 4 Maverick | 88.4% | 111 | 119 | 73 | 28 |

[空库回归](benchmarks/results/v016/REPORT.md)与 [Mem0 公开输出重评](benchmarks/results/comparison/v012/REPORT.md)按题号配对。相对 GPT-5 抽取版，memo-field 独对 26 题、对方独对 16 题，净增 10 题中 7 题来自跨会话。双侧配对检验 p≈0.164。双方回答模型不同，本项目曾使用这些题调优，结果不足以认定稳定领先。

### 其他公开结果

| 系统 | LongMemEval-S 问答准确率 | 来源与配置 |
|---|---:|---|
| ClickHouse Loom | 96.6% / 92.0% | [memory.ask / 固定 GPT-5 阅读器](https://github.com/ClickHouse/loom/blob/adacde2df5880f1ae036360a05b1e3432912a510/docs/benchmarks/results.md#longmemeval-s) |
| Hindsight | 94.6% | [官方 Gemini 单查询](https://benchmarks.hindsight.ai/benchmarks) |
| EverOS | 94.0% | [官方 500 题](https://github.com/EverMind-AI/EverOS/blob/main/benchmarks/README.md) |
| Supermemory | 94.0% | [官方 Claude Sonnet 5.5](https://supermemory.ai/research/) |
| Mastra OM | 93.6% | [按官方六类正确数复算](https://mastra.ai/research/observational-memory)，原页面另报 94.87% |
| Honcho | 90.4% | [官方 LongMem S](https://honcho.dev/evals/) |

不同模型和裁判的成绩不能合并排名。按各自判分，Loom ask 和 Mem0 GPT-5 同时通过、memo-field 未通过的有 **14 题**。[完整对比](docs/comparison.md)列出题号，以及 Graphiti、Letta、MemOS、Cognee、MemMachine、Memori 等系统的分项成绩、部署方式与上下文用量。OpenViking、Claude-Mem、MemPalace、memU 等另列适用范围，检索命中率与回答准确率分开统计。

## v0.15 评测结果

| 配置 | LongMemEval-S 正确 / 500 | BEAM 正确 / 200 | 目标事件覆盖 / 213 | 排序正确 / 40 | 无答案误答 / 40 ↓ |
|---|---:|---:|---:|---:|---:|
| v0.14 liteFTP | 468（93.6%） | 103（51.5%） | 135（63.4%） | 0 | 18（45.0%） |
| **v0.15 BCD2** | 468（93.6%） | **114（57.0%）** | 159（74.6%） | **4** | **11（27.5%）** |
| **v0.15 ABCD2** | 468（93.6%） | 113（56.5%） | **169（79.3%）** | 3 | **11（27.5%）** |

**BCD2** 优先保护融合时遗漏的单路证据，独立阅读事件并检查所问属性。**ABCD2** 额外扫描尚未读取的用户发言，多覆盖 10 个目标事件，但排序少答对 1 题。两版相对 liteFTP 在 LongMemEval-S 上均无逐题得分退步。

BEAM 取 100K 分片五类问题，后面三列均来自该子集。两套数据均参与过开发，使用本地自动裁判，部分排序答案存在漏项争议。分数仅用于内部回归，不能等同于官方排名或默认离线核心的问答准确率。

[完整消融](benchmarks/results/v015/ablation/REPORT.md) · [58 道错题复核](benchmarks/results/v015/REPORT.md) · [冻结校验清单](benchmarks/results/v015/candidates/sha256.json)

## 仓库导航

| 目录 | 内容 |
|---|---|
| [memo_field/](memo_field/) | 当前 Python 包，含存储、图与向量检索、重排、问答、CLI 和 MCP |
| [examples/](examples/quickstart.py) | 可直接运行的记忆变更示例 |
| [tests/](tests/) | 当前核心、适配器和 MCP 测试 |
| [benchmarks/](benchmarks/README.md) | 数据集适配器、版本实验、历史回归测试、报告与快照 |
| [docs/](docs/usage.md) | 使用指南和[早期设计记录](docs/history.md) |
| [ROADMAP.md](ROADMAP.md) | v0.1 至 v0.15 的实验取舍、门槛与 RC 决策 |

## 本地验证

```bash
python -m unittest -q
python -m benchmarks verify
python -m benchmarks test
```

第一条测试当前代码，第二条校验冻结候选，第三条运行历史实验测试。完整离线模型回放还需要本地数据与缓存，详见[复现说明](benchmarks/README.md)。
