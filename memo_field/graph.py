"""Scoped memory/entity graph and calendar normalization, without model calls."""
import calendar
import re
from datetime import date, timedelta
from unicodedata import normalize
from .retrieval import STOP

# Optional concept edges for broad questions whose answers often use examples.
CONCEPTS = (
    ("hobbies hobby activities pastimes", "enjoy love play hiking camping painting reading swimming running dancing"),
    ("occupation career profession employment", "job work working studying degree field business"),
    ("education studies qualifications", "school college university degree major studying graduated"),
    ("family relatives", "parents mother father mom dad wife husband kids sister brother"),
    ("relationship marital", "single married divorced dating partner wedding girlfriend boyfriend"),
    ("pets animals", "dog cat puppy kitten dogs cats"),
    ("sports exercise fitness", "gym football soccer swimming running basketball yoga tennis workout"),
    ("food meals cuisine dishes", "cook cooking ate dinner lunch breakfast restaurant"),
    ("books reading", "read novel author book"),
    ("travel traveled visited vacation", "trip went visit flight traveled"),
    ("music instruments", "guitar piano band song singing concert"),
    ("health medical", "doctor hospital injury sick surgery treatment"),
    ("support help", "supported helping helped assistance"),
    ("promote marketing advertising", "social media advertise ads promotion"),
    ("location city country", "live moved located based"),
    ("cost price", "paid pay spent dollars"),
    ("error failure exception", "failed traceback crash"),
)


def concepts(focus):
    bag = set(focus)
    return sorted({term for triggers, values in CONCEPTS if bag.intersection(triggers.split())
                   for term in values.split()} - bag)


def blend(hits, related, focus):
    existing = {r["id"]:r for r in hits}
    for rank, other in enumerate(related,1):
        speaker = other["body"].split(":",1)[0].casefold()
        weight = 1.0 if speaker in focus else 0.45
        if other["id"] not in existing:
            other["score"] = 0
            existing[other["id"]] = other
        existing[other["id"]]["score"] += 2.4*weight/(3+rank)
    return sorted(existing.values(),key=lambda r:(r["score"],r["id"]),reverse=True)

MONTHS = {name.lower():i for i,name in enumerate(calendar.month_name) if i}
DATES = re.compile(r"(\d{4})[-年/](\d{1,2})[-月/](\d{1,2})日?|"
                   r"(\d{1,2}) ([a-z]+),? (\d{4})|([a-z]+) (\d{1,2}),? (\d{4})",re.I)


def event_day(text, reference):
    for m in DATES.finditer(text.lower()):
        y,mo,d,day,month,year,mon,dd,yy = m.groups()
        try:
            if y:
                return date(int(y),int(mo),int(d)).isoformat()
            return date(int(year or yy),MONTHS[month or mon],int(day or dd)).isoformat()
        except (KeyError,ValueError):
            continue
    delta = re.search(r"(\d{1,4})\s*(?:天前|days? ago)|前天|昨天|昨日|今天|明天|后天|\b(?:yesterday|today|tomorrow)\b",text.lower())
    if delta:
        offsets = {"前天":-2,"昨天":-1,"昨日":-1,"今天":0,"明天":1,"后天":2,
                   "yesterday":-1,"today":0,"tomorrow":1}
        n = -int(delta[1]) if delta[1] else offsets[delta[0]]
        return (date.fromisoformat(reference)+timedelta(days=n)).isoformat()
    return ""


IGNORE = STOP | set("""yes no well hi hey wow thanks thank thankyou sounds love sure oh nice good
great amazing cool awesome exciting really just yeah glad congrats congratulations hope
last next recently got also way one two three today yesterday tomorrow very much
ll ve don ok okay let look tell""".split()) | set(MONTHS)
ENTITY = re.compile(r"[a-zA-Z][a-zA-Z0-9_.-]*|[\u3400-\u9fff]{2,}")
ZH_SPLIT = re.compile(r"总部位于|位于|就职于|工作在|任职于|部署在|依赖|使用|属于|来自|加入|负责|工作|部署|公司|总部|哪里|哪个|什么|的|在|是|了")


def entities(text):
    result = set()
    for word in ENTITY.findall(normalize("NFKC",text)):
        if word[0].isascii():
            key = word.strip("-.").casefold()
            if key not in IGNORE and len(key)>=2 and (not word.islower() or any(c.isdigit() for c in key)):
                result.add(key)
        else:
            result.update(x for x in ZH_SPLIT.split(word) if 2<=len(x)<=12)
        if len(result)>=48:
            break
    return sorted(result)[:48]


RELATIONS = {
    "works at":"employer", "works for":"employer", "就职于":"employer","任职于":"employer",
    "lives in":"residence", "居住在":"residence", "住在":"residence",
    "is based in":"location", "位于":"location", "部署在":"deployment",
    "uses":"uses", "使用":"uses", "的版本是":"version", "version is":"version",
}


def extract(text):
    """Accept only a single explicit statement; do not infer facts from questions."""
    clean = normalize("NFKC",text).strip().rstrip("。.")
    if re.search(r"[?。!\n;]|\b(?:not|might|maybe|if|never)\b|可能|如果|不再|没有|不是",clean,re.I):
        raise ValueError("expected a single affirmative fact")
    for verb, label in RELATIONS.items():
        sep = r"\s+"+verb+r"\s+" if verb.isascii() else re.escape(verb)
        match = re.fullmatch(r"([\w.-]{1,64})"+sep+r"(.{1,160})",clean,re.I)
        if match:
            subject, value = match.groups()
            return subject.casefold(), label, value.strip()
    raise ValueError("unsupported relation; use remember with an explicit key")


def index(db,mid,owner,space,text,reference,importance):
    day = event_day(text,reference)
    db.execute("INSERT INTO events VALUES(?,?,?,?)",(mid,reference,day,importance))
    db.executemany("INSERT INTO links VALUES(?,?,?,?)",
                   [(mid,owner,space,k) for k in entities(text)])


def migrate(db):
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='events'").fetchone():
        return
    db.execute("""CREATE TABLE events(mid INTEGER PRIMARY KEY REFERENCES memories(id) ON DELETE CASCADE,
               reference TEXT, day TEXT, importance REAL)""")
    db.execute("CREATE INDEX calendar_day ON events(day,mid)")
    db.execute("""CREATE TABLE links(mid INTEGER REFERENCES memories(id) ON DELETE CASCADE,
               owner TEXT, space TEXT, entity TEXT, PRIMARY KEY(mid,entity))""")
    db.execute("CREATE INDEX edges ON links(owner,space,entity,mid)")
    for r in db.execute("SELECT id,owner,space,body,created FROM memories"):
        index(db,r[0],r[1],r[2],r[3],(r[4] or "1970-01-01")[:10],0.5)


def spread(field, seeds, query, at, kind, day, half_life):
    """Bounded two-hop expansion. No edges cross an owner or space."""
    rows = {r["id"]:r for r in seeds}
    visible = """m.owner=? AND m.space=? AND m.start<=? AND (m.end IS NULL OR m.end>?)
                 AND (?='' OR m.kind=?)"""
    args = (*field.scope,at,at,kind,kind)
    cols = "m.id,m.name,m.body,m.kind,m.source,m.start,m.end,m.session"
    if day:
        for r in field.rows(f"""SELECT {cols} FROM events e JOIN memories m ON m.id=e.mid
                             WHERE e.day=? AND {visible} ORDER BY m.id DESC LIMIT 50""",day,*args):
            rows.setdefault(r["id"],dict(r,score=0.1))
    blocked = set(entities(query))
    visited = set()
    frontier = seeds[:5]
    experiment = getattr(field, "_ablation", None)
    # Reject hubs rather than emitting arbitrary high-degree neighbours.
    for depth in (1,2):
        if not frontier:
            break
        heads = {r["id"]:r for r in frontier}
        marks = ",".join("?" for _ in heads)
        keys = {}
        for link in field.rows(f"SELECT mid,entity FROM links WHERE mid IN ({marks}) ORDER BY mid,entity",*heads):
            if experiment and experiment.cut(link["mid"]):
                continue
            key = link["entity"]
            if key in blocked or key in visited:
                continue
            parent = heads[link["mid"]]
            if key not in keys or parent["score"]>keys[key]["score"]:
                keys[key] = parent
        new = {}
        for key in sorted(keys,key=lambda k:-keys[k]["score"])[:12]:
            visited.add(key)
            parent = keys[key]
            matches = field.rows(f"""SELECT {cols} FROM links l JOIN memories m ON m.id=l.mid
                WHERE l.owner=? AND l.space=? AND l.entity=? AND {visible} LIMIT 9""",
                *field.scope,key,*args)
            if not 2<=len(matches)<=8:
                continue
            for other in matches:
                mid = other["id"]
                if mid in heads or mid in visited:
                    continue
                score = parent["score"]*(0.53 if len(matches)<=3 else 0.28)
                if parent["session"]:
                    score *= 0.35
                if mid in rows and rows[mid]["score"]>=score:
                    continue
                other.update(score=score,via=parent.get("via",[])+[key],
                             via_ids=parent.get("via_ids",[])+[parent["id"]])
                rows[mid] = new[mid] = other
        visited.update(heads)
        frontier = sorted(new.values(),key=lambda r:-r["score"])[:3]
    if not rows:
        return []
    marks = ",".join("?" for _ in rows)
    asks_when = re.search(r"\bwhen\b|\bwhat (?:date|day|year)\b|何时|哪天|什么时候",query,re.I)
    for meta in field.rows(f"SELECT * FROM events WHERE mid IN ({marks})",*rows):
        r = rows[meta["mid"]]
        r.update(event_date=meta["day"],reference_date=meta["reference"],importance=meta["importance"])
        if day and day==meta["day"]:
            r["score"] += 1.5
        elif asks_when and meta["day"]:
            r["score"] *= 1.45
        r["score"] *= 0.5 + meta["importance"]
        if half_life:
            age = max(0,(date.fromisoformat(at[:10])-date.fromisoformat(r["start"][:10])).days)
            r["score"] *= 2**(-age/half_life)
    return sorted(rows.values(),key=lambda r:(r["score"],r["id"]),reverse=True)
