from time_compare import *
from statistics import mean
d={int(k):v for k,v in json.loads((root/"guard.json").read_bytes()).items()}
# Review of historical asymmetric decisions, indexed by immutable LoCoMo evaluation IDs.
names=dict(D="日期格式与等价表达",A="时间锚点",E="事件匹配",R="检索缺失",M="模型推理或拒答",G="日期粒度与评分",X="答案拦截",U="标注或比较存疑")
notes="""6 U 原文上周六，双方均答5月20日，标注却写周日
13 D 2023年发言中的十年前与2013年等价
31 G 原文上周，月份太宽而单日太窄
44 D 同一生日的英文和ISO写法
48 M last year在输入内，首次和复查均拒答
52 G this week不能锁定单日，另一侧只答月份
73 E 选中旅行之后的放松活动yesterday
161 G just teamed up不能证明具体日，应保持月份
162 G a few years ago被压成确定年份
163 G 上周与参考月份兼容，原文支持周粒度
165 E 同一发言中把下月举办比赛套到正在进行的宣传
171 E 已见录取发言，候选日期却来自更早发言，最后拒答
172 U 目前正在读不代表当天开始读
173 G 双方同日，标注仅到月
179 G 上周落在参考月，区间表达不同
183 G 上周与参考月兼容
185 G 周与月边界有歧义，原文支持上周
186 G 双方同日且原文明确today，标注仅到月
232 M 可见原文明确与母亲做饭，仍拒答
263 X 已推得2013，被拦截
270 R 命中事故描述但缺含yesterday的上文
288 A 直接用发言日期代替last weekend
401 M 原文可见电影名及观看时间，仍拒答
404 G 刚收养只能定位大致月份，两答均无法证明准确日期
408 U 原文two weekends later与参考周末不一致
409 X 已生成周末中的一天被拦截，未保留完整周末
410 R 缺少第三次赛事发言，选到11月赛事；对方只答月份
421 E 国际赛昨天在候选内，却选择另一场比赛的last Saturday
428 G 双方均表达上周，跨月区间与标注有歧义
448 R 未取回11月Valorant决赛
455 R 缺少约定明天见的确认发言
592 X 八月候选被拦截，两者均未精确到月初
626 G 双方同日，标注仅到月
627 R 未取回英国城堡之旅
628 R 缺少英国旅行发言
642 U 12月11日原文说上周五，项目答8日，标注指向无关发言
645 G 夏季丢失，只保留年份
773 G 将月级事件过度精确为发言日
782 M 原文可见伴侣、周末与露营计划，仍拒答
805 R 缺少多次领养证据，无法累计宠物数量
807 R 有宠物名字但缺领养日期的两端
819 M 问时长却只给出起点；另一方同样没有给出时长
887 X 已得2022年2月，核验改为拒答
904 R 缺少赛事组织时间yesterday所在的前一句
912 A day after tomorrow只匹配到tomorrow，少算一天
920 X 已得7月21日，核验改为拒答
921 E 把新工作入职时间当成旧IT工作的开始时间
923 R 缺少认识Samantha的海滩发言
930 X 已得9月11日，核验改为拒答
934 G 几个月前与夏季近似，不能锁定六月
935 R 没有项目开始与完成两端证据
946 U 按7月底到11月初约三个多月，两种近似无法直接裁定
1032 R 缺少年初电气工程项目发言
1034 X 已答几年前，被拦截
1049 E 前五条含购买时间，过滤后仅保留另一条领养叙述，标注对象也存疑
1053 U next Saturday存在两种理解，项目日期符合字面下一周六
1075 R 缺少4月9日的上周骑车证据，对方指定单日也缺依据
1076 X 候选已匹配参考日，核验拒答；同行者身份未明示
1077 R 缺少机器人项目完工的发言，转而匹配另一工程
1078 E 套用了另一项活动持续三年的说法，对方也未回答时长
1083 A day before yesterday只匹配到yesterday，晚算一天
1097 R 缺少巴西旅行，取到另一场泰国旅行
1110 R 前五条不含普吉岛静修，标注证据也指错
1113 R 缺少约定下月冲浪的发言
1227 U 原文只说考虑绘画，不能确认实际开始
1246 E 将新饮食训练计划套到更早的健身房计划
1262 R 缺少第二次就诊的时间端点
1268 U 参考要求落基山脉，对方改答冰原大道
1270 R 取回滑雪发言，但缺少紧邻的D8:26中last month锚点
1281 G 一年前推到月合理，具体日无依据
1286 R 未召回上周末急诊的关键证据
1291 X 复查已答对且主体核验OK，因最初拒答仍被丢弃
1293 R 缺少认识伴侣的起点
1296 G next summer丢失季节，被指定为六月
1299 G 几天前被指定为三天前，对方只到月
1381 A 发言日取代演出周末，原文缺精确锚点
1387 U 同一开店事件有多处时间冲突，对方也只答月份
1410 R 缺少旧金山的时间地点证据
1420 R 缺少波士顿见艺术家的发言
1425 R 取到其他月份车展，漏掉10月场次
1428 A August last year仅解析出去年，丢失月份
1438 R 缺维修起始发言，无法推导完整跨度"""
focus={i for i,r in d.items() if r["mc"] and not r["correct"]}
for line in notes.splitlines():
    i,k,note=line.split(' ',2)
    d[int(i)].update(cause=k,note=note)
assert {i for i,r in d.items() if 'cause' in r}==focus
# Conservative paired screen. Not a replacement gold standard.
uncertain={6,31,52,172,173,179,183,185,404,409,408,410,428,592,642,819,934,946,1049,1053,1075,1078,1227,1268,1299,1381,1387}
compatible={13,44,163,186,626}
assert not uncertain&compatible and uncertain|compatible<=focus
for i in focus:
    d[i]['finding']='待定' if i in uncertain else '可兼容' if i in compatible else '有差距'
for i,r in d.items():
    for field in ('mb','prediction'):
        v=r[field];t=r['reference']
        eq=normdate(t) is not None and normdate(t)==normdate(v)
        r[field+'_f1']=token_f1(v,t)
        r[field+'_norm']=1 if eq else token_f1(v,t)
for subset in [set(d),focus,focus-uncertain-compatible]:
 print(len(subset),Counter(d[i].get('cause') for i in subset),Counter(d[i].get("finding") for i in subset))
 print([round(100*mean(d[i][k] for i in subset),2) for k in ['mb_f1','prediction_f1','mb_norm','prediction_norm']])
 print(Counter('full' if set(d[i]['gold'])<=set(d[i]['visible']) else 'partial' if set(d[i]['gold'])&set(d[i]['visible']) else 'none' for i in subset),sum(d[i]['prediction']=='insufficient information' for i in subset))
print('prior',Counter((r['before'],r['correct']) for r in d.values()))
(root/'review.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in d.values()),encoding='utf8')
lines=['# 82 道原判差异题逐题复核','','两边分数来自不同裁判。可兼容表示本地答案有合理解释。待定包括对方未必答对、证据与标注冲突等情况。','','|编号|归因|复核|问题|参考|Memobase|memo-field|依据|','|---|---|---|---|---|---|---|---|']
for i in sorted(focus):
 r=d[i]
 lines.append('|'+'|'.join(str(v).replace('|','/').replace('\n',' ') for v in [i,names[r['cause']],r['finding'],r['question'],r['reference'],r['mb'],r['prediction'],r['note']])+'|')
(root/'cases.md').write_text('\n'.join(lines),encoding='utf8')

ranks=json.loads(Path("full_results.json").read_bytes())
for subset in [list(d.values()),[r for r in d.values() if r.get("cause")=="R"],[r for r in d.values() if r.get("cause")=="R" and r["finding"]=="有差距"]]:
    def near(r,k):
        s,t=k.split(":")
        return any(s+":"+str(j) in r["refs"] for j in range(int(t)-2,int(t)+3))
    print("coverage",len(subset),sum(set(r['gold'])<=set(ranks[r["i"]-1]["RRF"]) for r in subset),sum(set(r['gold'])<=set(r['refs']) for r in subset),sum(all(near(r,k) for k in r['gold']) for r in subset))
assert len(d)==320 and len(focus)==82
print("mb/memo",Counter((r["mc"],r["correct"]) for r in d.values()))
print("date format",[(k,sum(normdate(r["reference"]) is not None and normdate(r["reference"])==normdate(r[k]) and r[k+"_f1"]<1 for r in d.values())) for k in ("mb","prediction")])
