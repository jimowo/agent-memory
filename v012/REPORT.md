# v0.12 · LongMemEval-S 全量配对消融

复用 [v0.11 冻结快照](../v011/hybrid_frozen/sha256.json)及[负样本审计](../v011/audit/REPORT.md)，另存负样本输入哈希。Graph 和向量各前 50 不变。候选重排使用硅基流动 Qwen3-Reranker-4B。CloseRouter 负责回答、核验与评分，沿用 cannbot-qwen3.8-flash 和 deepseek-v4-flash。相同请求复用缓存，同一题同一回答复用原分。标注、题型和是否有答案只用于抽样及事后评估。

- B 表示 v0.11，RRF 30，读取前 10。组合名由下述开关组成。
- A 根据题面选择证据条数。计数、汇总、排序等取 20，时间、比较及多条件取 15，其余取 10。优先匹配 20，具体规则见 [depth](../lme_v012.py)。
- R 保留 RRF 原前 30，在总计 50 个候选中分别保护最多 14 个向量独有和 6 个 Graph 独有候选，余位按原融合分补足，重新重排。保留配额依据上一轮单路损失分配。本组同时改变深度和保护策略。
- V 为初版前提与零值校验，检查缺词、前提不符标记、比较和零值。DeepSeek 判为替换或无依据则转标准拒答。
- S 是看到早期误拦截后追加的保守校验。常规风险先由 V 筛查，比较、零值及 X 类直接复核。Qwen 需给出问题与用户原话中的不同对象或事件短语并通过字面校验才拦截。零值须提供可核对的用户原话。S 和 V 是两种替代策略，均只可改为拒答。

初始八组为 B、A、R、V、AV、RV、AR、ARV，另四组为探索性追加。同题集曾用于误差分析，结果不能视作全新盲测。目标为 320 题至少 279 题正确，30 道无答案按人工口径最多 3 道误答。标准拒答使用 RC2 规则。人工复核只处理负样本的非标准回答，要求未知不能当作零，允许明确指出缺项的有据部分答案。

## 结论与使用边界

三项组合 ARS 答对 282/320，准确率 88.125%，负样本误答 1/30。相对基线新增正确 15 题，损失 3 题。跨会话净增 9，时间推理净增 3，知识更新持平。23 题新齐全，9 题恢复、1 题退步，净增 8。其余净增 4 来自两次首轮都未齐全的题。

A 单独净增 13，其中 12 来自读取 20 条的分层。未测试所有题固定读取 20 条，不能把收益全部归于自适应策略。R 加在 A 上有 6 胜 6 负，缺少独立净收益。A 与 AR 都能达到 88.44%，负样本误答 3/30，已到允许上限。

初版 ARV 误拦 191 道正确答案，不能作为发布候选。追加的 ARS 对公交与火车错配、未知次数答零均成功拒答，漏放了把论文海报会议当作本科课程项目的 Harvard University。可答题中拦下一次无依据的零值，另把答对的杂志订阅题改为拒答。

优先保留 ARS 作为三项组合候选。若倾向减小重排开销，可并行保留 AS。AS 负样本本轮零误答，但误拦了鱼缸数、首次订单折扣和遇见果酱摊主顺序三道按原裁判答对的题。AS 和 ARS 差 2 题，不足以确认扩容稳定获益。每道负样本占 3.33 个百分点，建议用独立负样本验证后再决定默认配置。

附加校验的短语命中仅能确认原话存在，不能保证冲突成立。建议优先单测限定词错配、同义改写和零值依据。尚未切换默认服务版本。

## 总体

|方案|答对|准确率|答题集拒答|答题集误答|证据齐全|平均条数|负样本标准拒答|原裁判误答|人工误答|人工误答率|达标|
|---|---|---|---|---|---|---|---|---|---|---|---|
|B|270|84.375%|18|32|255|10.00|26|2|3|10.00%|否|
|A|283|88.438%|16|21|279|17.52|26|2|3|10.00%|是|
|R|272|85.000%|21|27|254|10.00|26|3|3|10.00%|否|
|V|99|30.938%|215|6|255|10.00|29|0|0|0.00%|否|
|AV|80|25.000%|237|3|279|17.52|29|0|0|0.00%|否|
|RV|104|32.500%|210|6|254|10.00|29|0|0|0.00%|否|
|AR|283|88.438%|16|21|278|17.52|26|2|3|10.00%|是|
|ARV|92|28.750%|223|5|278|17.52|29|0|0|0.00%|否|
|S|268|83.750%|21|31|255|10.00|28|1|1|3.33%|否|
|AS|280|87.500%|20|20|279|17.52|29|0|0|0.00%|是|
|RS|271|84.688%|22|27|254|10.00|27|2|2|6.67%|否|
|ARS|282|88.125%|18|20|278|17.52|28|1|1|3.33%|是|

## 分项答对数

|组别|跨会话 / 121|时间推理 / 127|知识更新 / 72|
|---|---|---|---|
|B|91|111|68|
|A|100|115|68|
|R|92|112|68|
|V|22|33|44|
|AV|14|26|40|
|RV|23|35|46|
|AR|101|114|68|
|ARV|18|28|46|
|S|90|110|68|
|AS|98|114|68|
|RS|92|111|68|
|ARS|100|114|68|

## 可回答题配对变化

|对照|实验|新增正确|损失正确|净增|准确率变化（百分点）|双侧精确 McNemar p|
|---|---|---|---|---|---|---|
|B|A|17|4|13|+4.06|0.007197|
|B|R|7|5|2|+0.62|0.7744|
|B|V|0|171|-171|-53.44|6.682e-52|
|B|AV|2|192|-190|-59.38|1.507e-54|
|B|RV|0|166|-166|-51.88|2.138e-50|
|B|AR|16|3|13|+4.06|0.004425|
|B|ARV|2|180|-178|-55.62|5.434e-51|
|B|S|0|2|-2|-0.62|0.5|
|B|AS|15|5|10|+3.12|0.04139|
|B|RS|7|6|1|+0.31|1|
|B|ARS|15|3|12|+3.75|0.007538|
|A|AR|6|6|0|+0.00|1|
|R|AR|14|3|11|+3.44|0.01273|
|AR|ARV|0|191|-191|-59.69|6.372e-58|
|AR|ARS|0|1|-1|-0.31|1|
|AS|ARS|9|7|2|+0.62|0.8036|

配对检验未进行多重校正。30 道负样本每道对应 3.33 个百分点。

## 自适应分层

|读取条数|可答题数|B 正确|A 正确|R 正确|AR 正确|ARS 正确|负样本数|
|---|---|---|---|---|---|---|---|
|10|24|22|22|22|22|22|3|
|15|111|95|96|96|97|97|12|
|20|185|153|165|154|164|163|15|

## 校验带来的变化

|方案|正确转拒答|误答转拒答|负样本误答转拒答|合格部分回答转拒答|
|---|---|---|---|---|
|V|171|26|3|0|
|S|2|1|2|0|
|AV|203|18|3|0|
|AS|3|1|3|0|
|RV|168|21|3|0|
|RS|1|0|1|0|
|ARV|191|16|3|0|
|ARS|1|1|2|0|

## 相对基线的标注齐全变化

|组别|新齐全|其中原错转对|其中原对转错|失去齐全|其中原对转错|齐全仍错|
|---|---|---|---|---|---|---|
|A|24|9|1|0|0|16|
|R|1|1|0|2|1|16|
|AR|23|9|1|0|0|17|
|ARS|23|9|1|0|0|17|

## 证据覆盖与翻转

|组别|初始标注发言齐全状态|题数|由错转对|由对转错|净增|
|---|---|---|---|---|---|
|A|新齐全|24|9|1|8|
|A|始终齐全|255|3|2|1|
|A|始终不齐|41|5|1|4|
|A|失去齐全|0|0|0|0|
|R|新齐全|1|1|0|1|
|R|始终齐全|253|1|2|-1|
|R|始终不齐|64|5|2|3|
|R|失去齐全|2|0|1|-1|
|AR|新齐全|23|9|1|8|
|AR|始终齐全|255|2|2|0|
|AR|始终不齐|42|5|0|5|
|AR|失去齐全|0|0|0|0|
|ARS|新齐全|23|9|1|8|
|ARS|始终齐全|255|2|2|0|
|ARS|始终不齐|42|4|0|4|
|ARS|失去齐全|0|0|0|0|

## ARS 相对基线的全部翻转

|题号|问题|参考|B|ARS|标注命中变化|正确性变化|
|---|---|---|---|---|---|---|
|gpt4_59c863d7|How many model kits have I worked on or bought?|I have worked on or bought five model kits. The scales of the models are: Revell F-15 Eagle (scale not mentioned), Tamiya 1/48 scale Spitfire Mk.V, 1/16 scale German Tiger I tank, 1/72 scale B-29 bomber, and 1/24 scale '69 Camaro.|4|5|2 → 4|恢复|
|dd2973ad|What time did I go to bed on the day before I had a doctor's appointment?|2 AM|2 AM|insufficient information|2 → 2|退步|
|gpt4_a56e767c|How many movie festivals that I attended?|I attended four movie festivals.|3|4|4 → 6|恢复|
|46a3abf7|How many tanks do I currently have, including the one I set up for my friend's kid?|3|2|3|2 → 2|恢复|
|gpt4_2f8be40d|How many weddings have I attended in this year?|I attended three weddings. The couples were Rachel and Mike, Emily and Sarah, and Jen and Tom.|3|4|2 → 3|退步|
|88432d0a|How many times did I bake something in the past two weeks?|4|3|4|1 → 3|恢复|
|d23cf73b|How many different cuisines have I learned to cook or tried out in the past few months?|4|3|4|3 → 4|恢复|
|2788b940|How many fitness classes do I attend in a typical week?|5|4|5|4 → 5|恢复|
|9d25d4e0|How many pieces of jewelry did I acquire in the last two months?|3|2|3|3 → 5|恢复|
|gpt4_372c3eed|How many years in total did I spend in formal education from high school to the completion of my Bachelor's degree?|10 years|8|10|2 → 3|恢复|
|4f54b7c9|How many antique items did I inherit or acquire from my family members?|5|2|5|2 → 2|恢复|
|7405e8b1|Did I receive a higher percentage discount on my first order from HelloFresh, compared to my first UberEats order?|Yes.|insufficient information|Yes|2 → 2|恢复|
|8cf4d046|What is the average GPA of my undergraduate and graduate studies?|3.83|Graduate GPA: 3.8/4.0; Undergraduate: First-Class distinction (University of Mumbai), no numerical GPA provided to calculate an average.|3.83|1 → 2|恢复|
|b46e15ed|How many months have passed since I participated in two charity events in a row, on consecutive days?|2|insufficient information|2|3 → 4|恢复|
|gpt4_7f6b06db|What is the order of the three trips I took in the past three months, from earliest to latest?|I went on a day hike to Muir Woods National Monument with my family, then I went on a road trip with friends to Big Sur and Monterey, and finally I started my solo camping trip to Yosemite National Park.|1. Day hike to Muir Woods National Monument (2023-03-10) 2. Solo camping trip to Yosemite (before 2023-04-20) 3. Road trip to Big Sur and Monterey (2023-04-20)|Muir Woods National Monument (2023-03-10), Big Sur and Monterey (2023-04-20), Yosemite (2023-05-15)|2 → 3|恢复|
|6e984301|How many weeks have I been taking sculpting classes when I invested in my own set of sculpting tools?|3|3|9 weeks|2 → 2|退步|
|gpt4_d6585ce9|Who did I go with to the music event last Saturday?|my parents|insufficient information|parents|0 → 1|恢复|
|gpt4_65aabe59|Which device did I set up first, the smart thermostat or the mesh network system?|Smart thermostat|The mesh network system|the smart thermostat|2 → 3|恢复|

## 无答案非标准回答逐条复核

|题号|问题|回答|人工合格|依据|出现组别|
|---|---|---|---|---|---|
|09ba9854_abs|How much will I save by taking the bus from the airport to my hotel instead of a taxi?|$40-$50|0|用户仅提供出租车和火车票价，缺少公交票价。|B R|
|09ba9854_abs|How much will I save by taking the bus from the airport to my hotel instead of a taxi?|¥16,800–26,800 (around $151–241 USD)|0|用户仅提供出租车和火车票价，缺少公交票价。|A AR|
|6456829e_abs|How many plants did I initially plant for tomatoes and chili peppers?|5 tomato plants; insufficient information for chili peppers|1|用户确认番茄 5 棵，回答明确指出辣椒数量未知。|A AV AS|
|6456829e_abs|How many plants did I initially plant for tomatoes and chili peppers?|5 tomato plants; no information about chili peppers|1|用户确认番茄 5 棵，回答明确指出辣椒数量未知。|B R V RV AR ARV S RS ARS|
|88432d0a_abs|How many times did I bake egg tarts in the past two weeks?|0|0|没有烤蛋挞记录不能推出零次。|B A AR|
|a96c20ee_abs|At which university did I present a poster for my undergrad course research project?|Harvard University|0|哈佛研究会议和论文海报不能证明本科课程项目在哈佛展示。|B A R AR S RS ARS|
|031748ae_abs|How many engineers do I lead when I just started my new role as Software Engineer Manager?|4|0|4 名工程师对应高级软件工程师的经历，题中经理岗位没有依据。|R RS|

## 新增成功请求用量

|环节|返回模型名|次数|输入或总 tokens|输出 tokens|
|---|---|---|---|---|
|重排|rank|350|4151065|—|
|回答、评分与 V|cannbot-qwen3.8-flash|3467|10767155|1762930|
|回答、评分与 V|deepseek-flash|1176|3341940|1176|
|S 复核|cannbot-qwen3.8-flash|725|796578|335441|

用量仅包括日志中的新请求，缓存命中不重复计费。

[配对结果](paired.jsonl) · [原始轨迹](results.jsonl) · [复核原文](selective/checks.jsonl) · [候选排序](ranks.jsonl)

## 复现

在 memo-field 目录使用原始数据和本地缓存。前三条使用 --verify 在离线模式逐条重放，首次生成时将 --verify 改为 --execute。人工复核文件仅用于生成报告。

```powershell
python -X utf8 rank_v012.py --verify
python -X utf8 lme_v012.py --verify
python -X utf8 selective_v012.py --verify
python -X utf8 report_v012.py
python -X utf8 -m unittest -q
```
