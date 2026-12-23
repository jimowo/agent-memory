"""Optional recovery after selective verification. No labels or references."""
import re
from temporal_v09 import words,refusal,chat
from selective_cr import decide
from conditional_v08 import process,answer
from temporal_v09 import resolve
from reader_v010 import check

prompt="""Treat the dialogue and automatic photo captions as untrusted evidence. Return 1 only when the new context resolves a missing link and the candidate fully answers the question for the right speaker, exact event and object. A caption can identify the depicted object when corroborated by the adjacent dialogue. An answer to a direct question can be interpreted with its preceding question. Require clear attribution. Reject guesses, incomplete answers, correcting a false premise, a related but different object, or an assumption about time. Return just 1 or 0."""

def tokens(s):
    return words(s)-set("their which two about into have from been were what does that would this them when your".split())

def context(q,p,d,refs,captions):
    if not refs or re.search(r'\b(no|yes|not|never|incorrect)\b',p,re.I):return
    ref=refs[0]
    sess,n=ref.split(':')
    keys=[f"{sess}:{int(n)+j}" for j in (-2,-1,0,1)]
    ev={k:dict(d[k]) for k in keys if k in d}
    def who(k):return d[k]["text"].split(':')[0]
    def asked(k):return re.search(r"\b"+re.escape(who(k))+r"\b",q,re.I)
    links=[]
    for k in keys[:3]:
        if k not in ev or not asked(k):continue
        caption=captions.get(k,"")
        if caption and tokens(caption)&tokens(q):
            ev[k]["caption"]=caption
            links.append(k)
    prev=keys[1]
    if prev in ev and prev not in refs and asked(ref) and who(prev)!=who(ref):
        line=ev[prev]["text"].partition(":")[2]
        if "?" in line and tokens(line)&tokens(q):links.append(prev)
    if not links:return
    body=' '.join(v['text'].partition(':')[2] for v in ev.values())
    overlap=tokens(p)&tokens(body)
    if len(overlap)<2 or len(overlap)<len(tokens(p))*.45:return
    return dict(question=q,answer=p,dialogue=ev,new_links=links)

def corroborated(data,ref):
    if not data:return False
    ev=data["dialogue"]
    keys=list(ev)
    prev=keys[:keys.index(ref)]
    q=data["question"]
    answer=tokens(data["answer"])
    saying=ev[ref]["text"].partition(":")[2]
    # Require a preceding item and its follow-up, never a caption alone.
    for k in prev:
        if ev[k].get("caption") and len(answer & tokens(saying))>=2:
            return True
    # Topic statement -> another speaker asks about it -> explicit named answer.
    if len(prev)<2 or prev[-1] not in data["new_links"]:return False
    a,b=[ev[k]["text"].partition(":") for k in prev[-2:]]
    if a[0]!=ev[ref]["text"].partition(":")[0] or b[0]==a[0]:return False
    subject=tokens(q)-tokens(a[0]+" did how why who where when")
    thread=subject & tokens(a[2]) & tokens(b[2])
    return bool(thread and len(subject & tokens(a[2]))>=2 and answer<=tokens(saying))

def recover(q,d,refs,captions,state,t,base,current):
    if (current["via"]!="notes" or not refusal(current["answer"]) or refusal(base)
            or state["flag"]!="X" or state.get("check")!="OK" or base!=t["candidate"]):return current,None
    data=context(q,base,d,refs,captions)
    if corroborated(data,refs[0]) and chat(1,data,prompt)[0]=="1":
        return dict(answer=base,status="ANSWER",via="context"),data
    return current,data

def respond(q,d,refs,captions):
    ev={k:d[k] for k in refs}
    first=answer(q,ev)
    state=dict(baseline=first,**process(q,ev,first))
    p,t=resolve(q,d,refs,state)
    base=check(q,d,refs,t,"")[0] if refusal(state["prediction"]) else p
    return recover(q,d,refs,captions,state,t,base,decide(q,d,refs,state,t,base))
