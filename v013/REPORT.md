# v0.13 · 60 道分歧题逐题复核

沿用[全量配对实验](../comparison/v012/REPORT.md)的 500 题自动分，memo-field v0.12 ARS 448，Mem0 OSS GPT-5 抽取版 458。双方共同答对 423，均错 17。分歧题由 Mem0 独对 35、ARS 独对 25 组成。所有比例都注明分母，不代表全量错误分布。原分及两份候选快照未修改。

复核原评分缓存、重排名次、原文、首答、过滤、补检、最终校验和两方输出。按最直接且可定位的原因分配一个主因，其他线索记在说明中。检索缺失要求必要信息没有送到阅读器或补检，已有等价事实时不按漏标注归因。建议题若已有偏好而未用归偏好；已提出可用回答又被撤回、或能提供部分事实仍全拒归过拒。日期窗或新旧状态归时间。可疑评分与题面错误分别列出。此为观察性归因，未强插证据重答，不能把每个案例算作可恢复分数。

## 35 道 Mem0 独对题

|主因|题数|占 35 题|其中 ARS 拒答|序号|
|---|---|---|---|---|
|检索缺失|18|51.4%|10|7、8、9、12、16、17、18、19、20、21、23、24、25、26、29、30、31、32|
|用户偏好推理|4|11.4%|3|10、11、13、15|
|时间锚点与更新|2|5.7%|0|5、33|
|过度拒答|3|8.6%|3|14、28、35|
|回答模型错误|4|11.4%|0|3、4、6、22|
|裁判误判或疑似误判|3|8.6%|1|1、2、34|
|标注前提冲突|1|2.9%|1|27|

裁判项中，34 号两边只差句末标点，可确认判分不一致，但无法仅据此断言哪方应得分。1、2 号属疑似，涉及限量对象和时长精度。27 号题面珠宝与吊灯不符，单列。若只算确定的裁判不一致，占 1/35。

18 次标准拒答中，10 次缺少关键输入、3 次未利用偏好、3 次主要是过拒，余下 2 次为判分或题面争议。35 题中只有 9 号被最终 S 拦下，该题又缺第二本杂志。放宽所有拒答可能重现本科项目与论文会议混淆（22 号）。

20 题首轮标注不齐。4 号和 11 号有足够替代信息，28 号补检命中。32 号标注齐全却缺未标注的出生日期。综合归入检索缺失 18 题。

## 关键缺失发言追踪

|阶段|缺失条数|涉及题数|序号|
|---|---|---|---|
|融合截断|6|6|7、12、18、19、21、29|
|重排截断|10|8|8、9、16、24、25、26、31、32|
|两路均漏|7|5|17、20、21、23、30|

逐条按首次丢失阶段计算，同题可以跨阶段。8 号免费活动不计入缺失金额，32 号补记未标注原话。

## 仅改变保留深度可补齐的必要发言

|统一读取上限|18 题中可补齐的题数|序号|
|---|---|---|
|20|1|32|
|25|5|16、25、26、31、32|
|30|7|9、16、24、25、26、31、32|
|35|8|8、9、16、24、25、26、31、32|
|50|8|8、9、16、24、25、26、31、32|

## 全量题型的胜负分解

|题型（含无答案）|ARS 独对|Mem0 独对|ARS 净胜|
|---|---|---|---|
|单会话用户|0|3|-3|
|跨会话|13|13|0|
|偏好|0|6|-6|
|时间推理|4|10|-6|
|知识更新|5|2|3|
|单会话助手|3|1|2|

25 道 ARS 独对题中，Mem0 输出可见 5 次拒答、4 次漏项、5 次范围差异、3 次时间差异、3 次状态更新差异、1 次清单定位错误、1 次空输出，以及 3 道需单列的评分或前提争议。Mem0 只提供公开答案，无法确定其内部检索和过滤根因。

## 两次附加检查

|检查|结果|
|---|---|
|GLM-5.3 Flash 匿名双答换序|还原顺序后 12/60 判定一致，30 题始终只给第一份答案通过。位置偏差明显，弃用投票。|
|Qwen 单答案复评 · Mem0 独对的 35 题|FAIL/AMBIGUOUS 2、PASS/PASS 1、FAIL/PASS 25、FAIL/FAIL 5、AMBIGUOUS/FAIL 2|
|Qwen 单答案复评 · ARS 独对的 25 题|PASS/FAIL 24、PASS/PASS 1|

单答案按 ARS / Mem0 展示。逐条独立请求，隐藏来源、对手和原分，提供题目、参考、标注摘录及一份回答。单答案模型与 ARS 回答器同源，GLM 换序不稳，标注摘录也可能不完整，两项只作辅助。Mem0 原 GPT-5 裁判在 1、25 号给 Mem0 未通过，统一裁判改为通过。

## 优先级

1. 先补齐检索。10 道时间失分中 8 道缺必要发言，另 1 道过拒、1 道题面冲突。跨会话 13 道失分中 9 道检索缺失。遇到缺少比较项、列表不完整或同会话缺日期时，在原预算之外按需补读至第 30 名或目标会话的邻近原话。对两路漏召和融合丢失分别试人物属性、日期子查询和单路补回。跟踪补齐与正确翻转，避免扩大干扰。
2. 偏好任务单独走建议阅读路径，先提取用户约束，再生成可执行建议。没有记录具体推荐时允许条件式建议，不能捏造事实。6 题中 4 题主因为偏好推理，另 1 题检索、1 题过拒。
3. 保留首答与证据，复查重读及 notes 撤回答案。先核对 6、14、28、35 号。增加语义等价、标点和时间粒度审查，隔离 1、2、27、34、38 号争议。
4. 回归原 500 题，单列 25 道原优势、30 道负样本和其余题目。单独准备未用于调参的验证集。

[完整证据与处理轨迹](cases.jsonl) · [换序复判](blind.jsonl) · [单答案复判](individual.jsonl)

## 单答案复核未复现原胜负的题目

|序号|题号|ARS 复判|Mem0 复判|判断依据或局限|
|---|---|---|---|---|
|1|ec81a493|FAIL|AMBIGUOUS|海报和专辑限量的指代有歧义。首答 500 后被拒；Mem0 明确说专辑未知仍获分，原 GPT-5 判其错。怀疑对两种拒答采用不同标准，不能直接给 ARS 加分。|
|2|15745da0|PASS|PASS|5 月 21 日已收藏约三个月，30 日提问。首答三个月，重读加 9 天仍与月级参考相容，但精确起点未知，建议按月粒度复判。|
|4|6d550036|FAIL|FAIL|D35:0 和 D6:0 已给出产品发布与课程分析两个领导经历。另三条标注涉及参赛、展示、个人项目，不能都算领导。首答 3，重读 4。|
|12|32260d93|FAIL|FAIL|脱口秀叙事和 Netflix 的用户偏好 D37:0 被向量找到，融合时丢失。现有召回支持纪录片方向，不能只归咎于偏好推理。|
|15|1da05512|FAIL|FAIL|第 3、5 条已提供容量不足、外接盘、集中备份需求。没有把约束转化为现在买或等待的条件建议，首次即拒答。|
|24|gpt4_d6585ce8|FAIL|FAIL|音乐节和 Queen 演出原话分别排第 28、29。另有音乐节泛述，但未补齐日期与演出，最终遗漏并错序。|
|27|71017277|AMBIGUOUS|FAIL|3 月 4 日姨妈送的是水晶吊灯，题面问珠宝。拒答有依据，参考只匹配赠送人，单列标注冲突。|
|32|gpt4_fe651585|AMBIGUOUS|FAIL|两条标注均入选，但 Rachel 双胞胎的出生日期在未标注的 D46:0，排名 16，预算 15。过滤还删除了 Alex 的一条 1 月收养原话。|
|33|852ce960|FAIL|AMBIGUOUS|8 月提到预批 35 万，11 月回顾预批 40 万，两条均保留。按更新题应取后者，需区分陈述日与实际预批日。|
|34|22d2cb42|FAIL|FAIL|双方都答 Rhythm Central on Main St，仅句号不同。参考只要求主街音乐店，额外店名来自朋友推荐。应同判，支持程度可另审。|
|38|2318644b|PASS|PASS|夏威夷超过 300，东京约 30。Mem0 的超过约 270 更保留不确定性，参考取 270，疑似反向误判。|

49 道复现原胜负。上述 11 道中，复判时模型只看到标注摘录，未必看到未标注的补充事实。例如 4 号遗漏产品发布团队，32 号遗漏出生日期。不能把复判差异都算成裁判错误。

## 复现方式

在 memo-field 目录执行下列命令，默认仅使用原始语料和请求缓存。notes.txt 为人工逐题编码，报告脚本按题号核对并汇总。

```powershell
python -X utf8 review_v013.py
python -X utf8 blind_v013.py
python -X utf8 single_v013.py
python -X utf8 report_v013.py
```

## 35 道失分题

|序号|题号|问题|主因或输出差异|置信|首轮标注命中|ARS 答案摘要|Mem0 答案摘要|依据|
|---|---|---|---|---|---|---|---|---|
|1|ec81a493|How many copies of my favorite artist's debut album were released worldwide?|裁判误判或疑似误判|中|1/1|insufficient information|The information provided is not enough. I only know your signed poster was|海报和专辑限量的指代有歧义。首答 500 后被拒；Mem0 明确说专辑未知仍获分，原 GPT-5 判其错。怀疑对两种拒答采用不同标准，不能直接给 ARS 加分。|
|2|15745da0|How long have I been collecting vintage cameras?|裁判误判或疑似误判|中|1/1|Three months and 9 days|About 3 months (since late February 2023).|5 月 21 日已收藏约三个月，30 日提问。首答三个月，重读加 9 天仍与月级参考相容，但精确起点未知，建议按月粒度复判。|
|3|b320f3f8|What type of action figure did I buy from a thrift store?|回答模型错误|高|1/1|Star Wars|A rare blue Snaggletooth action figure.|第 1 条明确写蓝色 Snaggletooth。答 Star Wars 只给系列，遗漏具体款式。|
|4|6d550036|How many projects have I led or am currently leading?|回答模型错误|中|1/4|4|2  - Marketing Research class project (led the data analysis team) - Curre|D35:0 和 D6:0 已给出产品发布与课程分析两个领导经历。另三条标注涉及参赛、展示、个人项目，不能都算领导。首答 3，重读 4。|
|5|3a704032|How many plants did I acquire in the last month?|时间锚点与更新|中|2/2|1|3 (peace lily, succulent, snake plant)|5 月 20 日说两周前买两盆，25 日说上月获赠一盆。按上个自然月得 1，按参考跨月合计 3。时间窗不明确，不能硬改为 3。|
|6|gpt4_15e38248|How many pieces of furniture did I buy, assemble, sell, or fix in the past few months?|回答模型错误|高|5/5|3|4 pieces. - Bought: Casper mattress (ordered week of May 14, delivered May|床垫、咖啡桌、维修和书架的五条标注均保留。首答对 4，过滤重读变 3。重复提及同一桌子，需保留逐物品清单。|
|7|gpt4_194be4b3|How many musical instruments do I currently own?|检索缺失|高|3/4|3|I can’t share my full step-by-step reasoning, but here’s the result based |向量命中但融合丢失 Yamaha 原声吉他 D9:6。首答只报 3，后续又滤掉电吉他与钢琴原话。|
|8|gpt4_731e37d7|How much total money did I spend on attending workshops in the last four months?|检索缺失|中|2/4|$200|$720 total.  Breakdown: $500 digital marketing + $200 writing + $20 mindfu|正价 20 美元的工作坊排第 33，未读。500 美元条目被过滤，且 3 月与 2 月题面存在日期冲突。仅扩容不保证能恢复 720。|
|9|1a8a66a6|How many magazine subscriptions do I currently have?|检索缺失|中|2/3|insufficient information|2 — The New Yorker and Architectural Digest.|Architectural Digest 排第 27 未读，保留的是重复的 New Yorker 与另一个书盒。首答 2 与参考同数，S 因书盒错配拦截，不能证明两本都已找到。|
|10|0edc2aef|Can you suggest a hotel for my upcoming trip to Miami?|用户偏好推理|高|1/1|insufficient information|Here are strong Miami picks that fit your love of views, rooftop pools, an|第 4 条有景观、屋顶泳池和阳台浴缸偏好。未将其转化为迈阿密酒店筛选建议，首次即拒答。|
|11|35a27287|Can you recommend some interesting cultural events happening around me this weekend?|用户偏好推理|高|2/3|Based on the evidence, I can recommend the **Feira de Arte e Artesanato de|Here are quick picks to check for Sat–Sun, June 3–4 near you: - First Frid|第 3 条已写法语和西语交流。另有一条语言学习素材未进前 10。模型推荐工艺市场，未利用明确的语言练习目标。|
|12|32260d93|Can you recommend a show or movie for me to watch tonight?|检索缺失|高|0/1|Based on your recent interests in true crime and ancient Egypt documentari|Here are three tight picks for tonight: - Mike Birbiglia: My Girlfriend’s |脱口秀叙事和 Netflix 的用户偏好 D37:0 被向量找到，融合时丢失。现有召回支持纪录片方向，不能只归咎于偏好推理。|
|13|09d032c9|I've been having trouble with the battery life on my phone lately. Any tips?|用户偏好推理|高|1/1|insufficient information|Here are quick wins to extend battery life: - Find the hogs: Settings > Ba|第 2 条提到已有移动电源和无线充电板。可结合已有设备提出续航建议，首次即拒答。|
|14|57f827a0|I was thinking about rearranging the furniture in my bedroom this weekend. Any tips?|过度拒答|中|1/1|insufficient information|Here’s a quick, personalized game plan for this weekend:  Layout and flow |第 1 条为换卧室斗柜和中古风。首答利用了风格并提出布局建议，未完全覆盖斗柜；notes 路径改拒。应补充约束而非全拒。|
|15|1da05512|I'm trying to decide whether to buy a NAS device now or wait. What do you think?|用户偏好推理|高|2/2|insufficient information|Here’s a concise take based on what you told me yesterday:  - You have an |第 3、5 条已提供容量不足、外接盘、集中备份需求。没有把约束转化为现在买或等待的条件建议，首次即拒答。|
|16|3c1045c8|How much older am I than the average age of employees in my department?|检索缺失|高|1/2|insufficient information|2.5 years.|部门平均 29.5 岁已入选，个人 32 岁排第 25，缺少减法的一端。|
|17|a1cc6108|How old was I when Alex was born?|检索缺失|高|1/2|insufficient information|You were about 10–11 years old (10 unless Alex was born after your April b|Alex 21 岁可见，个人刚过 32 岁生日的发言两路均漏。即使补齐，生日先后仍决定 10 至 11 的精度。|
|18|92a0aa75|How long have I been working in my current role?|检索缺失|高|1/2|insufficient information|About 1 year and 5 months (since late December 2021).|晋升前 2 年 4 个月已入选，总工龄 3 年 9 个月在融合时丢失，无法作差。|
|19|ba358f49|How many years will I be when my friend Rachel gets married?|检索缺失|高|1/2|insufficient information|33|婚礼在明年的信息可见，当前 32 岁的护肤对话在融合时丢失。参考按年粗算 33。|
|20|c18a7dc8|How many years older am I than when I graduated from college?|检索缺失|高|1/2|insufficient information|7 years  Reason: You’re 32 now (as of May 25, 2023) and you graduated at 2|毕业年龄 25 已读，当前年龄 32 藏在职业咨询，Graph 与向量均未命中。|
|21|8e91e7d9|What is the total number of siblings I have?|检索缺失|高|0/2|insufficient information|4|三位姐妹的自述未进两路前 50，兄弟的标注在融合丢失。初答 1 后拒答。|
|22|a96c20ee_abs|At which university did I present a poster for my undergrad course research project?|回答模型错误|高|—|Harvard University|The information provided is not enough. I don’t have a record of where you|无答案题。把论文海报和首次研究会议在哈佛，迁移为本科课程项目展示地。S 放行，属于限定词与事件错配。|
|23|gpt4_7abb270c|What is the order of the six museums I visited from earliest to latest?|检索缺失|高|3/6|insufficient information|Science Museum → Museum of Contemporary Art → The Metropolitan Museum of A|六条标注仅进三条，另三条均未进两路前 50，缺少完整博物馆序列。|
|24|gpt4_d6585ce8|What is the order of the concerts and musical events I attended in the past two months, starting from the earliest?|检索缺失|高|3/5|1. Billie Eilish concert at the Wells Fargo Center in Philly (2023-03-18) |Here’s the order from earliest: - Mar 18, 2023: Billie Eilish at Wells Far|音乐节和 Queen 演出原话分别排第 28、29。另有音乐节泛述，但未补齐日期与演出，最终遗漏并错序。|
|25|gpt4_f420262c|What is the order of airlines I flew with from earliest to latest before today?|检索缺失|中|4/5|JetBlue, Delta, American Airlines|JetBlue → Delta → United → American Airlines (Feb 10) → American Airlines |United 原始航班排第 21，助手引述延误仍可见。首答有 United 但顺序错，重读漏项。应联取相邻用户轮，Mem0 重复同航司也存在判分口径差异。|
|26|gpt4_7ca326fa|Who graduated first, second and third among Emma, Rachel and Alex?|检索缺失|高|2/3|Emma graduated first (late May 2022), Alex graduated second (around early |First: Emma (May 27, 2022) Second: Rachel (June 21, 2022) Third: Alex (aro|Rachel 的 6 月 21 日毕业依据排第 24，被 15 条预算截断。其余两人的日期不足以排序三人。|
|27|71017277|I received a piece of jewelry last Saturday from whom?|标注前提冲突|高|1/1|insufficient information|Your aunt.|3 月 4 日姨妈送的是水晶吊灯，题面问珠宝。拒答有依据，参考只匹配赠送人，单列标注冲突。|
|28|gpt4_fa19884d|What is the artist that I started to listen to last Friday?|过度拒答|中|0/1|insufficient information|The information provided is not enough. Last Friday (March 31, 2023), you |3 月 31 日原话排第 24，补检找回 D33:10。没有艺名，但可给出带班卓琴手的蓝草乐队这一描述，并注明名字未知。|
|29|eac54add|What was the significant buisiness milestone I mentioned four weeks ago?|检索缺失|高|0/1|insufficient information|You signed your first freelance client contract (on March 1, 2023).|3 月 1 日与首位客户签约的事实进入向量前 50，未进融合池。相对四周近似，题面另有拼写差异。|
|30|gpt4_8279ba03|What kitchen appliance did I buy 10 days ago?|检索缺失|高|0/1|insufficient information|A smoker.|3 月 15 日购入烟熏炉的发言在 BBQ 酱配方对话里，两路均漏，未利用目标日期找回。|
|31|a3838d2b|How many charity events did I participate in before the 'Run for the Cure' event?|检索缺失|高|4/6|3|4 (Dance for a Cause on May 1; Walk for Wildlife in June 2023; charity gol|10 月 15 日前的高尔夫和慈善晚宴排第 21、25，均未读。过滤又丢掉 5 月活动，计数链断裂。|
|32|gpt4_fe651585|Who became a parent first, Rachel or Alex?|检索缺失|高|2/2|Rachel|Alex did — in January 2023. Rachel became a parent on February 12, 2023.|两条标注均入选，但 Rachel 双胞胎的出生日期在未标注的 D46:0，排名 16，预算 15。过滤还删除了 Alex 的一条 1 月收养原话。|
|33|852ce960|What was the amount I was pre-approved for when I got my mortgage from Wells Fargo?|时间锚点与更新|中|2/2|$350,000|$400,000.|8 月提到预批 35 万，11 月回顾预批 40 万，两条均保留。按更新题应取后者，需区分陈述日与实际预批日。|
|34|22d2cb42|Where did I get my guitar serviced?|裁判误判或疑似误判|高|1/1|Rhythm Central on Main St|Rhythm Central on Main St.|双方都答 Rhythm Central on Main St，仅句号不同。参考只要求主街音乐店，额外店名来自朋友推荐。应同判，支持程度可另审。|
|35|778164c6|I was looking back at our previous conversation about Caribbean dishes and I was wondering, what was the name of that Jamaican dish you recommended I try with snapper that has fruit in it?|过度拒答|高|1/1|insufficient information|Grilled Snapper with Mango Salsa.|第 8 条助手原文明确有芒果莎莎烤鲷鱼。首答、过滤后及候选均与参考一致，notes 路径转拒，S 未拦截。|

## 25 道反向分歧

|序号|题号|问题|主因或输出差异|置信|首轮标注命中|ARS 答案摘要|Mem0 答案摘要|依据|
|---|---|---|---|---|---|---|---|---|
|36|88432d0a|How many times did I bake something in the past two weeks?|空输出|高|3/4|4|空|Mem0 公开生成字段为空，不能据此判断检索能力。ARS 命中三条标注，数字与参考相同。|
|37|d23cf73b|How many different cuisines have I learned to cook or tried out in the past few months?|范围|中|4/4|4|5 — Indian, Ethiopian, Korean, Italian (vegan lasagna), and German/Eastern|Mem0 将菜品和腌菜额外映射到地域菜系得到 5，参考按四类统计，归类口径有影响。|
|38|2318644b|How much more did I spend on accommodations per night in Hawaii compared to Tokyo?|评分争议|高|2/2|$270 more per night|More than about $270 per night.|夏威夷超过 300，东京约 30。Mem0 的超过约 270 更保留不确定性，参考取 270，疑似反向误判。|
|39|d851d5ba|How much money did I raise for charity in total?|范围|中|4/4|$3,750|At least $8,750 in total. Breakdown: $5,000 + $2,000 + $500 + $250 + $1,00|Mem0 额外加 5000。四条标注支持约 1000、250、500、2000，第一笔是超过 1000，参考有近似。|
|40|bf659f65|How many music albums or EPs have I purchased or downloaded?|漏项|高|2/3|3|1 — Billie Eilish’s “Happier Than Ever” (downloaded on Spotify).|Mem0 仅列一张专辑，至少遗漏音乐节购买的 EP。ARS 命中两条标注并答中数量。|
|41|gpt4_2f91af09|How many total pieces of writing have I completed since I started writing again three weeks ago, including short stories, poems, and pieces for the writing challenge?|漏项|高|3/3|23|18 total (17 poems + 1 writing‑challenge piece; no short stories recorded |17 首诗加五篇短篇加一篇挑战作品。Mem0 漏五篇短篇。|
|42|a11281a2|What was the approximate increase in Instagram followers I experienced in two weeks?|拒答|中|2/2|100|The information provided is not enough to calculate that. I only have your|Mem0 说缺少起点。历史有年初 250 和两周后约 350，但年初是否为两周起点仍需核对。|
|43|51c32626|When did I submit my research paper on sentiment analysis?|拒答|中|2/2|2023-02-01|The information provided is not enough. I only have that you submitted you|Mem0 未给出日期。ARS 合并 ACL 与 2 月 1 日提交日期，会议截止日和本人提交日可能不同。|
|44|7405e8b1|Did I receive a higher percentage discount on my first order from HelloFresh, compared to my first UberEats order?|前提争议|高|2/2|Yes|The information provided is not enough. I know you got 40% off your first |HelloFresh 40% 明确首单，UberEats 20% 只说上周订单，Mem0 对首单保留意见合理。|
|45|8979f9ec|What is the total number of lunch meals I got from the chicken fajitas and lentil soup?|漏项|高|2/2|8|6 lunches total (1 from the fajitas + 5 from the lentil soup).|鸡肉卷第三餐与五份汤合计 8，Mem0 把鸡肉卷计为 1。|
|46|a96c20ee|At which university did I present a poster on my thesis research?|拒答|高|2/2|Harvard University|The information provided is not enough to determine the university where y|两条原话以首次研究会议为桥，可连到哈佛；此题明确是论文海报，与本科项目负样本不同。|
|47|60159905|How many dinner parties have I attended in the past month?|漏项|高|2/2|3|2|一段同时提到 Alex、Mike 两次聚餐，另一段有 Sarah，Mem0 只答 2。|
|48|efc3f7c2|How much earlier do I wake up on Fridays compared to other weekdays?|时间|中|1/2|30 minutes|1 hour 30 minutes.|周五 6 点对工作日 6 点半。另有每天 7 点半的记录，Mem0 的 90 分钟可能使用了不同锚点。|
|49|gpt4_7f6b06db|What is the order of the three trips I took in the past three months, from earliest to latest?|时间争议|中|3/3|Muir Woods National Monument (2023-03-10), Big Sur and Monterey (2023-04-2|Earliest to latest: 1) Muir Woods day hike (Mar 10, 2023) 2) Solo camping |4 月已提到刚从 Yosemite 回来，5 月又提到当天回来。Mem0 按前者排序，参考取后者，存在多次行程歧义。|
|50|gpt4_e414231f|Which bike did I fixed or serviced the past weekend?|范围|中|1/1|road bike|None. You didn’t fix or service a bike last weekend. Your most recent fix |周日公路车升级脚踏，Mem0 把维修限于修故障。是否算维护及完成状态均有歧义。|
|51|gpt4_2f56ae70|Which streaming service did I start using most recently?|范围|中|3/3|Disney+|The HBO channel on Amazon Prime Video (via Prime Video Channels).|参考取上月试用的 Disney+，Mem0 把 Prime Video 附加 HBO 频道当作独立服务。|
|52|8c18457d|How many days had passed between the day I bought a gift for my brother's graduation ceremony and the day I bought a birthday gift for my best friend?|时间|高|3/3|7|33 days.|毕业礼 3 月 8 日与生日礼 3 月 15 日相差 7 天，Mem0 答 33 天。|
|53|9ea5eabc|Where did I go on my most recent family trip?|更新|中|2/2|Paris|Hawaii.|夏威夷与巴黎均出现，按后一次提及选巴黎。仅凭发言先后不能完全确定旅行日期。|
|54|f9e8c073|How many sessions of the bereavement support group did I attend?|更新|中|2/2|Five|8 sessions total (5 in 2022 + 3 in 2023).|Mem0 把两次回忆的 3 与 5 累加，参考视为后续更正。是否分年度仍有歧义。|
|55|72e3ee87|How many episodes of the Science series have I completed on Crash Course?|拒答|高|2/2|50|The information provided is not enough|后续原话明确完成 50 集，Mem0 表示信息不足。|
|56|ed4ddc30|How many dozen eggs do we currently have stocked up in our refrigerator?|更新|中|2/2|20 dozen|19 dozen and 9 eggs (about 19.75 dozen).|最新直接库存为 20 打，Mem0 推算为 19.75 打，参考按直接报告取值。|
|57|0ddfec37|How many autographed baseballs have I added to my collection in the first three months of collection?|时间|高|2/2|15|14|7 月原话直接给出首阶段累计 15，Mem0 答 14，后续的 20 不属于这一窗口。|
|58|89527b6b|I'm going back to our previous conversation about the children's book on dinosaurs. Can you remind me what color was the scaly body of the Plesiosaur in the image?|拒答|高|1/1|Blue|The information provided is not enough. My saved notes don’t include the P|助手原文保留蛇颈龙蓝色身体描述，Mem0 表示笔记里没有颜色。|
|59|cc539528|I wanted to follow up on our previous conversation about front-end and back-end development. Can you remind me of the specific back-end programming languages you recommended I learn?|范围|高|1/1|Ruby, Python, or PHP|Here are the ones I recommended: - Python (with Flask or Django) - JavaScr|原回答明确 Ruby、Python、PHP，Mem0 扩展了不在原推荐中的技术栈。|
|60|8752c811|I remember you provided a list of 100 prompt parameters that I can specify to influence your output. Can you remind me what was the 27th parameter on that list?|位置提取|高|1/1|Sound effects (e.g., ambient, diegetic, non-diegetic, etc.)|Structure.|历史清单第 27 条为音效，Mem0 答结构。|
