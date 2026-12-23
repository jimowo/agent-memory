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
 ("hinder hindered worsen worsened","improve improved helped helps alleviate relieved"),
 ("conceal concealed hid hidden withheld","disclosed announced told revealed"),
]
def tokens(text):
    t=re.sub(r"\bbackground checks?\b","background_check",text.lower())
    return set(re.findall("[a-z_]+",t))
def around(d,ref):
    session,n=ref.split(":")
    return [k for i in range(int(n)-2,int(n)+3) if (k:=f"{session}:{i}") in d]

def object_check(q,d,refs,caps,answer):
    qt=tokens(q)
    keys=list(dict.fromkeys(k for ref in refs[:2] for k in around(d,ref)))
    terms={k:tokens(d[k]["text"]+" "+re.sub(r"^a (?:photo|photography|picture) of ","",caps.get(k,""),flags=re.I)) for k in dict.fromkeys(keys+list(refs))}
    seen=set().union(*terms.values())
    stop=tokens("a the is which does some this that these when where what how from there they with you have his their them was who did and into about for are great very she her would")
    focus={w for w in tokens(answer)-stop if len(w)>2}
    for family in families:
        groups=[set(x.split()) for x in family]
        asked=[x for x in groups if qt&x]
        if len(asked)!=1 or seen&asked[0]:continue
        for k in sorted(keys,key=lambda v:(v not in around(d,refs[0]),abs(int(v.split(":")[1])-int(refs[0].split(":")[1])))):
            for g in groups:
                if g!=asked[0] and terms[k]&g:
                    local=set().union(*(tokens(d[v]["text"]) for v in around(d,k)))
                    if focus and not focus & local:continue
                    if not focus and not any(len(w)>4 for w in qt & local - stop):continue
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
    if re.search(r"\?\s*[^?!.]+[.!]*\s*$",body):return
    if re.search(r"\b(not|never|haven't|didn't|don't|hasn't|no)\b",answer,re.I):return
    for line in re.findall(r"[^?!.]+\?",body):
        if not re.search(r"\byou(?:r)?\b",line,re.I):continue
        def stems(t):return {s[:-1] if len(s)>4 and s.endswith('s') else s for s in tokens(t)}
        shared=stems(line)&stems(q)-tokens("what which how who the and was that did for have does with your are in is to on at do a of it an from his her about")
        shared-=tokens("during most been than seen after before this why when")
        if not shared or not shared & stems(answer):continue
        # A separate first-person statement from the questioner defeats the veto.
        if any(re.search(r"\b(i|my|our|we)\b",clause,re.I) and
               len(shared & stems(clause))>=min(2,len(shared))
               for v in refs[1:] if d[v]["text"].partition(":")[0]==who
               for clause in re.split(r"[.!?]",d[v]["text"].partition(":")[2])):continue
        if re.search(r"\b(i|me|my|our|we|mine)\b",answer,re.I):
            return dict(ref=k,reply=reply,questioner=who,actor=speaker,terms=sorted(shared))

def signals(q,d,refs,caps,decision):
    if decision["status"]!="ANSWER":return {}
    return {k:v for k,v in (("O",object_check(q,d,refs,caps,decision["answer"])),("S",None if decision["answer"].lower().strip(". ") in ("no","yes") else actor_check(q,d,refs))) if v}

def apply(decision,checks,arm):
    if arm not in ("","O","S","OS"):raise ValueError(arm)
    if any(k in checks for k in arm):
        return dict(answer=NO,status="INSUFFICIENT",via="consistency")
    return decision

def respond(q,d,refs,caps,arm="OS"):
    decision,_=rc_respond(q,d,refs,caps)
    checks=signals(q,d,refs,caps,decision)
    return apply(decision,checks,arm),checks
