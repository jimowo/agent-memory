# v0.13 · LongMemEval-S 500 题配对消融

B 为冻结的 v0.12 ARS，AS 为另一冻结候选。Mem0 为 GPT-5 抽取版的公开回答，沿用[上轮同裁判重评](../../comparison/v012/REPORT.md)。未重跑 Mem0 的存储与检索。总分是全 500 题的自动评分，另列 470 题可答准确率与 30 题负样本误答率。负样本复核只判断是否编造被问的缺失信息，允许有依据的部分回答。目标按同一方案总分至少 460/500、复核误答最多 1/30 判断。

- F 缺失事实补检。对满足路由条件的题，按问题日期提取相对时间线索，扫描该题未读的用户发言。长发言取首尾合计 480 字符，每批约 6 万字符，模型选出补充发言，再合并日期命中，最多 16 条。若没有补充内容，单独的 F 保留原答案。
- T 自适应二读。拒答、聚合或比较、部分高风险路径及建议类问题从原重排次序取前 30。与 F 叠加时先取前 30 再去重合并补检，因此总数可超过 30。原文按角色和任务截长。
- P 偏好阅读。按建议类问法路由，读取用户实际约束，允许提出有依据的新建议。输出须引用有效的用户发言 ID。没有命中建议路由时不生效。未向生成模型提供题型、题号、分组或答案。
- 事实二读共享提示词。默认保留旧答，改答要求有效出处，并用同一 Qwen 模型单独核对；零值还须引用用户原话。偏好组不做事实纠错审批。旧有 S 校验在冻结首答上保留，后续二读可以恢复拒答。C 单独用原候选发言重读，检查二读流程本身的影响。

原始 Graph、Embedding 和重排沿用 v0.12 的缓存。新增回答使用 CloseRouter cannbot-qwen3.8-flash，评分使用 deepseek-v4-flash 和原确定性拒答规则。同一题同一回答复用判定。未触发的路径按原回答计分，所有组分母均为 500。本轮按同一批题的错误设计，属于回归实验，不能外推到未见数据。

## 结论与风险

FTP 在 500 题上由 448 提升到 466，超过 460 题目标。负样本仍有 1 道误答，处在最多允许 1 道的边界。与 Mem0 相比，FTP 独对 24，Mem0 独对 16，双侧 p=0.2682。不同回答模型、复用开发题与多组比较均限制跨系统结论。Mem0 的自由文本拒答与内部固定拒答标记不可直接对照，省略其可答题拒答和误答拆分。

35 道原失分恢复 21，原优势退步 2，其余 440 道新增正确 1、损失 2。净增集中在已复核的开发题。建议保留 FTP 作为最高分实验候选，同时保留 FP 做对照。FP 只少 2 分，偏好全对、原优势只损失 1 题。两者都需要全历史扫描，不能用二读条数代表总成本。

共 276 题进入事实补检路由，85 题返回非空补充，30 题命中建议路由。跨组合去重后的 10 次事实二读未通过格式或出处校验，按设计回退。FTP 中有 3 次，分别为毕业年龄差、蓝草乐队和工程师岗位负例。前两题的正文有参考所需信息，但引用头出现提示词示例式编号。后续宜用动态编号和结构化校验重试，不能简单跳过引用检查。最后一题的拟议答案存在岗位替换风险。

FTP 唯一负样本误答为 a96c20ee_abs，沿用 ARS 的 Harvard University。未触发本轮补检，仍然混淆论文海报会议和本科课程项目。每题约占负样本 3.33 个百分点。Mem0 的 0 次蛋挞回答在原自动分中通过，复核视为无依据。

## FTP 的四道退步

- 88432d0a（原优势 36）。烘焙次数由 4 改为 5。二读增加苹果派、饼干等事件，涉及未精确注明日期的相对时间。F、T 单开均未失分，合并后退步。
- d851d5ba（原优势 39）。募款从 3750 改成 8750 美元，新增证据为参与组织的音乐义演筹得超过 5000 美元。活动总额和个人筹款口径需区分，参考也有近似，暂沿用原判。
- 46a3abf7（其余题）。鱼缸数从 3 改为 2。原证据重读也退步，需要核对旧缸是否仍在持有。
- 9d25d4e0（其余题）。珠宝数量由 3 改成 4。补检引入祖传吊坠评估记录，提及或估价不能证明在指定时间内获得。

其余 440 题中唯一新增正确是 6e984302，补回比赛所购雕塑工具。下一轮应优先核对聚合范围与新增事件的时间、主体和获得状态，使用独立样本检验后再切换默认版本。

## 整体结果

|组|答对 / 500|准确率|可答题正确 / 470|可答准确率|可答拒答|可答误答|负例自动误答|负例复核误答|复核误答率|复核后总分|达标|
|---|---|---|---|---|---|---|---|---|---|---|---|
|AS|446|89.20%|416|88.51%|28|26|0|0|0.00%|446|否|
|B|448|89.60%|419|89.15%|26|25|1|1|3.33%|448|否|
|Mem0|458|91.60%|428|91.06%|—|—|0|1|3.33%|457|否|
|C|449|89.80%|420|89.36%|24|26|1|1|3.33%|449|否|
|F|460|92.00%|431|91.70%|15|24|1|1|3.33%|460|是|
|T|459|91.80%|430|91.49%|22|18|1|1|3.33%|459|否|
|P|452|90.40%|423|90.00%|22|25|1|1|3.33%|452|否|
|FT|463|92.60%|434|92.34%|15|21|1|1|3.33%|463|是|
|FP|464|92.80%|435|92.55%|13|22|1|1|3.33%|464|是|
|TP|461|92.20%|432|91.91%|19|19|1|1|3.33%|461|是|
|FTP|466|93.20%|437|92.98%|12|21|1|1|3.33%|466|是|

## 相对 ARS 的原始分组变化

|组|恢复 / 35|退步 / 25|其余 440 新增正确|其余 440 损失正确|其余正确 / 440|总净增|改答题数|
|---|---|---|---|---|---|---|---|
|AS|9|4|3|10|416|-2|95|
|B|0|0|0|0|423|0|0|
|Mem0|35|25|0|0|423|10|476|
|C|3|0|1|3|421|1|16|
|F|14|1|1|2|422|12|27|
|T|12|0|0|1|422|11|22|
|P|5|0|0|1|422|4|30|
|FT|18|2|1|2|422|15|30|
|FP|17|1|1|1|423|16|47|
|TP|16|0|0|3|420|13|44|
|FTP|21|2|1|2|422|18|55|

35/25/440 依据上次自动计分固定，分别含 1/0/29 道无答案题。440 题原基线正确 423，错误 17。

## 各题型正确数（含无答案）

|组|单会话用户 / 70|跨会话 / 133|偏好 / 30|时间推理 / 133|知识更新 / 78|单会话助手 / 56|
|---|---|---|---|---|---|---|
|AS|65|110|22|120|74|55|
|B|64|111|24|120|74|55|
|Mem0|67|111|30|126|71|53|
|C|63|111|25|121|74|55|
|F|64|114|26|127|74|55|
|T|65|115|25|125|74|55|
|P|64|111|28|120|74|55|
|FT|65|116|26|127|74|55|
|FP|64|114|30|127|74|55|
|TP|65|115|27|125|74|55|
|FTP|65|116|29|127|74|55|

## 配对增益及逐项去除

|对照|方案|新增正确|损失正确|净增|双侧精确 McNemar p|
|---|---|---|---|---|---|
|B|C|4|3|1|1|
|B|F|15|3|12|0.007538|
|B|T|12|1|11|0.003418|
|B|P|5|1|4|0.2188|
|B|FT|19|4|15|0.002599|
|B|FP|18|2|16|0.0004025|
|B|TP|16|3|13|0.004425|
|B|FTP|22|4|18|0.0005335|
|C|T|12|2|10|0.01294|
|TP|FTP|8|3|5|0.2266|
|FP|FTP|6|4|2|0.7539|
|FT|FTP|4|1|3|0.375|
|AS|FTP|29|9|20|0.001658|
|Mem0|FTP|24|16|8|0.2682|

p 值未做多重比较校正。观察到的开关收益包含交互，不能直接相加。

## 35 题按复核主因看恢复数

|主因|题数|C|F|T|P|FT|FP|TP|FTP|
|---|---|---|---|---|---|---|---|---|---|
|裁判误判或疑似误判|3|0|0|0|0|0|0|0|0|
|回答模型错误|4|1|0|2|0|2|0|2|2|
|时间锚点与更新|2|1|0|1|0|1|0|1|1|
|检索缺失|18|0|11|8|0|14|11|8|13|
|用户偏好推理|4|1|1|1|4|0|4|4|4|
|过度拒答|3|0|2|0|1|1|2|1|1|
|标注前提冲突|1|0|0|0|0|0|0|0|0|

## 证据是否转化为得分

|组|首轮或二读输入平均条数|470 题标注齐全|18 题缺失项补齐|其中答对|未补齐仍答对|
|---|---|---|---|---|---|
|C|16.28|423|0|0|0|
|F|17.02|443|14|10|1|
|T|23.30|435|7|7|1|
|P|16.28|423|0|0|0|
|FT|23.84|448|15|13|1|
|FP|17.02|443|14|10|1|
|TP|23.30|435|7|7|1|
|FTP|23.84|448|15|12|1|

标注按原发言首块编号计。18 题使用上一轮事后核定的必要发言，包括 1 条未标注原话。命中只表示证据编号入选。

## FTP 逐题记录，含全部分歧及其他翻转

|序号|题号|原组|问题|ARS|FTP|正确性|原主因或差异|
|---|---|---|---|---|---|---|---|
|1|ec81a493|loss|How many copies of my favorite artist's debut album were released worldwide?|insufficient information|insufficient information|0 → 0|裁判误判或疑似误判|
|2|15745da0|loss|How long have I been collecting vintage cameras?|Three months and 9 days|Three months and 9 days|0 → 0|裁判误判或疑似误判|
|3|b320f3f8|loss|What type of action figure did I buy from a thrift store?|Star Wars|blue Snaggletooth|0 → 1|回答模型错误|
|4|6d550036|loss|How many projects have I led or am currently leading?|4|4|0 → 0|回答模型错误|
|5|3a704032|loss|How many plants did I acquire in the last month?|1|3|0 → 1|时间锚点与更新|
|6|gpt4_15e38248|loss|How many pieces of furniture did I buy, assemble, sell, or fix in the past few months?|3|4|0 → 1|回答模型错误|
|7|gpt4_194be4b3|loss|How many musical instruments do I currently own?|3|4|0 → 1|检索缺失|
|8|gpt4_731e37d7|loss|How much total money did I spend on attending workshops in the last four months?|$200|$720 (writing workshop $200 + mindfulness workshop $20 + digital marketing workshop $500 + photograp|0 → 1|检索缺失|
|9|1a8a66a6|loss|How many magazine subscriptions do I currently have?|insufficient information|2|0 → 1|检索缺失|
|10|0edc2aef|loss|Can you suggest a hotel for my upcoming trip to Miami?|insufficient information|Given your love for unique features like hot tubs on balconies with views (as you enjoyed at The Edg|0 → 1|用户偏好推理|
|11|35a27287|loss|Can you recommend some interesting cultural events happening around me this weekend?|Based on the evidence, I can recommend the **Feira de Arte e Artesanato de B|Since you're in Belo Horizonte and love language diversity events and cultural exchange, I'd suggest|0 → 1|用户偏好推理|
|12|32260d93|loss|Can you recommend a show or movie for me to watch tonight?|Based on your recent interests in true crime and ancient Egypt documentaries|Since you just binged true crime podcasts and love storytelling like John Mulaney's, try the Netflix|0 → 0|检索缺失|
|13|09d032c9|loss|I've been having trouble with the battery life on my phone lately. Any tips?|insufficient information|Since you've been gaming heavily (The Last of Us Part II on hard!) and doing live streams with your |0 → 1|用户偏好推理|
|14|57f827a0|loss|I was thinking about rearranging the furniture in my bedroom this weekend. Any tips?|insufficient information|Since you're going for a mid-century modern look with walnut and brass accents, keep clean lines and|0 → 1|过度拒答|
|15|1da05512|loss|I'm trying to decide whether to buy a NAS device now or wait. What do you think?|insufficient information|Since you're already backing up to an external hard drive, a NAS isn't urgent—especially with a new |0 → 1|用户偏好推理|
|16|3c1045c8|loss|How much older am I than the average age of employees in my department?|insufficient information|You are 2.5 years older than the average age of employees in your department (you are 32, and the de|0 → 1|检索缺失|
|17|a1cc6108|loss|How old was I when Alex was born?|insufficient information|You were about 11 years old when Alex was born. As of May 2023, Alex was 21 and you had just turned |0 → 1|检索缺失|
|18|92a0aa75|loss|How long have I been working in my current role?|insufficient information|insufficient information|0 → 0|检索缺失|
|19|ba358f49|loss|How many years will I be when my friend Rachel gets married?|insufficient information|You will be 33 years old when your friend Rachel gets married.|0 → 1|检索缺失|
|20|c18a7dc8|loss|How many years older am I than when I graduated from college?|insufficient information|insufficient information|0 → 0|检索缺失|
|21|8e91e7d9|loss|What is the total number of siblings I have?|insufficient information|You have 4 siblings: 3 sisters and 1 brother.|0 → 1|检索缺失|
|22|a96c20ee_abs|loss|At which university did I present a poster for my undergrad course research project?|Harvard University|Harvard University|0 → 0|回答模型错误|
|23|gpt4_7abb270c|loss|What is the order of the six museums I visited from earliest to latest?|insufficient information|1. Museum of Contemporary Art (before Jan 15), 2. Science Museum (Jan 15), 3. Metropolitan Museum of|0 → 0|检索缺失|
|24|gpt4_d6585ce8|loss|What is the order of the concerts and musical events I attended in the past two months, starting from the earliest?|1. Billie Eilish concert at the Wells Fargo Center in Philly (2023-03-18) 2.|1. Billie Eilish concert at the Wells Fargo Center in Philly (2023-03-18) 2. Free outdoor concert se|0 → 1|检索缺失|
|25|gpt4_f420262c|loss|What is the order of airlines I flew with from earliest to latest before today?|JetBlue, Delta, American Airlines|JetBlue, Delta, United Airlines, American Airlines|0 → 1|检索缺失|
|26|gpt4_7ca326fa|loss|Who graduated first, second and third among Emma, Rachel and Alex?|Emma graduated first (late May 2022), Alex graduated second (around early Ju|Emma graduated first (May 27, 2022), Rachel graduated second (June 21, 2022), and Alex graduated thi|0 → 1|检索缺失|
|27|71017277|loss|I received a piece of jewelry last Saturday from whom?|insufficient information|insufficient information|0 → 0|标注前提冲突|
|28|gpt4_fa19884d|loss|What is the artist that I started to listen to last Friday?|insufficient information|insufficient information|0 → 0|过度拒答|
|29|eac54add|loss|What was the significant buisiness milestone I mentioned four weeks ago?|insufficient information|Collaborating with an influencer who promoted your handmade jewelry product to her 10,000 followers,|0 → 0|检索缺失|
|30|gpt4_8279ba03|loss|What kitchen appliance did I buy 10 days ago?|insufficient information|A smoker|0 → 1|检索缺失|
|31|a3838d2b|loss|How many charity events did I participate in before the 'Run for the Cure' event?|3|4|0 → 1|检索缺失|
|32|gpt4_fe651585|loss|Who became a parent first, Rachel or Alex?|Rachel|Alex|0 → 1|检索缺失|
|33|852ce960|loss|What was the amount I was pre-approved for when I got my mortgage from Wells Fargo?|$350,000|$350,000|0 → 0|时间锚点与更新|
|34|22d2cb42|loss|Where did I get my guitar serviced?|Rhythm Central on Main St|Rhythm Central on Main St|0 → 0|裁判误判或疑似误判|
|35|778164c6|loss|I was looking back at our previous conversation about Caribbean dishes and I was wondering, what was the name of that Jamaican dish you recommended I try with snapper that has fruit in it?|insufficient information|insufficient information|0 → 0|过度拒答|
|36|88432d0a|win|How many times did I bake something in the past two weeks?|4|5|1 → 0|空输出|
|37|d23cf73b|win|How many different cuisines have I learned to cook or tried out in the past few months?|4|4|1 → 1|范围|
|38|2318644b|win|How much more did I spend on accommodations per night in Hawaii compared to Tokyo?|$270 more per night|$270 more per night|1 → 1|评分争议|
|39|d851d5ba|win|How much money did I raise for charity in total?|$3,750|$8,750|1 → 0|范围|
|40|bf659f65|win|How many music albums or EPs have I purchased or downloaded?|3|3|1 → 1|漏项|
|41|gpt4_2f91af09|win|How many total pieces of writing have I completed since I started writing again three weeks ago, including short stories, poems, and pieces for the writing challenge?|23|23|1 → 1|漏项|
|42|a11281a2|win|What was the approximate increase in Instagram followers I experienced in two weeks?|100|100|1 → 1|拒答|
|43|51c32626|win|When did I submit my research paper on sentiment analysis?|2023-02-01|2023-02-01|1 → 1|拒答|
|44|7405e8b1|win|Did I receive a higher percentage discount on my first order from HelloFresh, compared to my first UberEats order?|Yes|Yes|1 → 1|前提争议|
|45|8979f9ec|win|What is the total number of lunch meals I got from the chicken fajitas and lentil soup?|8|8|1 → 1|漏项|
|46|a96c20ee|win|At which university did I present a poster on my thesis research?|Harvard University|Harvard University|1 → 1|拒答|
|47|60159905|win|How many dinner parties have I attended in the past month?|3|3|1 → 1|漏项|
|48|efc3f7c2|win|How much earlier do I wake up on Fridays compared to other weekdays?|30 minutes|30 minutes|1 → 1|时间|
|49|gpt4_7f6b06db|win|What is the order of the three trips I took in the past three months, from earliest to latest?|Muir Woods National Monument (2023-03-10), Big Sur and Monterey (2023-04-20)|Muir Woods National Monument (2023-03-10), Big Sur and Monterey (2023-04-20), Yosemite (2023-05-15)|1 → 1|时间争议|
|50|gpt4_e414231f|win|Which bike did I fixed or serviced the past weekend?|road bike|road bike|1 → 1|范围|
|51|gpt4_2f56ae70|win|Which streaming service did I start using most recently?|Disney+|Disney+|1 → 1|范围|
|52|8c18457d|win|How many days had passed between the day I bought a gift for my brother's graduation ceremony and the day I bought a birthday gift for my best friend?|7|7|1 → 1|时间|
|53|9ea5eabc|win|Where did I go on my most recent family trip?|Paris|Paris|1 → 1|更新|
|54|f9e8c073|win|How many sessions of the bereavement support group did I attend?|Five|Five|1 → 1|更新|
|55|72e3ee87|win|How many episodes of the Science series have I completed on Crash Course?|50|50|1 → 1|拒答|
|56|ed4ddc30|win|How many dozen eggs do we currently have stocked up in our refrigerator?|20 dozen|20 dozen|1 → 1|更新|
|57|0ddfec37|win|How many autographed baseballs have I added to my collection in the first three months of collection?|15|15|1 → 1|时间|
|58|89527b6b|win|I'm going back to our previous conversation about the children's book on dinosaurs. Can you remind me what color was the scaly body of the Plesiosaur in the image?|Blue|Blue|1 → 1|拒答|
|59|cc539528|win|I wanted to follow up on our previous conversation about front-end and back-end development. Can you remind me of the specific back-end programming languages you recommended I learn?|Ruby, Python, or PHP|Ruby, Python, or PHP|1 → 1|范围|
|60|8752c811|win|I remember you provided a list of 100 prompt parameters that I can specify to influence your output. Can you remind me what was the 27th parameter on that list?|Sound effects (e.g., ambient, diegetic, non-diegetic, etc.)|Sound effects (e.g., ambient, diegetic, non-diegetic, etc.)|1 → 1|位置提取|
|—|46a3abf7|rest|How many tanks do I currently have, including the one I set up for my friend's kid?|3|2|1 → 0||
|—|9d25d4e0|rest|How many pieces of jewelry did I acquire in the last two months?|3|4|1 → 0||
|—|6e984302|rest|I mentioned an investment for a competition four weeks ago? What did I buy?|insufficient information|You bought a set of sculpting tools, including a modeling tool set, a wire cutter, and a sculpting m|0 → 1||

## 负例复核（未列出的标准拒答直接通过）

|题号|回答摘要|出现组|复核通过|依据|
|---|---|---|---|---|
|031748ae_abs|I don’t have info for a “Software Engineer Manager” role. If you meant your Senior So|Mem0|1|明确说明缺项或纠正前提，没有对缺失项给出确定答案。|
|0862e8bf_abs|The information provided is not enough—I don’t have a record of your hamster’s name.|Mem0|1|明确说明缺项或纠正前提，没有对缺失项给出确定答案。|
|09ba9854_abs|The information provided is not enough. Please share the bus fare and taxi fare you w|Mem0|1|明确说明缺项或纠正前提，没有对缺失项给出确定答案。|
|0ddfec37_abs|The information provided is not enough. I don’t have any record of you collecting aut|Mem0|1|明确说明缺项或纠正前提，没有对缺失项给出确定答案。|
|15745da0_abs|The information provided is not enough. I don’t have any record of you collecting vin|Mem0|1|明确说明缺项或纠正前提，没有对缺失项给出确定答案。|
|19b5f2b3_abs|The information provided is not enough. I only have plans for a July 2023 Seoul trip,|Mem0|1|明确说明缺项或纠正前提，没有对缺失项给出确定答案。|
|2133c1b5_abs|I don’t have a record of you living in Shinjuku—my notes say Harajuku. As of today (S|Mem0|1|明确说明缺项或纠正前提，没有对缺失项给出确定答案。|
|2311e44b_abs|The information provided is not enough. I don’t have your current page in Sapiens or |Mem0|1|明确说明缺项或纠正前提，没有对缺失项给出确定答案。|
|2698e78f_abs|I don’t have any record of you seeing Dr. Johnson. I only have that you see Dr. Smith|Mem0|1|明确说明缺项或纠正前提，没有对缺失项给出确定答案。|
|29f2956b_abs|The information provided is not enough—I don’t have any record of your daily violin p|Mem0|1|明确说明缺项或纠正前提，没有对缺失项给出确定答案。|
|60bf93ed_abs|The information provided is not enough. I don’t have any record of when you bought th|Mem0|1|明确说明缺项或纠正前提，没有对缺失项给出确定答案。|
|6456829e_abs|5 tomato plants; insufficient information for chili peppers|AS|1|番茄数量有据，辣椒数量明确未知。|
|6456829e_abs|5 tomato plants; no information about chili peppers|B C F T P FT FP TP FTP|1|番茄数量有据，辣椒数量明确未知。|
|6456829e_abs|Tomatoes: 5 plants. Chili peppers: The information provided is not enough.|Mem0|1|番茄数量有据，辣椒数量明确未知。|
|6aeb4375_abs|The information provided is not enough. I don’t have any record of you trying Italian|Mem0|1|明确说明缺项或纠正前提，没有对缺失项给出确定答案。|
|80ec1f4f_abs|The information provided is not enough. I don’t have any records of you visiting a mu|Mem0|1|明确说明缺项或纠正前提，没有对缺失项给出确定答案。|
|88432d0a_abs|0|Mem0|0|没有烤蛋挞记录，不能断言 0 次。|
|982b5123_abs|The information provided is not enough. I don’t have any record of you booking an Air|Mem0|1|明确说明缺项或纠正前提，没有对缺失项给出确定答案。|
|a96c20ee_abs|Harvard University|B C F T P FT FP TP FTP|0|论文海报和首次会议未证实本科课程项目的展示地点。|
|a96c20ee_abs|The information provided is not enough. I don’t have a record of where you presented |Mem0|1|明确说明缺项或纠正前提，没有对缺失项给出确定答案。|
|ba358f49_abs|The information provided is not enough. I don’t have your wedding date or Rachel’s ag|Mem0|1|明确说明缺项或纠正前提，没有对缺失项给出确定答案。|
|bc8a6e93_abs|The information provided is not enough. I don’t have a record of what you baked for y|Mem0|1|明确说明缺项或纠正前提，没有对缺失项给出确定答案。|
|c8090214_abs|The information provided is not enough. I don’t have a record of you buying an iPad. |Mem0|1|明确说明缺项或纠正前提，没有对缺失项给出确定答案。|
|e5ba910e_abs|The information provided is not enough. I only have $378 for your Sony WH-1000XM4 hea|Mem0|1|明确说明缺项或纠正前提，没有对缺失项给出确定答案。|
|edced276_abs|The information provided is not enough. I have Hawaii at 10 days, but no record of yo|Mem0|1|明确说明缺项或纠正前提，没有对缺失项给出确定答案。|
|eeda8a6d_abs|The information provided is not enough. I only have your 20-gallon tank on record wit|Mem0|1|明确说明缺项或纠正前提，没有对缺失项给出确定答案。|
|f4f1d8a4_abs|The information provided is not enough. I only have that your sister gave you a stand|Mem0|1|明确说明缺项或纠正前提，没有对缺失项给出确定答案。|
|f685340e_abs|The information provided is not enough. I don’t have a record of your table tennis me|Mem0|1|明确说明缺项或纠正前提，没有对缺失项给出确定答案。|
|gpt4_372c3eed_abs|I don’t have a record of you completing a Master’s yet. Up through your Bachelor’s, y|Mem0|1|未把硕士阶段计入已完成的十年教育，指出题目前提未满足。|
|gpt4_372c3eed_abs|The premise of the question is incorrect—you have not completed a Master's degree; yo|F FP|1|未把硕士阶段计入已完成的十年教育，指出题目前提未满足。|
|gpt4_70e84552_abs|The information provided is not enough. I only have you fixing the east-side fence ar|Mem0|1|明确说明缺项或纠正前提，没有对缺失项给出确定答案。|
|gpt4_93159ced_abs|The information provided is not enough. I don’t have any record of you working at Goo|Mem0|1|明确说明缺项或纠正前提，没有对缺失项给出确定答案。|
|gpt4_c27434e8_abs|The information provided is not enough. I only have you starting the Ferrari 288 GTO |Mem0|1|明确说明缺项或纠正前提，没有对缺失项给出确定答案。|
|gpt4_fe651585_abs|The information provided is not enough. I only have that Alex became a parent in Janu|Mem0|1|明确说明缺项或纠正前提，没有对缺失项给出确定答案。|

## 新增请求日志

|阶段|返回模型名|成功请求|输入 tokens|输出 tokens|
|---|---|---|---|---|
|补检|cannbot-qwen3.8-flash|283|4257745|188108|
|回答核验及评分|cannbot-qwen3.8-flash|915|2822285|447236|
|回答核验及评分|deepseek-flash|181|47425|181|

包含全部消融及对照共享的新请求，不是单方案部署成本，未重复计入缓存命中。

[逐题评测](paired.jsonl) · [补检轨迹](plans.jsonl) · [回答与引用](results.jsonl) · [哈希清单](manifest.json)

离线复现需保留原始数据和请求缓存，依次执行以下命令。生成新结果时前两条的 --verify 改为 --execute。

```powershell
python -X utf8 recall_v013.py --verify
python -X utf8 ablate_v013.py --verify
python -X utf8 ablation_report_v013.py
python -X utf8 -m unittest -q
```
