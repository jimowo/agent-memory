![memo-field · 记忆场](docs/assets/memo-field.svg)

# memo-field · 记忆场

**为本地 Agent 保存跨会话记忆。** 用 SQLite 记录项目事实和对话，检索时能找到原文，配置变更后也能查回旧值。

[快速上手](#快速上手)　·　[模型问答](#模型问答)　·　[跑分对比](#longmemeval-s-跑分对比)　·　[使用指南](docs/usage.md)　·　[路线图](ROADMAP.md)　·　[下载 RC](https://gitcode.com/qq_37917228/memo-field/releases)

| 本地存储 | 检索与问答 | 接入方式 |
|:---|:---|:---|
| SQLite + FTS5，按用户与空间隔离 | 默认离线图检索，可选向量检索与模型问答 | Python 3.11+ · CLI · MCP |

> **[v0.20.0-rc.1](docs/rc020.md) · 原子事实索引与选择性补检**
>
> 选择性补检在 LongMemEval-S 开发集答对 **485/500（97.0%）**。相对 v0.19 RC 恢复 5 题，无新增失分，额外调用模型 28 次。该配置尚未独立盲测，默认关闭。

## 快速上手

需要 Python 3.11+ 和支持 FTS5 的 SQLite。默认写入和检索均在本地完成，无需 API 密钥或第三方 Python 依赖。在仓库根目录运行以下示例。

```bash
python -X utf8 -m examples.quickstart
```

### 写入、确认变更、回看历史

同一个键出现新值时，旧值继续生效。确认变更后，仍可用 `as_of` 查询之前的版本。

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

### 接入 CLI 和 MCP

```bash
python -m memo_field tools
python -m memo_field --db memo.sqlite --user demo --space project mcp
```

第一条命令列出工具，第二条启动 stdio 服务并等待客户端输入。用户和空间用于逻辑隔离，数据库文件的访问权限由调用方管理。[查看客户端配置](docs/usage.md)

## 模型问答

只需要原文和来源时，使用 `recall()`。需要根据多段记忆生成答案时，使用 `ask()`。它会合并图检索与向量检索结果，重排后按需二次阅读。

> **数据与费用**　启用问答后，可见记忆片段会发送给模型服务，可能产生费用。

先按[问答配置](docs/usage.md#记忆问答)安装向量扩展、配置硅基流动和 CloseRouter 密钥，再设置 `MEMO_ENABLE_ASK=1`。硅基流动负责向量化与重排，CloseRouter 负责回答和核验。

```python
from memo_field import Field

memory = Field(":memory:", "demo", "project")
try:
    memory.remember("user: I started the migration today.",
                    session="s1", reference_date="2026-01-02")
    memory.remember("user: I completed the migration today.",
                    session="s2", reference_date="2026-01-16")
    result = memory.ask(
        "How many days passed between starting and completing the migration?",
        question_date="2026-01-17",
        recover=True,
        events="guarded",
        facts="selective",
    )
    print(result["answer"], result["sources"])
finally:
    memory.db.close()
```

对话记录用 `user: ` 和 `assistant: ` 标明角色，用 `reference_date` 标明发言日期。事件规则目前主要面向英文。CLI 和 MCP 接受同名参数。

| 使用场景 | 问答参数 | LongMemEval-S 开发集 |
|---|---|---:|
| 常规问答 | `ask(question)` | [468/500 · 93.6%](benchmarks/results/v016/REPORT.md) |
| 复查拒答和时间精度 | `ask(question, recover=True)` | [476/500 · 95.2%](docs/review017.md) |
| 核对计数、日期与跨会话事件 | `ask(question, recover=True, events="guarded")` | [480/500 · 96.0%](docs/rc019.md) |
| 选择性补检 | 在上一行基础上加 `facts="selective"` | [485/500 · 97.0%](docs/rc020.md) |

这些分数来自各版本的空库回归，复用了相同请求的模型响应。事件保护与补检规则在观察本集失分后调整。

## LongMemEval-S 跑分对比

各系统使用的阅读模型、裁判和调用预算不同。下表按仓库已收录的结果列示，不能据此直接比较检索能力。[对比口径与来源](docs/comparison.md) · [复算脚本](benchmarks/compare_systems.py)

| 主流系统 | LongMemEval-S 问答准确率 | 配置与来源 |
|---|---:|---|
| **[memo-field v0.20 RC](docs/rc020.md)** | **97.0%** | **485/500**，开启复查、事件保护与选择性补检，开发集回放 |
| [ClickHouse Loom](https://github.com/ClickHouse/loom/blob/adacde2df5880f1ae036360a05b1e3432912a510/docs/benchmarks/results.md#longmemeval-s) | 96.6% | 原生 memory.ask，固定 GPT-5 阅读器为 92.0% |
| [Hindsight](https://benchmarks.hindsight.ai/benchmarks) | 94.6% | 官方 Gemini 单查询 |
| [EverOS](https://github.com/EverMind-AI/EverOS/blob/main/benchmarks/README.md) | 94.0% | 官方 500 题 |
| [Supermemory](https://supermemory.ai/research/) | 94.0% | 官方 Claude Sonnet 5.5 |
| [Mastra OM](https://mastra.ai/research/observational-memory) | 93.6% | 按官方六类计数复算，页面另报 94.87% |
| [Mem0 OSS GPT-5](benchmarks/results/comparison/v012/REPORT.md) | 91.6% | 公开答案按本项目规则重评 |
| [Honcho](https://honcho.dev/evals/) | 90.4% | 官方 LongMem S |
| MemOS Cloud | 89.2% | OmniMemEval 云端 |
| Graphiti / Zep | 79.8% | OmniMemEval 自托管 |
| mem9 | 78.0% | OmniMemEval 云端 |
| Letta | 77.67% | OmniMemEval 云端 |
| MemMachine | 63.6% | OmniMemEval 自托管 |
| Cognee | 51.8% | OmniMemEval 自托管 |

最后六项来自 [OmniMemEval](https://github.com/MemTensor/OmniMemEval/blob/f3d8d35cfce8aead40e028eaea243f0fc25a162a/docs/user_memory/benchmark_results/longmemeval.md)。历史逐题分析见 [v0.16 与 Mem0 的差异](benchmarks/results/v016/systems.json)和 [Loom 共同失分题复核](docs/review017.md)。

## 文档与开发

`main` 跟进最新开发，每个 RC 通过独立 Git 标签固定。安装指定候选可从 [GitCode 预发行版](https://gitcode.com/qq_37917228/memo-field/releases)下载对应的 wheel。

| 想了解的内容 | 入口 |
|---|---|
| API、命令行与客户端配置 | [使用指南](docs/usage.md) · [可运行示例](examples/quickstart.py) |
| 核心实现与测试 | [Python 包](memo_field/) · [测试](tests/) |
| 各版本尝试与 RC 选型 | [路线图](ROADMAP.md) · [v0.20 事实补检](docs/rc020.md) · [v0.19 事件复核](docs/rc019.md) · [v0.18 融合与去重](docs/rc018.md) |
| 数据集与历史回归 | [评测与复现](benchmarks/README.md) · [v0.15 BEAM 消融](benchmarks/results/v015/ablation/REPORT.md) · [冻结清单](benchmarks/results/v015/candidates/sha256.json) |

### 本地验证

```bash
python -m unittest -q
python -m benchmarks verify
python -m benchmarks test
```

第一条测试当前代码，第二条校验冻结候选，第三条运行历史实验测试。完整离线模型回放还需要本地数据与缓存，详见[复现说明](benchmarks/README.md)。
