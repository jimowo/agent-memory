# 评测与复现

[返回首页](../README.md) · [v1.0 正式版验收](../docs/v100.md) · [v1.0 RC 验收](../docs/rc100.md) · [v0.35 冲突检测](../docs/rc035.md) · [v0.34 证据角色](../docs/rc034.md) · [v0.33 事件一致性](../docs/rc033.md) · [v0.32 隔离改写与盲测](../docs/rc032.md) · [v0.31 调度与选优](../docs/rc031.md) · [v0.30 实验记忆](../docs/rc030.md) · [v0.29 自适应排序](../docs/rc029.md) · [v0.28 贡献消融](../docs/rc028.md) · [v0.27 追踪审计](../docs/rc027.md) · [v0.26 迁移盲测](../docs/rc026.md) · [v0.25 清单与消歧](../docs/rc025.md) · [v0.24 补检消融](../docs/rc024.md) · [v0.23 盲测](../docs/rc023.md) · [v0.22 关系检索](../docs/rc022.md) · [v0.21 中文检索](../docs/rc021.md) · [v0.20 事实索引](../docs/rc020.md) · [v0.19 事件与时间线](../docs/rc019.md) · [v0.18 融合与选证](../docs/rc018.md) · [指标口径与选型](../ROADMAP.md) · [v0.15 报告](results/v015/ablation/REPORT.md)

## 从哪开始

从仓库根目录运行。以下命令均无需外部模型请求。

| 命令 | 用途 | 需要的数据 |
|---|---|---|
| `python -m benchmarks.audit031` | [调度、预算与多目标选优复核](../docs/rc031.md) | 已提交的配对结果 |
| `python -m benchmarks.memory030 verify` | [跨运行复用与隔离复核](../docs/rc030.md) | 已提交的指标、NumPy |
| `python -m benchmarks.rsi` | [RSI 离线回放、风险筛选和下一轮实验单](../docs/rsi.md) | v0.26 已提交逐题记录 |
| `python -m unittest -q` | 当前核心、CLI、MCP、适配器 | 仓库文件 |
| `python -m benchmarks verify` | 检查 BCD2 和 ABCD2 各 700 条记录及父快照完整性 | 仓库文件 |
| `python -m benchmarks.rc014` | 核对 liteFTP 两套冻结结果 | 加 `--replay` 用本地缓存验证包内二读模块，见 [RC 说明](../docs/rc014.md) |
| `python -m benchmarks test` | 版本实验的回归测试 | 缺少 BEAM 分片时跳过依赖该分片的测试 |
| `python -m benchmarks replay` | 用原始缓存逐题重放 ABCD、ABCD2、BCD2 共 2,100 份输出 | 两套原始数据、DuckDB、检索及模型请求缓存 |

**快照校验和模型回放是两种操作。** 新克隆可核对已提交的结果。请求缓存没有上传，只有原数据而没有缓存时，离线回放会报缺失，不会自动产生付费请求。

### 0.16 空库问答回归

[正式包路径回归结果](results/v016/REPORT.md)使用原始 LongMemEval-S 会话，按题从空库写入。除了 NumPy 及 `.cache/lme_s.json`，还需原始 `.cache/v011/` 模型响应和 `benchmarks/results/v010/longmem/closerouter/` 聊天响应。以下命令均不联网。

```powershell
python -m benchmarks.lme_vectors
python -m benchmarks.lme_core --workers 10 --output .cache/core500.jsonl
python -m benchmarks.lme_compare .cache/core500.jsonl --save .cache/core500-report
```

第一步把原始向量批次转换成按文本匹配的响应索引，约占 1 GB。第二步只通过安装包的公开问答入口推理，输出文件必须不存在。第三步才读取冻结报告做配对。独立验证 wheel 时将 `benchmarks/__init__.py`、`lme_core.py` 和 `lme_vectors.py` 复制到安装目录下的 `benchmarks/`，设置 `MEMO_BENCH_ROOT` 指向原仓库根目录，并在安装目录执行第二步。详细输出可能包含用户信息，仅在本地保留。

### 最新结果

| 想查看 | 文件 |
|---|---|
| 两个冻结候选 | [BCD2 配置](results/v015/candidates/BCD2.json) · [ABCD2 配置](results/v015/candidates/ABCD2.json) · [校验清单](results/v015/candidates/sha256.json) |
| 逐题回答和评分 | [BCD2](results/v015/candidates/BCD2.jsonl) · [ABCD2](results/v015/candidates/ABCD2.jsonl) |
| 事件、引用与失分 | [覆盖明细](results/v015/ablation/coverage.jsonl) · [状态变化](results/v015/ablation/changes.jsonl) · [错题复核](results/v015/REPORT.md) |
| 四项优化如何实现 | [事件检索与阅读](scripts/v0.15/events_v015.py) · [独立属性校验](scripts/v0.15/proof_v015.py) · [组合入口](scripts/v0.15/predict_v015.py) |

## 目录与历史脚本

- [数据集适配器](bench_locomo.py)与[性能测试](benchmark.py)直接使用当前 `memo_field` 包。
- [scripts/](scripts/) 按实验版本组织历史代码。[tests/](tests/) 存放这些实验的测试。
- [results/](results/) 保留原有 v07、v010、v015 等目录标识。旧报告中的脚本名、相对路径和复现命令按当时的平铺目录记录。查询当前路径可用下表。
- [运行入口](__main__.py)在临时目录还原原始模块名，通过目录链接访问历史输出和本地缓存。旧核心取自已冻结的 [v0.12 源码快照](results/v012/candidates/snapshot/)，避免把今天的代码误作原实验代码。Windows 使用目录联接。完成后临时入口会清理，原始结果保留。

| 阶段 | 实验代码 | 结果与复核 |
|---|---|---|
| v0.6 真实检索 | [脚本](scripts/v0.6/) | [LoCoMo 全量](results/v06/FULL.md) |
| v0.7 问答 | [脚本](scripts/v0.7/) | [三组问答](results/v07/REPORT.md) |
| v0.8 归一化与过滤 | [脚本](scripts/v0.8/) | [盲审基线](results/v08/BASELINE.md) · [条件过滤](results/v08/conditional/FINAL.md) |
| v0.9 时间推理 | [脚本](scripts/v0.9/) | [时间消融](results/v09/p0/REPORT.md) · [按需补检](results/v09/gated/REPORT.md) |
| v0.10 选择性核验 | [脚本](scripts/v0.10/) | [RC 与 RC2](results/v010/closerouter/consistency/REPORT.md) · [跨数据集](results/v010/longmem/REPORT.md) |
| v0.11 混合检索 | [脚本](scripts/v0.11/) | [结论](results/v011/SUMMARY.md) |
| v0.12 自适应候选 | [脚本](scripts/v0.12/) | [消融](results/v012/REPORT.md) · [与开源系统对照](results/comparison/v012/REPORT.md) |
| v0.13 主动补检 | [脚本](scripts/v0.13/) | [分歧复核](results/v013/REPORT.md) · [全量消融](results/v013/ablation/REPORT.md) |
| v0.14 降本与 BEAM | [脚本](scripts/v0.14/) | [两套数据集](results/v014/REPORT.md) |
| v0.15 事件级检索 | [脚本](scripts/v0.15/) | [消融与回归](results/v015/ablation/REPORT.md) |

## 使用当前核心跑基础评测

下面的适配器默认采用离线抽取式阅读。它们不包含 v0.15 研究流程，输出文件需要使用新路径。

```bash
python -m benchmarks.benchmark
python -m benchmarks.bench_locomo locomo10.json enriched --output offline.jsonl
python -m benchmarks.bench_longmemeval .cache/lme_s.json predictions.jsonl --mode graph --limit 1
```

- [LoCoMo](https://github.com/snap-research/locomo) 使用原始 `locomo10.json`。
- [LongMemEval-S](https://huggingface.co/datasets/xiaowu0162/longmemeval-cleaned) 清洗版放在 `.cache/lme_s.json`。
- [BEAM](https://huggingface.co/datasets/Mohammadta/BEAM) 使用 100K 分片，存为 `.cache/beam100.parquet`。解析需要 DuckDB，可在虚拟环境中安装，或放入 `.cache/beamdeps/`。

### 已有本地工作区的迁移

仓库根目录的 `.cache/` 保持原位。传统 CloseRouter 缓存随对应结果目录移到 `benchmarks/results/v010/` 下。请勿上传缓存和模型密钥。要原样执行旧版的在线实验，可在独立工作目录检出整理前的提交 `2723156`，保留旧版的路径和写入约定。
