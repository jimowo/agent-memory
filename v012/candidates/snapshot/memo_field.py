"""Memo Field · local, scoped, versioned agent memory."""
import argparse
import inspect
import json
import re
import sqlite3
import sys
import unicodedata
from datetime import datetime, timezone
from uuid import uuid4
from retrieval import rewrite, fuse
import graph
import activation
import enrichment
from datetime import date


def timestamp(value=None):
    dt = datetime.now(timezone.utc) if value is None else datetime.fromisoformat(value)
    if dt.tzinfo is None:
        raise ValueError("timezone required")
    return dt.astimezone(timezone.utc).isoformat(timespec="microseconds")


def terms(text, query=False):
    words = re.findall(r"[\u3400-\u9fff]+|[a-z0-9]+(?:\.[0-9]+)*|[^\W_]",
                       unicodedata.normalize("NFKC", text).casefold())
    result = []
    for w in words:
        if "\u3400" <= w[0] <= "\u9fff":
            if not query or len(w) == 1:
                result.extend(w)
            result.extend(w[i:i+2] for i in range(len(w)-1))
        else:
            result.append(w)
    return list(dict.fromkeys(result))


SCHEMA = """
CREATE TABLE IF NOT EXISTS memories(
 id INTEGER PRIMARY KEY AUTOINCREMENT, owner TEXT, space TEXT, name TEXT,
 body TEXT, kind TEXT, source TEXT, created TEXT, start TEXT, end TEXT,
 status TEXT, base INTEGER, votes INTEGER DEFAULT 0);
CREATE UNIQUE INDEX IF NOT EXISTS current_key ON memories(owner,space,name)
 WHERE status='active';
CREATE INDEX IF NOT EXISTS history ON memories(owner,space,name,created);
CREATE INDEX IF NOT EXISTS exact_body ON memories(owner,space,body,kind) WHERE name IS NULL;
CREATE INDEX IF NOT EXISTS proposals ON memories(base,status);
CREATE VIRTUAL TABLE IF NOT EXISTS idx USING fts5(scope,keywords,tokenize='unicode61');
CREATE TABLE IF NOT EXISTS calls(
 id TEXT PRIMARY KEY, owner TEXT, space TEXT, created TEXT, at_time TEXT);
CREATE TABLE IF NOT EXISTS hits(
 call TEXT REFERENCES calls ON DELETE CASCADE,
 mid INTEGER REFERENCES memories ON DELETE CASCADE,
 score REAL, vote INTEGER, PRIMARY KEY(call,mid));
CREATE INDEX IF NOT EXISTS by_memory ON hits(mid);
"""


class Field:
    def __init__(self, path, user, space):
        if not user.strip() or not space.strip():
            raise ValueError("empty user or space")
        self.scope = (user, space)
        self.token = "s" + json.dumps(self.scope).encode().hex()
        self.db = sqlite3.connect(path, timeout=10)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.executescript(SCHEMA)
        with self.db as db:
            db.execute("BEGIN IMMEDIATE")
            if "session" not in {r["name"] for r in db.execute("PRAGMA table_info(memories)")}:
                db.execute("ALTER TABLE memories ADD COLUMN session TEXT DEFAULT ''")
                db.execute("CREATE INDEX thread ON memories(owner,space,session,id)")
                db.execute("CREATE VIRTUAL TABLE stems USING fts5(scope,keywords,tokenize='porter unicode61')")
                db.execute("INSERT INTO stems(rowid,scope,keywords) SELECT rowid,scope,keywords FROM idx")
            graph.migrate(db)
            activation.install(db)
            enrichment.install(db)
            if "via" not in {r["name"] for r in db.execute("PRAGMA table_info(hits)")}:
                db.execute("ALTER TABLE hits ADD COLUMN via TEXT DEFAULT '[]'")
            db.execute("""CREATE TABLE IF NOT EXISTS path_nodes(
                        node INTEGER REFERENCES memories(id) ON DELETE CASCADE,
                        call TEXT, mid INTEGER, PRIMARY KEY(node,call,mid),
                        FOREIGN KEY(call,mid) REFERENCES hits(call,mid) ON DELETE CASCADE)""")

    def rows(self, sql, *args):
        return [dict(r) for r in self.db.execute(sql, args)]

    def remember(self, text: str, key: str = "", kind: str = "fact",
                 source: str = "", replace: bool = False, session: str = "",
                 reference_date: str = "", importance: float = 0.5, infer_key: bool = False,
                 enrich: str = ""):
        """Save one memory. Optional enrich: rules or llm. Use a different key per turn. Changes require review by default."""
        if not 0<=importance<=1:
            raise ValueError("importance must be in [0,1]")
        text, key = text.strip(), key.strip()
        if infer_key:
            if key:
                raise ValueError("choose key or infer_key")
            subject, relation, value = graph.extract(text)
            key = f"fact/{subject}/{relation}"
            kind = "dynamic"
        tokens = terms(key + " " + text)
        if not text or not tokens or len(text)+len(key)>16000 or kind not in ("fact","dynamic","procedure","gotcha"):
            raise ValueError("invalid text or kind")
        reference = date.fromisoformat(reference_date or timestamp()[:10]).isoformat()
        if enrich:
            context,prev = self._previous(session,kind,key=key)
            prepared = enrichment.prepare(text,prev,reference,enrich,terms)
        with self.db as db:
            db.execute("BEGIN IMMEDIATE")
            now = timestamp()
            if enrich and self._previous(session,kind,key=key)[0]!=context:
                raise ValueError("session changed during enrichment; retry")
            if key:
                old = db.execute("SELECT * FROM memories WHERE owner=? AND space=? AND status='active' AND name=?",
                                 (*self.scope,key)).fetchone()
            else:
                old = db.execute("SELECT * FROM memories WHERE owner=? AND space=? AND name IS NULL AND body=? AND kind=? AND session=?",
                                 (*self.scope,text,kind,session)).fetchone()
            if old and old["kind"] == kind:
                if old["body"] == text:
                    return dict(old)
                if infer_key:
                    try:
                        prior = graph.extract(old["body"])
                    except ValueError:
                        prior = None
                    if prior and prior[:2] == (subject,relation) and prior[2].casefold()==value.casefold():
                        return dict(old)
            pending = bool(old and not replace)
            if pending:
                same = db.execute("SELECT * FROM memories WHERE base=? AND body=? AND kind=? AND status='pending'",
                                  (old["id"],text,kind)).fetchone()
                if same:
                    return dict(same)
            elif old:
                self._retire(old["id"], now)
            mid = db.execute("""INSERT INTO memories(owner,space,name,body,kind,source,created,start,status,base,session)
                 VALUES(?,?,?,?,?,?,?,?,?,?,?)""", (*self.scope,key or None,text,kind,source,now,
                 None if pending else now,"pending" if pending else "active",old["id"] if old else None,session)).lastrowid
            db.execute("INSERT INTO idx(rowid,scope,keywords) VALUES(?,?,?)",
                       (mid,self.token," ".join(tokens)))
            db.execute("INSERT INTO stems(rowid,scope,keywords) VALUES(?,?,?)",
                       (mid,self.token," ".join(tokens)))
            graph.index(db,mid,*self.scope,text,reference,importance)
            if enrich:
                enrichment.store(self,mid,context,prepared)
            return self._get(mid)

    def _previous(self,session,kind,before=None,key=""):
        if session:
            row = self.db.execute("""SELECT id,body FROM memories WHERE owner=? AND space=?
                AND session=? AND kind=? AND status='active' AND id<? AND (name IS NULL OR name<>?)
                ORDER BY id DESC LIMIT 1""",
                (*self.scope,session,kind,before or 9223372036854775807,key)).fetchone()
            if row:
                return row["id"],row["body"]
        return None,""

    def profile(self, mid: int, rebuild: str = ""):
        """Read derived annotations. Optionally rebuild one active row using rules or llm."""
        m = self._get(mid)
        if m["status"]!="active":
            raise ValueError("only active records have a current profile")
        if rebuild:
            day = self.db.execute("SELECT reference FROM events WHERE mid=?",(mid,)).fetchone()[0]
            context,prev = self._previous(m["session"],m["kind"],mid)
            data = enrichment.prepare(m["body"],prev,day,rebuild,terms)
            with self.db as db:
                db.execute("BEGIN IMMEDIATE")
                if self._get(mid)["status"]!="active" or self._previous(m["session"],m["kind"],mid)[0]!=context:
                    raise ValueError("memory changed during enrichment; retry")
                enrichment.store(self,mid,context,data)
        row = self.db.execute("""SELECT v.context,v.payload FROM views05 v JOIN memories m ON m.id=v.mid
            LEFT JOIN memories p ON p.id=v.context WHERE v.mid=? AND m.status='active'
            AND (v.context IS NULL OR p.status='active')""",(mid,)).fetchone()
        return dict(id=mid,source=m["source"],context=row["context"] if row else None,
                    annotations=json.loads(row["payload"]) if row else None)

    def _get(self, mid):
        rows = self.rows("SELECT * FROM memories WHERE owner=? AND space=? AND id=?",*self.scope,mid)
        if not rows:
            raise ValueError("unknown memory")
        return rows[0]

    def _retire(self, mid, now):
        self.db.execute("UPDATE memories SET status='past',end=? WHERE id=?", (now,mid))
        self.db.execute("UPDATE memories SET status='rejected' WHERE base=? AND status='pending'",(mid,))

    def conflicts(self):
        """List pending changes and the values they would replace."""
        return self.rows("""SELECT m.*, b.body AS previous FROM memories m JOIN memories b ON b.id=m.base
            WHERE m.owner=? AND m.space=? AND m.status='pending' ORDER BY m.id""",*self.scope)

    def resolve(self, mid: int, accept: bool):
        """Approve or reject a pending memory by id."""
        with self.db as db:
            db.execute("BEGIN IMMEDIATE")
            m = self._get(mid)
            if m["status"] != "pending":
                raise ValueError("not pending")
            if accept:
                now = timestamp()
                self._retire(m["base"],now)
                db.execute("UPDATE memories SET status='active',start=? WHERE id=?", (now,mid))
            else:
                db.execute("UPDATE memories SET status='rejected' WHERE id=?", (mid,))
            return self._get(mid)

    def timeline(self, key: str):
        """List all versions of a key, including rejected proposals."""
        return self.rows("SELECT * FROM memories WHERE owner=? AND space=? AND name=? ORDER BY id",*self.scope,key)

    def _rank(self, index, tokens, at, kind, limit):
        match = "scope:" + self.token + " AND keywords:(" + " OR ".join('"'+t+'"' for t in tokens) + ")"
        return self.rows(f"""SELECT m.id,m.name,m.body,m.kind,m.source,m.start,m.end,m.session,
            -bm25({index},0,1)*(1+0.05*max(-5,min(5,m.votes))) AS score
            FROM {index} JOIN memories m ON m.id={index}.rowid WHERE {index} MATCH ?
            AND m.owner=? AND m.space=? AND m.start<=? AND (m.end IS NULL OR m.end>?)
            AND (?='' OR m.kind=?) ORDER BY score DESC,m.id DESC LIMIT ?""",
            match,*self.scope,at,at,kind,kind,limit)

    def _adjacent(self, row, at, kind):
        for op, order in (("<","DESC"),(">","ASC")):
            yield from self.rows(f"""SELECT id,name,body,kind,source,start,end,session FROM memories
                WHERE owner=? AND space=? AND session=? AND id {op} ?
                AND start<=? AND (end IS NULL OR end>?) AND (?='' OR kind=?)
                ORDER BY id {order} LIMIT 1""",*self.scope,row["session"],row["id"],at,at,kind,kind)

    def episode(self, mid: int, as_of: str = "", kind: str = ""):
        """Show source IDs in this event and related events from other sessions."""
        with self.db as db:
            db.execute("BEGIN")
            corpus = activation.snapshot(self,timestamp(as_of or None),kind,bool(as_of))
            if mid not in corpus.docs:
                raise ValueError("unknown or invisible memory")
            return corpus.episodes(mid)

    def recall(self, query: str, limit: int = 5, as_of: str = "", kind: str = "", mode: str = "graph",
               half_life_days: int = 0):
        """Search graph or enriched views, field, vector, hybrid or classic."""
        if mode not in ("classic","hybrid","graph","field","vector","enriched") or half_life_days<0:
            raise ValueError("invalid mode or half life")
        tokens = terms(query, True)
        if not 1 <= limit <= 50 or not 1 <= len(tokens) <= 64:
            raise ValueError("require 1-64 query terms and limit 1-50")
        call = uuid4().hex
        with self.db as db:
            db.execute("BEGIN" if mode=="enriched" else "BEGIN IMMEDIATE")
            now = timestamp()
            at = timestamp(as_of) if as_of else now
            if mode == "classic":
                hits = self._rank("idx",tokens,at,kind,limit)
            else:
                focus, expanded = rewrite(query,tokens,terms)
                size = max(24,limit)
                exact = self._rank("idx",focus,at,kind,size)
                stem = self._rank("stems",expanded,at,kind,size) if expanded else []
                hits = fuse(exact,stem,focus,lambda row:self._adjacent(row,at,kind))
                if mode in ("graph","field","vector","enriched"):
                    related = graph.concepts(focus)
                    if related:
                        hits = graph.blend(hits,self._rank("stems",related,at,kind,size),focus)
                    day = graph.event_day(query,at[:10])
                    if mode=="enriched":
                        combined = {h["id"]:h for h in hits}
                        for extra in enrichment.search(self,query,focus,at,kind,size):
                            if extra["id"] in combined:
                                combined[extra["id"]]["score"] += extra["score"]
                            else:
                                combined[extra["id"]] = extra
                        hits = sorted(combined.values(),key=lambda h:-h["score"])
                    hits = graph.spread(self,hits,query,at,kind,day,half_life_days)
                    if mode=="enriched":
                        hits = enrichment.rerank(query,hits)
                    if mode in ("field","vector"):
                        corpus = activation.snapshot(self,at,kind,bool(as_of))
                        hits = corpus.activate(hits,focus,at,half_life_days,mode=="vector")
                hits = hits[:limit]
            db.execute("INSERT INTO calls VALUES(?,?,?,?,?)",(call,*self.scope,now,at))
            db.executemany("INSERT INTO hits(call,mid,score,via) VALUES(?,?,?,?)",
                           [(call,h["id"],h["score"],json.dumps(h.get("via",[]))) for h in hits])
            db.executemany("INSERT INTO path_nodes VALUES(?,?,?)",
                           [(node,call,h["id"]) for h in hits for node in h.get("via_ids",[])])
        return {"call_id":call,"hits":hits}

    def explain(self, call_id: str):
        """Show saved ranking scores, sources and feedback for one recall."""
        results = self.rows("""SELECT c.at_time,h.mid,m.name,m.source,h.score,h.vote,h.via FROM calls c
            JOIN hits h ON c.id=h.call JOIN memories m ON m.id=h.mid
            WHERE c.owner=? AND c.space=? AND c.id=? ORDER BY h.score DESC,h.mid DESC""",*self.scope,call_id)
        for row in results:
            row["via"] = json.loads(row["via"])
        return results

    def outcome(self, call_id: str, mid: int, helpful: bool):
        """Give one feedback vote for a returned memory."""
        with self.db as db:
            vote = 1 if helpful else -1
            if not db.execute("""UPDATE hits SET vote=? WHERE call=? AND mid=? AND vote IS NULL
                   AND call IN (SELECT id FROM calls WHERE owner=? AND space=?)""",
                   (vote,call_id,mid,*self.scope)).rowcount:
                raise ValueError("unknown or already rated hit")
            db.execute("UPDATE memories SET votes=votes+? WHERE id=?", (vote,mid))
            return {"vote":vote}

    def forget(self, mid: int):
        """Permanently remove this memory and all versions sharing its key in this scope."""
        with self.db as db:
            db.execute("BEGIN IMMEDIATE")
            m = self._get(mid)
            ids = self.rows("SELECT id FROM memories WHERE owner=? AND space=? AND (id=? OR name=?)",
                            *self.scope,mid,m["name"])
            # Other results can contain a path through a now-forgotten fact.
            for item in ids:
                db.execute("""UPDATE hits SET via='[]' WHERE (call,mid) IN
                              (SELECT call,mid FROM path_nodes WHERE node=?)""",(item["id"],))
                db.execute("DELETE FROM idx WHERE rowid=?", (item["id"],))
                db.execute("DELETE FROM stems WHERE rowid=?", (item["id"],))
                db.execute("DELETE FROM memories WHERE id=?", (item["id"],))
            return {"deleted":len(ids)}


TOOLS = ("remember","recall","timeline","conflicts","resolve","explain","outcome","forget","episode","profile")


def schema(name):
    fn = getattr(Field,name)
    props, required = {}, []
    for k,p in inspect.signature(fn).parameters.items():
        if k == "self":
            continue
        props[k] = {"type":{str:"string",bool:"boolean",int:"integer",float:"number"}[p.annotation]}
        if p.default is inspect.Parameter.empty:
            required.append(k)
        else:
            props[k]["default"] = p.default
    return {"name":name,"description":fn.__doc__,"inputSchema":{
        "type":"object","properties":props,"required":required,"additionalProperties":False}}


def invoke(field,name,args):
    if name not in TOOLS or not isinstance(args,dict):
        raise ValueError("invalid tool or arguments")
    fn = getattr(field,name)
    sig = inspect.signature(fn)
    bound = sig.bind(**args)
    for k,v in bound.arguments.items():
        if sig.parameters[k].annotation is float and type(v) is int:
            continue
        if type(v) is not sig.parameters[k].annotation:
            raise ValueError("wrong type for "+k)
    return fn(**args)


def serve(field):
    version = "2025-06-18"
    for line in sys.stdin:
        reply = {"jsonrpc":"2.0","id":None}
        try:
            req = json.loads(line)
            if not isinstance(req,dict) or req.get("jsonrpc")!="2.0":
                raise ValueError("invalid request")
            if "id" not in req:
                continue
            reply["id"] = req["id"]
            method, params = req["method"], req.get("params",{})
            if method == "initialize":
                reply["result"] = {"protocolVersion":version,"capabilities":{"tools":{}},
                                   "serverInfo":{"name":"memo-field","version":"0.5.0"}}
            elif method == "ping":
                reply["result"] = {}
            elif method == "tools/list":
                reply["result"] = {"tools":[schema(n) for n in TOOLS]}
            elif method == "tools/call":
                try:
                    result = invoke(field,params["name"],params.get("arguments",{}))
                    content, failed = json.dumps(result,ensure_ascii=False),False
                except (TypeError,ValueError,sqlite3.Error,OverflowError) as exc:
                    content, failed = str(exc),True
                reply["result"] = {"content":[{"type":"text","text":content}],"isError":failed}
            else:
                reply["error"] = {"code":-32601,"message":"Unknown method"}
        except (ValueError,TypeError,KeyError,AttributeError) as exc:
            reply["error"] = {"code":-32600,"message":str(exc)}
        print(json.dumps(reply),flush=True)


if __name__ == "__main__":
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="memo-field · 记忆场")
    parser.add_argument("--db",default="memo.sqlite")
    parser.add_argument("--user",default="local")
    parser.add_argument("--space",default="default")
    parser.add_argument("command",choices=(*TOOLS,"mcp","tools"))
    parser.add_argument("arguments",nargs="?",default="{}",help="JSON object or - for stdin")
    opts = parser.parse_args()
    if opts.command == "tools":
        print(json.dumps([schema(n) for n in TOOLS],indent=2))
        sys.exit()
    field = Field(opts.db,opts.user,opts.space)
    try:
        if opts.command == "mcp":
            serve(field)
        else:
            payload = sys.stdin.read() if opts.arguments=="-" else opts.arguments
            print(json.dumps(invoke(field,opts.command,json.loads(payload)),ensure_ascii=False,indent=2))
    except (ValueError,TypeError,sqlite3.Error,OverflowError) as exc:
        parser.error(str(exc))
    finally:
        field.db.close()
