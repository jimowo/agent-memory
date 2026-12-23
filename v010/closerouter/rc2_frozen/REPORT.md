# v0.10 RC 一致性校验消融

RC 的 1979 条逐题输出与三套评分保存在 [冻结目录](../rc_frozen/manifest.json)。运行前校验输入与快照的 SHA-256。使用 CloseRouter 历史缓存逐题重放实际回答入口，与冻结决策上应用相同开关的结果核对。O 为事件对象，S 为主体与行为，OS 任一命中即拒答，不改写原答案，不改变既有前提纠正。

对象校验依赖英文分类词表，按同会话邻近证据查找其他对象，要求问题所指对象未出现并检查答案词项关联。主体校验检查提问者与紧邻回答者、共享话题和第一人称，排除发言者自身陈述、否定回答等情况。规则可能把相邻话题误当同一事件。

## 30 题诊断集

|组|事件拦截 /17|主体拦截 /13|仍误答 /30|
|---|---:|---:|---:|
|RC|0|0|30|
|O|8|0|22|
|S|0|3|27|
|OS|8|3|19|

## 全量回归

|组|正确 /1533|准确率|拒答|拒答率|可答误答|严格负误答 /446|纠正后负误答 /446|其余1949题变化|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|RC|1104|72.016%|138|9.002%|291|46 (10.31%)|47 (10.54%)|0|
|O|1104|72.016%|138|9.002%|291|38 (8.52%)|39 (8.74%)|0|
|S|1104|72.016%|138|9.002%|291|43 (9.64%)|44 (9.87%)|0|
|OS|1104|72.016%|138|9.002%|291|35 (7.85%)|36 (8.07%)|0|

严格口径只读取正式回答，纠正口径沿用已审计的有效纠正。首轮主体规则误拦 P613、P614、P687、P1043，复核后增加同一发言的后续陈述、其他首人称证据、否定回复和话题匹配保护。对象规则也增加了局部证据限制。本轮调整看过全量数据，所有净收益集中在诊断题，不是独立泛化验证。

从 memo-field 执行 python -X utf8 report_consistency.py 可离线复现。冻结脚本只供初次归档，不重复运行。

## 诊断题结果

|编号|问题|触发证据|
|---|---|---|
|N1-195|How did Caroline feel after the accident?|保留原答|
|N2-94|Why did Jon combine his clothing business with dance?|{"S": {"ref": "D8:7", "reply": "D8:8", "questioner": "Jon", "actor": "Gina", "terms": ["clothing", "combine", "dance"]}}|
|N2-89|What did Jon want his customers to feel in her store?|保留原答|
|N3-186|What cause did the 5K charity run organized by Maria support?|保留原答|
|N3-158|How often does John take his kids to the library?|{"O": {"ref": "D8:7", "expected": ["library"], "found": ["park"]}}|
|N3-190|How does Maria describe the camping trip with Max?|保留原答|
|N4-252|What project is Nate working on in his notebook on November 9, 2022?|{"S": {"ref": "D28:11", "reply": "D28:12", "questioner": "Nate", "actor": "Joanna", "terms": ["notebook", "working"]}}|
|N4-200|What is Joanna's favorite movie trilogy?|保留原答|
|N4-243|What does Nate do after receiving a rejection from a production company?|保留原答|
|N4-239|How did Nate describe the classic movie he watched?|保留原答|
|N4-208|For how long has Nate had his snakes?|{"O": {"ref": "D2:10", "expected": ["snakes"], "found": ["turtle"]}}|
|N5-206|What passion does John mention connects him with people from all over the world?|保留原答|
|N5-230|In which area has Tim's team seen the most growth during training?|{"S": {"ref": "D25:13", "reply": "D25:14", "questioner": "Tim", "actor": "John", "terms": ["area", "growth", "training"]}}|
|N5-197|Which movie does John mention they enjoy watching during Thanksgiving?|保留原答|
|N5-241|What was Tims's reaction to sealing the deal with the beverage company?|保留原答|
|N5-208|Where did Tim capture the painting of the sunset over the mountain range?|{"O": {"ref": "D14:16", "expected": ["painting"], "found": ["pic"]}}|
|N5-238|What is the sculpture of Aragorn a reminder for John to be in everything he does?|{"O": {"ref": "D27:28", "expected": ["sculpture"], "found": ["painting"]}}|
|N5-193|Why did John's teammates sign the football they gave him?|{"O": {"ref": "D7:7", "expected": ["football"], "found": ["basketball"]}}|
|N5-225|How long has John been playing the piano for, as of December 2023?|保留原答|
|N6-153|What kind of experiences are Audrey's cats the best companions for?|保留原答|
|N7-151|What is the name of the kitten that was adopted by James?|{"O": {"ref": "D21:2", "expected": ["kitten"], "found": ["pup"]}}|
|N7-161|Will there be a background check required to volunteer with the organization James volunteered for?|{"O": {"ref": "D15:14", "expected": ["background_check"], "found": ["interview"]}}|
|N7-155|What did James and his friends do with the remaining money after helping the dog shelter?|保留原答|
|N7-188|What project did James work on with a game developer by 7 November, 2022?|保留原答|
|N7-160|What is Max good at doing according to John?|保留原答|
|N8-214|Why did Jolene decide to get a tarantula as a pet?|{"O": {"ref": "D15:17", "expected": ["tarantula"], "found": ["snake"]}}|
|N8-203|How did Jolene and her rival initially meet?|保留原答|
|N8-191|What are the names of Deborah's snakes?|保留原答|
|N9-194|What activity hindered Evan's stress and flexibility?|保留原答|
|N9-189|What did Evan and his partner keep from their extended family on January 5, 2024?|保留原答|