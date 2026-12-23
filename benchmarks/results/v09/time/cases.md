# 82 道原判差异题逐题复核

两边分数来自不同裁判。可兼容表示本地答案有合理解释。待定包括对方未必答对、证据与标注冲突等情况。

|编号|归因|复核|问题|参考|Memobase|memo-field|依据|
|---|---|---|---|---|---|---|---|
|6|标注或比较存疑|待定|When did Melanie run a charity race?|The sunday before 25 May 2023|20 May 2023|2023-05-20|原文上周六，双方均答5月20日，标注却写周日|
|13|日期格式与等价表达|可兼容|How long ago was Caroline's 18th birthday?|10 years ago|10 years ago.|2013|2023年发言中的十年前与2013年等价|
|31|日期粒度与评分|待定|When did Melanie go camping in June?|The week before 27 June 2023|June 2023.|2023-06-20|原文上周，月份太宽而单日太窄|
|44|日期格式与等价表达|可兼容|When is Melanie's daughter's birthday?|13 August|August 13, 2023.|2023-08-13|同一生日的英文和ISO写法|
|48|模型推理或拒答|有差距|When did Caroline and Melanie go to a pride fesetival together?|2022|2022|insufficient information|last year在输入内，首次和复查均拒答|
|52|日期粒度与评分|待定|When did Caroline apply to adoption agencies?|The week of 23 August 2023|August 2023|2023-08-23|this week不能锁定单日，另一侧只答月份|
|73|事件匹配|有差距|When did Melanie's family go on a roadtrip?|The weekend before 20 October 2023|14-15 October 2023|2023-10-19|选中旅行之后的放松活动yesterday|
|161|日期粒度与评分|有差距|When did Gina team up with a local artist for some cool designs?|February, 2023|February 2023|2023-02-08|just teamed up不能证明具体日，应保持月份|
|162|日期粒度与评分|有差距|When did Gina get her tattoo?|A few years ago|A few years before 2023.|2020|a few years ago被压成确定年份|
|163|日期粒度与评分|可兼容|When did Jon start to go to the gym?|March, 2023|March 2023|the week before 2023-03-16|上周与参考月份兼容，原文支持周粒度|
|165|事件匹配|有差距|When did Jon start expanding his studio's social media presence?|April, 2023|April 3, 2023|2023-05|同一发言中把下月举办比赛套到正在进行的宣传|
|171|事件匹配|有差距|When did Gina get accepted for the design internship?|27 May, 2023|27 May 2023|insufficient information|已见录取发言，候选日期却来自更早发言，最后拒答|
|172|标注或比较存疑|待定|When did Jon start reading "The Lean Startup"?|May, 2023|27 May 2023|insufficient information|目前正在读不代表当天开始读|
|173|日期粒度与评分|待定|When did Gina develop a video presentation to teach how to style her fashion pieces? |June, 2023|13 June 2023|2023-06-13|双方同日，标注仅到月|
|179|日期粒度与评分|待定|When was Jon in Rome?|June 2023|12-18 June 2023|the week before 2023-06-19|上周落在参考月，区间表达不同|
|183|日期粒度与评分|待定|When did Gina design a limited collection of hoodies?|June 2023|14-20 June 2023|the week before 2023-06-21|上周与参考月兼容|
|185|日期粒度与评分|待定|When did Gina start being recognized by fashion editors?|July 2023|Early July 2023.|the week before 2023-07-09|周与月边界有歧义，原文支持上周|
|186|日期粒度与评分|可兼容|When did Jon start learning marketing and analytics tools?|July, 2023|2023/07/09|2023-07-09|双方同日且原文明确today，标注仅到月|
|232|模型推理或拒答|有差距|Who did Maria have dinner with on May 3, 2023?|her mother|Her mom.|insufficient information|可见原文明确与母亲做饭，仍拒答|
|263|答案拦截|有差距|When did John get his dog Max?|In 2013|2013|insufficient information|已推得2013，被拦截|
|270|检索缺失|有差距|When did Maria get in a car accident?|July 2, 2023|2 July 2023|2023-07-03|命中事故描述但缺含yesterday的上文|
|288|时间锚点|有差距|When did John participate in a 5K charity run?|first weekend of August 2023|August 5 or 6, 2023.|2023-08-09|直接用发言日期代替last weekend|
|401|模型推理或拒答|有差距|What movie did Joanna watch on 1 May, 2022?|Lord of the Rings|"The Lord of the Rings" Trilogy|insufficient information|原文可见电影名及观看时间，仍拒答|
|404|日期粒度与评分|待定|When did Nate adopt Max?|May 2022|Before or on 20 May 2022.|2022-05-20|刚收养只能定位大致月份，两答均无法证明准确日期|
|408|标注或比较存疑|待定|When is Nate hosting a gaming party?|The weekend after 3June, 2022.|17-19 June 2022|2022-06-17|原文two weekends later与参考周末不一致|
|409|答案拦截|待定|When did Joanna hike with her buddies?|The weekend after 3June, 2022.|4 or 5 June 2022|insufficient information|已生成周末中的一天被拦截，未保留完整周末|
|410|检索缺失|待定|When did Nate win his third tourney?|The week before 3June, 2022|May 2022|2022-11-05|缺少第三次赛事发言，选到11月赛事；对方只答月份|
|421|事件匹配|有差距|When did Nate win an international tournament?|21 August, 2022|August 21, 2022|2022-11-05|国际赛昨天在候选内，却选择另一场比赛的last Saturday|
|428|日期粒度与评分|待定|When did Nate win a lot of money in a video game tournament?|September 2022|September 29 to October 5, 2022.|the week before 2022-10-06|双方均表达上周，跨月区间与标注有歧义|
|448|检索缺失|有差距|Which torunament did Nate win in the beginning of November 2022?|Valorant|Valorant tournament.|insufficient information|未取回11月Valorant决赛|
|455|检索缺失|有差距|When did Joanna plan on going to Nate's to watch him play with his turtles?|10 November, 2022|10 November 2022|insufficient information|缺少约定明天见的确认发言|
|592|答案拦截|待定|When was John in Seattle for a game?|early August, 2023|August 2023|insufficient information|八月候选被拦截，两者均未精确到月初|
|626|日期粒度与评分|可兼容|When did John and his wife go on a European vacation?|November, 2023.|6 November 2023|2023-11-06|双方同日，标注仅到月|
|627|检索缺失|有差距|Which country was Tim visiting in the second week of November?|UK|UK|insufficient information|未取回英国城堡之旅|
|628|检索缺失|有差距|Where was Tim in the week before 16 November 2023?|UK|Visited a castle in the UK.|insufficient information|缺少英国旅行发言|
|642|标注或比较存疑|待定|When did John achieve a career-high assist performance?|December 11, 2023|December 2023|2023-12-08|12月11日原文说上周五，项目答8日，标注指向无关发言|
|645|日期粒度与评分|有差距|When did John organize a basketball camp for kids?|summer 2023|Summer 2023|2023|夏季丢失，只保留年份|
|773|日期粒度与评分|有差距|When did Audrey move to a new place?|June 2023|June 2023|2023-06-26|将月级事件过度精确为发言日|
|782|模型推理或拒答|有差距|Where did Andrew go during the first weekend of August 2023?|camping with girlfriend|Camping with his girlfriend Toby.|insufficient information|原文可见伴侣、周末与露营计划，仍拒答|
|805|检索缺失|有差距|How many pets will Andrew have, as of December 2023?|three|Three dogs.|1|缺少多次领养证据，无法累计宠物数量|
|807|检索缺失|有差距|How many months passed between Andrew adopting Buddy and Scout|one month|One month.|insufficient information|有宠物名字但缺领养日期的两端|
|819|模型推理或拒答|待定|How long has it been since Andrew adopted his first pet, as of November 2023?|4 months|Since before 2023/07/11.|2023-07|问时长却只给出起点；另一方同样没有给出时长|
|887|答案拦截|有差距|When did John resume playing drums in his adulthood?|February 2022|February 2022|insufficient information|已得2022年2月，核验改为拒答|
|904|检索缺失|有差距|When did John first organize a charity tournament with his friends?|May 7, 2022|7 May 2022|2022-05-08|缺少赛事组织时间yesterday所在的前一句|
|912|时间锚点|有差距|When did James depart for his trip to Canada?|July 11, 2022|11 July 2022|2022-07-10|day after tomorrow只匹配到tomorrow，少算一天|
|920|答案拦截|有差距|When did John spend time with his sister and dogs?|July 21, 2022|21 July 2022|insufficient information|已得7月21日，核验改为拒答|
|921|事件匹配|有差距|When did John start his job in IT?|2019|July 2019|2022-07|把新工作入职时间当成旧IT工作的开始时间|
|923|检索缺失|有差距|When did James meet Samantha?|August 9, 2022|August 9, 2022|insufficient information|缺少认识Samantha的海滩发言|
|930|答案拦截|有差距|When did James, Samantha and John go to the baseball game together?|September 11, 2022|11 September 2022|insufficient information|已得9月11日，核验改为拒答|
|934|日期粒度与评分|待定|When did John start working on his 2D Adventure mobile game?|approximately summer of 2022|A few months before September 2022.|2022-06|几个月前与夏季近似，不能锁定六月|
|935|检索缺失|有差距|How long did it take for James to complete his Witcher-inspired game?|six months|Approximately 6 months.|insufficient information|没有项目开始与完成两端证据|
|946|标注或比较存疑|待定|How long did John practice chess for before winning the chess tournament?|nearly four months|Approximately 3 months.|insufficient information|按7月底到11月初约三个多月，两种近似无法直接裁定|
|1032|检索缺失|有差距|What kind of project was Jolene working on in the beginning of January 2023?|electricity engineering project|Electrical engineering project.|insufficient information|缺少年初电气工程项目发言|
|1034|答案拦截|有差距|When did Deborah`s mother pass away?|a few years before 2023|A few years before 2023.|insufficient information|已答几年前，被拦截|
|1049|事件匹配|待定|When did Jolene buy her pet Seraphim?|in 2022|2022|2021|前五条含购买时间，过滤后仅保留另一条领养叙述，标注对象也存疑|
|1053|标注或比较存疑|待定|When do Jolene and her partner plan to complete the game "Walking Dead"?|Saturday after 27 January, 2023|4 February 2023|2023-01-28|next Saturday存在两种理解，项目日期符合字面下一周六|
|1075|检索缺失|待定|When did Deborah go for a bicycle ride with Anna?|first week of April, 2023|2 April 2023|insufficient information|缺少4月9日的上周骑车证据，对方指定单日也缺依据|
|1076|答案拦截|有差距|When did Deborah go to an art show with Anna?|on 9 April, 2023|9 April 2023|insufficient information|候选已匹配参考日，核验拒答；同行者身份未明示|
|1077|检索缺失|有差距|When did Jolene finish her robotics project?|May 2023|May 2023|the week before 2023-01-23|缺少机器人项目完工的发言，转而匹配另一工程|
|1078|事件匹配|待定|How long did Jolene work on the robotics project given to her by her Professor?|four months|Since February 2023.|3 years|套用了另一项活动持续三年的说法，对方也未回答时长|
|1083|时间锚点|有差距|When did Jolene buy a new aquarium for Seraphim?|24 June, 2023|24 June 2023|2023-06-25|day before yesterday只匹配到yesterday，晚算一天|
|1097|检索缺失|有差距|Which country was Jolene located in during the last week of August 2023?|Brazil|Brazil|Thailand|缺少巴西旅行，取到另一场泰国旅行|
|1110|检索缺失|有差距|Where did Jolene and her partner spend most of September 2023?|Phuket|Phuket, meditation retreat.|insufficient information|前五条不含普吉岛静修，标注证据也指错|
|1113|检索缺失|有差距|When did the Deboran and Jolene agree to go surfing?|in October 2023|October 2023.|insufficient information|缺少约定下月冲浪的发言|
|1227|标注或比较存疑|待定|Which hobby did Sam take up in May 2023?|painting|Painting.|insufficient information|原文只说考虑绘画，不能确认实际开始|
|1246|事件匹配|有差距|When did Sam start working out at the gym?|July 28, 2023|July 28, 2023|2023-08-21|将新饮食训练计划套到更早的健身房计划|
|1262|检索缺失|有差距|How many months lapsed between Sam's first and second doctor's appointment?|three months|Three months.|insufficient information|缺少第二次就诊的时间端点|
|1268|标注或比较存疑|待定|Which places in Canada was Evan visiting in July 2023?|Banff, Rocky Mountains|Banff, Icefields Parkway.|insufficient information|参考要求落基山脉，对方改答冰原大道|
|1270|检索缺失|有差距|When did Evan go skiing in Banff?|July 2023|July 2023|2023|取回滑雪发言，但缺少紧邻的D8:26中last month锚点|
|1281|日期粒度与评分|有差距|When did Evan start lifting weights?|October 2022|October 2022|2022-10-08|一年前推到月合理，具体日无依据|
|1286|检索缺失|有差距|When was Sam in the ER?|weekend before 17 October, 2023.|October 14-15, 2023|insufficient information|未召回上周末急诊的关键证据|
|1291|答案拦截|有差距|What was Sam doing on December 4, 2023?|Attending a Weight Watchers meeting|Attended a Weight Watchers meeting.|insufficient information|复查已答对且主体核验OK，因最初拒答仍被丢弃|
|1293|检索缺失|有差距|How long did Evan and his partner date before getting married?|four months|Approximately 4 months.|insufficient information|缺少认识伴侣的起点|
|1296|日期粒度与评分|有差距|When is Evan planning a big family reunion?|Summer 2024|Summer 2024|2024-06|next summer丢失季节，被指定为六月|
|1299|日期粒度与评分|待定|When did Evan finish the painting that's hanging in the exhibit?|few days before 17 December, 2023.|December 2023|2023-12-14|几天前被指定为三天前，对方只到月|
|1381|时间锚点|待定|When did Dave see Aerosmith perform live?|on the weekend before March 26, 2023|18-19 March 2023|2023-03-26|发言日取代演出周末，原文缺精确锚点|
|1387|标注或比较存疑|待定|When did Dave start his car maintenance shop?|May 1, 2023|May 2023|the week before 2023-05-16|同一开店事件有多处时间冲突，对方也只答月份|
|1410|检索缺失|有差距|Where was Dave in the last two weeks of August 2023?|San Francisco|San Francisco.|insufficient information|缺少旧金山的时间地点证据|
|1420|检索缺失|有差距|Which city was Calvin at on October 3, 2023?|Boston|Boston|insufficient information|缺少波士顿见艺术家的发言|
|1425|检索缺失|有差距|What was Dave doing in the first weekend of October 2023?|attending a car show|Attended a car show.|insufficient information|取到其他月份车展，漏掉10月场次|
|1428|时间锚点|有差距|When did Calvin and Frank Ocean start collaborating?|August 2022|August 2022|2022|August last year仅解析出去年，丢失月份|
|1438|检索缺失|有差距|How long did Dave's work on the Ford Mustang take?|nearly two months|Approximately 2 months.|insufficient information|缺维修起始发言，无法推导完整跨度|