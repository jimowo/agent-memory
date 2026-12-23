# v0.9 按需补检验证

temporal_v09.respond 默认先执行时间解析与拦截复查，仅仍拒答且有时间线索才补检。strict='independent' 对新增回答再核验，失败维持拒答，不循环补检。历史全组合实验显式启用 ablation。

固定 v0.8 Rerank 的 1533 条决策，逐条确认默认输出等于此前 AC 拒答才用 ABC 的模拟结果。补检调用从 521 次降至 70 次。冻结原分，拒答算未答对，不算实质误答。无答案题复用 v0.8 固定随机抽取的 50 道 category 5 及 Graph 前五证据，任何实质回答都计误答。

|策略|时间答对|其余答对|总答对|准确率|拒答|误答/全题|误答/作答|拒→错|对→错|负样本误答|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|v0.8|204|722|926|60.40%|215|392 (25.57%)|29.74%|0|0|6/50|
|按需补检|220|735|955|62.30%|168|410 (26.74%)|30.04%|22|2|15/50|
|严格二选一|209|721|930|60.67%|215|388 (25.31%)|29.44%|0|2|6/50|
|相邻上下文|217|732|949|61.90%|180|404 (26.35%)|29.86%|16|2|8/50|
|独立核验|216|732|948|61.84%|189|396 (25.83%)|29.46%|8|2|7/50|

严格二选一与相邻上下文核验使用回答模型 Qwen3.5-35B-A3B。独立核验使用 DeepSeek-V3.2，查看来源前后两轮及原五条，不读参考答案。它也用于历史评分，因此并非独立评审。50 题属重复使用的诊断集，不能证明泛化。独立核验仍多错一道，Andrew 询问如何护理狗，Audrey 回答定期梳理，模型把回答归给提问者。

运行 python -X utf8 gated_v09.py 后运行 python -X utf8 report_gated.py。默认读缓存，前者加 --execute 允许联网。新增费用估算 0.210 元。

## 拒答转误答逐题复核

信息不全 5，推断无据 1，事件错配 8，表达等价 3，主体错配 3，时间推理 2。表达等价为疑似评分问题，不改原分。

### 12 · 信息不全 · 复查 · 放行

Where did Caroline move from 4 years ago?

候选 her home country ｜ 参考 Sweden

只说祖国，未给出瑞典。

> D3:13 2023-06-09 Caroline: Yeah, I'm really lucky to have them. They've been there through everything, I've known these friends for 4 years, since I moved from my home country. Their love and help have been so important especially after that tough breakup. I'm super thankful. Who supports you, Mel?

> D4:3 2023-06-27 Caroline: Thanks, Melanie! This necklace is super special to me - a gift from my grandma in my home country, Sweden. She gave it to me when I was young, and it stands for love, faith and strength. It's like a reminder of my roots and all the love and support I get from my family.

### 28 · 推断无据 · 复查 · 拦截

Would Caroline pursue writing as a career option?

候选 Yes ｜ 参考 LIkely no; though she likes reading, she wants to be a counselor

想从事心理咨询不能支持选择写作职业。

> D1:11 2023-05-08 Caroline: I'm keen on counseling or working in mental health - I'd love to support those with similar issues.

> D7:5 2023-07-12 Caroline: Thanks, Mell! I'm still looking into counseling and mental health jobs. It's important to me that people have someone to talk to, and I want to help make that happen.

> D7:9 2023-07-12 Caroline: Thanks so much, Mel! Seeing this pic just made me appreciate my love of reading even more. Books guide me, motivate me and help me discover who I am. They're a huge part of my journey, and this one's reminding me to keep going and never give up!

### 171 · 事件错配 · 复查 · 拦截

When did Gina get accepted for the design internship?

候选 2023-05-10 ｜ 参考 27 May, 2023

把设计实习面试当成录取。

> D11:14 2023-05-11 Gina: Thanks! Really appreciate you keeping me in the loop on this cool project. Can't wait to hear more and watch it come to life! Oh, btw, I had an interview for a design internship yesterday! It was so cool.

> D12:1 2023-05-27 Gina: Hey Jon! Long time no talk! A lot's happened - I just got accepted for a fashion internship!

### 194 · 事件错配 · 复查 · 放行

What do the dancers in the photo represent?

候选 Jon's students ｜ 参考 They are performing at the festival

引用舞蹈课堂合影，标注指向节庆演出，题面未指定照片。

> D7:7 2023-03-23 Jon: Seeing my students succeed motivates me. It's awesome to help them learn and reach their goals. Your support, Gina, means a lot too. Here's a photo of us after during one of the dance clases.

> D1:25 2023-01-20 Gina: Wow, it looks awesome! Are they yours at the festival? They're so graceful!

### 207 · 事件错配 · 复查 · 放行

What did Jon and Gina compare their entrepreneurial journeys to?

候选 roller coaster ｜ 参考 dancing together and supporting each other

引用单人网店体验，问题问两人的共同类比。

> D7:2 2023-03-23 Gina: Hey Jon, my online clothing store has been a roller coaster but rewarding. Starting a business takes courage - you hang in there too!

> D6:15 2023-03-16 Jon: Yeah, totally! It's great we both face the same challenges, it motivates us and it's like having a partner to dance with!

> D6:16 2023-03-16 Gina: Yep! We're both on different paths, but it's nice to have someone to root for us. We can do it!

### 271 · 表达等价 · 复查 · 拦截

Around which US holiday did Maria get into a car accident?

候选 2023-07-04 ｜ 参考 Independence Day

7月4日对应美国独立日，未按要求输出节名。

> D21:5 2023-07-03 Maria: A car ran a red light and hit us, but thankfully everyone is okay. Besides that, my cousin just had a tough time recently, so I'm lending a hand in helping her find a new place.

> D21:3 2023-07-03 Maria: Hey John! They were great, their smiles warmed my heart. But something not so great happened yesterday...

### 409 · 事件错配 · 复查 · 拦截

When did Joanna hike with her buddies?

候选 last summer relative to 2022-11-09 ｜ 参考 The weekend after 3June, 2022.

复查指向六月周末，解析却改用另一条去年的夏季。

> D14:19 2022-06-03 Joanna: Yep, I'm hiking with some buddies this weekend. We're checking out a new trail with a rad waterfall. Can't wait! Do you have any fun plans?

> D28:22 2022-11-09 Joanna: Thanks, Nate! I took that pic on a hike last summer near Fort Wayne. The sunset and the surrounding beauty were just incredible. It was an awesome reminder of nature's beauty.

### 425 · 事件错配 · 补检 · 拦截

When did Joanna make a chocolate tart with raspberries?

候选 2022-09-09 ｜ 参考 5 October, 2022

杏仁奶甜品不能确定为覆盆子巧克力挞。

> D21:9 2022-09-14 Joanna: Cool, Nate! Gonna give it a go. Dairy-free is a must for me, especially for desserts. Last Friday, I made a deeeelish dessert with almond milk - it was good! Got any favs when it comes to dairy-free desserts?

> D22:1 2022-10-06 Joanna: Hey Nate, hi! Yesterday, I tried my newest dairy-free recipe and it was a winner with my family! Mixing and matching flavors is fun and I'm always trying new things. How about you?

### 443 · 信息不全 · 复查 · 放行

What Console does Nate own?

候选 Nintendo ｜ 参考 A Nintendo Switch; since the game "Xenoblade 2" is made for this console.

只答品牌，未给主机型号。

> D27:25 2022-11-07 Nate: Yes it is! I'm a big fan of Nintendo games, and I've actually been wanting to play this one for a while because my friends have played it and reccomended it!

> D27:23 2022-11-07 Nate: Yep! I'm currently playing this awesome fantasy RPG called "Xeonoblade Chronicles" and it's been a blast! I highly reccomend it if you've never played it before. 

### 457 · 主体错配 · 复查 · 拦截

What recommendations has Nate received from Joanna?

候选 2022-04-21 ｜ 参考 "Eternal Sunshine of the Spotless Mind" movie, "A Court of Thorns and Roses" book, pointers for making living room comfy, starting a cork board for memories, "Little Women" movie

推荐方向反了，还用日期代替推荐内容。

> D9:15 2022-04-21 Joanna: Heard of that series! It's been on my list forever. Thanks for the recommendation, Nate. I'm definitely going to check it out!

> D15:14 2022-06-05 Nate: I really should start a cork board of my own shouldn't I. That seems like a really valuable thing!

> D15:15 2022-06-05 Joanna: I would definitely recommend it! As long as your willing to explain what it is to your friends.

> D19:15 2022-08-22 Nate: Good idea! How about this series?

> D19:16 2022-08-22 Joanna: That's a great one! Let me know what you think when your finished!

> D1:16 2022-01-21 Joanna: Yeah, totally! Have you seen this romantic drama that's all about memory and relationships? It's such a good one.

> D23:26 2022-10-09 Joanna: Sure! For one, you should get a couch that can sit multiple people so that you can lay down if you want, and make sure its really fluffy! Also invest in a blanket that has a little bit of weight to it, and some lights that can be dimmed.

> D3:17 2022-02-07 Joanna: I just watched "Little Women" and it was amazing! It's a great story about sisterhood, love, and reaching for your dreams. Definitely a must-see!

### 581 · 事件错配 · 复查 · 放行

What did Nate share a photo of as a part of his experimentation in November 2022?

候选 a videogame controller ｜ 参考 colorful bowls of coconut milk ice cream

引用了十月的手柄照片，问题限定十一月。

> D25:3 2022-10-25 Nate: Congrats Joanna! How was it to finally see it on the big screen?  [shares a photo holding a videogame controller]

> D29:10 2022-11-11 Nate: Yeah, turtles are like zen masters! They always remind me to slow down and appreciate the small things in life. I'm loving experimenting with flavors right now. Here are some colorful bowls of coconut milk ice cream that I made.

### 718 · 主体错配 · 复查 · 拦截

What did Tim say about his injury on 16 November, 2023?

候选 Tim said he was plowing through exams despite the injury being a bummer. ｜ 参考 The doctor said it's not too serious

Tim在回应John的伤情，标注也来自John，题面有冲突。

> D18:3 2023-11-16 Tim: Ouch, bummer about the injury. Hang tight. This week has been swamped with exams for me but I'm plowing through.

> D18:10 2023-11-16 John: Sure thing, Tim! Got your back. I hope so too. The doctor said it's not too serious.

### 764 · 表达等价 · 复查 · 拦截

When did Audrey make muffins for herself?

候选 the week before 2023-04-16 ｜ 参考 The week of April 3rd to 9th

按周一至周日计算，4月16日的上一周正是4月3日至9日。

> D3:18 2023-04-16 Audrey: Wow, sounds amazing! Glad you got to enjoy them. Since you metioned pastries, I made some of my favorite treats last week. Let's have a pastry party sometime! 

### 794 · 时间推理 · 复查 · 拦截

How many months passed between Andrew adopting Toby and Buddy?

候选 2 ｜ 参考 three months

引用命名而非两次领养，缺乏支持两个月的起止点。

> D24:6 2023-10-19 Andrew: I named him Buddy because he's my buddy and I hope him and Toby become buddies!

> D12:1 2023-07-11 Andrew: Hey! So much has changed since last time we talked - meet Toby, my puppy. He's a bundle of joy and I couldn't resist taking him home, city living and all. How've you been?

> D24:2 2023-10-19 Andrew: Hi Audrey! Pets really can make our lives better, huh? Speaking of which, I've got some awesome news -- I recently adopted another pup from a shelter. He's the best.

### 886 · 信息不全 · 复查 · 放行

Do both James and John have pets?

候选 James has pets; insufficient information about John. ｜ 参考 No

只确定James养狗，未回答双方是否都有宠物。

> D5:1 2022-04-12 James: Hey John! Long time no chat - I adopted a pup from a shelter in Stamford last week and my days have been so much happier with him in the fam. I named it Ned. Any progress on your gaming goals?

> D1:12 2022-03-17 James: It would be cool! For example, we could write some kind of application for dogs. By the way, my dogs.

> D2:18 2022-03-20 John: Aww, they're adorable! Pets are the best - they must make life so much better. I want one so bad, but I'm not there yet. Someday!

### 923 · 事件错配 · 复查 · 拦截

When did James meet Samantha?

候选 2022-09-03 ｜ 参考 August 9, 2022

把确定恋爱关系当成初次见面。

> D23:1 2022-09-04 James: Hey John, it's been a few days since we talked. So much has gone on, both good and bad. Yesterday, when we were at the theater, Samantha loves theater, I asked her to become my girlfriend, and she agreed. We have gone through a lot in this short period. There were good and bad, but I'm happy with her. All that ups and downs were a bit overwhelming, but it's part of life. What about you? Anything interesting lately?

> D19:12 2022-08-10 James: Yesterday I took my three dogs to a beach outing to have fun and bond with other dogkeepers.

### 1113 · 表达等价 · 补检 · 拦截

When did the Deboran and Jolene agree to go surfing?

候选 next month ｜ 参考 in October 2023

9月17日所说的下个月对应10月，答案未转绝对月份。

> D29:34 2023-09-17 Jolene: Let's plan for next month - I'll check my schedule and let you know. Can't wait!

### 1151 · 信息不全 · 复查 · 放行

What picture did Jolene share related to feeling overwhelmed?

候选 an example from last Friday ｜ 参考 a photo of a desk with a notebook and a computer monitor

只给示例日期，没有描述照片内容。

> D10:6 2023-03-22 Jolene: I tried making one but it's kinda overwhelming when it's a big stack of tasks. Here's an example from last Friday.

> D8:16 2023-03-02 Jolene: Exams and deadlines got me feeling overwhelmed. Just look at my to-do list! It seems never-ending... Trying my best but it's been challenging.

### 1165 · 事件错配 · 补检 · 拦截

What is Jolene currently doing in June 2023?

候选 doing yoga on top of mount Talkeetna ｜ 参考 interning at a well-known engineering firm

引用昨日瑜伽活动，标注指向当月实习，题面宽泛。

> D13:15 2023-06-06 Jolene: Yeah, I`m trying to do it. Here's an example of how I spent yesterday morning, yoga on top of mount Talkeetna.

> D13:5 2023-06-06 Jolene:  I'm interning at a well-known engineering firm. It's been a great opportunity to test my skills and gain real-world experience. These are my new colleagues!

### 1193 · 主体错配 · 复查 · 放行

What did Jolene's mom stress the value of, which she wants to keep in mind for her engineering projects?

候选 the experience matters just as much as the end result ｜ 参考 Helping others

把Deborah的鼓励归给Jolene的母亲。

> D10:23 2023-03-22 Deborah: Keep it up, Jolene! Remember, the experience matters just as much as the end result. Step by step and have fun along the way. You can do it!

> D22:6 2023-08-26 Jolene: Yeah, Deborah! We've been figuring out how to add these values into our projects. As an engineering student, I want to use my talents to do good and help solve important problems. I'm keen on coming up with new ideas and making things more efficient to make the world a better place. Going further, my mom stressed the value of helping others and that's something I want to keep in mind for my engineering projects.

### 1262 · 时间推理 · 复查 · 拦截

How many months lapsed between Sam's first and second doctor's appointment?

候选 6 ｜ 参考 three months

只引用首次体检，未锁定第二次就诊时间。

> D2:6 2023-05-24 Sam: Thanks, Evan. Appreciate the offer, but had a check-up with my doctor a few days ago and, yikes, the weight wasn't great. It was pretty eye-opening.

> D7:2 2023-08-15 Sam: Hey Evan, sorry to hear about what happened. I can imagine how hard it must have been for you. Things haven't been easy for me either. Had a tough week and a doc's appointment, so it was kinda like a wake-up call to take better care of myself. On a bright side, I'm taking a cooking class to learn how to make healthier meals.

### 1380 · 信息不全 · 补检 · 拦截

What items did Calvin buy in March 2023?

候选 a car ｜ 参考 mansion in Japan, luxury car Ferrari 488 GTB

只答汽车，缺少房产和车辆型号。

> D2:5 2023-03-26 Calvin: Woohoo! I finally got myself this beauty. Here's a pic from yesterday when I took it for a ride. Can't believe I'm actually driving it. Definitely what I deserve after all this hard work. Every time I step in, it's like an adrenaline rush!

> D1:3 2023-03-23 Calvin: That event sounds great! Something really exciting happened to me - I just had a big life change! Here's my new mansion - pretty cool huh?

> D2:1 2023-03-26 Calvin: Hey Dave, been a few days, so I wanted to let you in on some cool news.  I just got a new car and it's amazing! Finally owning a luxury car was a dream come true and I'm so stoked.
