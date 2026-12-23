"""Conservative vetoes on supported answers only. No benchmark or labels."""
import re
from recover_cr import respond as rc_respond
from selective_cr import NO

# Mutually distinct types for the same role. Alias groups, not individual question patterns.
families=[
 ("dog dogs pup pups puppy puppies canine","cat cats kitten kittens kitty feline","snake snakes python pythons","turtle turtles tortoise","tarantula tarantulas spider spiders","bird birds parrot"),
 ("football soccer","basketball basketballs","baseball","volleyball","tennis"),
 ("sculpture sculptures statue figurine","painting paintings canvas","photo photograph snapshot pic photos"),
 ("library libraries","park parks playground","museum museums","cinema theater theatre","beach beaches","gym"),
 ("piano keyboard","guitar guitars","violin","clarinet","flute"),
 ("rival rivals enemy opponent","partner girlfriend boyfriend spouse husband wife","sibling sister brother"),
 ("interview interviews","background_check screening","exam test"),
 ("hinder hindered hinder worsen worsened","improve improved helped helps alleviate relieved"),
 ("conceal concealed hid hidden withheld","disclosed announced told revealed"),
]
def tokens(text):
    t=re.sub(r"\bbackground checks?\b","background_check",text.lower())
    return set(re.findall("[a-z_]+",t))
def around(d,ref):
    session,n=ref.split(":")
    return [k for i in range(int(n)-2,int(n)+3) if (k:=f"{session}:{i}") in d]

def object_check(q,d,refs,caps):
    qt=tokens(q)
    keys=list(dict.fromkeys(k for ref in refs[:2] for k in around(d,ref)))
    terms={k:tokens(d[k]["text"]+" "+caps.get(k,"")) for k in dict.fromkeys(keys+list(refs))}
    seen=set().union(*terms.values())
    for family in families:
        groups=[set(x.split()) for x in family]
        asked=[x for x in groups if qt&x]
        if len(asked)!=1 or seen&asked[0]:continue
        for k in keys:
            for g in groups:
                if g!=asked[0] and terms[k]&g:
                    return dict(ref=k,expected=sorted(qt&asked[0]),found=sorted(terms[k]&g))

def actor_check(q,d,refs):
    if not refs:return
    k=refs[0]
    who,_,body=d[k]["text"].partition(":")
    if not re.search(r"\b"+re.escape(who)+r"\b",q,re.I):return
    if re.search(r"\b(i|me|my|our|we|us|mine)\b",body,re.I):return
    session,n=k.split(":")
    reply=f"{session}:{int(n)+1}"
    if reply not in d:return
    speaker,_,answer=d[reply]["text"].partition(":")
    if speaker==who or re.search(r"\b"+re.escape(speaker)+r"\b",q,re.I):return
    for line in re.findall(r"[^?!.]+\?",body):
        if not re.search(r"\byou(?:r)?\b",line,re.I):continue
        shared=tokens(line)&tokens(q)-tokens("what which how who the and was that did for have does with your are in is to on at do a of it an from his her about")
        if not shared:continue
        if re.search(r"\b(i|me|my|our|we|mine)\b",answer,re.I):
            return dict(ref=k,reply=reply,questioner=who,actor=speaker,terms=sorted(shared))

def signals(q,d,refs,caps,decision):
    if decision["status"]!="ANSWER":return {}
    return {k:v for k,v in (("O",object_check(q,d,refs,caps)),("S",actor_check(q,d,refs))) if v}

def apply(decision,checks,arm):
    if arm not in ("","O","S","OS"):raise ValueError(arm)
    if any(k in checks for k in arm):
        return dict(answer=NO,status="INSUFFICIENT",via="consistency")
    return decision

def respond(q,d,refs,caps,arm="OS"):
    decision,_=rc_respond(q,d,refs,caps)
    checks=signals(q,d,refs,caps,decision)
    return apply(decision,checks,arm),checks
