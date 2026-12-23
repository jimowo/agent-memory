# memo-field · 记忆场

面向本地 Agent 的长期记忆库。把项目事实、操作流程和踩坑记录写入 SQLite，跨会话检索原文，追踪事实变更，并用 MCP 接入开发工具。

[快速上手](#快速上手) · [Python 与 MCP](docs/usage.md) · [开发路线与 RC 选型](ROADMAP.md) · [评测与复现](benchmarks/README.md)

**最新研究进展 · v0.15**　已冻结 [BCD2](benchmarks/results/v015/candidates/BCD2.json) 和 [ABCD2](benchmarks/results/v015/candidates/ABCD2.json) 两个问答候选。默认安装提供离线 Graph 检索。模型问答与候选复现单独放在 `benchmarks/`，运行快速示例无需密钥。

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
| [memo_field/](memo_field/) | 当前 Python 包，含存储、检索、图扩展、CLI 和 MCP |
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
