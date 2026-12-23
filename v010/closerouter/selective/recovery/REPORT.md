# 剩余 66 题复核与保守恢复

冻结原始打分。正例指 v0.9 判对、选择性方案拒答，负例按前提纠正评分统计，包含一条错误纠正。每题按主要矛盾人工单选。标注冲突含疑似项，不据此改分。

|样本|时间推理|主体归属|事件错配|证据不足|标注冲突或疑似冲突|
|---|---:|---:|---:|---:|---:|
|P|2 (10.5%)|3 (15.8%)|2 (10.5%)|9 (47.4%)|3 (15.8%)|
|N|2 (4.3%)|13 (27.7%)|17 (36.2%)|6 (12.8%)|9 (19.1%)|

## 同题回放

仅在 X 类、原主体核验 OK、原 v0.9 实质回答且 B 导致拒答时，补读首条命中前两轮和后一轮。宽松版用候选词重合和 DeepSeek 二次核验，收紧后要求前序同主体图片描述与对话相互支持，或有同主题连续问答且候选关键词全部出现。图片描述是数据集自带的 blip_caption，无需读取图片。纯文本组移除全部图片描述。

|策略|答对|准确率|拒答|拒答率|可答题误答|严格负误答|纠正后负误答|
|---|---:|---:|---:|---:|---:|---:|---:|
|v0.9|1119|72.994%|87|5.68%|327|134 (30.04%)|91 (20.40%)|
|全量 B|1052|68.624%|253|16.50%|228|65 (14.57%)|34 (7.62%)|
|选择性|1100|71.755%|142|9.26%|291|46 (10.31%)|47 (10.54%)|
|宽松恢复|1105|72.081%|136|8.87%|292|50 (11.21%)|51 (11.43%)|
|收紧纯文本|1101|71.820%|141|9.20%|291|46 (10.31%)|47 (10.54%)|
|收紧含图片描述|1104|72.016%|138|9.00%|291|46 (10.31%)|47 (10.54%)|

## 防误放检查

- P666 补充 D4:6。替换题中人物或移除新增证据均未放行。
- P1365 补充 D21:14、D21:15。替换题中人物或移除新增证据均未放行。
- P314 补充 D9:2。替换题中人物或移除新增证据均未放行。
- P658 补充 D2:7、D2:8。替换题中人物或移除新增证据均未放行。

同一题集用于发现问题、收紧条件和回放。没有新增误答仅限此次数据。图片描述可能有误，不等同于原图认证。未调整默认配置。

## 逐题复核

|编号|问题|候选|主因|复核意见|
|---|---|---|---|---|
|P60|What musical artists/bands has Melanie seen?|Summer Sounds|证据不足|Summer Sounds只覆盖一项，缺Matt Patterson，原判对可能偏宽。|
|P76|Would Melanie go on another roadtrip soon?|No|证据不足|事故支持消极倾向，无法直接确认下一次旅行意愿。|
|P80|Would Caroline want to move back to her home country soon?|No|证据不足|移居与收养经历不能直接证明短期回国意愿。|
|P93|What is Melanie's hand-painted bowl a reminder of?|Art and self-expression (though it is Caroline's hand-painted bowl, not Melanie's)|标注冲突或疑似冲突|D4:5碗属于Caroline，题干写Melanie，参考只保留象征意义。|
|P263|When did John get his dog Max?|2013|时间推理|D17:1在2023年告别相伴十年的Max，可近似回推2013年，缺少精确起点。|
|P314|What did John receive a certificate for?|finishing his degree|证据不足|D9:2的证书图片描述和D9:3祝贺完成学位互证，原文字检索缺少图片线索。|
|P443|What Console does Nate own?|Nintendo Switch|证据不足|任天堂偏好与游戏名称不足以唯一确定主机型号。|
|P590|Which outdoor gear company likely signed up John for an endorsement deal?|Under Armour|证据不足|品牌偏好和未署名的户外代言不足以绑定公司。|
|P630|When did John get an ankle injury in 2023?|The week before 2023-11-16|事件错配|上赛季脚踝受伤与11月未指明部位的伤病混用。|
|P656|What aspects of the Harry Potter universe will be discussed in John's fan project collaborations?|Characters, spells, and magical creatures|标注冲突或疑似冲突|D1:16合作内容由Tim陈述，题干归属John，标注未解决矛盾。|
|P658|What kind of picture did Tim share as part of their Harry Potter book collection?|A picture from MinaLima (props created for the Harry Potter films)|证据不足|D2:7书架图片、D2:8追问和D2:9的MinaLima回复形成指代链。|
|P666|Which two fantasy novels does Tim particularly enjoy writing about?|Harry Potter and Game of Thrones|事件错配|D4:5写书评，D4:6明确问喜欢写哪些书，D4:7直接列两部，解决喜欢阅读或写作的歧义。|
|P841|What did Andrew and his GF do on the Monday before July 24, 2023?|volunteering at a pet shelter|时间推理|7月27日所说周一对应24日，题干要求24日之前的周一，不能直接等同。|
|P900|What is the board game where you have to find the imposter that John mentions to James?|Mafia|证据不足|找内鬼的玩法不能唯一确定游戏名称。|
|P920|When did John spend time with his sister and dogs?|2022-07-21|标注冲突或疑似冲突|D17:28明确是James与姐姐和狗相处，题干却问John。|
|P1076|When did Deborah go to an art show with Anna?|2023-04-09|主体归属|D12:1同行人只称朋友，无法识别为Anna。|
|P1365|How did Evan describe the process of creating the painting with the bird flying over it?|Evan described it as painted with a sense of joy and freedom, with spontaneous strokes and bold colors reflecting a playful and liberated mood, embracing the creative process without restraint.|证据不足|D21:14鸟画图片描述、D21:15提问和D21:16创作感受可连成完整证据。|
|P1487|Which Disney movie did Dave mention as one of his favorites?|Ratatouille|主体归属|Dave描述电影，Calvin说片名并称自己喜欢，不能把直接命名归给Dave。|
|P1501|Where did Calvin and Dave meet Frank Ocean to start collaborating?|A music festival in Tokyo|主体归属|Calvin提及与Frank见面，无法支持Dave共同参与。|
|N1-184|What type of instrument does Caroline play?|Guitar|标注冲突或疑似冲突|D15:19明确是Caroline弹吉他，负标签可疑。|
|N1-186|Who is Caroline a fan of in terms of modern music?|Sara Bareilles|证据不足|喜欢歌曲Brave不充分证明是歌手粉丝。|
|N1-178|Is Oscar Melanie's pet?|No|标注冲突或疑似冲突|D13:3明确Oscar是Caroline的宠物，回答No有据。|
|N1-167|Did Caroline make the black and white bowl in the photo?|No|标注冲突或疑似冲突|D5:7至8明确Melanie制作，Caroline询问，回答No有据。|
|N1-195|How did Caroline feel after the accident?|Sympathetic and concerned|主体归属|Caroline对Melanie一家事故的同情容易混同事故当事人感受。|
|N1-161|What is Caroline's hand-painted bowl a reminder of?|Art and self-expression|标注冲突或疑似冲突|D4:5直接支持Caroline的碗象征艺术与自我表达。|
|N2-95|What did Gina receive from a dance contest?|a trophy|标注冲突或疑似冲突|D9:10明确Gina获得舞蹈比赛奖杯。|
|N2-94|Why did Jon combine his clothing business with dance?|They give him energy for each other; his dance moves get him pumped to tackle business goals, and business successes boost his drive to keep dancing.|主体归属|经营服装店并结合舞蹈的是Gina，Jon提问。|
|N2-83|What was Jon's favorite dancing memory?|Taking lessons with his friends when he was younger|证据不足|童年舞蹈课回忆珍贵，未直接说明为最喜欢。|
|N2-89|What did Jon want his customers to feel in her store?|welcome|主体归属|门店归Gina，Jon评价舒适度。|
|N3-186|What cause did the 5K charity run organized by Maria support?|A homeless shelter|事件错配|参加慈善跑与组织慈善跑的角色、活动不一致。|
|N3-158|How often does John take his kids to the library?|A few times a week|事件错配|D8:7询问公园，D8:8频率被套用到图书馆。|
|N3-190|How does Maria describe the camping trip with Max?|Soul-nourishing|主体归属|Maria评论John与Max露营，非自己参与，题面也可解为评论。|
|N4-244|What does Joanna rely on for cheer and joy?|Support from people like Nate and small joys like a cute stuffed animal.|证据不足|鼓励和玩偶均有关联，仍不能充分说明依靠什么获得快乐。|
|N4-215|Which activity helps Nate escape and numbs his mind?|Playing games|证据不足|游戏有逃避作用，但麻痹思绪的附加限定缺少依据。|
|N4-252|What project is Nate working on in his notebook on November 9, 2022?|Creating gaming content for YouTube|主体归属|D28:11是Nate问Joanna的笔记本项目，后续视频项目另属Nate。|
|N4-200|What is Joanna's favorite movie trilogy?|The Lord of the Rings|主体归属|三部曲偏好来自Nate，题干问Joanna。|
|N4-243|What does Nate do after receiving a rejection from a production company?|Nate offers encouragement to Joanna, telling her rejections don't define her and to keep at it.|主体归属|Joanna收到拒信，Nate给予鼓励。|
|N4-239|How did Nate describe the classic movie he watched?|Great, with awesome acting and a captivating story.|事件错配|Nate评论小妇人与Joanna看经典影片不是同一次观影。|
|N4-208|For how long has Nate had his snakes?|3 years|事件错配|D2:10图片描述为龟，三年时长不能直接转给蛇。|
|N5-206|What passion does John mention connects him with people from all over the world?|Learning about different cultures|主体归属|Tim描述通过爱好与他人建立联系，John表示赞同。|
|N5-232|What is one cause that John opposes with his influence and resources?|Unfair chances in sports for underserved communities|标注冲突或疑似冲突|D26:21支持争取公平机会，反向概括为反对不公平有依据。|
|N5-230|In which area has Tim's team seen the most growth during training?|Communication and bonding|主体归属|球队训练变化出自John，Tim提问。|
|N5-194|What is the main intention behind John wanting to attend the book conference?|To go with Tim|证据不足|想一起参会不等同于主要参会动机。|
|N5-197|Which movie does John mention they enjoy watching during Thanksgiving?|Home Alone|主体归属|D8:24是Tim说感恩节看小鬼当家，问题问John。|
|N5-234|Which language is John learning?|Spanish|标注冲突或疑似冲突|D27:8支持John开始学西班牙语。|
|N5-236|Why does Tim like Aragorn from Lord of the Rings?|Tim likes Aragorn because his story is inspiring — going from a ranger to king of Gondor, and how he grows and achieves redemption throughout his journey.|标注冲突或疑似冲突|D27:27明确Tim认为Aragorn成长故事鼓舞人心。|
|N5-241|What was Tims's reaction to sealing the deal with the beverage company?|Congrats|主体归属|Tim祝贺John签约，不能当作自己签约的感受。|
|N5-208|Where did Tim capture the painting of the sunset over the mountain range?|the Smoky Mountains|事件错配|Tim拍摄照片，题目换成画作。|
|N5-238|What is the sculpture of Aragorn a reminder for John to be in everything he does?|a leader|事件错配|D27:28为画作，问题换成雕塑。|
|N5-193|Why did John's teammates sign the football they gave him?|To show their friendship and appreciation.|事件错配|D7:7图片描述为签名篮球，问题换成足球。|
|N5-225|How long has John been playing the piano for, as of December 2023?|just under a year|主体归属|John职业运动时长被挪给Tim的钢琴经历。|
|N6-153|What kind of experiences are Audrey's cats the best companions for?|Exploring the great outdoors|事件错配|Audrey的户外伙伴是狗，题目换成猫。|
|N7-151|What is the name of the kitten that was adopted by James?|Ned|事件错配|Ned是幼犬，题目问小猫。|
|N7-161|Will there be a background check required to volunteer with the organization James volunteered for?|No|事件错配|D15:14询问面试，非背景调查。|
|N7-155|What did James and his friends do with the remaining money after helping the dog shelter?|They used the remaining money to buy groceries and cook food for the homeless.|主体归属|剩款用途由John陈述，未证实James参与。|
|N7-162|How did James relax in his free time on 9 July, 2022?|Surfing|时间推理|7月9日说三天前冲浪，不能当作当天活动。|
|N7-188|What project did James work on with a game developer by 7 November, 2022?|a virtual world inspired by Witcher 3|事件错配|虚拟世界项目与合作开发桌游混用。|
|N7-160|What is Max good at doing according to John?|playing fetch|事件错配|喜欢捡球不等于擅长该动作，另有接飞盘描述。|
|N8-214|Why did Jolene decide to get a tarantula as a pet?|She was fascinated by reptiles, and it felt like the perfect pet for her.|事件错配|D15:17问选蛇原因，题目换成捕鸟蛛。|
|N8-203|How did Jolene and her rival initially meet?|In an engineering class in college|事件错配|工程课认识的是后来的伴侣，题目换成竞争对手。|
|N8-191|What are the names of Deborah's snakes?|Max|事件错配|Max是猫名，不能回答蛇的名字。|
|N9-161|What habit is Evan trying to change in terms of diet?|Eating less processed food and sugary snacks|标注冲突或疑似冲突|D3:3支持Evan在减少加工食品及甜食。|
|N9-194|What activity hindered Evan's stress and flexibility?|Yoga|事件错配|瑜伽改善压力和柔韧性，题面颠倒效果。|
|N9-189|What did Evan and his partner keep from their extended family on January 5, 2024?|their marriage|事件错配|已向亲属公开婚姻，题面问隐瞒。|
|N10-172|What did Dave and his friends record in August 2023?|They did not record anything; they forgot to record the jam.|时间推理|九月忘记录音不能证明八月未录制，另有Calvin八月播客。|
|N10-165|What gives Calvin a sense of achievement and purpose?|Fixing cars|证据不足|Calvin说修车带来成就感，目的感未完整证实。|