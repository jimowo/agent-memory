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

### 相同 500 题与本地评分规则

| 系统与配置 | 总准确率 | 可答题正确 | 无答案通过 |
|---|---:|---:|---:|
| **memo-field v0.14 RC1 · liteFTP** | **93.6%** | 439/470 | 29/30 |
| memo-field v0.14 · liteFP | 93.0% | 436/470 | 29/30 |
| Mem0 OSS · GPT-5 抽取 | 91.6% | 428/470 | 30/30 |
| Mem0 OSS · GPT-OSS-120B 抽取 | 89.8% | 421/470 | 28/30 |

liteFTP 比 Mem0 GPT-5 公开输出重评多答对 **10/500**，无答案少通过 1 题。memo-field 使用 Qwen3.8 Flash 回答，Mem0 使用 GPT-5 回答。两者沿用项目 DeepSeek V4 Flash 评分流程和固定拒答规则。只重评了 [Mem0 公开答案](https://github.com/mem0ai/memory-benchmarks/tree/4b61c5d31b9c668a12b4f5e78064248a02c82d2b/results/oss)，没有重跑对方的建库与检索。题目和分歧分析曾用于调优，结果仅作回归参考。[本项目消融](benchmarks/results/v014/REPORT.md) · [重评记录](benchmarks/results/comparison/v012/REPORT.md)

### 其他公开结果（不同模型与裁判）

| 系统 | LongMemEval-S 准确率 | 测试来源 |
|---|---:|---|
| Hindsight v0.4.19 | 94.6% | [官方单查询，Gemini 回答和评分](https://hindsight.ai/articles/longmemeval-explained) |
| EverOS | 80.4% | OmniMemEval 自托管复现 |
| Graphiti / Zep | 79.8% | OmniMemEval 自托管复现 |
| Hindsight | 72.2% | OmniMemEval 自托管复现 |
| MemMachine | 63.6% | OmniMemEval 自托管复现 |
| Cognee | 51.8% | OmniMemEval 自托管复现 |

[OmniMemEval 结果表](https://github.com/MemTensor/OmniMemEval/blob/main/docs/user_memory/benchmark_results/longmemeval.md)使用其[评测协议](https://github.com/MemTensor/OmniMemEval/blob/main/docs/user_memory/results.md)。同一系统在不同协议下得分可能相差很大，两表不能合并排名。以上均为问答准确率，不能用作默认 Graph 检索的召回率或独立二读模块的准确率。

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
