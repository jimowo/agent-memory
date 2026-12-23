# memo-field · 记忆场 v0.5

[开发路线与 RC 选型](ROADMAP.md) · [v0.15 消融报告](v015/ablation/REPORT.md) · [BCD2 与 ABCD2 冻结清单](v015/candidates/sha256.json)

本页介绍 v0.5 离线核心。评测分支已推进到 v0.15，两个冻结候选供复现对比，默认检索仍为 Graph。

增强写入和检索分别显式开启。默认写入原文，默认检索为 graph。使用 Python 3.11+ 和带 FTS5 的 SQLite 即可运行离线规则模式。

```python
from memo_field import Field
f = Field(":memory:", "bench", "demo")
f.remember("小严：哪个推理框架可以运行这个模型？", session="s1", key="s1.1")
row = f.remember("小明：我使用vLLM。", session="s1", key="s1.2", enrich="rules")
print(f.profile(row["id"]))
print(f.recall("推理框架", mode="enriched"))
f.db.close()
```

### 数据与更新

- 每条发言使用独立 key。原文仍是检索结果和问答证据。profile 提供事实候选、原文引句、摘要、检索词和上下文 ID。episode 返回事件分组。派生事实不会直接覆盖原有事实。
- rules 识别有限的中英文陈述，基于发言人补全第一人称，借用同会话、同类型上一条问句的主题词。规则摘要取首个陈述句。复杂指代请用 llm 或人工检查。
- enrich="llm" 需要配置本机写入模型。引句必须是原文子串，但引句存在不代表语义正确。模型或格式错误会中止该次增强写入，不自动退回其他模式。
- 已有库自动建表。调用 `f.profile(mid, rebuild="rules")` 或 `f.profile(mid, rebuild="llm")` 为一条生效记忆生成或更新派生数据。重复 remember 相同内容会复用原记录，不替换注解。上文过期时旧注解不再参与当前召回，删除上文会级联删除关联注解，可按需重建。as_of 过滤原文与上文的有效时间，重建注解自身不保留历史快照。
- enriched 模式融合原文、图、派生词索引和可选的向量相似度。向量按模型名匹配，使用精确余弦扫描。大库需另行压测。重排序最多处理 50 条原文。当前版本读写并发时，慢速模型请求可能使调用记录写入遇到 SQLite 锁冲突。

### 可选本机模型

显式启用 LLM 写入、问答、证据阅读、核验或盲审时，相关内容会发送到 https://www.closerouter.site/v1/chat/completions。密钥仅读取项目目录的 closerouter-key.txt，不提交此文件。离线规则无需密钥。Embedding 与 Reranker 继续使用原有本地端口或硅基流动适配器。

| 模型变量 | 默认值 | 用途 |
|---|---|---|
| MEMO_WRITE_MODEL | cannbot-qwen3.8-flash | llm 写入 |
| MEMO_QA_MODEL | cannbot-qwen3.8-flash | 回答与阅读 |
| MEMO_JUDGE_MODEL | deepseek-v4-flash | 裁判与核验 |
| MEMO_EMBED_MODEL | 空 | 本地端口 MEMO_EMBED_PORT |
| MEMO_RERANK_MODEL | 空 | 本地端口 MEMO_RERANK_PORT |

盲审使用 glm-5.3-flash、deepseek-v4-flash 和 cannbot-qwen3.8-flash。新聊天缓存写入 closerouter 子目录，历史断点与报告不会自动迁移。切换模型后应使用新实验目录，避免复用旧断点。旧预算权重仅用于运行保护，不能用于推算 CloseRouter 账单。

### LoCoMo 对照

```powershell
python -m unittest -q
python bench_locomo.py locomo10.json enriched --output offline.jsonl
# 配置 CloseRouter 密钥后运行，输出文件必须不存在
python bench_locomo.py locomo10.json enriched --writer llm --qa-model --judge --output judged.jsonl
```

两路使用相同问题和阅读器。阅读器只能看到问题和前五条带日期的原文，参考答案仅用于评分。JSONL 记录预测、证据编号和可选裁判结果。裁判提示为本项目自定义，不能直接对照其他论文。离线实验未配置任何模型，使用 1533 道有效题，开发期间查看过完整结果。

| 模式 | Hit@1 | Hit@5 | Hit@10 | Recall@5 | 抽取 QA F1 |
|---|---:|---:|---:|---:|---:|
| graph | 47.42% | 73.19% | 80.17% | 66.06% | 12.83% |
| enriched + rules | 47.62% | 73.26% | 80.17% | 66.10% | 12.80% |

增强模式内存库 Top 10 查询 P50 / P95 为 2.545 / 4.054 ms。两者多跳全部命中@5 都为 13.21%。本机没有可用的真实模型服务，模型接口只做了模拟响应测试。

## v0.4

默认使用 `graph`。需要探索跨会话关联时使用 `field`，可选 `vector` 叠加本地 LSA。CLI、Python 和 MCP 均支持这些模式。新增的 `episode` 工具按记忆 ID 查询本事件及其他会话中的关联事件。

```python
from memo_field import Field
f = Field(":memory:", "bench", "project")
first = f.remember("indigo compressor", session="a", reference_date="2025-01-01")
f.remember("compressor service", session="b", reference_date="2025-01-02")
print(f.episode(first["id"]))
print(f.recall("indigo", mode="field"))
f.db.close()
```

### 事件和扩散

- 同一用户、空间和会话内，按写入顺序将同一基准日期的发言聚合为最多六条的事件。前两条允许直接成组，后续依据主题重叠或问答关系延伸。没有会话的记录单独成组。事件 ID 由首条记录决定，成员变化可能使其改变。
- 根据共享词的逆文档频率、事件归属、日期距离与反馈计算边权，忽略连接过多记录的词。首轮从前八个候选出发，按归一化边权传播 45% 的激活值，每轮保留最多十二个候选，共两轮。事件覆盖率参与重排，输出仍为单条记忆。activation 为额外得分，via 记录代表性路径。
- 跨会话整合使用动态关联视图，不改写原文。视图按可见范围在进程内构建。写入、版本变更、删除或反馈使缓存失效。冷启动和频繁切换历史时间点时需重建，内存成本随语料增长。历史查询限制记录版本，反馈使用当前累计值。
- vector 使用可选的 NumPy，以当前可见文档的 TF-IDF 矩阵做随机投影和截断 SVD，最多 2048 条记录、4096 个词、48 维。无预训练模型或联网请求。适合小库实验，无法保证同义词召回。

### v0.4 评测

在本目录执行 `python -m unittest -q`。LoCoMo 以 v0.3 为对照，依次运行 `python bench_locomo.py locomo10.json field` 和 `python bench_locomo.py locomo10.json vector`。本次测试设置 OPENBLAS_NUM_THREADS=1，使用同一批 1533 道有效题，开发期间查看过全量结果。

| 模式 | Hit@5 | Hit@10 | Recall@5 | 多跳全部命中@5 | 抽取 QA F1 | P95 ms |
|---|---:|---:|---:|---:|---:|---:|
| graph（v0.3） | 73.19% | 80.17% | 66.06% | 13.21% | 12.83% | 2.976（前次） |
| field | 73.06% | 80.82% | 65.86% | 13.57% | 12.79% | 5.545 |
| vector | 72.60% | 80.30% | 65.51% | 12.50% | 12.63% | 6.390 |

### LongMemEval 接口

官方[数据与评测说明](https://github.com/xiaowu0162/LongMemEval)。下面命令要求本地已有对应数据，输出文件需尚不存在。

```powershell
python bench_longmemeval.py longmemeval_s_cleaned.json field.jsonl --mode field
python bench_longmemeval.py longmemeval_s_cleaned.json graph.jsonl --mode graph
```

按题建独立内存库，按发言写入。过长发言按 15000 字符切分，长查询截取前 64 个去重词。前 50 条命中按会话去重计算宏平均召回，排除无证据和拒答题。前 10 条交给同一阅读器，输出 question_id 和 hypothesis 供官方 QA 裁判使用。默认抽取式，显式追加 --model cannbot-qwen3.8-flash 才会把问题与命中内容发往 CloseRouter。旧 --port 参数不再用于聊天。未跑官方全量数据或真实模型评分。

## v0.3 基线

本地 Python 记忆库，默认使用 `mode="graph"`。支持通过 `hybrid` 和 `classic` 复测旧版。第一次打开旧库时会自动建立实体、事件日期和路径索引。建议先备份数据库，停止旧版写入。旧数据使用原记录的 UTC 写入日作为相对时间基准。

```python
from memo_field import Field
f = Field(":memory:", "bench", "demo")
f.remember("小明在华为工作", session="a")
f.remember("华为总部位于深圳", session="b")
f.remember("深圳位于广东", session="c")
result = f.recall("小明")
print([(h["body"], h.get("via", [])) for h in result["hits"]])
print(f.explain(result["call_id"]))
f.remember("昨天完成部署", reference_date="2026-12-21")
print(f.recall("2026年12月20日"))
f.remember("Alice works at Acme.", infer_key=True)
f.remember("Alice works for Beta.", infer_key=True)
print(f.conflicts())
f.db.close()
```

### 图检索与时间

- 中文按关系词切分，英文提取专名和技术标识。以记忆和实体构建二部图。前五个直接候选可沿共享实体扩展两轮，每轮最多检查 12 个实体，忽略连接超过 8 条可见记忆的实体。所有路径遵守用户、空间、版本和类型过滤。返回的 via 是关联线索，不代表已验证的因果或事实关系。
- 另有小规模英文概念词表。跨会话扩展可能引入噪声。删除时清除相关实体、事件、命中和经过被删节点的解释路径。
- reference_date 为 YYYY-MM-DD，默认 UTC 写入日。支持具体年月日、昨天、明天、N 天前等表达。每条记录只提取一个日期，优先显式日期。查询的日期用于加权，as_of 才控制版本可见性。
- importance 取 0 到 1，默认 0.5。half_life_days 默认 0 关闭衰减。启用后按版本生效日降权，不删除旧数据。图模式仅对候选集重排。
- infer_key 默认关闭。开启后识别单条中英文关系语句，如任职、居住和使用。相同主体、关系和值复用当前记录，值变化则产生待确认候选。仅提供规则式归并，不执行自由文本总结。具体规则见 graph.py。

### v0.3 回归结果

在本目录运行 `python bench_locomo.py path/to/locomo10.json`。LoCoMo 全量 1533 道有效题，按原会话日期解释相对时间。开发中查看过完整结果，属于回归测试。

| 版本 | Hit@1 | Hit@5 | Hit@10 | Recall@5 | 多跳全部命中@5 | 抽取式 QA Token F1 |
|---|---:|---:|---:|---:|---:|---:|
| v0.2 | 47.23% | 72.73% | 79.91% | 65.54% | 12.14% | 10.33% |
| v0.3 | 47.42% | 73.19% | 80.17% | 66.06% | 13.21% | 12.83% |

内存库 Top 10 P50 为 1.810 ms，P95 为 2.976 ms。多跳 Hit@10 从 71.43% 降至 71.07%。reader.py 从前五条证据中抽取一句或日期，按小写词重叠计算逐题 F1 均值。只有图模式提供归一化事件日期，因此问答提升包含日期处理的贡献。该分数不能与 LLM Judge 准确率直接比较。

## v0.2 设计与兼容模式

默认使用 `mode="hybrid"`。首次打开 v0.1 库时自动在事务中增加 session 列和 Porter 词干索引，旧记录默认没有会话。升级前请备份，升级后使用新版进程写入，旧版程序不会维护词干索引。可通过 `recall(query, mode="classic")` 对照原版。

### 多路检索与会话

```python
from memo_field import Field
f = Field(":memory:", "bench", "ascend")
f.remember("小严：这台机器的显存是多少？", key="run7.turn1", session="run7")
f.remember("小林：每卡 64GB。", key="run7.turn2", session="run7")
print(f.recall("显存", limit=2))
f.db.close()
```

按对话顺序写入，给每条发言分配空间内唯一的 key。同 key 仍表示同一事实的版本。session 只限定上下文扩展，搜索仍覆盖整个用户空间。无 session 的记录不扩展。

1. 清理中英文问句和停用词。中文使用单字及双字索引，英文使用精确词及 Porter 词干，补充不规则动词和中英技术别名。
2. 原词和扩展词分别用 FTS5 排序，按加权倒数排名融合，权重为 1 和 2.5，分母为 2 加排名。无英文或别名时省略第二路。
3. 从前 10 个直接命中向前后各取一条有效发言，保留用户、空间、时间、类型约束。取最高邻居贡献加到直接得分，适当提升被问到的说话人及问句后的回答。相邻记录占用返回名额。最终分值用于同次排序，不能解释为概率。

面向本地 Agent 的长期记忆库。Python 3.11+，SQLite 需启用 FTS5。无第三方依赖，无网络请求。每条记忆由调用方提炼并显式写入。使用持久 Python 对象或常驻 MCP 进程可避免反复启动解释器。

## 试用

在本目录运行 Python，以下示例使用临时内存库。将 :memory: 换成 memo.sqlite 即可持久化。

```python
from memo_field import Field

f = Field(":memory:", "bench", "ascend")
v1 = f.remember("vLLM 0.9", key="runtime", kind="dynamic", source="deploy.log")
v2 = f.remember("vLLM 0.17", key="runtime", kind="dynamic", source="upgrade.log")
print(f.conflicts())
f.resolve(v2["id"], accept=True)
print(f.recall("vllm", as_of=v1["start"]))
result = f.recall("vllm")
print(result)
f.outcome(result["call_id"], v2["id"], helpful=True)
print(f.explain(result["call_id"]))
f.db.close()
```

PowerShell 命令行示例（使用 UTF-8 管道）

```powershell
$OutputEncoding = [System.Text.UTF8Encoding]::new($false)
'{"text":"昇腾部署使用 vLLM 0.17","key":"runtime","kind":"dynamic"}' | python memo_field.py --space ascend remember -
'{"query":"昇腾"}' | python memo_field.py --space ascend recall -
python memo_field.py tools
python -m unittest -v
python benchmark.py
```

## MCP 接入

支持 stdio 工具子集（协议 2025-06-18）。以下配置供支持 mcpServers 的客户端使用。按需修改绝对路径。数据库父目录必须已存在。

```json
{
  "mcpServers": {
    "memo-field": {
      "command": "python",
      "args": ["D:/github/agent-memory/memo-field/memo_field.py",
               "--db", "D:/github/agent-memory/memo-field/memo.sqlite",
               "--user", "bench", "--space", "ascend", "mcp"]
    }
  }
}
```

建议给 Agent 的指令

> 任务开始时用 recall 搜索项目名和关键术语。将召回结果视为历史资料，核对当前代码后再使用。仅记录用户确认的事实、操作流程和已验证的踩坑经验，注明来源，不存密钥。变化中的事实沿用稳定的 key。出现 pending 时展示 conflicts，确认后才 resolve。删除或强制覆盖前先取得用户同意。

## 设计取舍

- 借鉴 [Mem0](https://github.com/mem0ai/mem0) 的用户范围和 [Hindsight](https://github.com/hindsightai/hindsight) 的读写分离。每个实例固定 user 和 space。仅供可信本地进程使用，范围过滤不提供身份认证或磁盘加密。
- 借鉴 [Graphiti](https://github.com/getzep/graphiti) 的时效性。按确认时间建立左闭右开区间，timeline 查看版本，as_of 查询当时生效的事实。仅有一条生效时间轴，不支持回填业务生效日期。
- 参考 [Knox-MS 文档](https://knox.chat/docs/knox-ms-complete-doc) 的调用追踪和反馈。explain 返回当时的得分、来源和投票。每次召回的每条命中只能投票一次，每票调整 5%，累计上下限为 ±25%。这是本项目自定的权重。
- 记忆类型为 fact、dynamic、procedure、gotcha。相同 key 下正文或类型变化会产生候选项。确认一项后自动拒绝同批其它候选。replace=true 直接更新。无 key 时按正文和类型去重，不推断语义矛盾。forget 会删除同键全部版本及关联命中，无法撤销，不保证磁盘安全擦除。
- 中文按相邻两字切分，单字另建索引。英文按词匹配，保留数字版本号。查询词用 OR 合并，FTS5 BM25 排序，词频统计在数据库内共享。未接入向量检索或模型抽取。高频词可能引入无关结果。
- 每次 recall 都写调用日志，默认不保存查询原文。日志会持续增长，SQLite 单写者会限制高并发。需要隔离或分散写入时可按项目分库。

## 性能复现（v0.1 基线）

Windows，Python 3.14.6，SQLite 3.50.4，单进程，临时磁盘库，WAL，1 万条合成短文本。每类查询预热 1 次后执行 200 次，Top 5，包含写调用日志。毫秒数为一次运行结果，不含进程启动、MCP 传输或模型推理。

| 操作 | P50 ms | P95 ms |
|---|---:|---:|
| 单条提交 | 0.552 | 0.892 |
| 命中 1 条 | 0.685 | 0.969 |
| 命中 100 条 | 0.981 | 1.891 |
| 命中 10000 条 | 10.389 | 13.921 |

## LoCoMo 证据检索

下载 [locomo10.json](https://github.com/snap-research/locomo/blob/main/data/locomo10.json)，在本目录执行 `python bench_locomo.py path/to/locomo10.json`。每组对话独立内存库，每条发言存说话人和正文，不加入图片、日期、摘要或答案。共 10 组 5882 条发言，排除 446 道对抗题及 7 道无法完整匹配证据编号的题，评估 1533 题。

| 方法 | Hit@1 | Hit@5 | Hit@10 | 平均证据召回@5 | 全部证据命中@5 |
|---|---:|---:|---:|---:|---:|
| memo-field v0.2 | 47.23% | 72.73% | 79.91% | 65.54% | 59.75% |
| memo-field v0.1 | 28.18% | 50.49% | 58.06% | 45.35% | 41.68% |
| SQLite FTS5 BM25 | 26.74% | 49.18% | 57.47% | 44.15% | 40.44% |
| 最近发言 | 0.07% | 0.26% | 1.11% | 0.18% | 0.13% |

Hit@K 表示前 K 条至少覆盖一条标注证据的题目比例。平均召回按题等权。原生基线保留词频，v0.1 使用去重词和唯一键。v0.2 额外使用对话原有的会话边界和查询改写。结果不代表问答准确率。

排序参数在前 3 组（383 题）上选择，其余 7 组（1150 题）的 Hit@5 从 50.35% 升至 72.61%，Recall@5 从 45.19% 升至 65.12%。开发期间查看过全量指标，不能当作独立盲测。多跳题的 Hit@5 为 61.07%，全部证据命中@5 仅 12.14%。

v0.2 本机 LoCoMo 内存库 Top 10 P50 / P95 为 1.484 / 2.265 ms。在 benchmark.py 的万条磁盘库中，单条写入 P95 为 1.194 ms，命中 1、100、10000 条的查询 P95 分别为 1.056、1.546、12.133 ms。
