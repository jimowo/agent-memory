<p align="center"><strong>简体中文</strong> · <a href="README.en.md">English</a></p>

<p align="center">
  <img src="docs/assets/memo-field.svg" width="860" alt="memo-field · 记忆场">
</p>

<h1 align="center">让 Agent 记住项目，也记住每次变更</h1>

<p align="center"><a href="#quickstart">快速上手</a> &nbsp;·&nbsp; <a href="#qa">模型问答</a> &nbsp;·&nbsp; <a href="#benchmarks">跑分对比</a> &nbsp;·&nbsp; <a href="ROADMAP.md">路线图</a> &nbsp;·&nbsp; <a href="https://gitcode.com/qq_37917228/memo-field/releases">下载正式版</a></p>

<p align="center">
  <code>Python 3.11+</code>　<code>SQLite + FTS5</code>　<code>CLI</code>　<code>MCP</code>
</p>

**memo-field** 把对话和项目决策保存在本地 SQLite 中。下次会话里，Agent 可以找回原文，确认当前配置，也能查到上次部署时用的是哪个版本。

## 最新进展

**[v1.0.0 · 本地记忆服务正式版](docs/v100.md)**　Windows、Linux 和 macOS 上的 Python 3.11–3.14 共 12 组测试通过。修复连续写入时历史版本时间戳重合的问题。提供离线模式、整库快照、校验恢复及 16 个 MCP 工具。

```bash
python -m pip install ./memo_field-1.0.0-py3-none-any.whl
```

```bash
python -m memo_field --offline --db project.sqlite mcp
python -m memo_field.snapshot backup project.sqlite project-backup.sqlite
```

备份包含所有用户及空间。保存输出中的 SHA-256，按[恢复与回滚说明](docs/rc100.md#restore)恢复到新文件。

## 适用场景

- **接着上次的工作**　用 `remember` 保存项目决策，用 `recall` 找回原文和来源。
- **管理配置变更**　同键新值先待确认。用 `resolve` 接受变更，用 `as_of` 回看历史。
- **跨会话问答**　用 `ask` 合并多次会话中的证据，核对时间、数量和更新后的事实。

<a id="quickstart"></a>

## 快速上手

安装 Python 3.11+ 和支持 FTS5 的 SQLite 后，在仓库根目录运行以下命令。离线示例无需密钥或第三方 Python 依赖。

```bash
python -X utf8 -m examples.quickstart
```

在仓库外使用时，先在仓库根目录执行 `python -m pip install .`。也可以从 [GitCode 正式版](https://gitcode.com/qq_37917228/memo-field/releases) 下载指定版本的 wheel。

### Python

```python
from memo_field import Field

memory = Field(":memory:", "demo", "project")
try:
    old = memory.remember("Production uses vLLM 0.9", key="runtime")
    new = memory.remember("Production uses vLLM 0.17", key="runtime")
    print(new["status"])  # pending

    memory.resolve(new["id"], accept=True)
    current = memory.recall("vLLM")
    previous = memory.recall("vLLM", as_of=old["start"])
    print(current["hits"][0]["body"])   # Production uses vLLM 0.17
    print(previous["hits"][0]["body"])  # Production uses vLLM 0.9
finally:
    memory.db.close()
```

将 `:memory:` 换成 `memo.sqlite` 即可跨进程保存。后两个参数是用户和空间，用于逻辑隔离。请单独管理数据库文件权限。

### 本地神经检索

用 `python -m pip install ".[neural]"` 安装可选依赖，准备本地权重后通过 `FieldIndex` 搜索当前可见的记忆。支持稠密、稀疏、混合及多向量匹配。[模型配置、实测数据与限制](docs/rc021.md)

### CLI & MCP

```bash
python -m memo_field tools
python -m memo_field --db memo.sqlite --user demo --space project mcp
```

第一条命令列出工具，第二条启动 stdio 服务并等待客户端输入。[查看 MCP 客户端配置](docs/usage.md)

<a id="qa"></a>

## 模型问答

只需查看原文时，直接用 `recall()`。下例用 `ask()` 从两段会话计算迁移耗时。

> **数据与费用**　启用后，可见记忆片段会发送给硅基流动做向量化与重排，并发送给 CloseRouter 做回答和核验，可能产生费用。

先执行 `python -m pip install ".[vector]"`。将 `MEMO_SILICONFLOW_KEY_FILE` 和 `MEMO_CLOSEROUTER_KEY_FILE` 设为对应密钥文件的路径，然后设置 `MEMO_ENABLE_ASK=1`。[完整配置](docs/usage.md#记忆问答)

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

用 `user: ` 和 `assistant: ` 标记发言角色，用 `reference_date` 记录发言日期。事件和补检规则主要面向英文。CLI 与 MCP 接受同名参数。

<a id="benchmarks"></a>

## v1.0.0 正式版评测

正式安装包从空库重建，模型请求复用缓存。前两行是问答准确率，后三行只统计检索。

| 数据集 | 指标 | 对照 | 对比配置 |
|---|---|---:|---:|
| LongMemEval-S · 500 | Field.ask | 默认 93.6% | 增强 **97.0%** |
| HotpotQA · 500 | 语义准确率，v0.26 阅读器 | Atomic **92.2%** | Entity alias 92.0% |
| LoCoMo · 1,533 | 证据齐全率@10 | Classic 47.7% | Graph **66.4%** |
| BEAM · 355 | 证据齐全率@10 | Classic 31.8% | Graph **33.2%** |
| 中文工程合成集 · 40 | 证据齐全率@10 | Classic 45.0% | Graph **47.5%** |

BEAM 在 Top 5 时 Graph 反而少找齐 17 题。 [评测协议](docs/stable100.md) · [逐题结果](benchmarks/results/stable100/) · [GitHub Release](https://github.com/jimowo/agent-memory/releases/tag/v1.0.0)

## LongMemEval-S 跑分对比

各系统采用不同的阅读模型、裁判与调用预算。下表汇总仓库已收录的结果，仅供参考。[评测口径](docs/comparison.md) · [复算脚本](benchmarks/compare_systems.py)

| 主流系统 | LongMemEval-S 问答准确率 | 配置与来源 |
|---|---:|---|
| **[memo-field v1.0.0](docs/stable100.md)** | **97.0%** | **485/500**，开启复查、事件保护与选择性补检，开发集回放 |
| [ClickHouse Loom](https://github.com/ClickHouse/loom/blob/adacde2df5880f1ae036360a05b1e3432912a510/docs/benchmarks/results.md#longmemeval-s) | 96.6% | 原生 memory.ask，固定 GPT-5 阅读器为 92.0% |
| [Hindsight](https://benchmarks.hindsight.ai/benchmarks) | 94.6% | 官方 Gemini 单查询 |
| [EverOS](https://github.com/EverMind-AI/EverOS/blob/main/benchmarks/README.md) | 94.0% | 官方 500 题 |
| [Supermemory](https://supermemory.ai/research/) | 94.0% | 官方 Claude Sonnet 5.5 |
| [memo-field v1.0.0](docs/stable100.md) | 93.6% | 默认配置 · 468/500 |
| [Mastra OM](https://mastra.ai/research/observational-memory) | 93.6% | 按官方六类计数复算，页面另报 94.87% |
| [Mem0 OSS GPT-5](benchmarks/results/comparison/v012/REPORT.md) | 91.6% | 公开答案按本项目规则重评 |
| [Honcho](https://honcho.dev/evals/) | 90.4% | 官方 LongMem S |
| MemOS Cloud | 89.2% | OmniMemEval 云端 |
| Graphiti / Zep | 79.8% | OmniMemEval 自托管 |
| mem9 | 78.0% | OmniMemEval 云端 |
| Letta | 77.67% | OmniMemEval 云端 |
| MemMachine | 63.6% | OmniMemEval 自托管 |
| Cognee | 51.8% | OmniMemEval 自托管 |

最后六项来自 [OmniMemEval](https://github.com/MemTensor/OmniMemEval/blob/f3d8d35cfce8aead40e028eaea243f0fc25a162a/docs/user_memory/benchmark_results/longmemeval.md)。

### memo-field 各版本问答配置

| 版本 | 相对上一行新增的选项 | 开发集正确率 |
|---|---|---:|
| [v0.16](benchmarks/results/v016/REPORT.md) | `ask(question)` | 468/500 · 93.6% |
| [v0.17](docs/review017.md) | `recover=True` | 476/500 · 95.2% |
| [v0.19 RC](docs/rc019.md) | `events="guarded"` | 480/500 · 96.0% |
| [v0.20 RC](docs/rc020.md) | `facts="selective"` | **485/500 · 97.0%** |

各版本从空库重建记忆，相同模型请求复用缓存。详见 [Mem0 逐题对比](benchmarks/results/v016/systems.json)和 [Loom 共同失分复核](docs/review017.md)。

## 文档与开发

`main` 跟进最新开发，每个 RC 用独立 Git 标签固定。

- [使用指南](docs/usage.md) · [示例](examples/quickstart.py) · [核心代码](memo_field/) · [测试](tests/)
- [路线图与 RC 选型](ROADMAP.md) · [融合和去重](docs/rc018.md) · [评测复现](benchmarks/README.md)
- [BEAM 消融](benchmarks/results/v015/ablation/REPORT.md) · [冻结清单](benchmarks/results/v015/candidates/sha256.json)

在仓库根目录依次运行核心测试、冻结候选校验和历史评测测试。

```bash
python -m unittest -q
python -m benchmarks verify
python -m benchmarks test
```

---

<p align="center"><strong>简体中文</strong> · <a href="README.en.md">English</a></p>
