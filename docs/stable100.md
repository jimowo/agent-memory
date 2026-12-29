# memo-field v1.0.0 · 五组评测

[查看最新五套数据、四种配置的统一评分](five100.md)。本页保留此前的评测协议与结果。

后续已完成 [LoCoMo、BEAM 和中文工程端到端问答](e2e100.md)。本页保留首轮离线评测记录，零新增调用仅适用于首轮。

从两站下载核对的 wheel SHA-256 为 `ad50504ce3125afbc441ef5001b5c7a43cf77211a93c1ffea8025d6f6b250ad8`。使用安装包重建索引并重新执行检索，模型响应与裁判复用已有缓存，新增远程调用为 0。数据已用于开发，这次回归不能估计全新任务的准确率。不同任务不合并计分。

## 问答

| 数据与协议 | 配置 | 答对 | 其他指标 |
|---|---|---:|---|
| LongMemEval-S · Field.ask | 默认 | 468/500 · 93.6% | 无答案 29/30 |
| LongMemEval-S · Field.ask | 增强 | 485/500 · 97.0% | 无答案 29/30 |
| LongMemEval-S · 已收录公开答案重评 | Mem0 GPT-5 | 458/500 · 91.6% | 对增强版独赢 7，独输 34 |
| HotpotQA · v0.26 阅读器 | atomic | 461/500 · 92.2% | 严格 EM 338/500 · 67.6% |
| HotpotQA · v0.26 阅读器 | entity_alias | 460/500 · 92.0% | 严格 EM 337/500 · 67.4% |

LongMemEval-S 每题从空库开始。增强开启 recover、guarded 事件保护和 selective 补检，较默认恢复 17 题，新增失分 0。两组均用 protected 融合，关闭多样性。第三方模型与预算不同，详见[历史对照](comparison.md)。

HotpotQA 复用 v0.26 的 500 题切片。逐题校验 Top 5 排序和阅读请求对应的缓存输出，再按原协议重算语义分与精确匹配。实体消歧净增 3 题完整证据，语义答对数反降 1 题。这个差异很小，尚不足以推荐切换阅读配置。

## 检索

每题须在前 K 个结果中找齐全部标注来源。HotpotQA 按文档标题，其他按来源 ID 去重。长轮次每 15,000 字符分段，共用原来源。表中为题数。

| 数据 | 有效题 | Classic@5 | Graph@5 | Classic@10 | Graph@10 |
|---|---:|---:|---:|---:|---:|
| HotpotQA | 500 | 347 | 378 | — | — |
| LoCoMo | 1,533 | 639 | 925 | 732 | 1,018 |
| BEAM | 355 | 94 | 77 | 113 | 118 |
| 中文工程合成集 | 40 | 11 | 13 | 18 | 19 |

HotpotQA 的 atomic@5 为 466，entity_alias@5 为 469。LoCoMo 去除类别 5 后共 1,540 题，另排除 7 题缺少可解析的完整标注。BEAM 将嵌套来源展平，400 题中排除 45 题无可用完整来源。排除项不作为拒答成功。BEAM 的 Graph 在小窗口退步，扩大窗口后才略有收益。中文集仅多命中 1 题，需扩大样本。后三组仅测试离线检索。

## 复算

在仓库根目录运行 `python -m benchmarks.score_stable100`。用[逐题记录](../benchmarks/results/stable100/)复算[分类汇总](../benchmarks/results/stable100/summary.json)，包括任一命中、完整命中和宏平均召回。记录仅含题目标识、类别、计数和评分等字段。

重新检索另需本地数据和模型缓存。将正式 wheel 安装到独立目录并将该目录置于 PYTHONPATH 首位，仓库根目录其次。使用 `python -P -m benchmarks.lme_core --workers 10 --output .cache/stable100/default.jsonl`，设置 MEMO_BENCH_EXECUTE=0。增强组另设 MEMO_BENCH_RECOVER=1、MEMO_BENCH_EVENTS=guarded、MEMO_BENCH_FACTS=selective，输出改用 selective.jsonl。随后运行 `python -P -m benchmarks.stable100 --qa` 和 `python -P -m benchmarks.stable100`。依赖 [v0.26](../benchmarks/blind026.py) 缓存、LoCoMo 原始文件、BEAM parquet 与 DuckDB。公开记录可复算统计，无法单独重建模型回答。
