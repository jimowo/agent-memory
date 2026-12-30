# BEAM 与 LoCoMo 旧答案重评

**LoCoMo 默认 82.92%，BEAM 最高为 Graph 58.42 分。** 统一评分项后 BEAM 仍有差距，LoCoMo 的公开分数已接近 Hindsight 与 Cognee。外部差值只作参考，无法隔离裁判、阅读器和上下文预算的影响。

## 范围与协议

复用 v1.0.0 的 Classic、Graph、默认、增强及 v1.0.1-rc.1 的 audit=3。两套共 1,940 题，9,700 份已有答案，没有重新检索、生成或训练。沿用 [OmniMemEval 固定版本](https://github.com/MemTensor/OmniMemEval/blob/f3d8d35cfce8aead40e028eaea243f0fc25a162a/docs/user_memory/results.md#evaluation-setup) 的提示词、温度 0、单次裁判和题均聚合，独立实现解析和统计。原版推荐 GPT-4o mini 2024-07-18，CloseRouter 未列出该模型，别名试调用返回 503，实际采用 DeepSeek V4 Flash。既有回答由 Qwen3.8 Flash 生成，与推荐 GPT-4.1 mini 不同。本次属于评分规则对齐，未在同一模型环境重跑第三方。

- [BEAM 100K](https://github.com/MemTensor/OmniMemEval/blob/f3d8d35cfce8aead40e028eaea243f0fc25a162a/scripts/beam/beam_eval.py) 共 20 段对话，十类各 40 题。非排序题逐条评 0、0.5、1，再按题取均值。排序题按已找到事件的 Kendall τ-b 归一化后乘以覆盖率，少于两个事件时取覆盖率的一半。以百分制报告，非整题正确率。
- [LoCoMo](https://github.com/MemTensor/OmniMemEval/blob/f3d8d35cfce8aead40e028eaea243f0fc25a162a/scripts/locomo/locomo_eval.py) 共 10 段对话，去掉类别 5，逐题对照金标判 CORRECT / WRONG。未套用旧拒答正则。
- 相同判定请求共享结果。12,090 项判定去重后有 7,271 项，含 2,687 条普通评分、122 次排序、4,462 次二分类。成功结果共 3,615,115 Token，未计失败请求。本地日志含网络重试共 7,364 次尝试，全部完成。

## 内部对照

|配置|BEAM 旧整题准确率|BEAM 新分|LoCoMo 旧准确率|LoCoMo 新准确率|
|---|---:|---:|---:|---:|
|Classic|43.75%|57.43|50.71%|56.43%|
|Graph|45.75%|58.42|67.27%|73.57%|
|默认|40.75%|51.86|75.71%|82.92%|
|增强|40.75%|51.98|75.71%|82.92%|
|RC|43.50%|55.14|75.65%|82.86%|

BEAM 默认原来判错的 237 题中，144 题获得部分分、5 题满分。原判正确中 52 题变部分分、2 题变零分。评分变化包含评分单位和裁判提示词的影响。LoCoMo 默认 118 道错转对、7 道对转错。新旧分差没有反映系统能力变化。

|BEAM 分项|Graph|默认|RC|
|---|---:|---:|---:|
|无答案|66.25|58.75|58.75|
|矛盾消解|70.63|27.81|54.38|
|事件排序|16.06|40.40|39.78|
|信息提取|80.63|69.48|69.06|
|指令遵循|51.88|56.88|61.88|
|知识更新|58.75|46.25|53.13|
|跨会话|54.08|47.06|42.17|
|偏好遵循|82.50|78.96|78.33|
|摘要|32.19|44.22|44.57|
|时间推理|71.25|48.75|49.38|

|LoCoMo 分项|题数|默认|Mem0|Hindsight|MemOS|Cognee|
|---|---:|---:|---:|---:|---:|---:|
|单跳|841|86.56|81.09|88.98|93.58|87.99|
|多跳|282|75.18|76.12|78.84|89.36|78.84|
|时间|321|86.60|77.15|73.52|89.41|81.83|
|开放域|96|61.46|54.17|58.33|72.92|63.19|

按整段对话有放回配对重采样 10,000 次。BEAM RC 相对默认 +3.29 分，34 题提高、13 题降低，95% 百分位区间 [+1.66,+4.79]；相对 Graph −3.28，区间 [−6.17,−0.56]。LoCoMo 默认比 Graph 高 9.35 个百分点，区间 [+8.31,+10.58]。RC 仅单跳少答对 1 题。对话数较少，区间不反映换模型或裁判的不确定性。

## 外部参考

[BEAM 公开表](https://github.com/MemTensor/OmniMemEval/blob/f3d8d35cfce8aead40e028eaea243f0fc25a162a/docs/user_memory/benchmark_results/beam.md) 和 [LoCoMo 公开表](https://github.com/MemTensor/OmniMemEval/blob/f3d8d35cfce8aead40e028eaea243f0fc25a162a/docs/user_memory/benchmark_results/locomo.md) 的复现行。部署可能随数据集不同，例如 Hindsight、Cognee 在 BEAM 自托管，在 LoCoMo 用云服务。差值为本项目该列最高分减外部分数，跨列最高分来自不同配置。

|系统|BEAM|Graph 差值|LoCoMo|默认差值|
|---|---:|---:|---:|---:|
|Mem0|70.41|−11.99|77.68|+5.24|
|Hindsight|70.22|−11.80|81.99|+0.93|
|MemOS|66.87|−8.45|90.65|−7.73|
|Cognee|59.30|−0.88|83.48|−0.56|
|Zep / Graphiti|68.70|−10.28|63.83|+19.09|
|Supermemory|65.98|−7.56|73.53|+9.39|
|EverOS|58.64|−0.22|82.75|+0.17|
|Letta|69.22|−10.80|77.12|+5.80|
|MemMachine|64.80|−6.38|73.90|+9.02|
|Viking|70.76|−12.34|69.33|+13.59|

## 复算

仓库根目录运行 `python -m benchmarks.score_omni101`，只需[逐题标签](../benchmarks/results/omni101/labels.jsonl)和[汇总](../benchmarks/results/omni101/summary.json)。排序题保留位置数组，其他题保留分项分数。原始私有数据与模型回复不公开。重新送判另需原五组答案缓存和固定版本的 [prompts.py](https://github.com/MemTensor/OmniMemEval/blob/f3d8d35cfce8aead40e028eaea243f0fc25a162a/scripts/utils/prompts.py) 原始字节放在 `.cache/om101/prompts.py`，脚本校验 Git blob 后仅提取字符串。运行 `python -m benchmarks.omni101 --live` 会产生裁判费用，随后用 `python -m benchmarks.score_omni101 --export` 导出。
