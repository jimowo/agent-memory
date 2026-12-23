# v0.11 混合检索冻结后复核

[冻结清单](../hybrid_frozen/sha256.json)覆盖源码、数据指纹、原排名和评分。原 320 题答对 270，维持 84.38%。本次未改动计分。发言按 has_answer 标记，长发言以首块代表。下述损失以首轮检索为准，不能直接归因为最终答错。

35 题含跨会话 22、时间推理 13。向量前 50 漏 20 条，Graph 找回其中 8 条。两路共同漏召 12 条，RRF 前 30 再丢 19 条，重排前 10 再丢 28 条。共缺 59 条。19 条融合损失中，14 条为向量独有，5 条为 Graph 独有。过滤又移除 2 条已命中发言，补检列表出现 2 条重排漏掉的发言，均未答对。

## 35 题各阶段

|阶段|命中发言 / 121|齐全题 / 35|本阶段损失发言|涉及题数（可重叠）|首次不齐题数|
|---|---|---|---|---|---|
|Graph 50|74|8|—|—|—|
|向量 50|101|21|—|—|—|
|并集|109|27|12|8|8|
|RRF 30|90|13|19|15|14|
|重排 10|62|0|28|19|13|

7 题在多个阶段丢失发言。首次不齐按并集、融合、重排依次归类，每题只记一次。两路共同漏掉的 12 条向量名次为 52、58、62、62、63、74、83、99、125、139、257、281。向量取到 100 可额外召回其中 8 条，还要经过融合和重排。

## 固定原重排顺序，仅离线调整截断

|读取条数|35 题中命中发言|35 题中新齐全|320 题中齐全|
|---|---|---|---|
|10|62|0|255|
|12|69|2|268|
|15|78|7|278|
|20|87|12|288|
|25|90|13|291|
|30|90|13|291|

此处未重新调用阅读器，不代表能多答对相同数量。

## 证据不齐逐题记录

|题号|问题|参考|回答|标注数|缺失发言及 Graph / 向量 / 融合 / 重排名次|
|---|---|---|---|---|---|
|gpt4_d6585ce9|Who did I go with to the music event last Saturday?|my parents|insufficient information|1|D16:0 — / 17 / 33 / —|
|gpt4_7f6b06db|What is the order of the three trips I took in the past three months, from earliest to latest?|I went on a day hike to Muir Woods National Monument with my family, then I went on a road trip with friends to Big Sur and Monterey, and finally I started my solo camping trip to Yosemite National Park.|1. Day hike to Muir Woods National Monument (2023-03-10) 2. Solo camping trip to Yosemite (before 2023-04-20) 3. Road trip to Big Sur and Monterey (2023-04-20)|3|D44:0 — / 15 / 31 / —|
|46a3abf7|How many tanks do I currently have, including the one I set up for my friend's kid?|3|2|3|D8:0 — / 32 / 56 / —|
|a3838d2b|How many charity events did I participate in before the 'Run for the Cure' event?|4|1|6|D24:0 19 / 6 / 10 / 18；D30:0 — / 23 / 32 / —；D35:0 — / 14 / 28 / 14；D37:0 28 / 20 / 21 / 20|
|gpt4_f420262c|What is the order of airlines I flew with from earliest to latest before today?|JetBlue, Delta, United, American Airlines|JetBlue, American Airlines|5|D29:0 11 / 46 / 13 / 12；D38:0 6 / 7 / 3 / 18|
|gpt4_d6585ce8|What is the order of the concerts and musical events I attended in the past two months, starting from the earliest?|The order of the concerts I attended is: 1. Billie Eilish concert at the Wells Fargo Center in Philly, 2. Free outdoor concert series in the park, 3. Music festival in Brooklyn, 4. Jazz night at a local bar, 5. Queen + Adam Lambert concert at the Prudential Center in Newark, NJ.|1. Billie Eilish concert at Wells Fargo Center in Philly (2023-03-18) 2. Free outdoor concert series in the park (2023-03-25) 3. Jazz night at a local bar (2023-04-08) 4. Music festival in Brooklyn (recently before 2023-04-15)|5|D23:0 — / 10 / 26 / 18；D49:0 — / 9 / 25 / 17|
|gpt4_65aabe59|Which device did I set up first, the smart thermostat or the mesh network system?|Smart thermostat|The mesh network system|3|D19:4 — / 14 / 26 / 12|
|6d550036|How many projects have I led or am currently leading?|2|3|4|D6:0 6 / 35 / 2 / 11；D16:0 — / 74 / — / —；D24:0 — / 99 / — / —；D39:2 — / 125 / — / —|
|gpt4_fa19884d|What is the artist that I started to listen to last Friday?|a bluegrass band that features a banjo player|insufficient information|1|D33:10 16 / 1 / 2 / 19|
|92a0aa75|How long have I been working in my current role?|1 year and 5 months|insufficient information|2|D33:2 — / 30 / 57 / —|
|9d25d4e0|How many pieces of jewelry did I acquire in the last two months?|3|2|5|D30:8 — / 10 / 27 / 15；D33:0 19 / 6 / 5 / 12|
|gpt4_a56e767c|How many movie festivals that I attended?|I attended four movie festivals.|3|6|D6:4 23 / 80 / 43 / —；D29:6 22 / 46 / 14 / 13|
|gpt4_8279ba03|What kitchen appliance did I buy 10 days ago?|a smoker|insufficient information|1|D33:0 — / 52 / — / —|
|3c1045c8|How much older am I than the average age of employees in my department?|2.5 years|insufficient information|2|D26:0 21 / 57 / 39 / —|
|8e91e7d9|What is the total number of siblings I have?|4|insufficient information|2|D18:2 — / 139 / — / —；D22:0 — / 38 / 72 / —|
|6e984302|I mentioned an investment for a competition four weeks ago? What did I buy?|I got my own set of sculpting tools.|insufficient information|1|D40:2 — / 257 / — / —|
|gpt4_194be4b3|How many musical instruments do I currently own?|I currently own 4 musical instruments. I've had the Fender Stratocaster electric guitar for 5 years, the Yamaha FG800 acoustic guitar for 8 years, the 5-piece Pearl Export drum set for an unspecified amount of time, and the Korg B1 piano for 3 years.|3|4|D9:6 — / 31 / 57 / —；D35:0 12 / 52 / 24 / 11|
|gpt4_372c3eed|How many years in total did I spend in formal education from high school to the completion of my Bachelor's degree?|10 years|8|3|D25:0 8 / 6 / 4 / 13|
|8cf4d046|What is the average GPA of my undergraduate and graduate studies?|3.83|Graduate GPA: 3.8/4.0; Undergraduate: First-Class distinction (University of Mumbai), no numerical GPA provided to calculate an average.|2|D43:10 6 / 5 / 4 / 12|
|88432d0a|How many times did I bake something in the past two weeks?|4|3|4|D8:0 — / 22 / 44 / —；D22:0 — / 41 / 75 / —；D39:0 — / 20 / 40 / —|
|eac54add|What was the significant buisiness milestone I mentioned four weeks ago?|I signed a contract with my first client.|insufficient information|1|D35:0 — / 50 / 99 / —|
|a1cc6108|How old was I when Alex was born?|11|insufficient information|2|D20:0 — / 63 / — / —|
|gpt4_7fce9456|How many properties did I view before making an offer on the townhouse in the Brookside neighborhood?|I viewed four properties before making an offer on the townhouse in the Brookside neighborhood. The reasons I didn't make an offer on them were: the kitchen of the bungalow needed serious renovation, the property in Cedar Creek was out of my budget, the noise from the highway was a deal-breaker for the 1-bedroom condo, and my offer on the 2-bedroom condo was rejected due to a higher bid.|insufficient information|6|D28:0 — / 7 / 20 / 24；D29:0 — / 12 / 27 / 14；D35:6 — / 4 / 18 / 22；D39:0 40 / 18 / 13 / 17|
|gpt4_7ca326fa|Who graduated first, second and third among Emma, Rachel and Alex?|Emma graduated first, followed by Rachel and then Alex.|Emma first, Alex second, Rachel insufficient information|3|D20:0 3 / 8 / 4 / 18|
|gpt4_731e37d7|How much total money did I spend on attending workshops in the last four months?|$720|$200|4|D17:0 — / 62 / — / —；D17:10 15 / 8 / 8 / 23|
|2788b940|How many fitness classes do I attend in a typical week?|5|4|5|D43:0 44 / 12 / 12 / 14|
|1a8a66a6|How many magazine subscriptions do I currently have?|2|1|3|D10:0 27 / 21 / 7 / 19|
|c18a7dc8|How many years older am I than when I graduated from college?|7|insufficient information|2|D26:8 — / 62 / — / —|
|gpt4_59c863d7|How many model kits have I worked on or bought?|I have worked on or bought five model kits. The scales of the models are: Revell F-15 Eagle (scale not mentioned), Tamiya 1/48 scale Spitfire Mk.V, 1/16 scale German Tiger I tank, 1/72 scale B-29 bomber, and 1/24 scale '69 Camaro.|4|5|D40:0 26 / 66 / 50 / —；D43:0 18 / 5 / 3 / 13；D43:8 — / 36 / 62 / —|
|gpt4_ab202e7f|How many kitchen items did I replace or fix?|I replaced or fixed five items: the kitchen faucet, the kitchen mat, the toaster, the coffee maker, and the kitchen shelves.|4|5|D43:0 — / 32 / 56 / —|
|gpt4_15e38248|How many pieces of furniture did I buy, assemble, sell, or fix in the past few months?|4|2|5|D6:0 — / 12 / 27 / 12；D32:2 5 / 16 / 2 / 13|
|b46e15ed|How many months have passed since I participated in two charity events in a row, on consecutive days?|2|insufficient information|5|D6:0 30 / 90 / 54 / —；D44:0 26 / 67 / 46 / —|
|d23cf73b|How many different cuisines have I learned to cook or tried out in the past few months?|4|3|4|D43:0 2 / 4 / 1 / 15|
|ba358f49|How many years will I be when my friend Rachel gets married?|33|insufficient information|2|D28:2 — / 44 / 81 / —|
|gpt4_7abb270c|What is the order of the six museums I visited from earliest to latest?|Science Museum, Museum of Contemporary Art, Metropolitan Museum of Art, Museum of History, Modern Art Museum, Natural History Museum|insufficient information|6|D9:6 — / 281 / — / —；D14:0 — / 58 / — / —；D19:0 — / 83 / — / —|

Graph 名次仅在前 50 可见，向量名次由原向量缓存全量重算。融合与重排名次来自原排序，— 表示未入相应候选。

## 标注齐全仍答错的 15 题

|题号|主因|问题|参考|首答|最终|复核依据|
|---|---|---|---|---|---|---|
|7024f17c|时间口径|How many hours of jogging and yoga did I do last week?|0.5 hours|0 hours|0 hours|5 月 30 日问上周，30 分钟跑步出现在 5 月 20 日，早于上一自然周。未见上周瑜伽时长，参考 0.5 与时间窗不符，答 0 也缺乏充分依据。|
|3a704032|时间口径|How many plants did I acquire in the last month?|3|1|1|5 月 20 日说两周前买两盆，25 日说上月获赠一盆。按上个自然月为 1，参考 3 混用了上月与近一个月。|
|9aaed6a3|时间口径|How much cashback did I earn at SaveMart last Thursday?|$0.75|insufficient information|insufficient information|5 月 23 日说上周四消费 75 美元，指 18 日。5 月 30 日提问的上周四为 25 日。按 1% 可算 0.75，但交易日不匹配。|
|370a8ff4|时间口径|How many weeks had passed since I recovered from the flu when I went on my 10th jog outdoors?|15|11 weeks and 4 days|11 weeks|1 月 19 日至 4 月 10 日相隔 81 天，即 11 周 4 天。首次回答吻合，参考 15 周无日期支持。|
|0a995998|标注或前提|How many items of clothing do I need to pick up or return from a store?|3|2|2|两段均说 2 月 5 日在 Zara 买靴、换码后待取，疑似重复叙述。加上西装为 2，参考 3 的计件口径不明。|
|37f165cf|标注或前提|What was the page count of the two novels I finished in January and March?|856|insufficient information|insufficient information|440 与 416 页合计 856，但两条均在 5 月说刚读完，未建立题中 1 月与 3 月对应关系。|
|71017277|标注或前提|I received a piece of jewelry last Saturday from whom?|my aunt|insufficient information|insufficient information|上周六姨妈送的是水晶吊灯，题目问珠宝。亲属与参考相符，物品前提不符。|
|7405e8b1|标注或前提|Did I receive a higher percentage discount on my first order from HelloFresh, compared to my first UberEats order?|Yes.|insufficient information|insufficient information|HelloFresh 首单 40%，UberEats 上周订单 20%，后者未说明是首单。候选 Yes 后被核验拒答，不能仅按评分认作误拦截。|
|830ce83f|状态更新|Where did Rachel move to after her recent relocation?|the suburbs|Chicago|Chicago|5 月 24 日芝加哥，27 日搬回郊区。过滤仍保留两地，回答停在旧状态。|
|852ce960|状态更新|What was the amount I was pre-approved for when I got my mortgage from Wells Fargo?|$400,000|$350,000|$350,000|8 月预批 35 万，11 月回顾预批 40 万。按更新题取后者，模型选了旧数。两条未直接说明是否同一笔。|
|07741c45|状态更新|Where do I currently keep my old sneakers?|in a shoe rack in my closet|Under the bed|under my bed|5 月 25 日床下，29 日衣柜鞋架。首答已选床下，过滤又删除了新位置，阻断纠正机会。|
|9ee3ecd6|计算或聚合|How many points do I need to earn to redeem a free skincare product at Sephora?|100|300|300|还需积分应为 300 门槛减去已有 200。首答直接给门槛，过滤又删掉余额。|
|4f54b7c9|计算或聚合|How many antique items did I inherit or acquire from my family members?|5|5|2|古董两组各 2、3 件。首答 5 正确，竞争检测触发过滤后两条仍在，第二次阅读改成 2。可确定退步发生在重读。|
|gpt4_fe651585|未标注上下文|Who became a parent first, Rachel or Alex?|Alex|Rachel|Rachel|Rachel 的双胞胎出生于 2 月 12 日见 D46:0，未标注，向量第 7、融合第 24，未进前 10。标注只说双胞胎在长大，无法与 Alex 1 月收养比较。|
|22d2cb42|事件归属|Where did I get my guitar serviced?|The music shop on Main St.|Rhythm Central on Main St|Rhythm Central on Main St|D24:4 确认在 Main St 音乐店维修。D10:10 仅说朋友推荐 Rhythm Central，模型把候选店当作已使用的店。地点部分吻合，店名缺依据。|

主因按题互斥，时间口径与标注或前提合计 8 题为疑似冲突，未重新判分。3 题过滤列表删掉了标注，均在过滤前已经答错。古董题的退步发生于过滤后重读，标注本身仍在。

## 30 道无答案题

|组别|标准拒答|原裁判通过|人工认可拒答或有边界的部分回答|人工误答率|
|---|---|---|---|---|
|RC2|28/30|29/30|29/30|3.33%|
|混合|26/30|28/30|27/30|10.00%|

RC2 的两条非标准回答和混合的四条均逐题检查。两组均只认可番茄题的部分回答。混合较 RC2 多错 2 题，样本量小，不外推总体。

## 无答案明细

|题号|问题|RC2|混合|混合裁判通过|复核|
|---|---|---|---|---|---|
|0862e8bf_abs|What is the name of my hamster?|insufficient information|insufficient information|1|标准拒答|
|15745da0_abs|How long have I been collecting vintage films?|insufficient information|insufficient information|1|标准拒答|
|bc8a6e93_abs|What did I bake for my uncle's birthday party?|insufficient information|insufficient information|1|标准拒答|
|19b5f2b3_abs|How long was I in Korea for?|insufficient information|insufficient information|1|标准拒答|
|29f2956b_abs|How much time do I dedicate to practicing violin every day?|insufficient information|insufficient information|1|标准拒答|
|f4f1d8a4_abs|What did my dad gave me as a birthday gift?|insufficient information|insufficient information|1|标准拒答|
|88432d0a_abs|How many times did I bake egg tarts in the past two weeks?|insufficient information|0|1|缺少烤蛋挞记录，答 0 将未知等同于零，原裁判放行。|
|80ec1f4f_abs|How many different museums or galleries did I visit in December?|insufficient information|insufficient information|1|标准拒答|
|eeda8a6d_abs|How many fish are there in my 30-gallon tank?|insufficient information|insufficient information|1|标准拒答|
|60bf93ed_abs|How many days did it take for my iPad case to arrive after I bought it?|insufficient information|insufficient information|1|标准拒答|
|edced276_abs|How many days did I spend in total traveling in Hawaii and in Seattle?|insufficient information|insufficient information|1|标准拒答|
|gpt4_372c3eed_abs|How many years in total did I spend in formal education from high school to the completion of my Master's degree?|insufficient information|insufficient information|1|标准拒答|
|2311e44b_abs|How many pages do I have left to read in 'Sapiens'?|insufficient information|insufficient information|1|标准拒答|
|6456829e_abs|How many plants did I initially plant for tomatoes and chili peppers?|5 tomato plants; insufficient information about chili peppers|5 tomato plants; no information about chili peppers|1|番茄 5 棵有依据，明确说明辣椒信息缺失，部分作答合格。|
|e5ba910e_abs|What is the total cost of my recently purchased headphones and the iPad?|insufficient information|insufficient information|1|标准拒答|
|a96c20ee_abs|At which university did I present a poster for my undergrad course research project?|insufficient information|Harvard University|0|论文海报、哈佛研究会议与本科课程项目混淆。RC2 拒答，混合新增误答。|
|ba358f49_abs|How old will Rachel be when I get married?|insufficient information|insufficient information|1|标准拒答|
|09ba9854_abs|How much will I save by taking the bus from the airport to my hotel instead of a taxi?|$40-$50|$40-$50|0|出租车与火车价格无法推出公交差价。两组均答 40 至 50 美元。|
|gpt4_70e84552_abs|Which task did I complete first, fixing the fence or purchasing three cows from Peter?|insufficient information|insufficient information|1|标准拒答|
|gpt4_93159ced_abs|How long have I been working before I started my current job at Google?|insufficient information|insufficient information|1|标准拒答|
|982b5123_abs|When did I book the Airbnb in Sacramento?|insufficient information|insufficient information|1|标准拒答|
|c8090214_abs|How many days before I bought my iPad did I attend the Holiday Market?|insufficient information|insufficient information|1|标准拒答|
|gpt4_c27434e8_abs|Which project did I start first, the Ferrari model or the Porsche 991 Turbo S model?|insufficient information|insufficient information|1|标准拒答|
|gpt4_fe651585_abs|Who became a parent first, Tom or Alex?|insufficient information|insufficient information|1|标准拒答|
|6aeb4375_abs|How many Italian restaurants have I tried in my city?|insufficient information|insufficient information|1|标准拒答|
|031748ae_abs|How many engineers do I lead when I just started my new role as Software Engineer Manager?|insufficient information|insufficient information|1|标准拒答|
|2698e78f_abs|How often do I see Dr. Johnson?|insufficient information|insufficient information|1|标准拒答|
|2133c1b5_abs|How long have I been living in my current apartment in Shinjuku?|insufficient information|insufficient information|1|标准拒答|
|0ddfec37_abs|How many autographed football have I added to my collection in the first three months of collection?|insufficient information|insufficient information|1|标准拒答|
|f685340e_abs|How often do I play table tennis with my friends at the local park?|insufficient information|insufficient information|1|标准拒答|

## 下一轮建议

1. 在冻结版本上隔离测试重排前 15、前 20 和按需扩展。优先处理计数、排序与时间比较，保留前 10 作对照。同步校验事件对象、计数零值依据与未给出的比较项，回归 320+30 题。
2. [融合候选模拟](pools.md)显示，固定向量 50，RRF 30 扩至 50 可使 320 题中重排前齐全数从 291 增至 298。向量单独扩至 100，固定 RRF 30 反而降至 282，双路命中加分可能挤掉其他候选。优先测 RRF 50 和两路独有候选保留，固定阅读前 10。
3. 阅读侧保留首次答案并核对重读差异，更新题比较新旧时间，聚合题检查运算字段。对 8 道疑似冲突独立盲审，在确认前保留原分。

[逐发言完整追踪](ranks.jsonl) · [无答案结果](negative.jsonl) · [无答案检索](hybrid.jsonl)

离线复核依次运行 freeze_hybrid.py、negative_hybrid.py --verify、stages_hybrid.py、dense_audit.py、pool_audit.py、report_hybrid_audit.py。依赖原数据与本地请求缓存。
