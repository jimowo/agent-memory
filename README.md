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

**[v1.1.0-rc.1 · 离线证据质量分析](docs/evidence110.md)**　新增 `evidence_features` 和 `python -m memo_field evidence -`。复核 1,940 题中的 BEAM 142 道可提升题、LoCoMo 79 道可恢复题和反向失分。附[逐题表](benchmarks/results/evidence110/cases.csv)与按对话留出的复算结果。评分、默认检索和 MCP 工具保持原样。

**[v1.0.1-rc.1 · 可选证据复核](docs/consistency101.md)**　`Field.ask(question, audit=3)` 在 BEAM 上从 40.75% 提升至 43.50%，低于 Graph 的 45.75%。LongMemEval-S 从 94.0% 降至 92.6%，因此默认关闭。下方正式版跑分保持不变。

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

**97.40% 是 LongMemEval-S 的单项成绩。** 同一增强配置在其余四组 2,480 题上的准确率为 **73.91%**。四组使用同一裁判协议，Classic 和 Graph 使用相同外部阅读器，后两列调用完整的 `Field.ask()`。中文工程为合成集。

| 数据集 | 题数 | Classic | Graph | 默认 | 增强 |
| --- | ---: | ---: | ---: | ---: | ---: |
| LongMemEval-S | 500 | 70.20% | 72.60% | 94.00% | 97.40% |
| HotpotQA | 500 | 94.80% | 94.20% | 93.60% | 93.60% |
| LoCoMo | 1,540 | 50.71% | 67.27% | 75.71% | 75.71% |
| BEAM 100K | 400 | 43.75% | 45.75% | 40.75% | 40.75% |
| 中文工程 | 40 | 45.00% | 47.50% | 90.00% | 90.00% |
| 其余四组 | 2,480 | 58.39% | 68.91% | 73.91% | 73.91% |
| 全部 | 2,980 | 60.37% | 69.53% | 77.28% | 77.85% |

增强配置相对默认在 LongMemEval-S 多答对 17 题，在其余四组各得失 1 题。BEAM 上，默认配置比 Graph 多找齐 67 题证据，却少答对 20 题。本次为已知数据回归。HotpotQA 三题中的 10 个 HTTP 400 失败结果均计错。

| 方案 | 证据齐全@10 | 拒答率 | Tokens / 题 | 在线 P95 |
| --- | ---: | ---: | ---: | ---: |
| Classic | 60.56% | 17.92% | 3,525 | 43.33 s |
| Graph | 70.60% | 10.27% | 3,908 | 80.38 s |
| 默认 | 80.68% | 5.23% | 22,605 | 84.75 s |
| 增强 | 80.68% | 4.77% | 23,326 | 76.40 s |

准确率按题汇总。证据齐全率仅统计 2,898 道可核对来源的题。Token 包括查询向量、重排与回答，按预热索引计算。在线 P95 每组方案抽取相同的 100 题，每个数据集 20 题。历史版增强成绩 97.0% 和本次 97.4% 的回答完全相同，差异来自评分。

[五组详细结果与复算](docs/five100.md) · [逐题统计](benchmarks/results/five100/) · [GitHub Release](https://github.com/jimowo/agent-memory/releases/tag/v1.0.0)

### 开源系统对照

**LoCoMo 同题 Token F1** · 1,533 题，词元重合度与整题正确率分开计算。外部成绩来自公开答案重评，阅读器与预算不同。

| 系统 | Token F1 |
|---|---:|
| memo-field v1.0.0 Classic | 19.30% |
| memo-field v1.0.0 Graph | 24.84% |
| Memobase 0.0.37 | 52.71% |
| Mem0 Platform | 46.43% |

[OmniMemEval 已收录快照](docs/comparison.md) 中，Mem0、Hindsight、Zep 的 BEAM 事实点覆盖分别为 70.41%、70.22%、68.70%。该指标允许部分得分，不能与上表整题准确率直接排名。

[完整分析、BEAM 与主流系统对照](docs/e2e100.md) · [逐题记录](benchmarks/results/stable100/) · [正式版评测](docs/stable100.md) · [GitHub Release](https://github.com/jimowo/agent-memory/releases/tag/v1.0.0)

## LongMemEval-S 跑分对比（历史协议）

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
