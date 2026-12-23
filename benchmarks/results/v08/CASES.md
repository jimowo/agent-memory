# v0.8 翻转题逐题复核

方向指加入向量融合后原裁判分数的变化。候选归因未改动分数。题号对应全量结果的 i。

|题号|方向|归因|问题|参考|原判通过|原判未通过|依据|
|---:|---|---|---|---|---|---|---|
|3|改善|检索|What fields would Caroline be likely to pursue in her educaton?|Psychology, counseling certification|counseling, mental health|insufficient information|缺少关键发言或多跳事实|
|18|退步|上下文干扰|When is Caroline going to the transgender conference?|July 2023|2023-07|2023-09|选择了另一组没有的时间短语来源|
|19|退步|回答模型|Where has Melanie camped?|beach, mountains, forest|beach, mountains, forest|insufficient information|已有相关证据仍拒答，可能受上下文影响|
|28|退步|待定|Would Caroline pursue writing as a career option?|LIkely no; though she likes reading, she wants to be a counselor|No|Yes|替代证据、指代、猜测或多重因素难区分|
|31|改善|待定|When did Melanie go camping in June?|The week before 27 June 2023|the week before 2023-06-27|insufficient information|替代证据、指代、猜测或多重因素难区分|
|42|改善|检索|Would Melanie be more interested in going to a national park or a theme park?|National park; she likes the outdoors|national park|insufficient information|标注之外的替代证据或补充事实|
|46|改善|检索|Who supports Caroline when she has a negative experience?|Her mentors, family, and friends|friends, family, people she looked up to, support group|Melanie, family, support group|标注之外的替代证据或补充事实|
|65|改善|检索|What does Melanie do with her family on hikes?|Roast marshmallows, tell stories|roast marshmallows, tell stories around the campfire, explore nature|insufficient information|缺少关键发言或多跳事实|
|73|退步|上下文干扰|When did Melanie's family go on a roadtrip?|The weekend before 20 October 2023|2023-10-14|2023-10-19|选择了另一组没有的时间短语来源|
|77|改善|检索|What items has Melanie bought?|Figurines, shoes|figurines, shoes|figurines|缺少关键发言或多跳事实|
|99|退步|待定|What kind of place does Caroline want to create for people?|a safe and inviting place for people to grow|A safe and loving home|a safe and loving home for kids, a library for her future children, a symbol of togetherness, and a safe, inviting place for people to grow|标注与原文范围、精度或主体存在歧义|
|103|改善|回答模型|What book did Caroline recommend to Melanie?|"Becoming Nicole"|Becoming Nicole|Insufficient information|已有相关证据仍拒答，可能受上下文影响|
|105|改善|检索|What are the new shoes that Melanie got used for?|Running|running|insufficient information|标注之外的替代证据或补充事实|
|118|退步|回答模型|How did Melanie feel while watching the meteor shower?|in awe of the universe|Awe-inspiring, tiny, at one with the universe|insufficient information|已有相关证据仍拒答，可能受上下文影响|
|123|改善|回答模型|What pets does Melanie have?|Two cats and a dog|dog, cat, cat|pup, kitty, Bailey, Oliver, Oscar, Luna|时间选择、事实遗漏、计数或答非所问|
|124|改善|疑似裁判误判|Where did Oliver hide his bone once?|In Melanie's slipper|in Melanie's slipper|in my slipper|语义等价或兼容信息被区别评分|
|126|改善|检索|What did Caroline make for a local church?|a stained glass window|a stained glass window|art|缺少关键发言或多跳事实|
|134|退步|回答模型|What setback did Melanie face in October 2023?|She got hurt and had to take a break from pottery.|Melanie got hurt and had to take a break from pottery.|Last month (September 2023) she got hurt and had to take a break from pottery.|时间选择、事实遗漏、计数或答非所问|
|141|改善|疑似裁判误判|How do Melanie and Caroline describe their journey through life together?|An ongoing adventure of learning and growing.|They describe it as a journey of learning, exploring, and growing together, where they motivate and help each other to make an impact, and where having each other makes life's struggles more bearable.|They describe it as a journey, trip, and adventure of learning, exploring, and growing together, where they motivate and help each other, make a real impact, and tackle life's challenges.|语义等价或兼容信息被区别评分|
|148|退步|疑似裁判误判|What do Melanie's family give her?|Strength and motivation|love, motivation, strength|love, support, motivation, joy, strength|语义等价或兼容信息被区别评分|
|155|退步|待定|Why did Jon decide to start his dance studio?|He lost his job and decided to start his own business to share his passion.|inspired by lifelong passion and escape, pushed by job loss|insufficient information|替代证据、指代、猜测或多重因素难区分|
|156|改善|回答模型|What Jon thinks the ideal dance studio should look like?|By the water, with natural light and Marley flooring|Jon thinks the ideal dance studio should be by the water, downtown, have natural light, be large enough for him and his students, and have Marley flooring.|insufficient information|已有相关证据仍拒答，可能受上下文影响|
|175|改善|疑似裁判误判|Which events has Jon participated in to promote his business venture?|fair, networking events, dance competition|2023-04-24 fair, 2023-06-20 networking events|insufficient information|明显漏项或过宽判对，含粒度不一致|
|177|改善|检索|When did Jon receive mentorship to promote his venture?|15 June, 2023|2023-06-15|2023-07-09|缺少关键发言或多跳事实|
|201|退步|回答模型|What did Jon say about Gina's progress with her store?|hard work's paying off|Jon said Gina found the perfect spot for her store and that her hard work is paying off.|insufficient information|已有相关证据仍拒答，可能受上下文影响|
|211|改善|检索|What does Jon's dance make him?|happy|happy|stress-buster|缺少关键发言或多跳事实|
|224|改善|上下文干扰|How does Gina describe the feeling that dance brings?|magical|magical|joy, thrill, happiness, stress relief|新增发言中可追溯的竞争答案或多余细节|
|229|退步|回答模型|According to Gina, what makes Jon a perfect mentor and guide?|His positivity and determination|positivity and determination|insufficient information|已有相关证据仍拒答，可能受上下文影响|
|234|改善|检索|What martial arts has John done?|Kickboxing, Taekwondo|kickboxing, taekwondo|insufficient information|缺少关键发言或多跳事实|
|239|改善|检索|What items des John mention having as a child?|A doll, a film camera|doll, film camera|insufficient information|缺少关键发言或多跳事实|
|246|改善|检索|Would John be considered a patriotic person?|Yes|Yes|insufficient information|缺少关键发言或多跳事实|
|253|改善|检索|What areas of the U.S. has John been to or is planning to go to?|Pacific northwest, east coast|Pacific Northwest, East Coast|East Coast, West County|缺少关键发言或多跳事实|
|255|退步|待定|What desserts has Maria made?|Banana split sundae, Peach cobbler|peach cobbler, banana split sundae|peach cobbler, banana split sundae, cakes|标注与原文范围、精度或主体存在歧义|
|261|改善|检索|What events is Maria planning for the homeless shelter funraiser?|Chili cook-off, ring-toss tournament|ring-toss tournament, chili cook-off|ring-toss tournament|缺少关键发言或多跳事实|
|272|改善|检索|What are the names of John's children?|Kyle, Sara|Sara, Kyle|Kyle|缺少关键发言或多跳事实|
|279|退步|疑似裁判误判|What exercises has John done?|Weight training, Circuit training, Kickboxing, yoga|weight training|weight training, yoga, kickboxing, circuit training, boot camps|明显漏项或过宽判对，含粒度不一致|
|288|退步|待定|When did John participate in a 5K charity run?|first weekend of August 2023|2023-08-06|insufficient information|标注与原文范围、精度或主体存在歧义|
|297|退步|回答模型|What is John's main focus in local politics?|Improving education and infrastructure|education and infrastructure|insufficient information|已有相关证据仍拒答，可能受上下文影响|
|305|改善|回答模型|Who inspired Maria to start volunteering?|Her aunt|inspired by her aunt|insufficient information|已有相关证据仍拒答，可能受上下文影响|
|313|退步|疑似裁判误判|Where did Maria get the idea for the castle shadow box in her home?|England|England|London|语义等价或兼容信息被区别评分|
|315|退步|上下文干扰|What areas is John particularly interested in for policymaking?|education and infrastructure|education, infrastructure|education, infrastructure, veterans|新增发言中可追溯的竞争答案或多余细节|
|365|退步|回答模型|What did John do the week before August 3, 2023 involving his kids?|Had a meaningful experience at a military memorial|Last week, John had a meaningful experience at a military memorial with his kids.|insufficient information|已有相关证据仍拒答，可能受上下文影响|
|371|改善|回答模型|What did John do to help his community last year in his hometown?|Helped renovate a rundown community center.|renovated a rundown community center|insufficient information|已有相关证据仍拒答，可能受上下文影响|
|381|改善|回答模型|What is John currently doing as a volunteer in August 2023?|mentoring students at a local school|Volunteering as a mentor for a local school|insufficient information|已有相关证据仍拒答，可能受上下文影响|
|392|改善|检索|When did Nate get his first two turtles?|2019|2019|insufficient information|缺少关键发言或多跳事实|
|402|改善|检索|Which outdoor spot did Joanna visit in May?|Whispering Falls waterfall|Whispering Falls|insufficient information|缺少关键发言或多跳事实|
|403|改善|回答模型|How many times has Joanna found new hiking trails?|twice|2|3|时间选择、事实遗漏、计数或答非所问|
|416|改善|检索|Where did Joanna travel to in July 2022?|Woodhaven|Woodhaven|insufficient information|缺少关键发言或多跳事实|
|434|退步|检索|What is something Nate gave to Joanna that brings her a lot of joy?|stuffed toy pup|a stuffed animal dog|insufficient information|标注之外的替代证据或补充事实|
|437|退步|待定|How many times has Nate taken his turtles on a walk?|Twice.|2|1|替代证据、指代、猜测或多重因素难区分|
|450|改善|疑似裁判误判|What pets does Nate have?|A dog and threeturtles.|Nate has turtles and a dog.|Nate has a turtle and a dog.|明显漏项或过宽判对，含粒度不一致|
|459|退步|待定|How has Nate tried to disburse his vegan ice-cream recipes?|teaching others, cooking show|2022-06-24: shared with some people in his vegan diet group; 2022-09-14: taught people on his own cooking show|Last Monday (2022-09-12): taught people on his own cooking show. Last Friday (2022-06-17): shared with people in his vegan diet group. Since 2022-08-14: started teaching people how to make it.|标注与原文范围、精度或主体存在歧义|
|473|改善|待定|What is Nate's favorite movie trilogy?|Lord of the Rings|The Lord of the Rings|insufficient information|替代证据、指代、猜测或多重因素难区分|
|488|改善|回答模型|What flavor of ice cream did Nate make for his friend on 25 February, 2022?|chocolate and vanilla swirl|chocolate and vanilla swirl|insufficient information|已有相关证据仍拒答，可能受上下文影响|
|498|退步|疑似裁判误判|What kind of films does Joanna enjoy?|Dramas and emotionally-driven films|dramas and emotionally-driven films|Dramas, romcoms, emotionally-driven films|语义等价或兼容信息被区别评分|
|521|退步|上下文干扰|What did Joanna discover at the library in Woodhaven?|cool old book collection|a cool old book collection|a super cool book from the 1900s with stories and sketches|新增发言中可追溯的竞争答案或多余细节|
|530|改善|待定|What type of ice cream does Joanna mention that Nate makes and is delicious?|Coconut milk ice cream|coconut milk ice cream|coconut|标注与原文范围、精度或主体存在歧义|
|538|退步|待定|What is Nate's favorite dish from the cooking show he hosted?|Coconut milk ice cream|Coconut milk ice cream|insufficient information|替代证据、指代、猜测或多重因素难区分|
|550|退步|待定|What does Joanna recommend to make a living room comfy like hers?|couch for multiple people, fluffy blanket, lights that can be dimmed|couch that can sit multiple people, really fluffy, weighted blanket, dimmable lights|A couch that can sit multiple people, a weighted blanket, and dimmable lights.|标注与原文范围、精度或主体存在歧义|
|556|退步|检索|What encouragement does Nate give to Joanna after her setback?|rejections don't define her, keep grinding and she'll find the perfect opportunity|Nate encourages Joanna not to give up on her dreams and to keep at it, noting that rejections do not define her or mean she lacks talent.|insufficient information|缺少关键发言或多跳事实|
|558|退步|待定|What does Joanna use to remember her dog from Michigan?|naming a stuffed animal dog Tilly|the stuffed animal dog|the name|标注与原文范围、精度或主体存在歧义|
|565|改善|回答模型|What did Joanna find in old notebooks last week that prompted her to reflect on her progress as a writer?|early writings|old notebooks with her early writings|2022-10-28|时间选择、事实遗漏、计数或答非所问|
|596|退步|疑似裁判误判|What kind of writing does Tim do?|comments on favorite books in a fantasy literature forum, articles on fantasy novels, studying characters, themes, and making book recommendations, writing a fantasy novel|fantasy novels|Fantasy novel articles|明显漏项或过宽判对，含粒度不一致|
|608|退步|疑似裁判误判|Which TV series does Tim mention watching?|That, Wheel of Time|The Wheel of Time|The Wheel of Time, Harry Potter, Game of Thrones, Elf|明显漏项或过宽判对，含粒度不一致|
|613|改善|疑似裁判误判|What month did Tim plan on going to Universal Studios?|September, 2023|September 2023|2023-09|语义等价或兼容信息被区别评分|
|629|改善|检索|When did John get married at a greenhouse?|last week of September 2023|the week before 2023-10-02|2023-10-02|缺少关键发言或多跳事实|
|641|改善|检索|Which career-high performances did John achieve in 2023?|highest point score, highest assist|2023-07-09: 40 points (career-high) 2023-12-08: career-high in assists|insufficient information|缺少关键发言或多跳事实|
|643|退步|疑似裁判误判|What books has John read?|inpsiring book on dreaming big, The Alchemist, fantasy series, non-fiction books on personal development, Dune|The Alchemist|insufficient information|明显漏项或过宽判对，含粒度不一致|
|644|改善|待定|What does John do to share his knowledge?|gives seminars, mentors younger players.|Mentoring younger players, providing advice and support, and conducting seminars.|Mentoring younger players, giving seminars, writing and mailing|标注与原文范围、精度或主体存在歧义|
|670|退步|回答模型|How did John get introduced to basketball?|Dad signed him up for a local league|John was introduced to basketball at age ten when his dad signed him up for a local league.|insufficient information|已有相关证据仍拒答，可能受上下文影响|
|678|改善|检索|Which movie's theme is Tim's favorite to play on the piano?|"Harry Potter and the Philosopher's Stone"|Harry Potter and the Philosopher's Stone|insufficient information|缺少关键发言或多跳事实|
|683|改善|回答模型|How was John's experience in New York City?|Amazing|John described his experience in New York City as amazing, incredible, and an adventure he would never forget, highlighting the culture, food, energy, diversity, and the support from fans at games.|insufficient information|已有相关证据仍拒答，可能受上下文影响|
|692|退步|上下文干扰|What book recommendation did Tim give to John for the trip?|A fantasy novel by Patrick Rothfuss|The Name of the Wind by Patrick Rothfuss|The Alchemist|新增发言中可追溯的竞争答案或多余细节|
|699|改善|待定|What motivates John's team to get better, according to John?|facing tough opponents|tough opponents|tough opponents, struggles, challenges, strong team/support, supportive people|标注与原文范围、精度或主体存在歧义|
|708|退步|回答模型|What does John write on the whiteboard to help him stay motivated?|motivational quotes and strategies|motivational quotes and strategies|insufficient information|已有相关证据仍拒答，可能受上下文影响|
|710|改善|待定|What type of meal does John often cook using a slow cooker?|honey garlic chicken with roasted veg|honey garlic chicken with roasted veg|insufficient information|替代证据、指代、猜测或多重因素难区分|
|714|退步|待定|Why do Tim and John find LeBron inspiring?|LeBron's determination and the epic block in Game 7 of the '16 Finals|Tim: epic block in a Finals game; John: determination, heart, work ethic, dedication|inspiration from epic block in Finals game, determination and heart, skills and leadership, winning title and making difference off court|标注与原文范围、精度或主体存在歧义|
|727|退步|回答模型|Where was the forest picture shared by John on December 1,2023 taken?|near his hometown|near John's hometown|insufficient information|已有相关证据仍拒答，可能受上下文影响|
|736|退步|检索|How did John feel about the atmosphere during the big game against the rival team?|electric and intense|John felt the atmosphere was electric and thrilling.|insufficient information|缺少关键发言或多跳事实|
|755|改善|检索|Which city in Ireland will Tim be staying in during his semester abroad?|Galway|Galway|insufficient information|缺少关键发言或多跳事实|
|756|改善|检索|What charity event did John organize recently in 2024?|benefit basketball game|benefit basketball game|insufficient information|缺少关键发言或多跳事实|
|759|退步|检索|Which city did John recommend to Tim in January 2024?|Barcelona|Barcelona|insufficient information|缺少关键发言或多跳事实|
|778|退步|检索|Where did Audrey get Pixie from?|breeder|Audrey got Pixie from a breeder nearby.|insufficient information|缺少关键发言或多跳事实|
|806|退步|待定|How many pets did Andrew have, as of September 2023?|one|1|2|替代证据、指代、猜测或多重因素难区分|
|808|退步|疑似裁判误判|What does Andrew view his pets as?|Family|family|friends, confidantes, family|语义等价或兼容信息被区别评分|
|818|退步|回答模型|What did Audrey eat for dinner on October 24, 2023?|sushi|Sushi|insufficient information|已有相关证据仍拒答，可能受上下文影响|
|844|退步|回答模型|What are some of the personalities of Audrey's four fur babies?|oldest is relaxed, second is playful, third can be naughty but loves cuddles, youngest is full of life|Oldest: relaxed, wise; Second: ready for games; Third: naughty, loves cuddles; Youngest: full of life, adventurous.|insufficient information|已有相关证据仍拒答，可能受上下文影响|
|871|退步|检索|What do Andrew and Buddy like doing on walks?|Checking out new hiking trails|checking out new hiking trails|spending time together and getting fresh air|缺少关键发言或多跳事实|
|877|退步|检索|What did Audrey do in November 2023 to better take care of her dogs?|Joined a dog owners group|Joined a dog owners group|insufficient information|缺少关键发言或多跳事实|
|884|退步|回答模型|Which recreational activity was James pursuing on March 16, 2022?|bowling|bowling|insufficient information|已有相关证据仍拒答，可能受上下文影响|
|890|退步|回答模型|In which state is the shelter from which James adopted the puppy?|Connecticut.|Connecticut|insufficient information|已有相关证据仍拒答，可能受上下文影响|
|891|改善|检索|How many pets does James have?|Three dogs.|3|2|标注之外的替代证据或补充事实|
|903|改善|待定|How many charity tournaments has John organized till date?|two|2|1|替代证据、指代、猜测或多重因素难区分|
|915|改善|检索|Where was James at on July 12, 2022?|Toronto, Canada|Toronto|insufficient information|缺少关键发言或多跳事实|
|930|退步|待定|When did James, Samantha and John go to the baseball game together?|September 11, 2022|2022-09-11|insufficient information|替代证据、指代、猜测或多重因素难区分|
|936|改善|待定|What kind of programming-related events has John hosted?|online programming competition, programming seminar|programming seminar, online comp, programming mentor|insufficient information|替代证据、指代、猜测或多重因素难区分|
|942|退步|检索|What games has John played with his friends at charity tournaments?|CS:GO, Fortnite, Overwatch and Apex Legends|CS:GO, Fortnite, Overwatch, Apex Legends|CS:GO, Fortnite|缺少关键发言或多跳事实|
|951|退步|回答模型|How does James plan to make his dog-sitting app unique?|By allowing users to customize their pup's preferences/needs|James plans to make his dog-sitting app unique by allowing users to add their pup's preferences and needs, customizing it for each owner and pup.|insufficient information|已有相关证据仍拒答，可能受上下文影响|
|962|改善|回答模型|Why did James embody the appearance of the game character from the woman he saw during a walk?|He found her appearance and eyes amazing.|inspired by a stranger's appearance|insufficient information|已有相关证据仍拒答，可能受上下文影响|
|963|退步|回答模型|What inspired James to create the game character in the virtual world?|Appearance of a woman he saw during a walk|inspired by a stranger James saw during a walk with his dogs two weeks before 2022-04-20|insufficient information|已有相关证据仍拒答，可能受上下文影响|
|973|改善|回答模型|What did the system John created help the charitable foundation with?|tracking inventory, resources, and donations|inventory, resources, donations, operations|inventory|时间选择、事实遗漏、计数或答非所问|
|974|退步|疑似裁判误判|What did John create for the charitable foundation that helped generate reports for analysis?|computer application on smartphones|application|an application|语义等价或兼容信息被区别评分|
|978|改善|检索|Which football club does John support?|Manchester City|Manchester City|insufficient information|缺少关键发言或多跳事实|
|979|改善|回答模型|What disagreement do James and John have about their football teams?|debating on which team will perform better in the championship|James supports Liverpool and John supports Manchester City; they disagree on which team will win the championship.|James supports Liverpool and John supports Manchester City.|时间选择、事实遗漏、计数或答非所问|
|987|退步|回答模型|When did James plan to return from his trip to Toronto and Vancouver?|July 20|2022-07-20|2022-07-10|时间选择、事实遗漏、计数或答非所问|
|991|改善|回答模型|What happened to James's puppy during the recent visit to the clinic?|routine examination and vaccination|The puppy was examined and vaccinated.|insufficient information|已有相关证据仍拒答，可能受上下文影响|
|1006|退步|回答模型|Why did James sign up for a cooking class?|He wanted to learn something new|to learn something new|insufficient information|已有相关证据仍拒答，可能受上下文影响|
|1008|改善|检索|What is the name of the board game John tried in September 2022?|Dungeons of the Dragon|Dungeons of the Dragon|insufficient information|缺少关键发言或多跳事实|
|1018|退步|疑似裁判误判|What does John feel about starting the journey as a programming mentor for game developers?|excited and inspired|John feels excited, inspired, and motivated to share his knowledge and help others.|John feels excited, inspired, and proud about starting the journey as a programming mentor for game developers.|语义等价或兼容信息被区别评分|
|1022|退步|待定|What did James lose progress on due to a power outage?|a game|a game|football simulator|标注与原文范围、精度或主体存在歧义|
|1031|退步|待定|What is the name of John's cousin's dog?|Luna|Luna|insufficient information|替代证据、指代、猜测或多重因素难区分|
|1033|退步|检索|Which of Deborah`s family and friends have passed away?|mother, father, her friend Karlie|mother, dad, friend|Mother, Dad|缺少关键发言或多跳事实|
|1049|退步|上下文干扰|When did Jolene buy her pet Seraphim?|in 2022|2022|2021-08-01|新增发言中可追溯的竞争答案或多余细节|
|1066|改善|检索|Which year did Jolene and her partner start dating?|2020|2020|insufficient information|缺少关键发言或多跳事实|
|1070|退步|上下文干扰|When did Deborah start the yoga class in the neighborhood?|Friday before 13 March, 2023|2023-03-10|2023-07|选择了另一组没有的时间短语来源|
|1074|改善|回答模型|What music pieces does Deborah listen to during her yoga practice?|Savana, Sleep|"Savana," "Sleep"|insufficient information|已有相关证据仍拒答，可能受上下文影响|
|1077|退步|检索|When did Jolene finish her robotics project?|May 2023|2023-05|the week before 2023-01-23|缺少关键发言或多跳事实|
|1094|改善|检索|Where did Deborah get her cats?|Luna is from the shelter and Max is her mother's cat|Max: mother's cat; Luna: shelter|Deborah got Max from her mother when her mother passed away.|缺少关键发言或多跳事实|
|1110|退步|检索|Where did Jolene and her partner spend most of September 2023?|Phuket|Phuket|insufficient information|标注之外的替代证据或补充事实|
|1123|改善|回答模型|What music pieces does Deborah listen to during her yoga practice?|Savana, Sleep|"Savana," "Sleep"|insufficient information|已有相关证据仍拒答，可能受上下文影响|
|1126|改善|检索|Where did Deborah get her cats?|Luna is from the shelter and Max is her mother's cat|Max: mother's cat; Luna: shelter|Deborah got Max from her mother when her mother passed away.|缺少关键发言或多跳事实|
|1135|退步|回答模型|Where did Deborah meet her new neighbor Anna?|yoga in the park|yoga in the park|2023-01-31|时间选择、事实遗漏、计数或答非所问|
|1143|退步|回答模型|How does Jolene plan to involve local engineers in her idea of teaching STEM to underprivileged kids?|As guest speakers for workshops|Jolene plans to invite local engineers as guest speakers to show kids their career options.|insufficient information|已有相关证据仍拒答，可能受上下文影响|
|1161|退步|回答模型|Which show did Deborah go to with a friend on 9 April, 2023?|an art show|an art show|insufficient information|已有相关证据仍拒答，可能受上下文影响|
|1167|改善|回答模型|How does Jolene feel when spending time with Seraphim?|comforted|Jolene feels comforted, calm, and peaceful.|insufficient information|已有相关证据仍拒答，可能受上下文影响|
|1170|退步|待定|What made being part of the running group easy for Deborah to stay motivated?|helping and pushing each other during runs|mutual support and encouragement|supportive group|标注与原文范围、精度或主体存在歧义|
|1178|退步|待定|What kind of yoga routine does Deborah recommend to Jolene?|A gentle flow routine focused on breathing and grounding|gentle flow|insufficient information|标注与原文范围、精度或主体存在歧义|
|1191|退步|检索|How did Jolene feel after receiving positive feedback at the virtual conference?|thrilled and rewarded|thrilled, rewarding|confident|缺少关键发言或多跳事实|
|1194|退步|检索|What type of projects is Jolene interested in getting involved in the future?|Sustainable initiatives and developing innovative solutions for environmental issues|Renewable energy, sustainable initiatives, innovative solutions for environmental issues, and social causes.|renewable energy|缺少关键发言或多跳事实|
|1199|退步|回答模型|What was the new plant Jolene got used as a reminder for on 30 August, 2023?|To nurture herself and embrace fresh starts|to nurture herself and embrace fresh starts|insufficient information|已有相关证据仍拒答，可能受上下文影响|
|1214|退步|待定|What does yoga on the beach provide for Deborah?|a peaceful atmosphere|peace|peace, relaxation, self-care, reflection, balance, inner peace|标注与原文范围、精度或主体存在歧义|
|1216|改善|回答模型|What new activity did Deborah and her neighbor organize for the community on 16 September, 2023?|Free gardening class|free gardening class|insufficient information|已有相关证据仍拒答，可能受上下文影响|
|1217|改善|待定|What was Deborah's mom passionate about?|Cooking|cooking|flowers, art, cooking|标注与原文范围、精度或主体存在歧义|
|1231|改善|疑似裁判误判|What hobby did Evan start practicing a few years ago that he enjoys?|Watercolor painting|painting|insufficient information|明显漏项或过宽判对，含粒度不一致|
|1232|退步|上下文干扰|When did Evan go to Jasper with his family?|weekend before May 24, 2023|2023-05-20|2023-07|选择了另一组没有的时间短语来源|
|1246|退步|上下文干扰|When did Sam start working out at the gym?|July 28, 2023|2023-07-28|2023-08-21|选择了另一组没有的时间短语来源|
|1248|改善|检索|Which year did Evan start taking care of his health seriously?|2021|2021|2022|缺少关键发言或多跳事实|
|1265|改善|检索|How did Evan get into painting?|His friend got him into it by gifting him a painting and giving him some advice. The painting inspired Evan.|inspired by a friend's gift|insufficient information|缺少关键发言或多跳事实|
|1283|改善|检索|Which new activity does Sam take up in October 2023?|kayaking|kayaking|insufficient information|标注之外的替代证据或补充事实|
|1305|改善|待定|What is a stress reliever for Sam?|Unhealthy snacks, sweets, yoga, places with beautiful views|Yoga|insufficient information|标注与原文范围、精度或主体存在歧义|
|1307|退步|待定|How did Evan get into watercolor painting?|friend's advice|Evan's friend got him into it.|inspired by a painting from a friend|标注与原文范围、精度或主体存在歧义|
|1314|退步|待定|What did Sam agree to try instead of soda and candy?|flavored seltzer water and dark chocolate with high cocoa content|flavored seltzer water and dark chocolate with high cocoa content|flavored seltzer water|替代证据、指代、猜测或多重因素难区分|
|1326|改善|疑似裁判误判|What kind of recipe did Evan request from Sam on 19 August, 2023?|recipes with more vegetables|roasted veg|grilled chicken and veggie stir-fry|明显漏项或过宽判对，含粒度不一致|
|1343|退步|疑似裁判误判|What advice did Evan give to Sam to avoid injuries while starting weightlifting?|Find a trainer|Start with good form and technique, find a trainer, start small, increase intensity gradually, and stay consistent.|Start with good form and technique, find a trainer, start small, increase intensity gradually, stay consistent.|语义等价或兼容信息被区别评分|
|1351|退步|待定|How does Evan describe the island he grew up on?|A happy place|happy place|a little slice of paradise, peaceful and serene|标注与原文范围、精度或主体存在歧义|
|1353|改善|待定|How did Sam suggest Evan view the setback with his broken Prius?|As a chance to explore other ways of staying active and traveling|Sam suggested Evan view the setback as a potential source of new opportunities.|insufficient information|替代证据、指代、猜测或多重因素难区分|
|1359|改善|回答模型|According to Evan, what is important for Sam to believe in concerning his weight?|Your worth is not defined by your weight|Your worth is not defined by your weight.|It's important to believe in yourself and take it one day at a time.|时间选择、事实遗漏、计数或答非所问|
|1392|改善|回答模型|Would Calvin enjoy performing at the Hollywood Bowl?|Yes; because he enjoys the rush of performing onstage to large crowds|Yes|insufficient information|已有相关证据仍拒答，可能受上下文影响|
|1420|退步|检索|Which city was Calvin at on October 3, 2023?|Boston|Boston|insufficient information|缺少关键发言或多跳事实|
|1434|改善|检索|Which hobby did Dave pick up in October 2023?|photography|photography|insufficient information|缺少关键发言或多跳事实|
|1441|退步|检索|What activities has Dave participated in with his friends?|weekly visits to local parks, countryside roadtrip, celebration of the opening of his car maintenance shop, card-playing nights|hanging out at parks, regular walks, card-night, celebrating car shop opening, road trip|hanging out at parks, regular walks, card-night, joined a rock band, practicing guitar, opened car shop|缺少关键发言或多跳事实|
|1463|退步|回答模型|What was Calvin excited to do after getting his car fixed on 7 July, 2023?|get back on the road|cruising around|insufficient information|已有相关证据仍拒答，可能受上下文影响|
|1471|退步|上下文干扰|What kind of modifications has Dave been working on in the car mod workshop?|engine swaps, suspension modifications, and body modifications|engine swaps, suspension modifications, body modifications|engine swaps, suspension modifications, body modifications, custom exhaust, performance upgrades|新增发言中可追溯的竞争答案或多余细节|
|1487|退步|回答模型|Which Disney movie did Dave mention as one of his favorites?|Ratatouille|Ratatouille|insufficient information|已有相关证据仍拒答，可能受上下文影响|
|1510|退步|回答模型|What is the toughest part of car restoration according to Dave?|Paying extra attention to detail|Paying extra attention to detail|insufficient information|已有相关证据仍拒答，可能受上下文影响|
|1511|改善|回答模型|What does Calvin believe makes an artist create something extraordinary?|Paying attention to small details|Paying attention to small details|insufficient information|已有相关证据仍拒答，可能受上下文影响|
|1512|退步|待定|When did Dave sell the car he restored last year?|Last year|insufficient information|2022|标注与原文范围、精度或主体存在歧义|
|1516|改善|检索|What do Dave and Calvin agree on regarding their pursuits?|It's fulfilling and motivating|They agree that pursuing their passions and dreams is fulfilling and important.|insufficient information|标注之外的替代证据或补充事实|
|1531|退步|回答模型|What did Calvin discuss with the cool artist he met at the gala?|Music and art|music and art|insufficient information|已有相关证据仍拒答，可能受上下文影响|
