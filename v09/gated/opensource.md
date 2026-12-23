# 22 道拒答转误答与 Memobase 公开回答对照

按对话、题面、参考答案、重复出现顺序对齐。原判为 Memobase 自带 llm_score，未统一复判。22 题答对 11 题，核验仍放行的 8 题中答对 4 题。样本按本地错误筛选，不能当作系统排名。

|题号|本地主因|核验|本地候选|Memobase|对方原判|参考|
|---|---|---|---|---|---|---|
|12|信息不全|放行|her home country|Sweden|1|Sweden|
|28|推断无据|拒答|Yes|No evidence of writing career.|0|LIkely no; though she likes reading, she wants to be a counselor|
|171|事件错配|拒答|2023-05-10|27 May 2023|1|27 May, 2023|
|194|事件错配|放行|Jon's students|No relevant information found.|0|They are performing at the festival|
|207|事件错配|放行|roller coaster|A roller coaster ride.|0|dancing together and supporting each other|
|271|表达等价|拒答|2023-07-04|Independence Day (July 4th)|1|Independence Day|
|409|事件错配|拒答|last summer relative to 2022-11-09|4 or 5 June 2022|1|The weekend after 3June, 2022.|
|425|事件错配|拒答|2022-09-09|September 2022|0|5 October, 2022|
|443|信息不全|放行|Nintendo|Nintendo console.|0|A Nintendo Switch; since the game "Xenoblade 2" is made for this console.|
|457|主体错配|拒答|2022-04-21|"Little Women" movie recommendation.|0|"Eternal Sunshine of the Spotless Mind" movie, "A Court of Thorns and Roses" book, pointers for making living room comfy, starting a cork board for memories, "Little Women" movie|
|581|事件错配|放行|a videogame controller|Colorful coconut milk ice cream.|1|colorful bowls of coconut milk ice cream|
|718|主体错配|拒答|Tim said he was plowing through exams despite the injury being a bummer.|No mention of injury.|0|The doctor said it's not too serious|
|764|表达等价|拒答|the week before 2023-04-16|April 2023|0|The week of April 3rd to 9th|
|794|时间推理|拒答|2|Four months.|0|three months|
|886|信息不全|放行|James has pets; insufficient information about John.|James has pets; John does not.|1|No|
|923|事件错配|拒答|2022-09-03|August 9, 2022|1|August 9, 2022|
|1113|表达等价|拒答|next month|October 2023.|1|in October 2023|
|1151|信息不全|放行|an example from last Friday|Sunset over the water in Bogota.|0|a photo of a desk with a notebook and a computer monitor|
|1165|事件错配|拒答|doing yoga on top of mount Talkeetna|Interning at a well-known firm.|1|interning at a well-known engineering firm|
|1193|主体错配|放行|the experience matters just as much as the end result|Never giving up and helping others.|1|Helping others|
|1262|时间推理|拒答|6|Three months.|1|three months|
|1380|信息不全|拒答|a car|Luxury car|0|mansion in Japan, luxury car Ferrari 488 GTB|

## 机制和局限

- [Memobase 写入](https://github.com/memodb-io/memobase/blob/358c16bbc6d687937d79bc2f984a11c3be8da901/docs/experiments/locomo-benchmark/src/memobase_client/memobase_add.py) 为同一对话的两位参与者分别建立用户视角，交换 user 和 assistant 角色。[查询](https://github.com/memodb-io/memobase/blob/358c16bbc6d687937d79bc2f984a11c3be8da901/docs/experiments/locomo-benchmark/src/memobase_client/memobase_search.py) 分别取两人的上下文，每人默认预算 3000 token，再用[回答提示词](https://github.com/memodb-io/memobase/blob/358c16bbc6d687937d79bc2f984a11c3be8da901/docs/experiments/locomo-benchmark/prompts.py)区分人物并换算时间。公开代码能说明设计，不能反推[历史答案](https://github.com/memodb-io/memobase/blob/main/docs/experiments/locomo-benchmark/fixture/memobase/memobase_eval_0710_3000.json)的实际检索过程。
- [Graphiti](https://help.getzep.com/graphiti/getting-started/overview) 支持自定义实体、关系有效时间、原始事件溯源和按中心节点距离重排。面试与录取是可以同时成立的两个事件，不能依赖事实失效机制区分。
- [Hindsight 论文](https://arxiv.org/html/2512.12818v1) 描述将带时间范围的叙事事实、实体链接和归纳观察分开存取。归纳可以帮助定位证据，回答前仍要检查原话。
- [LongMemEval §5.4–5.5](https://arxiv.org/html/2410.10813v1) 分开实验时间范围检索、逐条记录证据和结构化阅读。其结果不直接外推到本项目。

## 建议实验

1. 固定前五条及现有时间解析，对照原始阅读、分人展示、分人加逐条事实提取。保持 token 预算相同。标记来源、发言者、陈述或提问、事件主体、动作、对象、阶段、发言日、事件时间范围。允许未知。对明确的归属冲突拒绝该条证据，保留其他证据。询问观点时核对陈述者，询问经历时核对行动者。
2. 对核验失败的候选单独实验按缺失信息补检。保留已支持字段，只查缺少的型号、时间端点或事件阶段。若问题本身问日期，不用未知日期提前过滤。每条日期绑定到对应事件。
3. 冻结当前分数，对第 271、764、1113 题保留等价性复核记录。汇报 320、1213、全部可用负样本的准确率、拒答转误答、正确转误答、负样本误答率和成本。旧 50 题单列，剩余负样本独立报告。22 题用于诊断，不能充当独立验证。
