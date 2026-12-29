# memo-field 与主流记忆系统对比

[查看最新五套数据、四种配置的统一评分](five100.md)。本页保留此前的评测协议与结果。

[正式版三组问答与外部同题 F1](e2e100.md) · [正式版五组评测与逐题复算](stable100.md) · 以下保留历史版本的对照口径。

2026-12-23 · [返回首页](../README.md) · [500 题空库回归](../benchmarks/results/v016/REPORT.md) · [逐题分歧与统计](../benchmarks/results/v016/systems.json)

**最强的同口径证据来自 Mem0 OSS。** 在相同 500 题和项目裁判下，memo-field 比 Mem0 GPT-5 抽取版多答对 10 题。差距主要在跨会话。对方在无答案题多通过 1 题。另有 14 道题被 Mem0 和 Loom 的各自裁判判对、memo-field 判错，适合优先复核。

本页比较 35 个公开仓库，并补充第三方评测中的云服务和贡献者结果。按 GitHub [agent-memory](https://github.com/topics/agent-memory) 和 [ai-memory](https://github.com/topics/ai-memory) 两个主题按星数各取前 50 个项目作为候选，人工筛选记忆库、Agent 记忆功能和检索组件，另补充常用框架、研究基线与有逐题数据的实现。范围不覆盖所有仓库。星数为 GitHub API 查询快照，不代表问答质量。公开仓库不保证对应云端引擎可自托管，许可证以各代码目录为准。

## 同题核对

### Mem0 OSS 与 memo-field 共用评分流程

| 系统或抽取配置 | 正确 / 500 | 准确率 | 无答案通过 / 30 | 本项目独对 | 对方独对 |
|---|---:|---:|---:|---:|---:|
| memo-field 0.16.0.dev0 | 468 | 93.6% | 29 | — | — |
| Mem0 GPT-5 | 458 | 91.6% | 30 | 26 | 16 |
| Mem0 GPT-OSS-120B | 449 | 89.8% | 28 | 38 | 19 |
| Mem0 Gemma 4 31B | 446 | 89.2% | 28 | 36 | 14 |
| Mem0 Llama 4 Maverick | 442 | 88.4% | 28 | 44 | 18 |

基于 [Mem0 公开输出](https://github.com/mem0ai/memory-benchmarks/tree/4b61c5d31b9c668a12b4f5e78064248a02c82d2b/results/oss)的[本地重评记录](../benchmarks/results/comparison/v012/REPORT.md)，重新对齐 v0.16 的题号、题型、无答案标志与判分。项目使用 Qwen3.8 Flash 回答，Mem0 各组均用 GPT-5 回答。自动评分使用项目 DeepSeek V4 Flash 流程与固定拒答规则。未重跑对方记忆构建或检索。对 GPT-5 抽取版的双侧精确 McNemar p≈0.164，未校正多重比较。项目曾对照这些题调优，不能据此认定稳定领先。

### Loom 使用原发布判分

[ClickHouse Loom 结果说明](https://github.com/ClickHouse/loom/blob/adacde2df5880f1ae036360a05b1e3432912a510/docs/benchmarks/results.md#longmemeval-s)与[逐题 CSV](https://raw.githubusercontent.com/ClickHouse/loom/adacde2df5880f1ae036360a05b1e3432912a510/bench/results/longmemeval_s.csv)包含两组各 500 个唯一 ID，1,000 条题面全部与本地数据一致。保留其 GPT-4o 裁判原判。表中独对表示双方各自的判分差异，无法直接归因于记忆系统。

| Loom 配置 | 正确 / 500 | 准确率 | 无答案通过 / 30 | memo-field 独对 | Loom 独对 |
|---|---:|---:|---:|---:|---:|
| memory.ask | 483 | 96.6% | 29 | 8 | 23 |
| 固定 GPT-5 阅读前 200 条 | 460 | 92.0% | 24 | 27 | 19 |

同一产品改变检索后的阅读配置，结果相差 23 题，超过本项目与 Mem0 GPT-5 的 10 题差距。下一次对照应固定回答模型、评分模型、证据预算与允许的二读次数。

### 哪些题最值得复核

| 题型 | 题量 | memo-field | Mem0 GPT-5 | Loom ask | 两方均通过而本项目失分 |
|---|---:|---:|---:|---:|---:|
| 跨会话 | 133 | 118 | 111 | 122 | 5 |
| 时间推理 | 133 | 127 | 126 | 129 | 3 |
| 知识更新 | 78 | 74 | 71 | 78 | 2 |
| 用户事实 | 70 | 65 | 67 | 68 | 2 |
| 助手回忆 | 56 | 55 | 53 | 56 | 1 |
| 用户偏好 | 30 | 29 | 30 | 30 | 1 |

14 道交集占 32 道失分题的 43.75%，其中 5 道固定拒答、9 道实答失分。先查跨会话的 5 题，尤其是 `46a3abf7` 从正确计数 3 改成 2，以及 `a96c20ee_abs` 缺乏证据仍给出具体校名。随后核对 3 道时间题与 2 道更新题。建议先盲审证据再改策略，避免直接照搬对方裁判。

- multi-session　`46a3abf7`、`gpt4_731e37d7`、`92a0aa75`、`c18a7dc8`、`a96c20ee_abs`
- temporal-reasoning　`gpt4_7abb270c`、`gpt4_fa19884d`、`eac54add`
- knowledge-update　`852ce960`、`22d2cb42`
- single-session-user　`ec81a493`、`15745da0`
- single-session-assistant　`778164c6`
- single-session-preference　`32260d93`

## 公开的 LongMemEval-S 结果

| 项目 | 公开成绩 | 口径与限制 |
|---|---:|---|
| [Loom](https://github.com/ClickHouse/loom/blob/adacde2df5880f1ae036360a05b1e3432912a510/docs/benchmarks/results.md#longmemeval-s) | 96.6% / 92.0% | 产品问答 / 固定阅读器，见上表 |
| [Mastra Observational Memory](https://mastra.ai/research/observational-memory) | 93.6% 按题复算 | GPT-5 mini 回答、Gemini 2.5 Flash 观察与反思。官方列出 75+116+53+30+67+127=468，页面另报 94.87%，无法由所列计数复原 |
| [Hindsight](https://benchmarks.hindsight.ai/benchmarks) | 94.6% | 单查询，Gemini 3.1 Pro 回答、Gemini 2.5 Flash-Lite 评分 |
| [EverOS](https://github.com/EverMind-AI/EverOS/blob/main/benchmarks/README.md) | 94.0% | 500 题，Qwen3.6-27B 决策、Gemini 3.6 Flash 回答 |
| [Supermemory](https://supermemory.ai/research/) | 94.0% | 2026 年 11 月 Claude Sonnet 5.5 结果，不能回填为自托管分数 |
| [Honcho](https://honcho.dev/evals/) | 90.4% | LongMem S，Claude Haiku 4.5 |
| [Mem0 与 Zep](https://github.com/MemTensor/OmniMemEval/blob/f3d8d35cfce8aead40e028eaea243f0fc25a162a/docs/user_memory/benchmark_results/longmemeval.md#published-reference-results) | 94.4% / 90.2% | OmniMemEval 收录的外部参考值，与上面的 OSS 重评、下面的适配器复现分开 |

不同产品的生成、裁判、上下文长度、调优和无答案规则不同。这张表用于查证公开说法，不计算跨协议名次。

## OmniMemEval 的 19 组全量配置

数据固定在 [OmniMemEval f3d8d35](https://github.com/MemTensor/OmniMemEval/blob/f3d8d35cfce8aead40e028eaea243f0fc25a162a/docs/user_memory/benchmark_results/longmemeval.md)，[推荐协议](https://github.com/MemTensor/OmniMemEval/blob/f3d8d35cfce8aead40e028eaea243f0fc25a162a/docs/user_memory/results.md#evaluation-setup)使用 GPT-4.1 mini 回答、GPT-4o mini 裁判。部署和模型存在例外。最后 7 行来自贡献者，详见[运行记录](https://github.com/MemTensor/OmniMemEval/blob/f3d8d35cfce8aead40e028eaea243f0fc25a162a/docs/user_memory/results.md#contributor-run-notes)。Maasv 与 Excellent 是闭源后端，cachly 有私有重排器，AI-Memory-Book 更换了回答模型和预算并使用开发集。它们只提供边界参考。Viking 为云端服务。memo-field 尚未按这一协议运行。

### LongMemEval-S

分项与总分为百分数，列末为回答阶段平均上下文令牌数，不含全部写入和核验成本。行按原表顺序排列。

| 系统 | 部署或来源 | 全量 | 跨会话 | 时间 | 更新 | 用户 | 助手 | 偏好 | 上下文 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Mem0 | 云端 | 56.00 | 50.38 | 51.13 | 79.49 | 8.57 | 85.71 | 96.67 | 856 |
| graphiti-zep | 自托管 | 79.80 | 67.67 | 74.44 | 79.49 | 94.29 | 100.00 | 86.67 | 117,106 |
| Supermemory | 云端 | 66.07 | 60.15 | 68.42 | 71.37 | 87.14 | 41.07 | 65.56 | 6,635 |
| Viking | 云端 | 61.07 | 57.89 | 55.39 | 60.26 | 75.24 | 46.43 | 96.67 | 2,291 |
| Cognee | 自托管 | 51.80 | 37.59 | 47.37 | 51.28 | 67.14 | 60.71 | 83.33 | 10,305 |
| Letta | 云端 | 77.67 | 65.41 | 69.42 | 82.05 | 95.71 | 98.21 | 76.67 | 49,431 |
| Hindsight | 自托管 | 72.20 | 71.43 | 82.71 | 78.21 | 82.86 | 14.29 | 96.67 | 29,755 |
| Memori | 云端 | 20.80 | 18.80 | 3.76 | 6.41 | 84.14 | 1.79 | 23.33 | 2,779 |
| EverOS | 自托管 | 80.40 | 66.17 | 81.95 | 79.49 | 91.43 | 89.29 | 96.67 | 12,379 |
| MemMachine | 自托管 | 63.60 | 39.85 | 55.64 | 75.64 | 75.71 | 96.43 | 83.33 | 2,803 |
| mem9 | 云端 | 78.00 | 62.41 | 77.44 | 85.90 | 95.71 | 94.64 | 56.67 | 3,805 |
| MemOS | 云端 | 89.20 | 78.95 | 89.47 | 84.62 | 100.00 | 100.00 | 100.00 | 4,151 |
| LCM-X | 贡献者 | 87.00 | 75.19 | 85.71 | 92.31 | 95.71 | 94.64 | 96.67 | 5,164 |
| Maasv | 贡献者 | 91.20 | 86.47 | 89.47 | 89.74 | 98.57 | 98.21 | 93.33 | 3,999 |
| cachly | 贡献者 | 89.60 | 83.46 | 87.97 | 88.46 | 100.00 | 98.21 | 86.67 | 4,564 |
| ThreadAtlas | 贡献者 | 87.00 | 77.44 | 84.21 | 87.18 | 100.00 | 96.43 | 93.33 | 4,351 |
| CPersona | 贡献者 | 89.60 | 85.71 | 86.47 | 88.46 | 97.14 | 94.64 | 96.67 | 4,262 |
| Excellent | 贡献者 | 83.80 | 76.69 | 78.95 | 84.62 | 95.71 | 98.21 | 80.00 | 25,247 |
| AI-Memory-Book | 贡献者 | 96.00 | 90.23 | 96.24 | 98.72 | 100.00 | 100.00 | 96.67 | 13,381 |

自托管组里 EverOS 和 Graphiti 总分相近，但 Graphiti 的平均回答上下文约为前者的 9.5 倍。Hindsight 时间推理为 82.71%，助手回忆只有 14.29%。直接看总分会掩盖这种差异，尤其是角色是否保留以及可查范围的差异。

### 跨数据集

下表复核自[统一结果表](https://github.com/MemTensor/OmniMemEval/blob/f3d8d35cfce8aead40e028eaea243f0fc25a162a/docs/user_memory/results.md)。同一个项目在不同数据集可能切换云端与自托管。例如 [LoCoMo](https://github.com/MemTensor/OmniMemEval/blob/f3d8d35cfce8aead40e028eaea243f0fc25a162a/docs/user_memory/benchmark_results/locomo.md) 中 Zep、Cognee、Hindsight 和 EverOS 均为云端。横线表示该快照没有完整结果。[BEAM](https://github.com/MemTensor/OmniMemEval/blob/f3d8d35cfce8aead40e028eaea243f0fc25a162a/docs/user_memory/benchmark_results/beam.md) 使用事实点覆盖评分，100K 为 400 题。本项目 v0.15 的 100K 五类子集只有 200 题且按整题二元判分，不能把 57.0% 放入此表。LoCoMo 的 1,540 题也不同于本项目排除异常后的 1,533 题。

| 系统 | LoCoMo | BEAM 100K | BEAM 10M | PersonaMem v2 | HaluMem |
|---|---:|---:|---:|---:|---:|
| Mem0 | 77.68 | 70.41 | 43.33 | 36.76 | 73.64 |
| Zep / Graphiti | 63.83 | 68.70 | 56.11 | 32.34 | 81.71 |
| Supermemory | 73.53 | 65.98 | 52.49 | 39.64 | 52.61 |
| Viking | 69.33 | 70.76 | 58.14 | 30.80 | 77.39 |
| Cognee | 83.48 | 59.30 | 56.02 | 26.46 | 72.60 |
| Letta | 77.12 | 69.22 | 52.30 | 35.12 | 85.43 |
| Hindsight | 81.99 | 70.22 | 59.75 | 37.98 | 83.99 |
| Memori | 41.34 | - | - | 33.16 | 49.38 |
| EverOS | 82.75 | 58.64 | 47.73 | 35.94 | 88.66 |
| MemMachine | 73.90 | 64.80 | 51.90 | 34.14 | 47.02 |
| mem9 | 73.64 | 65.75 | 57.30 | 30.76 | 72.80 |
| MemOS | 90.65 | 66.87 | 56.75 | 40.58 | 80.91 |
| LCM-X | 78.83 | 71.84 | 63.32 | 33.96 | 81.68 |
| Maasv | 87.73 | 76.38 | 65.09 | 39.86 | 82.29 |
| cachly | 90.71 | 73.04 | - | - | - |
| ThreadAtlas | 88.90 | 73.12 | - | 36.92 | 83.82 |
| CPersona | 84.03 | - | - | - | - |
| Excellent | - | 75.88 | 62.87 | - | - |
| AI-Memory-Book | 92.14 | 75.90 | 68.29 | 54.36 | 83.76 |

## 热门仓库索引

按仓库星数排序。框架星数属于整个仓库。只有召回、F1、抽样成绩或没有核实到全量分数的项目保留能力说明，缺失项不记为零。

| 仓库 | Stars | 定位 | 本次可用证据或对照方向 |
|---|---:|---|---|
| [thedotmack/claude-mem](https://github.com/thedotmack/claude-mem) | 123,888 | 编码会话自动记录与上下文注入 | [社区测试](https://github.com/thedotmack/claude-mem/issues/2978)讨论排序与召回，需补真实工程任务 |
| [hindsightai/hindsight](https://github.com/hindsightai/hindsight) | 75,935 | 长期事实与反思 | 官方 94.6%，另有自托管复现 |
| [mem0ai/mem0](https://github.com/mem0ai/mem0) | 70,860 | 事实抽取与多信号检索 | 4 组 OSS 公开回答本地重评 |
| [MemPalace/mempalace](https://github.com/MemPalace/mempalace) | 61,099 | 分层存储与重排 | [项目报告](https://github.com/MemPalace/mempalace)的 R@5 是检索命中，不能当作答对率 |
| [langchain-ai/langgraph](https://github.com/langchain-ai/langgraph) | 46,670 | 状态与持久化基础设施 | [本机旧测](../benchmarks/results/comparison/REPORT.md)为 InMemoryStore 检索 |
| [volcengine/OpenViking](https://github.com/volcengine/OpenViking) | 43,988 | 文件系统式上下文管理 | [项目的 DolphinBench](https://github.com/volcengine/OpenViking) 为 475/600，云 Viking 分数不归到此仓库 |
| [HKUDS/LightRAG](https://github.com/HKUDS/LightRAG) | 41,288 | 图谱增强 RAG | 可作检索基线，需外接对话写入与阅读器 |
| [topoteretes/cognee](https://github.com/topoteretes/cognee) | 34,142 | 知识图谱与记忆 SDK | 自托管复现 |
| [getzep/graphiti](https://github.com/getzep/graphiti) | 33,817 | 时态知识图谱 | 分开看 Graphiti 本地版与 Zep 服务 |
| [supermemoryai/supermemory](https://github.com/supermemoryai/supermemory) | 32,299 | 记忆与上下文引擎 | 有官方和云端成绩，仓库可见范围另核 |
| [mastra-ai/mastra](https://github.com/mastra-ai/mastra) | 30,345 | Agent 框架的观察式记忆 | 公开六类计数可复算 |
| [letta-ai/letta](https://github.com/letta-ai/letta) | 25,803 | 有状态 Agent 与记忆块 | 本表采用云端评测 |
| [MemoriLabs/Memori](https://github.com/MemoriLabs/Memori) | 18,862 | 模型无关的记忆层 | 本表采用云端评测 |
| [memvid/memvid](https://github.com/memvid/memvid) | 17,467 | 便携式记忆存储与检索 | [仓库](https://github.com/memvid/memvid)展示 LoCoMo，需对齐阅读器和题集 |
| [NevaMind-AI/memU](https://github.com/NevaMind-AI/memU) | 14,684 | 个人与跨 Agent 记忆 | [MemEval](https://github.com/ProsusAI/MemEval) 有 LoCoMo 结果 |
| [EverMind-AI/EverOS](https://github.com/EverMind-AI/EverOS) | 14,140 | 本地 Markdown 长期记忆 | 原 EverMemOS，官方和自托管结果分列 |
| [MemTensor/MemOS](https://github.com/MemTensor/MemOS) | 12,685 | 记忆管理与更新 | 本表采用云端评测 |
| [plastic-labs/honcho](https://github.com/plastic-labs/honcho) | 8,592 | 用户建模与推断 | 官方 90.4% |
| [CaviraOSS/LongMemory](https://github.com/CaviraOSS/LongMemory) | 4,656 | 本地持久记忆库 | 需接入统一阅读器 |
| [OSU-NLP-Group/HippoRAG](https://github.com/OSU-NLP-Group/HippoRAG) | 4,201 | 知识图谱多跳检索 | 适合验证跨会话召回 |
| [aiming-lab/SimpleMem](https://github.com/aiming-lab/SimpleMem) | 3,895 | 对话压缩和记忆检索 | [MemEval](https://github.com/ProsusAI/MemEval) 报告 102 题抽样裁判分 0.667 |
| [zilliztech/memsearch](https://github.com/zilliztech/memsearch) | 3,102 | Markdown 记忆搜索 | 需接入统一阅读器 |
| [MemMachine/MemMachine](https://github.com/MemMachine/MemMachine) | 3,099 | 多类长期记忆 | 自托管复现 |
| [tigerless-labs/agent-memory](https://github.com/tigerless-labs/agent-memory) | 3,011 | Markdown 长期记忆运行时 | 适合工程任务对照 |
| [memodb-io/memobase](https://github.com/memodb-io/memobase) | 2,984 | 用户画像与事件更新 | [同题 LoCoMo 归一化 F1](../benchmarks/results/comparison/REPORT.md) 为 53.16% |
| [cortexkit/magic-context](https://github.com/cortexkit/magic-context) | 2,685 | 长会话上下文管理 | 适合上下文预算对照 |
| [oceanbase/powercontext](https://github.com/oceanbase/powercontext) | 2,633 | Agent 上下文管理 | 适合长会话对照 |
| [moorcheh-ai/memanto](https://github.com/moorcheh-ai/memanto) | 2,538 | Agent 记忆层 | 需补统一评测 |
| [doobidoo/mcp-memory-service](https://github.com/doobidoo/mcp-memory-service) | 2,226 | MCP 持久记忆服务 | 适合接口与离线能力对照 |
| [RedPlanetHQ/core](https://github.com/RedPlanetHQ/core) | 2,042 | 个人记忆与跨工具上下文 | 需补统一评测 |
| [langchain-ai/langmem](https://github.com/langchain-ai/langmem) | 1,828 | 长期记忆 SDK | 需固定图编排和读写模型 |
| [Dataojitori/nocturne_memory](https://github.com/Dataojitori/nocturne_memory) | 1,458 | 可回滚的长期记忆 | 适合版本冲突与删除测试 |
| [agiresearch/A-mem](https://github.com/agiresearch/A-mem) | 1,244 | 关联笔记式记忆 | 需补统一评测 |
| [mem9-ai/mem9](https://github.com/mem9-ai/mem9) | 1,238 | Agent 记忆服务 | 本表采用云端评测 |
| [ClickHouse/loom](https://github.com/ClickHouse/loom) | 393 | 记忆搜索与问答 | 两种配置各有 500 个逐题判分 |

## 离线复算

从仓库根目录运行第一条命令可复算四组 Mem0。第二条需要下载上文固定提交的 Loom CSV 并保存为 `.cache/loom.csv`。脚本校验文件摘要、题号和题型，输出包含各组独对题号，运行期间不调用模型。

```powershell
python -m benchmarks.compare_systems
python -m benchmarks.compare_systems --loom .cache/loom.csv --save .cache/systems.json
```

[复算脚本](../benchmarks/compare_systems.py) · [memo-field 逐题分数](../benchmarks/results/v016/paired.jsonl) · [Mem0 重评分](../benchmarks/results/comparison/v012/paired500.jsonl)
