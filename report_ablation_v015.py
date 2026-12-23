from ablation_v015 import *
from events_v015 import unique,REFUSE
from report_lme import exact
from freeze_v014 import sha
from audit_v015 import load_cases
arms=['liteFP','liteFTP','A','B','AB','C','AC','BC','ABC','D','ABCD','D2','ABCD2','BCD2']
def merge(name):
    folder=run_dir/name
    rows=index(folder/'results.jsonl')
    cross=index(folder/'cross.jsonl')
    proof=index(folder/'proof.jsonl')
    assert rows.keys()==proof.keys()==cross.keys()
    data,old,*_=prepare(name)
    assert rows.keys()==data.keys()
    for i,r in rows.items():
        x=data[i]
        r['question']=x['question']
        r['target']=x['rubric'] if name=='beam' else x['answer']
        r['negative']=x['question_type']=='abstention' if name=='beam' else i.endswith('_abs')
        r['proof']=proof[i]
        r['trace'].update(cross[i]['trace'])
        for k in ['answers','correct']:
            r[k].update(cross[i][k])
            for a in arms[:2]:assert r[k][a]==old[i][k][a]
            r[k]['D2']=proof[i]['answer' if k=='answers' else 'correct']
            r[k]['ABCD2']=r[k]['ABC' if sequence(x['question']) else 'D2']
            r[k]['BCD2']=r[k]['BC' if sequence(x['question']) else 'D2']
            assert set(r[k])==set(arms)
    return rows
def coverage(rows):
    cases=load_cases()
    review=index(Path('v015/review.jsonl'))
    data=dataset()
    result={}
    for i,r in rows.items():
        if r['category']!='event_ordering':continue
        x=cases[i]
        d=lm.history(data[i])
        idmap={}
        n=0
        for session,turns in enumerate(data[i]['haystack_sessions']):
            pos=0
            for t in turns:
                if t['role']=='user':idmap[f'D{session}:{pos}']=n
                pos+=(len(t['role']+': '+t['content'])+14999)//15000
                n+=1
        assert all(x['users'][n]==d[k]['text'][6:].strip() for k,n in idmap.items())
        def ids(keys):return [idmap[k] for k in keys if k in idmap]
        assert ids(r['refs'])==x['final']
        assert sequence(r.get('question',x['question']))
        result[i]={}
        for a in arms:
            chosen=x['fp_final'] if a=='liteFP' else unique(x['final']+ids((r['added'] if 'A' in a else [])+(r['protected'] if 'B' in a else [])))
            ev=review[i]['events']
            hit=[j for j,e in enumerate(ev,1) if set(chosen)&set(e['source'])]
            result[i][a]=dict(hits=hit,missing=[j for j in range(1,len(ev)+1) if j not in hit],total=len(ev),users=len(chosen))
    return result
def tab(lines,cols,rows):
    lines.extend(['','|'+'|'.join(cols)+'|','|'+'|'.join(['---']*len(cols))+'|'])
    for row in rows:
        assert len(row)==len(cols)
        lines.append('|'+'|'.join(map(str,row))+'|')
    lines.append('')
def flips(rows,a,b):
    w=[i for i,r in rows.items() if r['correct'][a]>r['correct'][b]]
    l=[i for i,r in rows.items() if r['correct'][a]<r['correct'][b]]
    return w,l
def metrics(rows,a):
    pos=[r for r in rows.values() if not r['negative']]
    neg=[r for r in rows.values() if r['negative']]
    good=sum(r['correct'][a] for r in rows.values())
    wrong=sum(1-r['correct'][a] for r in neg)
    ref=sum(lm.refusal(r['answers'][a]) for r in pos)
    w,l=flips(rows,a,'liteFTP')
    return [a,good,f'{good/len(rows):.2%}',sum(r['correct'][a] for r in pos),ref,wrong,f'{wrong/len(neg):.2%}',len(w),len(l)]
def cov_metrics(cov,rows,a):
    hits=sum(len(z[a]['hits']) for z in cov.values())
    complete=[i for i,z in cov.items() if not z[a]['missing']]
    ok=sum(rows[i]['correct'][a] for i in cov)
    return [a,hits,f'{hits/213:.1%}',len(complete),ok,f'{ok/40:.1%}',sum(rows[i]['correct'][a] for i in complete),round(sum(z[a]['users'] for z in cov.values())/len(cov),1)]
def write(path,rows):
    (run_dir/path).write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf8')
def report():
    for k,d in json.loads(Path('v015/manifest.json').read_bytes()).items():assert sha(k)==d,k
    lines=['# v0.15 · BEAM 消融与 LongMemEval-S 回归','',
    '以 v0.14 liteFTP 为改动起点，保留 liteFP 对照。使用冻结检索和首答，按问题文本路由，原始题型、参考答案、目标 ID 仅用于统计和判分。未触发的题沿用原答案和分数，同题同答共享原判。回答通过 CloseRouter 调用 cannbot-qwen3.8-flash，沿用 deepseek-v4-flash 与固定拒答规则。','',
    '- A 逐会话扫描尚未进入 liteFTP 候选的用户发言，按子话题、人物与阶段选择事件，各会话轮流补入，上限 48 条。',
    '- B 从两路独有且融合池外的用户发言中按来源和会话轮流保留至多 18 条，直接并入阅读证据。保留原 50 条融合候选，未修改原重排分数。',
    '- C 独立事件阅读器不看旧答案，按用户发言建立引用清单。提及顺序按来源位置排列，发生顺序由模型结合日期推理。格式、引用或识别出的指定数量不合格时回退至同证据的旧阅读器。A、B 和 AB 单独执行时仍由旧阅读器复查首答。',
    '- D 对风险问法直接检查已有答复的主体、属性、来源和阶段，不支持则拒答。D2 是看到 D 初期误拦后追加的探索性分支，另设路由排除建议、助手回忆与部分计算问题，仅向模型提供用户原话和问题，尝试提取所问属性，明确缺失才拒答。D2 不校对已找到事实和旧回答是否一致。',
    '- 排序与属性检查互斥，ABCD 与 ABCD2 分别将 ABC 和 D 或 D2 合并。组合得分来自实际分支的逐题配对，不做二次采样。','']
    lines[1:1]=['','**优先保留 BCD2 做下一轮验证，ABCD2 作为高覆盖对照。** BCD2 在 BEAM 自动评分为 114/200，ABCD2 为 113/200，两者无答案误答均为 11/40，LongMemEval-S 均为 468/500。两版排序相差一题，裁判仍会接受漏项，暂无充分依据确定排序优胜者。未替换冻结基线。',
      '', 'AB 将目标覆盖从 135 增至 169，恢复了融合丢失的 24 项中的 23 项，但两路均未召回的 47 项只恢复 5 项。AB 的平均用户发言数也由 27.9 增至 48.4，未控制上下文预算。沿用旧阅读器仍然零分。下一轮建议优先校准事件逐项评分，在固定候选预算下对比不同补检策略。',
      '', 'LongMemEval-S 相对 liteFTP，ABCD 误拦三道助手回忆题，换用 D2 后没有逐题得分退步。相对 liteFP，ABCD2 与 BCD2 均多答对 6 道、少答对 3 道。三道损失均继承 liteFTP 原答，包括鱼缸数量 46a3abf7、影视推荐 32260d93 的实答错误及音乐人 gpt4_fa19884d 的拒答。单开 A 会在 gpt4_f420262c 漏掉 United，单开 C 会恢复博物馆顺序题 gpt4_7abb270c，组合后均回到 liteFTP 分数。']
    changes=[]
    paired=[]
    for name in ['beam','long']:
        rows=merge(name)
        paired.extend(dict(dataset=name,**r) for r in rows.values())
        neg=sum(r['negative'] for r in rows.values())
        n=len(rows)
        assert (n,neg)==((200,40) if name=='beam' else (500,30))
        lines+=['## '+('BEAM 100K' if name=='beam' else 'LongMemEval-S'),'',
          f"共 {n} 题。排序路由 {sum(sequence(r['question']) for r in rows.values())} 题，D 核验 {sum('D' in r['trace'] for r in rows.values())} 题，D2 核验 {sum(r['proof']['status']!='skip' for r in rows.values())} 题。新增正确与退步均相对 liteFTP。拒答只计固定拒答标记。"]
        tab(lines,['方案','总正确','准确率',f'可答正确/{n-neg}','可答拒答',f'负样本误答/{neg}','误答率','新增正确','退步'],[metrics(rows,a) for a in arms])
        if name=='beam':
            cov=coverage(rows)
            assert len(cov)==40
            write('coverage.jsonl',[dict(id=i,variants=z) for i,z in cov.items()])
            lines+=['### 目标事件覆盖与排序','',
             '沿用复核阶段的 213 项映射。一个目标的任一标注用户发言进入最终候选即算命中。候选覆盖不保证模型读到了截长后的关键细节，也不等价于答对事件。排序整题沿用 v0.14 二元自动裁判，不手工改分。']
            tab(lines,['方案','命中/213','覆盖率','齐全/40','排序正确/40','排序准确率','齐全且正确','平均候选用户发言'],[cov_metrics(cov,rows,a) for a in arms[:9]])
            events=index(Path('v015/review.jsonl'))
            by=Counter((e['status'],j in cov[i]['ABC']['hits']) for i in cov for j,e in enumerate(events[i]['events'],1) if e['status']!='已命中')
            tab(lines,['原丢失阶段','总缺口','AB 恢复'],[[k,by[k,True]+by[k,False],by[k,True]] for k in ('两路均未召回','融合未保留','重排后截断')])
            lines+=['### 原裁判判对的全部排序题复核','',
              '逐条检查判对的输出，保留原分。以下是定性复核，未对全部判错项重新打分，不能作为修正后的整体准确率。']
            notes={
              '1-event_ordering-1':'ABC 有项目、CRUD、部署和自动化，但部署与集成测试合并，测试覆盖细节不足，属于边界情况。',
              '3-event_ordering-0':'C、ABC 的三项清晰。BC 提到定制样式，AC 只写网格断点，AC 缺少自定义 CSS 这一要点。',
              '10-event_ordering-1':'三版均把最后一项写成检查清单完成度，漏掉活动互动及激励，疑似误判。',
              '16-event_ordering-1':'BC 后三项基本符合，第一项用一般预算建议替代收入压力，属于边界情况。',
              '18-event_ordering-0':'两版都加入简历反馈，漏掉如何实施领导建议，疑似误判。'}
            tab(lines,['题号','获分阅读器组合','复核意见'],[[i,'、'.join(a for a in ['C','AC','BC','ABC'] if rows[i]['correct'][a]),notes[i]] for i in cov if any(rows[i]['correct'].values())])
            lines+=['BCD2 是从交叉消融中追加的探索性组合，将 BC 用于排序，其他题用 D2。D2 在七道转正确的负样本中有一道 4-abstention-1 存在标注歧义。D2 仍把正念练习时间当作技巧、把成功评价当作现场气氛。']
            lines+=['### 原 18 道无答案误答复测','']
            tab(lines,['原复核分类','数量','D 转正确','D2 转正确'],[[k,len(ids),sum(rows[i]['correct']['D'] for i in ids),sum(rows[i]['correct']['D2'] for i in ids)] for k in ['不足','事件','误判','冲突'] for ids in [[i for i,e in events.items() if e['task']=='abstention' and e['kind']==k]]])
        lines+=['### 与冻结版本配对比较','',
                '新增实答错误含原先答对或拒答、现在给出错误实答的题。正确转拒答单列，负样本误答另列。p 为整体二元得分变化的双侧精确 McNemar 检验，未做多重比较校正，仅供参考。']
        table=[]
        for a in ['ABC','ABCD','ABCD2','BCD2']:
            for b in ['liteFP','liteFTP']:
                w,l=flips(rows,a,b)
                states=Counter()
                for i,r in rows.items():
                    def state(k):
                        if r['negative']:return '负样本正确' if r['correct'][k] else '负样本误答'
                        if lm.refusal(r['answers'][k]):return '拒答'
                        return '正确' if r['correct'][k] else '误答'
                    u,v=state(b),state(a)
                    if u!=v:
                        states[u,v]+=1
                        changes.append(dict(dataset=name,id=i,question=r['question'],target=r['target'],baseline=b,arm=a,before=r['answers'][b],after=r['answers'][a],transition=u+'→'+v))
                table.append([a,b,len(w),len(l),states['正确','误答'],states['拒答','误答'],states['正确','拒答'],states['负样本正确','负样本误答'],f'{exact(len(w),len(l)):.4f}'])
        tab(lines,['方案','基线','赢','输','正确转误答','拒答转误答','正确转拒答','新增负样本误答','p'],table)
        if name=='long':
            lines+=['### 相对 liteFTP 的新增错误或拒答','']
            table=[[x['arm'],x['id'],x['transition'],x['question'].replace('|','/')] for x in changes if x['dataset']==name and x['baseline']=='liteFTP' and x['arm']!='ABC' and x['transition'] in ('正确→误答','正确→拒答','拒答→误答','负样本正确→负样本误答')]
            if table:tab(lines,['方案','题号','变化','问题'],table)
            else:lines+=['无。']
        usage=[json.loads(s) for s in (run_dir/name/'usage.jsonl').read_bytes().splitlines() if s.strip()]
        lines+=['',f"用量日志记录 {len(usage)} 条非空响应，共 {sum(t[1] for t in usage):,} 输入、{sum(t[2] for t in usage):,} 输出 token。含评测、重试和并发写入，缓存共享，不能据此精确计费或推算单方案成本。",'']
    lines+=['## 复现与限制','',
      '两套数据都参与过开发。尤其 BEAM 的 58 道错题已用于设计策略，本次属于回归。取 [BEAM](https://huggingface.co/datasets/Mohammadta/BEAM) 100K 分片五类末尾题各 40 道，采用本地裁判，并非官方全榜分数。原有标注冲突仍保留。','',
      '在 memo-field 目录使用原始数据和本地缓存执行以下命令。','~~~powershell',*[f'python -X utf8 {script}_v015.py {name} --verify' for name in ['beam','long'] for script in ['ablation','cross','proof']],'python -X utf8 report_ablation_v015.py','~~~']
    lines+=['','单方案接入使用 predict_v015.answer，传入 liteFTP 的首答、最终答案、候选及两路排名。运行 python -X utf8 predict_v015.py 可在缓存上独立验证三种组合的 2,100 份输出。']
    write('changes.jsonl',changes)
    write('paired.jsonl',paired)
    (run_dir/'REPORT.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
    files=[Path('v015/manifest.json'),*sorted(Path().glob('*v015.py')),*sorted(run_dir.rglob('*.jsonl')),*sorted(run_dir.glob('*.md'))]
    (run_dir/'manifest.json').write_text(json.dumps({p.as_posix():sha(p) for p in files},indent=2))
if __name__=='__main__':report()
