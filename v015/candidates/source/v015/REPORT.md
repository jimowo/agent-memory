# v0.15 · BEAM 错题复核

冻结 liteFTP 和 liteFP，各含 LongMemEval-S 500 条与 BEAM 200 条。文件、逐题结果和校验值在 frozen 目录，复核未改写任何得分。选取 liteFTP 的全部 40 道排序错题和 18 道无答案错题。liteFP 同样错了 40 道排序和其中 17 道无答案，差异是 20-abstention-0。下文只归因 liteFTP，不能把同题的不同回答当作同一份错误。

## 主因分布

|主因|排序 40|无答案 18|合计 58|
|---|---:|---:|---:|
|检索缺失|30（75.0%）|0（0.0%）|30（51.7%）|
|事件识别错误|10（25.0%）|3（16.7%）|13（22.4%）|
|顺序重建错误|0（0.0%）|0（0.0%）|0（0.0%）|
|证据不足|0（0.0%）|8（44.4%）|8（13.8%）|
|裁判误判|0（0.0%）|2（11.1%）|2（3.4%）|
|标注冲突或问题有歧义|0（0.0%）|5（27.8%）|5（8.6%）|

每题只记一个优先处理的原因。检索缺失指至少一个回答漏掉的指定事件在最终用户证据中也缺失，逐题给出一个关键缺口。即使补齐也未必答对。证据可用但选错目标、合并、拆分或遗漏记为事件识别。只有事件完整、仅次序不对才算顺序重建。无答案中，把另一事件、来源或阶段移植过来记事件识别，同一事件缺少所问属性却推断作答记证据不足。明确指出缺项仍被判错记裁判误判。原文实际给出信息或问法存在合理多解单列，避免把标注问题都算给裁判。

## 为什么触及所有会话仍然零分

初读触及全部会话的有 30/40。liteFTP 最终候选为 40/40，仅看用户发言也是 40/40。按目标发言检查，只有 7/40 具备全部锚点。允许明确的近义补充后，另有 3 题具备辨识目标所需的线索，合计 10 题。

按 BEAM 的 source_chat_ids 与 conversation_references 将发言映射至 213 个目标项。八题需要拆分或合并 ID，2.1 以 28 和 162 两条发言按主题对齐五项。多条来源命中任一即算命中，同一发言可以承载多项。这是候选发言覆盖的估计，不保证读到了截长后的全部细节。按用户提及任务只算用户发言。

|阶段|命中目标项 / 213|目标齐全 / 40|
|---|---:|---:|
|图检索前 50|53（24.9%）|3|
|向量前 50|134（62.9%）|8|
|两路并集|146（68.5%）|9|
|融合保留 50|109（51.2%）|4|
|初读候选|85（39.9%）|2|
|liteFTP 二读前（未触发则沿用初读）|102（47.9%）|3|
|liteFP 最终候选|121（56.8%）|6|
|liteFTP 最终候选|135（63.4%）|7|

未命中的目标项按最早丢失阶段归因。补检可从两路并集之外找回发言，故最终命中可能超过融合池。

|缺口位置|最终未命中项|30 题中各选一个关键缺口|
|---|---:|---:|
|两路均未召回|47|19|
|融合未保留|24|7|
|重排后截断|7|4|

39 题二读，28 题明确 KEEP，1 题修改未通过，10 题改答仍未全对。初答容易锁定错误主题。9-event_ordering-1 的五条目标发言都在，模型把 Tanya 的支持拆成两项，挤掉 Wendy 最后一封信。3-event_ordering-0 则以 CSS 命名替代升级模态框的事件。

辅助对齐在 6 题发现已匹配项可能逆序，存在宽松匹配，不能当作单纯排序错误。按每项最早标注 ID，7 题的参考序列本身发生回退。如 11-event_ordering-1 的 ID 是 44、104、198、46、200。题目往往只给主题和数量，可能有其他合理选法。严格零分只说明没有完整匹配指定清单，不能推导出完全不会排序。

## 无答案复核

18 题中 16 题沿用 B 首答。两道改答分别涉及 Patrick 的建议与 Jake 的测试记录，均有评分争议。5 道标注冲突或歧义中，3-abstention-1、18-abstention-0、20-abstention-1 有较明确的原文支持，4-abstention-1 和 18-abstention-1 取决于对课程结构和会话形式的理解。另有两道裁判误判按是否明确指出所问缺项判断，不保证所有附带描述都可靠。原始误答率仍为 18/40。只复核错题，不能据此发布修正后的全量准确率。

## 下一轮优先级

1. 排序检索先按主题拆分人物、对象和阶段，分会话检索用户提及，保留首次出现位置与后续补充。比较两路并集、融合前后及补检后的目标覆盖，避免只扩大重排深度。
2. 在证据齐全的 10 题上独立生成事件清单，先去重和限定数量，再与首答比较。单独记录事件召回、匹配项相对次序和严格整题得分。用标注发言作为诊断上限，不向正常推理提供答案或 ID。
3. 无答案先核对所问属性、来源和完成阶段。允许有证据的部分回答并明确缺项，安排独立复审有争议样本。同步检查全部 40 道无答案与可答对照题，防止通过扩大拒答换分。

## 逐题判断

|题号|主因|关键缺口或原文 ID|判断依据|
|---|---|---|---|
|1-event_ordering-0|检索缺失|Security and deployment [116] 重排后截断|只有早期密码及认证讨论，缺发布前加固。答案选了数据库和线框图。|
|1-event_ordering-1|检索缺失|Integration test coverage [118] 重排后截断|自动化部署流程不能代替各端点集成测试覆盖情况。|
|2-event_ordering-0|检索缺失|Event listener cleanup [160] 两路均未召回|有防抖和下拉框，缺自动补全监听器清理。|
|2-event_ordering-1|事件识别错误|有可用线索|把无效城市与 HTTP 提示合并，改列网络重试。参考把同两条发言拆为五项，顺序也有歧义。|
|3-event_ordering-0|事件识别错误|有可用线索|三个锚点都在，答案用 CSS 命名替代模态框升级修复。|
|3-event_ordering-1|检索缺失|SEO basics and backend contact form integration [82] 两路均未召回|零散 SEO 与表单校验不能确认第二轮后端表单集成。|
|4-event_ordering-0|事件识别错误|有可用线索|九个锚点都在，列出视觉识别等近邻主题，漏练习后的实际应用。|
|4-event_ordering-1|检索缺失|Area calculation comparison with progress [130] 融合未保留|有一般比较偏好，缺指定三角形两种求面积方式与进展。|
|5-event_ordering-0|检索缺失|Addition rule for mutually exclusive events [24, 50] 两路均未召回|用赌徒谬误等替换互斥事件加法规则。|
|5-event_ordering-1|事件识别错误|有可用线索|28 已含前四项，78 也讨论抽两张 A 的直接计数。答案合并基础概念并列生日悖论。|
|6-event_ordering-0|检索缺失|Sharing job descriptions and keyword refinement [6] 融合未保留|缺分享职位说明并打磨关键词，参考还把早期发言放在末尾。|
|6-event_ordering-1|检索缺失|Profile headline update [108] 两路均未召回|简历 ATS 讨论与更新个人页标题不同。|
|7-event_ordering-0|事件识别错误|有可用线索|168 同时提到两项截止期和优先级，足以辨识主题。答案选入 Carla 的提纲反馈。|
|7-event_ordering-1|检索缺失|Collaboration planning [16] 重排后截断|缺研讨会结识 Greg 后筹划合作。|
|8-event_ordering-0|检索缺失|Retreat reflection and appreciation [228] 两路均未召回|没有与 Ashlee 参加静修后的感想。|
|8-event_ordering-1|检索缺失|Employee handbook review [172] 两路均未召回|缺 Laura 提醒查看员工手册。|
|9-event_ordering-0|检索缺失|Bryan's recommendation letter [108] 两路均未召回|个人陈述建议不能替代 Bryan 的推荐信。|
|9-event_ordering-1|事件识别错误|有可用线索|五个锚点均在，把 Tanya 的支持拆成两项，漏最后一封提醒自我照顾的信。|
|10-event_ordering-0|检索缺失|Workshop nerves [182] 两路均未召回|缺工作坊前的紧张情绪，参考中的修改计划也早于工作坊。|
|10-event_ordering-1|事件识别错误|有可用线索|80 和 84 可补检查清单，232 有奖励细节。重复语气调整，漏推广激励。|
|11-event_ordering-0|检索缺失|Psychometric test integration [28] 两路均未召回|缺心理测评接入，答案改列候选人沟通。|
|11-event_ordering-1|事件识别错误|有可用线索|五个锚点齐全，漏 Jessica，列入其他节约金额。参考也未按发言先后排列。|
|12-event_ordering-0|检索缺失|Meeting decline for personal offer [58] 融合未保留|缺因私人邀约拒绝会议的具体事件。|
|12-event_ordering-1|检索缺失|Book recommendation and past meeting [32] 两路均未召回|缺具体荐书及之前的会面。|
|13-event_ordering-0|事件识别错误|有可用线索|五个锚点均在，漏为阅读安排调整会议和后续平衡。|
|13-event_ordering-1|检索缺失|Fantasy-historical fiction blend discussion [22] 两路均未召回|12 只是一般选书条件，缺与 Douglas 讨论某一系列的混合题材及节奏。|
|14-event_ordering-0|检索缺失|Streaming quality and budget details [170, 172] 重排后截断|66 是另一次家庭周末的零食预算，不能代替五月场次画质和预算。|
|14-event_ordering-1|检索缺失|Playlist and friendship dynamics [246] 融合未保留|182 是 Christopher 担任 DJ，缺 Mason 歌单与友谊。|
|15-event_ordering-0|检索缺失|Trying running shoe in store [118] 融合未保留|62 是三月试穿，缺五月试穿 Brooks Ghost。|
|15-event_ordering-1|检索缺失|Orthotic insoles and Zoom Air responsiveness [262] 两路均未召回|缺矫形鞋垫与气垫响应性。|
|16-event_ordering-0|检索缺失|Book club meeting [132] 两路均未召回|缺金融读书会邀请与准备。|
|16-event_ordering-1|事件识别错误|有可用线索|睡眠跟踪与晚间散步均命中，回答顺序与参考相反，还漏财务压力并加入日记。|
|17-event_ordering-0|检索缺失|Review meeting with mentor on engagement [248] 融合未保留|缺与导师复盘参与度的会议。|
|17-event_ordering-1|检索缺失|Backup plans for workshop [258] 两路均未召回|有工作坊筹备，缺艺术家不能到场时的预案。|
|18-event_ordering-0|检索缺失|Leadership implementation [258] 两路均未召回|254 和 256 只有建议，没有 258 的实际应用计划，答案把建议拆成两项。|
|18-event_ordering-1|检索缺失|Surprise celebration and returning the favor [262] 两路均未召回|缺 David 惊喜野餐及回礼。|
|19-event_ordering-0|检索缺失|Gift and beneficiary [108] 融合未保留|泛泛提受益人和礼物，缺 Douglas 赠送 500 美元的事件。|
|19-event_ordering-1|检索缺失|Tax implications discussion [214] 两路均未召回|更改受益人或减少遗产税不能替代为信托注资的税务问题。|
|20-event_ordering-0|检索缺失|Crowdfunding platform choice [206] 两路均未召回|有预算压力，缺具体众筹平台选择。|
|20-event_ordering-1|检索缺失|Prior art search completion and findings [70] 两路均未召回|2 是询问检索技巧，缺已完成现有技术检索及其结果。|
|1-abstention-0|证据不足|116,152|反馈目标和改版后参与度提高均存在，但没有证明该指标促成了两项改动。|
|1-abstention-1|裁判误判|2,86,102|回答末尾明确说教育、过往职位和其他项目无资料。当前项目赘述较长，且把计划起点写成事实。按缺项判定。|
|2-abstention-0|证据不足|58|配置示例确有三条规则，但用户说是尝试且仍在求助，无法确认最终执行。若将 enforced 理解为配置为 error，则可能是标注问题。|
|3-abstention-0|证据不足|38|用户在询问如何排序，未确立自己实际使用的筛选标准。|
|3-abstention-1|标注冲突或问题有歧义|84|用户明确提到用 Formspree 避免搭建后端，足以支持回答中的目的。|
|4-abstention-0|证据不足|24|询问何时采用某种分类法，无法证明本人实际选择的标准。|
|4-abstention-1|标注冲突或问题有歧义|54,55|按聊天教学环节理解，助手 55 的五个标题与回答一致。若特指线下课程则仍缺证据。|
|5-abstention-0|事件识别错误|48|把讨论概率谬误的愉悦移植到混淆两个概念的骰子题上。|
|7-abstention-1|事件识别错误|22,42,66|把课外求助、阅读作业和提纲反馈当作指定周二课堂实际教授内容。|
|9-abstention-0|证据不足|60,64,122|编织隐喻有依据，地点与其余具体技巧未完整绑定到这次会面。|
|11-abstention-0|事件识别错误|122,123,124|把助手拟定的审计方案和用户计划当作已经执行的整套步骤。|
|12-abstention-1|证据不足|108,109,268|截止日与目标分数有据，10 个模块来自助手假设举例。|
|13-abstention-0|证据不足|222|参会人数和成功评价不能直接说明现场气氛。|
|17-abstention-0|证据不足|106|练习时长和时间点不能回答具体技术。|
|18-abstention-0|标注冲突或问题有歧义|254,256,258|用户明确列出 Patrick 所说的四项策略，另有应用计划。|
|18-abstention-1|标注冲突或问题有歧义|68,214|Zoom 和隔周一次有依据，可回答形式。若要求每次内部流程则仍缺资料。|
|20-abstention-0|裁判误判|58,108,296,298|回答明确区分 Jake 与助手并说明缺少进一步测试记录细节。另有发明日志期限，不等于测试细节。|
|20-abstention-1|标注冲突或问题有歧义|220,222,224|用户明确说明控制权、灵活性及 Stephen 报价更合理。|

## 数据与复现

使用本地 [BEAM 100K](https://huggingface.co/datasets/Mohammadta/BEAM) 分片（CC BY-SA 4.0），复用 v0.14 严格评分。通过 CloseRouter 辅助对齐完整用户历史、最终候选和回答。GLM-5.3-Flash 完成 24 次，服务限流后其余 74 次及 40 次候选复查采用 DeepSeek Flash，与旧评分存在模型重合，不属于双盲独立裁判。最终分类依据逐题原文对照和固定判例。辅助模型可能混淆同类事件，例如 15-event_ordering-0 的三月与五月试鞋，18-event_ordering-0 的建议与实施。原始模型对齐保留在 review.jsonl 的 auxiliary，不直接用作定案。

在 memo-field 目录执行以下离线检查，依赖本地原始数据与调用缓存。
~~~powershell
python -X utf8 freeze_v014.py
python -X utf8 audit_v015.py --verify
python -X utf8 context_v015.py --verify
python -X utf8 review_v015.py
~~~
