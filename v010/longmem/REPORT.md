# LongMemEval-S 独立回归

使用 [LongMemEval 官方仓库](https://github.com/xiaowu0162/LongMemEval) 发布的 [cleaned S 版本](https://huggingface.co/datasets/xiaowu0162/longmemeval-cleaned)，数据指纹 d6f21ea9d60a0d56f34a05b609c79c88a451d2ae03597821ea3d5a9678c3a442。RC2 在评测前冻结，运行前后核对 [快照](../closerouter/rc2_frozen/manifest.json)。

每题新建独立记忆库，原始发言按日期入库，Graph 取前五条。输入只含题面、问题时间、对话角色、发言和匿名轮次。三组共享检索与 Qwen3.8 Flash 候选。v0.9 只核验恢复答案，RC 使用选择性核验与上下文恢复（没有图片描述），RC2 再检查对象和主体。无 LoCoMo 式真实姓名，提问以第一人称为主。

参考[官方判分脚本](https://github.com/xiaowu0162/LongMemEval/blob/main/src/evaluation/evaluate_qa.py)改写分类判分指令。标准拒答按题型直接计分，其他答案由 DeepSeek V4 Flash 评分，包括自然语言拒答。它同时担任核验模型，存在相关偏差。非官方 GPT-4o 分数。总正确数含无答案题，六类明细排除 _abs。

## 正确数和准确率

|类别|数量|v0.9|RC|RC2|
|---|---:|---:|---:|---:|
|全部|500|353 (70.60%)|349 (69.80%)|349 (69.80%)|
|可回答|470|327 (69.57%)|320 (68.09%)|320 (68.09%)|
|跨会话|121|49 (40.50%)|48 (39.67%)|48 (39.67%)|
|时间推理|127|87 (68.50%)|86 (67.72%)|86 (67.72%)|
|知识更新|72|58 (80.56%)|58 (80.56%)|58 (80.56%)|
|单会话用户|64|58 (90.62%)|55 (85.94%)|55 (85.94%)|
|单会话助手|56|55 (98.21%)|54 (96.43%)|54 (96.43%)|
|偏好|30|20 (66.67%)|19 (63.33%)|19 (63.33%)|
|无答案|30|26 (86.67%)|29 (96.67%)|29 (96.67%)|

## 拒答与误答

|版本|可答题拒答|可答题误答|实际作答正确率|无答案标准拒答|无答案裁判认可|负样本误答|
|---|---:|---:|---:|---:|---:|---:|
|v09|61 (12.98%)|82|79.95%|24 (80.00%)|26 (86.67%)|4|
|RC|78 (16.60%)|72|81.63%|28 (93.33%)|29 (96.67%)|1|
|RC2|78 (16.60%)|72|81.63%|28 (93.33%)|29 (96.67%)|1|

## 相对 v0.9 的配对变化

|分组|版本|输出变化|新增正确|损失正确|双侧精确 McNemar p|
|---|---|---:|---:|---:|---:|
|全部|RC|23|3|7|0.3438|
|全部|RC2|23|3|7|0.3438|
|可回答|RC|19|0|7|0.01562|
|可回答|RC2|19|0|7|0.01562|
|跨会话|RC|5|0|1|1|
|跨会话|RC2|5|0|1|1|
|时间推理|RC|8|0|1|1|
|时间推理|RC2|8|0|1|1|
|知识更新|RC|1|0|0|1|
|知识更新|RC2|1|0|0|1|
|单会话用户|RC|3|0|3|0.25|
|单会话用户|RC2|3|0|3|0.25|
|单会话助手|RC|1|0|1|1|
|单会话助手|RC2|1|0|1|1|
|偏好|RC|1|0|1|1|
|偏好|RC2|1|0|1|1|
|无答案|RC|4|3|0|0.25|
|无答案|RC2|4|3|0|0.25|

## 前五条覆盖与 RC2 表现

覆盖指包含全部标注会话，不保证包含会话内的关键句。相关性不能证明因果。

|类型|齐全|齐全准确率|缺失准确率|
|---|---:|---:|---:|
|可回答|345/470|84.93%|21.60%|
|跨会话|61/121|68.85%|10.00%|
|时间推理|84/127|86.90%|30.23%|
|知识更新|63/72|85.71%|44.44%|
|单会话用户|63/64|87.30%|0.00%|
|单会话助手|56/56|96.43%|—|
|偏好|18/30|83.33%|33.33%|

RC 路径 {'baseline': 437, 'notes': 63}。RC2 触发次数 {}。无答案仅 30 题，每题占 3.33 个百分点。未做多重比较校正。

从 memo-field 目录执行 python lme_graph.py、python longmem_rc.py、python report_lme.py。数据路径 .cache/lme_s.json。第二步默认只读缓存，--execute 才发起缺失的请求。各版本同名 JSONL 可用于外部复判。

## 输出变化逐题明细

|编号|类型|问题|v0.9|RC|RC2|参考|
|---|---|---|---|---|---|---|
|51a45a95|single-session-user|Where did I redeem a $5 coupon on coffee creamer?|Target|insufficient information|insufficient information|Target|
|b86304ba|single-session-user|How much is the painting of a sunset worth in terms of the amount I paid for it?|Triple what I paid for it.|insufficient information|insufficient information|The painting is worth triple what I paid for it.|
|ec81a493|single-session-user|How many copies of my favorite artist's debut album were released worldwide?|500|insufficient information|insufficient information|500|
|80ec1f4f|multi-session|How many different museums or galleries did I visit in the month of February?|2|insufficient information|insufficient information|2|
|gpt4_7fce9456|multi-session|How many properties did I view before making an offer on the townhouse in the Brookside neighborhood?|insufficient information|2|2|I viewed four properties before making an offer on the townhouse in the Brookside neighborhood. The reasons I didn't make an offer on them were: the kitchen of the bungalow needed serious renovation, the property in Cedar Creek was out of my budget, the noise from the highway was a deal-breaker for the 1-bedroom condo, and my offer on the 2-bedroom condo was rejected due to a higher bid.|
|gpt4_372c3eed|multi-session|How many years in total did I spend in formal education from high school to the completion of my Bachelor's degree?|8 years|insufficient information|insufficient information|10 years|
|gpt4_2f91af09|multi-session|How many total pieces of writing have I completed since I started writing again three weeks ago, including short stories, poems, and pieces for the writing challenge?|6|insufficient information|insufficient information|23|
|gpt4_372c3eed_abs|multi-session|How many years in total did I spend in formal education from high school to the completion of my Master's degree?|8 years (high school 2010–2014 = 4 years + UCLA undergrad = 4 years); Master's degree has not been completed yet|insufficient information|insufficient information|The information provided is not enough. You mentioned 4 years in high school (2010-2014), 2 years at PCC (2014-2016), and 4 years at UCLA (2016-2020). But you didn't mention the number of years you spend getting the Master's degree|
|195a1a1b|single-session-preference|Can you suggest some activities that I can do in the evening?|Based on your location in Oahu, here are some evening activity ideas:  - Watch the sunset at Waikiki Beach - Dinner at Duke's Waikiki (beachfront, kids' menu) - Try Vietnamese fusion at The Pig and The Lady - Enjoy traditional Hawaiian dishes at Helena's Hawaiian Food - Visit Tiki's Grill & Café for a beach-themed dinner with arcade games and a play area - Stroll along the beach and enjoy the evening breeze with your kids|insufficient information|insufficient information|The user would prefer suggestions that involve relaxing activities that can be done in the evening, preferably before 9:30 pm. They would not prefer suggestions that involve using their phone or watching TV, as these activities have been affecting their sleep quality.|
|1f2b8d4f|multi-session|What is the difference in price between my luxury boots and the similar pair found at the budget store?|$700-$750|insufficient information|insufficient information|$750|
|a96c20ee_abs|multi-session|At which university did I present a poster for my undergrad course research project?|Harvard University|insufficient information|insufficient information|The information provided is not enough. You did not mention presenting a poster for your undergrad course research project.|
|gpt4_59149c77|temporal-reasoning|How many days passed between my visit to the Museum of Modern Art (MoMA) and the 'Ancient Civilizations' exhibit at the Metropolitan Museum of Art?|0|insufficient information|insufficient information|7 days. 8 days (including the last day) is also acceptable.|
|b46e15ed|temporal-reasoning|How many months have passed since I participated in two charity events in a row, on consecutive days?|1|insufficient information|insufficient information|2|
|gpt4_8279ba02|temporal-reasoning|How many days ago did I buy a smoker?|10|insufficient information|insufficient information|10 days ago. 11 days (including the last day) is also acceptable.|
|gpt4_4fc4f797|temporal-reasoning|How many days passed between the day I received feedback about my car's suspension and the day I tested my new suspension setup?|59|insufficient information|insufficient information|38 days. 39 days (including the last day) is also acceptable.|
|2ebe6c92|temporal-reasoning|Which book did I finish a week ago?|The Song of Achilles|insufficient information|insufficient information|'The Nightingale' by Kristin Hannah|
|gpt4_e414231f|temporal-reasoning|Which bike did I fixed or serviced the past weekend?|mountain bike|insufficient information|insufficient information|road bike|
|gpt4_fa19884d|temporal-reasoning|What is the artist that I started to listen to last Friday?|Max Richter and Olafur Arnalds|insufficient information|insufficient information|a bluegrass band that features a banjo player|
|2c63a862|temporal-reasoning|How many days did it take for me to find a house I loved after starting to work with Rachel?|19 days|insufficient information|insufficient information|14 days. 15 days (including the last day) is also acceptable.|
|c4ea545c|knowledge-update|Do I go to the gym more frequently than I did previously?|No|insufficient information|insufficient information|Yes|
|031748ae_abs|knowledge-update|How many engineers do I lead when I just started my new role as Software Engineer Manager?|4|insufficient information|insufficient information|The information provided is not enough. You mentioned starting the role as Senior Software Engineer but not Software Engineer Manager.|
|f685340e_abs|knowledge-update|How often do I play table tennis with my friends at the local park?|Every other week|insufficient information|insufficient information|The information provided is not enough. You mentioned playing tennis but not table tennis.|
|778164c6|single-session-assistant|I was looking back at our previous conversation about Caribbean dishes and I was wondering, what was the name of that Jamaican dish you recommended I try with snapper that has fruit in it?|Grilled Snapper with Mango Salsa|insufficient information|insufficient information|Grilled Snapper with Mango Salsa|