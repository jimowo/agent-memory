# memo-field 与开源记忆方案的 LoCoMo 对照

当前可执行版本为 v0.8 条件过滤和拒答复查。v0.9 为误答诊断。10 组对话独立存储，5882 条原文，排除 446 道对抗题和 7 道异常题，保留 1533 道。项目开发已查看过这些题，结果用于回归。

## 本机同题检索

|方案|Hit@1|Hit@5|Hit@10|Recall@5|多跳全命中@5|
|---|---:|---:|---:|---:|---:|
|BM25Okapi|26.48%|48.34%|57.40%|43.58%|3.21%|
|Mem0 0.1.118 原文写入|34.18%|58.90%|68.30%|51.75%|11.43%|
|LangGraph InMemoryStore|34.18%|58.90%|68.30%|51.75%|11.43%|
|memo-field Graph|47.42%|73.19%|80.17%|66.06%|13.21%|
|Graph + 重排|60.99%|81.15%|85.26%|73.73%|23.57%|
|Graph + 向量融合 + 重排|62.17%|84.21%|88.71%|76.69%|25.71%|

用公开包的写入、检索接口实跑。Mem0 使用 infer=False、内存 Qdrant、逐条原文，不启用 LLM 事实提取、合并或图。LangGraph 使用 langgraph-checkpoint 4.4.1 的语义记忆存储组件，不是 LangMem。两者共用 Qwen3-Embedding-4B 2560 维缓存，前五位排名逐题一致，代表一种向量基线。Graph 重建并核对排名，重排使用既有候选及 Qwen3-Reranker-4B 响应缓存，未给外部系统追加重排。各方案返回的每条发言占一个名额。按题平均证据覆盖率，多跳采用类别 1。不同组件预算的结果不能证明完整系统的优劣。

## 同题问答重评分

|来源|原始 Token F1|归一化后 F1|时间题原始 → 归一化|非时间题 F1|
|---|---:|---:|---:|---:|
|memo-field Graph|42.59%|45.64%|33.51% → 48.10%|44.99%|
|Graph + 重排|47.26%|50.47%|39.87% → 55.27%|49.21%|
|Graph + 向量融合 + 重排|48.99%|52.18%|41.41% → 56.71%|50.98%|
|Memobase 0.0.37 公开答案|52.71%|53.16%|65.49% → 67.65%|49.33%|
|Mem0 Platform 公开答案|46.43%|46.70%|58.70% → 59.99%|43.19%|

memo-field 用缓存重放全部 4599 条问答，文本、判分与历史逐条一致。本项目原口径准确率分别为 51.99%、59.36%、60.40%。外部两组用公开答案重评，未重新运行其回答模型。按对话、问题、参考答案匹配，重复项按出现顺序逐一消费，各取 1533 条。原始分用 reader.token_f1 计算；敏感性分析仅在 320 道时间题中将完整答案能解析为相同日期和粒度的答案视作满分。其余 1213 题不变。两列都不是语义准确率。不同阅读器与输出长度会改变排名。尤其是 Mem0 Platform 采用 GPT-5 和 top 200，且原始文件有一条空回答，按空文本处理。该组属于额外参考，不能代替本地 Mem0 OSS。

时间格式归一化让完整方案与 Memobase 的总分差距从 3.72 缩至 0.98 个百分点；时间题仍差 10.94 个百分点。后续优先检查时间锚点、区间和事件选择，再对齐生成模型与证据预算评估。

## 数据与复现

- [Memobase 原始评测](https://github.com/memodb-io/memobase/blob/main/docs/experiments/locomo-benchmark/fixture/memobase/memobase_eval_0710_3000.json)，本地 .cache/memobase.json，Git blob da19a72e7d1ed748ee6103c4022e79ed78ebee7e。
- [Mem0 Platform 原始评测](https://github.com/mem0ai/memory-benchmarks/blob/4b61c5d31b9c668a12b4f5e78064248a02c82d2b/results/platform/locomo_results.json)，本地 .cache/platform.json。
- [同题逐项得分](scores.jsonl) · [环境版本](requirements.txt) · [原始统计输出](metrics.txt)

在 memo-field 目录、现有缓存和比较环境下运行以下命令。不会新增模型费用。

```powershell
.cache/compare/Scripts/python.exe -X utf8 compare_oss.py
python -X utf8 replay_compare.py
python -X utf8 score_comparison.py
```
