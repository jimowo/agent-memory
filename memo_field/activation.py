"""Scope-local event index. Derived links never replace source memories."""
from collections import defaultdict
from datetime import date
from math import log, sqrt
import re

from .retrieval import STOP


def install(db):
    db.execute("""CREATE TABLE IF NOT EXISTS revisions(
        owner TEXT, space TEXT, rev INTEGER, PRIMARY KEY(owner,space))""")
    for action, ref in (("insert","new"),("update","new"),("delete","old")):
        db.execute(f"""CREATE TRIGGER IF NOT EXISTS invalidate_{action} AFTER {action} ON memories
            BEGIN INSERT INTO revisions VALUES({ref}.owner,{ref}.space,1)
            ON CONFLICT(owner,space) DO UPDATE SET rev=rev+1; END""")


def snapshot(field, at, kind, historical):
    rev = field.db.execute("SELECT rev FROM revisions WHERE owner=? AND space=?",field.scope).fetchone()
    key = (field.scope,rev[0] if rev else 0,kind,at if historical else None)
    if getattr(field,"_snapshot_key",None) != key:
        rows = field.rows("""SELECT m.id,m.name,m.body,m.kind,m.source,m.start,m.end,m.session,m.votes,
                    e.day AS event_date,e.reference AS reference_date,e.importance
                    FROM memories m JOIN events e ON e.mid=m.id WHERE owner=? AND space=?
                    AND start<=? AND (end IS NULL OR end>?) AND (?='' OR kind=?) ORDER BY m.id""",
                    *field.scope,at,at,kind,kind)
        field._snapshot = Corpus(rows)
        field._snapshot_key = key
    return field._snapshot


def features(text):
    tokens = re.findall(r"[a-z0-9]+|[\u3400-\u9fff]+",text.casefold())
    result = set()
    for token in tokens:
        if token.isascii():
            if len(token)>2 and token not in STOP:
                result.add(token)
        else:
            result.update(token[i:i+2] for i in range(len(token)-1))
    return result


class Corpus:
    def __init__(self, rows):
        self.docs, self.words, self.days = {}, {}, {}
        self.postings = defaultdict(set)
        self.groups = defaultdict(list)
        self.event, self.speaker = {}, {}
        self.vectors = None
        recent = {}
        for row in rows:
            mid = row["id"]
            self.docs[mid] = row
            self.days[mid] = date.fromisoformat(row["event_date"] or row["reference_date"]).toordinal()
            name,sep,body = row["body"].replace("：",":",1).partition(":")
            dialog = sep and row["session"] and len(name)<=48
            self.speaker[mid] = name.strip().casefold() if dialog else ""
            words = features(body if dialog else row["body"])
            self.words[mid] = words
            for word in words:
                self.postings[word].add(mid)
            # Bound an episode to a single session, at most six related turns.
            session = row["session"]
            eid = recent.get(session) if session else None
            if eid is not None:
                group = self.groups[eid]
                prev = self.docs[group[-1]]
                same_topic = any(words & self.words[x] for x in group[-2:])
                reply = prev["body"].rstrip().endswith(("?","？"))
                if (len(group)>=6 or prev["reference_date"]!=row["reference_date"]
                        or (len(group)>=2 and not (same_topic or reply))):
                    eid = None
            if eid is None:
                eid = mid
                recent[session] = mid
            self.groups[eid].append(mid)
            self.event[mid] = eid
        self.idf = {w:log((1+len(rows))/(1+len(ids))) for w,ids in self.postings.items()}

    def neighbors(self, mid, exclude):
        """Local event links plus cross-session co-occurrences of informative terms."""
        candidates = defaultdict(list)
        for other in self.groups[self.event[mid]]:
            if other != mid:
                candidates[other].append("@event")
        rare = sorted(self.words[mid]-exclude,key=lambda w:(-self.idf[w],w))
        count = 0
        for w in rare:
            ids = self.postings[w]
            if not 2<=len(ids)<=min(32,max(4,len(self.docs)//12)):
                continue
            for other in sorted(ids):
                if other!=mid:
                    candidates[other].append(w)
            count += 1
            if count>=8:
                break
        for other, links in candidates.items():
            event = links[0]=="@event"
            shared = [w for w in links if w!="@event"]
            strength = sum(max(0.1,self.idf[w]) for w in shared)/max(1,log(1+len(self.docs)))
            distance = abs(self.days[mid]-self.days[other])
            trust = 1 + 0.07*max(-5,min(5,self.docs[other]["votes"]))
            weight = (0.55*event + min(1.5,strength)) * trust / sqrt(1+distance/45)
            yield other,weight,links

    def episodes(self, mid):
        members = self.groups[self.event[mid]]
        related = {}
        for x in members:
            for other,w,links in self.neighbors(x,set()):
                if self.docs[x]["session"]==self.docs[other]["session"]:
                    continue
                eid = self.event[other]
                item = related.setdefault(eid,dict(event=eid,members=self.groups[eid],weight=0,terms=set()))
                item["terms"].update(links)
                item["weight"] += w
        top = sorted(related.values(),key=lambda x:(-x["weight"],x["event"]))[:8]
        for item in top:
            item["terms"] = sorted(item["terms"])
        return dict(event=self.event[mid],members=members,related=top)

    def activate(self, hits, focus, at, half_life, vector=False):
        by_id = {h["id"]:h for h in hits}
        query = set(focus)
        energy = {h["id"]:h["score"] for h in hits[:8]}
        gains = defaultdict(float)
        paths = {}
        seen = set()
        for _ in range(2):
            incoming = defaultdict(float)
            seen.update(energy)
            for src,amount in energy.items():
                edges = list(self.neighbors(src,query))
                norm = max(1,sum(w for _,w,_ in edges))
                for dest,w,links in edges:
                    if dest in seen:
                        continue
                    bonus = amount*0.45*w/norm
                    if bonus<=0:
                        continue
                    incoming[dest] += bonus
                    if bonus>paths.get(dest,(0,))[0]:
                        paths[dest] = (bonus,energy_path(paths,src)+[src],
                                       paths.get(src,(0,[],[]))[2]+[links[0]])
            energy = dict(sorted(incoming.items(),key=lambda x:-x[1])[:12])
            for dest,amount in energy.items():
                gains[dest] += amount
        if vector:
            for mid,score in self.semantic(query):
                gains[mid] += score
        # An episode with several independent query terms is better evidence
        # than a single common speaker name. Score individual turns, not blocks.
        weighted = {w:self.idf[w] for w in sorted(query) if w in self.idf}
        total = sum(weighted.values())
        if total:
            for eid in sorted({self.event[mid] for mid in by_id}):
                group = self.groups[eid]
                matches = [self.words[mid] & weighted.keys() for mid in group]
                coverage = sum(weighted[w] for w in sorted(set().union(*matches)))/total
                for mid,overlap in zip(group,matches):
                    if not overlap:
                        continue
                    direct = sum(weighted[w] for w in sorted(overlap))/total
                    speaker = self.speaker[mid]
                    relevance = (0.35*coverage + 0.65*direct)
                    if speaker and speaker in query:
                        relevance *= 1.8
                    if self.docs[mid]["body"].endswith(("?", "？")):
                        relevance *= 0.4
                    gains[mid] += relevance*0.54
        for mid,gain in gains.items():
            if mid not in by_id:
                h = dict(self.docs[mid],score=0)
                h.pop("votes")
                if mid in paths:
                    _,h["via_ids"],h["via"] = paths[mid]
                by_id[mid] = h
            row = by_id[mid]
            gain *= 0.5+row["importance"]
            if half_life:
                age = (date.fromisoformat(at[:10])-date.fromisoformat(row["start"][:10])).days
                gain *= 2**(-max(0,age)/half_life)
            row["score"] += gain
            row["activation"] = gain
        for mid,h in by_id.items():
            h["event_id"] = self.event[mid]
        return sorted(by_id.values(),key=lambda h:(h["score"],h["id"]),reverse=True)

    def semantic(self, query):
        """Small-corpus latent semantic analysis. No downloads or hosted APIs."""
        try:
            import numpy as np
        except ImportError as exc:
            raise ValueError("vector mode requires numpy") from exc
        if len(self.docs)>2048:
            raise ValueError("local LSA supports at most 2048 visible memories")
        if not self.docs or not self.postings:
            return []
        if self.vectors is None:
            vocab = sorted(self.idf,key=lambda w:(-len(self.postings[w]),w))[:4096]
            ids = list(self.docs)
            position = {mid:i for i,mid in enumerate(ids)}
            matrix = np.zeros((len(ids),len(vocab)),dtype=np.float32)
            for j,w in enumerate(vocab):
                for mid in self.postings[w]:
                    matrix[position[mid],j] = 1+self.idf[w]
            matrix /= np.maximum(1e-8,np.linalg.norm(matrix,axis=1,keepdims=True))
            # Randomized projection avoids a full vocabulary-sized SVD.
            rng = np.random.default_rng(42)
            basis,_ = np.linalg.qr(matrix @ rng.standard_normal((len(vocab),56),dtype=np.float32))
            _,_,vt = np.linalg.svd(basis.T @ matrix,full_matrices=False)
            projection = vt[:48].T
            docs = matrix @ projection
            docs /= np.maximum(1e-8,np.linalg.norm(docs,axis=1,keepdims=True))
            self.vectors = ids,vocab,projection,docs
        ids,vocab,projection,docs = self.vectors
        q = np.array([(1+self.idf[w]) if w in query else 0 for w in vocab]) @ projection
        sims = docs @ q/max(1e-8,np.linalg.norm(q))
        return [(ids[i],float(sims[i])*0.65) for i in np.argsort(-sims)[:12] if sims[i]>0.15]


def energy_path(paths, mid):
    return paths.get(mid,(0,[]))[1]
