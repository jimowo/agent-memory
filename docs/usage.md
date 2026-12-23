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
