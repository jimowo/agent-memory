# 使用 memo-field

[项目首页](../README.md) · [核心源码](../memo_field/) · [可运行示例](../examples/quickstart.py) · [实验复现](../benchmarks/README.md)

## 安装与数据范围

在仓库根目录即可运行 `python -m memo_field tools`。若希望从其他工作目录调用，可用 `python -m pip install .`，再执行 `memo-field tools`。Python 包和 MCP 共用 `memo_field.__version__`。独立 Python 二读模块见 [liteFTP 预发行说明](rc014.md)，v0.15 标识评测迭代。

`Field(path, user, space)` 固定一个用户和空间。相对数据库路径从调用进程的工作目录解析，父目录必须存在。生产数据建议用绝对路径，首次升级前备份旧库。每次召回都写调用记录，SQLite 单写者和同步模型调用会限制并发。

## 命令行

在 PowerShell 中运行以下命令，输入通过 UTF-8 管道传递。每条命令使用同一个数据库、用户和空间。

```powershell
$OutputEncoding = [System.Text.UTF8Encoding]::new($false)
'{"text":"推理服务使用 vLLM","key":"runtime","kind":"dynamic","source":"deploy.md"}' | python -m memo_field --db memo.sqlite --user demo --space project remember -
'{"query":"推理服务","limit":3}' | python -m memo_field --db memo.sqlite --user demo --space project recall -
```

| 参数 | 建议 |
|---|---|
| `key` | 对会变化的事实使用稳定键。若存完整对话，为每条发言分配不同键 |
| `kind` | 支持 `fact`、`dynamic`、`procedure`、`gotcha` |
| `session` | 标记同一会话，便于提取相邻发言和聚合事件 |
| `reference_date` | 以 YYYY-MM-DD 指定相对日期的解释基准，默认按 UTC 写入日 |
| `as_of` | 传入带时区的时间戳，查询当时生效的版本。历史查询仍使用当前累计反馈 |
| `limit` | 取 1 到 50 条，默认 5 条 |

## 检索与派生信息

默认 `graph` 结合文本、实体与事件日期。`classic` 和 `hybrid` 供对照，`field` 使用事件关联与反馈扩散。`vector` 为小规模本地 LSA，可用 `python -m pip install ".[vector]"` 安装 NumPy。`enriched` 使用派生检索词，并可按配置使用模型。

```python
from memo_field import Field

db = Field(":memory:", "demo", "infra")
db.remember("小严：部署用什么推理框架？", key="s1.1", session="s1")
row = db.remember("小明：我使用 vLLM。", key="s1.2", session="s1", enrich="rules")
print(db.profile(row["id"]))
hit = db.recall("推理框架", mode="enriched")
print(hit["hits"])
print(db.explain(hit["call_id"]))
db.db.close()
```

规则增强只生成派生信息，回答时仍需核对原文。重建 profile 不保留派生信息的历史快照。`replace=True` 会直接更新，`forget` 删除同键全部版本及关联命中。建议先确认操作范围。

## 记忆问答

`main` 的 `Field.ask`、CLI `ask` 与 MCP 工具 `ask` 共用同一条问答流程。`recall` 仍只检索，不会自动调用问答模型。v0.14 RC 标签仅有独立二读模块。

### 启用模型

在仓库根目录安装 NumPy 扩展。下面的变量只在当前 PowerShell 进程及其子进程生效，路径替换成本地密钥文件。MCP 需要在服务启动环境中设置相同的变量。密钥不通过工具参数传入。

```powershell
python -m pip install ".[vector]"
$env:MEMO_SILICONFLOW_KEY_FILE = "D:\secrets\siliconflow.txt"
$env:MEMO_CLOSEROUTER_KEY_FILE = "D:\secrets\closerouter.txt"
$env:MEMO_ENABLE_ASK = "1"
```

**启用后可能产生费用。** 首次问答会把可见发言的前 384 字符发送给硅基流动 Qwen3-Embedding-4B，并把候选的前 1,600 字符交给 Qwen3-Reranker-4B。CloseRouter 承担回答与核验，按需扫描可能包含所有可见用户发言的摘录。只在允许外发的库和受信任的客户端启用。默认回答与核验分别使用 `cannbot-qwen3.8-flash` 和 `deepseek-v4-flash`。可通过 `MEMO_QA_MODEL` 和 `MEMO_JUDGE_MODEL` 配置。

### Python

```python
from memo_field import Field

db = Field("memo.sqlite", "demo", "project")
try:
    db.remember("user: I moved the build cache to drive E.", key="s1.0",
                session="s1", reference_date="2026-01-02", source="chat")
    result = db.ask("Where did I move my build cache?", question_date="2026-01-05")
    print(result["answer"], result["refused"], result["sources"])
finally:
    db.db.close()
```

对话按发言顺序写入，同一会话使用相同 `session`。用 `user: ` 和 `assistant: ` 标明角色。无前缀的旧记忆仍参与检索，用户偏好补检仅扫描明确标为用户的发言。当前规则和回归数据以英文为主。

### CLI 与 MCP

以下命令使用上面示例写入的同一数据库，真实调用模型。

```powershell
'{"question":"Where did I move my build cache?","question_date":"2026-01-05"}' | python -m memo_field --db memo.sqlite --user demo --space project ask -
```

MCP 客户端可在初始化后调用下列工具。服务启动参数需选中相同数据库、用户与空间。

```json
{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"ask","arguments":{"question":"Where did I move my build cache?","question_date":"2026-01-05"}}}
```

| 参数或返回值 | 含义 |
|---|---|
| `question`、`question_date` | 问题必填。问题日期用于相对时间推理，建议 YYYY-MM-DD，默认使用快照 UTC 日期 |
| `as_of`、`kind` | 带时区的库快照时间和记忆类型，作用于图、向量、核验和补检。问题日期不改变库的可见范围 |
| `max_requests` | 默认 64，每次模型请求均计入。超限、缺少依赖、网络错误和响应格式异常可报错，不能将调用失败计作拒答 |
| `facts` | 默认 `off`。可选 `index`、`fill`、`selective`。复现 v0.20 RC 时同时开启 `recover=True`、`events="guarded"` 和 `facts="selective"`。选择性补检可将最多 30 条可见发言各前 1500 字符发至 CloseRouter，调试记录可能含原文。所有调用受总请求预算限制。详见[实验与成本](rc020.md) |
| `events` | 默认 `off`。对英文计数、合计、日期及排序问题提供可选事件复核。`events`、`compute`、`timeline`、`cross` 为消融组，`guarded` 为保护组。启用后可能额外发送可见范围内最多 36 条用户发言，每条最多 1200 字符，模型请求计入 `max_requests`。调试输出 `trace.events` 可能含逐字引文。详见[复现与限制](rc019.md) |
| `fusion` | 默认 `protected`（等权并保护单路证据）。`equal`、`static`、`dynamic` 分别为等权、向量权重 1.1 和按查询调整权重。后两种也可用 `protected_static`、`protected_dynamic` 开启单路保护 |
| `diversify` | 默认 false。开启后，从重排前 30 条中选择首读证据，推迟同日同角色且数字一致的近重复片段。原始排名见调试输出 `trace.reranked`，实际阅读顺序见 `trace.ranking`。详见 [v0.18 复现记录](rc018.md) |
| `recover` | 可选，默认 false。固定拒答或混合时间精度时，追加独立证据阅读，最多再提供 14 条排名证据和 32 条用户发言。仅采纳可逐字定位到用户原话的结果。计入请求预算，可能增加外发内容与费用 |
| `answer`、`refused`、`review_fallback` | 最终答案、是否固定拒答、二读输出无效时是否回退。空库直接拒答 |
| `evidence`、`sources`、`citations` | 阅读候选 ID、来源与日期、已采纳改答的明确引用。保留初答时引用可能为空。候选未必逐条支持结论 |
| `call_id`、`debug` | 调用 ID 指向 Graph 召回记录。`debug=True` 额外返回各路排名、首读、初答与局部证据 ID 对照，包含敏感信息 |
| `usage` | 各模型请求数、已报告令牌和缺失用量的请求数。不是费用上限 |

两路各取前 50，RRF 常数 60，保留前 30 并为独有向量、图证据分别预留最多 14、6 条，重排后自适应首读 10/15/20 条，必要时再读前 30 条并补检。向量按记忆版本保存至 `qa_vectors`，再次查询复用，删除时级联清理。新增表不改变既有记忆，备份时应按敏感数据处理。程序化测试可向 `Field` 构造函数提供 `model_post(path, data)` 替代外部请求。

## MCP 客户端

将路径替换为本机绝对路径。使用源码兼容入口时，客户端可在任意工作目录启动。

```json
{
  "mcpServers": {
    "memo-field": {
      "command": "python",
      "args": [
        "D:/projects/memo-field/memo_field.py",
        "--db", "D:/data/project.sqlite",
        "--user", "demo",
        "--space", "project",
        "mcp"
      ]
    }
  }
}
```

安装后可把首个脚本路径替换为两个参数 `"-m", "memo_field"`。服务通过 stdio 提供 MCP 工具，协议版本为 2025-06-18。将召回文本视为待核对的历史信息。出现 pending 时先查冲突，再由用户确认版本。不要把密钥或不应留存的数据写入记忆。

## 可选模型与隐私

核心默认不需要模型。启用 LLM 增强、模型问答或裁判后，任务相关文本会发送到 CloseRouter，可能产生费用。源码模式默认读取根目录的 `closerouter-key.txt`，安装后建议通过 `MEMO_CLOSEROUTER_KEY_FILE` 指定受保护的密钥文件路径。该变量只作用于当前包，冻结脚本保持历史行为。

| 环境变量 | 用途 |
|---|---|
| `MEMO_WRITE_MODEL` | LLM 增强，默认 cannbot-qwen3.8-flash |
| `MEMO_QA_MODEL` | 回答与阅读，默认 cannbot-qwen3.8-flash |
| `MEMO_JUDGE_MODEL` | 核验与判分，默认 deepseek-v4-flash |
| `MEMO_EMBED_MODEL`、`MEMO_EMBED_PORT` | 指定本地向量服务，模型名默认空 |
| `MEMO_RERANK_MODEL`、`MEMO_RERANK_PORT` | 指定本地重排服务，模型名默认空 |

本地向量和重排端口默认 8000。硅基流动适配器可用 `python -m memo_field.memo_siliconflow` 做无请求预检。使用外部服务前确认数据允许外发。

## 问答追踪

用 `result = field.ask(question, track=True)` 开启单次追踪。`field.ask_trace(result["call_id"])` 可查回 `result["tracking"]`。CLI 和 MCP 的 `ask` 同样接受 `track`，`ask_trace` 接受 `call_id`。默认关闭。删除关联记忆会清除整条追踪。详见[阶段定义和限制](rc027.md)。

## 任务自适应排序（Python 实验接口）

默认不加载反馈。传入冻结策略后，`ask` 保留原始排序，返回 `ranking_trial` 供影子比较。下例用空历史验证冷启动，生产使用时应从同一作用域下已核验的配对实验读取观测。

```python
from datetime import date
from memo_field import Field, Observation, RankPolicy

feedback = ()  # 每条形如 Observation("multi", date(2026, 12, 26), 1)
policy = RankPolicy(feedback, as_of=date.today())
field = Field("memory.sqlite", "local", "project", rank_policy=policy)
result = field.ask("How many deployments did I complete?")
trial = result.get("ranking_trial")  # 空库没有排序
```

观测任务可取 `multi`、`time`、`preference`。收益等于保留证据的正确分减去移除后的正确分，允许 −1、0、1。不要把曝光、引用或无反馈当作收益。策略只接收聚合前的匿名观测，不读取其他用户的记忆或自动修改投票。使用时按用户与空间隔离输入，改变评估日时重建快照，失效或删除后剔除相关样本。

`original` 和 `candidate` 是精排后和候选的记忆 ID 顺序。`depth` 是候选初读长度。`probability` 表示在种子随机化的分配规则下获得这一候选顺序和长度的概率。相同种子与问题重复执行会分配到同一分支。`action` 区分冷启动、保持、探索、保护和缩短初读。`ranking_trial` 仅随本次请求返回，`ask_trace` 继续保存实际走过的路径。

仅在隔离评测中显式设置 `Field(..., rank_policy=policy, apply_ranking=True)` 才会采用实验排序。取消该参数回到影子模式，移除策略恢复原路径。新写入的记忆默认保护 7 个 UTC 日历日，按查询时点和入库日计算。详见[评测报告](rc029.md)。
