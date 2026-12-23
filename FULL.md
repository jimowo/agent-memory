# v0.6 · LoCoMo 全量检索评测

10 组独立对话，1533 道有效题，失败 0 题。多跳题采用类别 1。

|方法|Hit@1|Hit@5|Hit@10|Recall@5|多跳全部命中@5|候选 Hit@30|
|---|---:|---:|---:|---:|---:|---:|
|Graph|47.42%|73.19%|80.17%|66.06%|13.21%|87.28%|
|Dense|34.18%|58.90%|68.30%|51.75%|11.43%|80.30%|
|RRF|42.53%|69.15%|78.21%|61.51%|12.50%|92.11%|
|Graph + Reranker|60.99%|81.15%|85.26%|73.73%|23.57%|87.28%|
|RRF + Reranker|62.17%|84.21%|88.71%|76.69%|25.71%|92.11%|

Graph 单独评测取前 10，候选覆盖取 Graph 前 50 中的前 30。RRF 融合 Graph 与 Dense 各 50 条，常数 60。两路重排各取前 30。

## 逐题 Recall@5 对比

- Graph → GraphRerank 提升 232 题，下降 51 题，平均变化 +7.67 个百分点。
  - 第 8 题 What is Caroline's relationship status? 证据覆盖从 0% 变为 50%。
  - 第 15 题 Would Caroline still want to pursue counseling as a career if she hadn't received support growing up? 证据覆盖从 50% 变为 0%。
- RRF → Rerank 提升 356 题，下降 49 题，平均变化 +15.18 个百分点。
  - 第 3 题 What fields would Caroline be likely to pursue in her educaton? 证据覆盖从 0% 变为 100%。
  - 第 15 题 Would Caroline still want to pursue counseling as a career if she hadn't received support growing up? 证据覆盖从 50% 变为 0%。
- GraphRerank → Rerank 提升 124 题，下降 58 题，平均变化 +2.97 个百分点。
  - 第 3 题 What fields would Caroline be likely to pursue in her educaton? 证据覆盖从 0% 变为 100%。
  - 第 43 题 What kind of art does Caroline make? 证据覆盖从 33% 变为 0%。

## 费用估算

按账单每百万输入 tokens 0.14 元估算，未扣优惠。逻辑用量含缓存复用。

- index 共 187,002 tokens，一次建库约 0.0262 元。
- query 共 40,175 tokens，每千题约 0.0037 元。
- rerank 共 5,204,316 tokens，每千题约 0.4753 元。
- graph_rerank 共 5,257,938 tokens，每千题约 0.4802 元。

本轮新增调用估算 1.4797 元，未确认用量的重试按预留值计。以平台账单为准。

数据 SHA256 `79fa87e90f04081343b8c8debecb80a9a6842b76a7aa537dc9fdf651ea698ff4`

模型 Qwen/Qwen3-Embedding-4B（2560 维）和 Qwen/Qwen3-Reranker-4B。本次仅评价检索，未测最终回答。

## 各对话的 API 请求延迟范围（毫秒）

包含网络等待，按各组独立计算分位数后取范围。向量按最多 8 条一批发送，重排每题一次。

|阶段|逻辑请求数|P50 范围|P95 范围|
|---|---:|---:|---:|
|index|740|293–418|422–953|
|query|196|289–412|441–3226|
|rerank|1533|561–597|1114–2297|
|graph_rerank|1533|519–599|1236–2139|

查询指令为 `Instruct: Retrieve conversation evidence that answers the question.`，换行后接 `Query: ` 和原题。

本机保留缓存时，执行 python full_sf.py 后执行 python report_sf.py 可离线复核。
