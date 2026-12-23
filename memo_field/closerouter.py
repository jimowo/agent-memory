"""Chat only. Never forward the local credential to other providers."""
import json
import os
from http.client import HTTPSConnection, HTTPException
from pathlib import Path
from .cached_sf import Cached

HOST="www.closerouter.site"
PATH="/v1/chat/completions"
KEY=Path(os.environ.get("MEMO_CLOSEROUTER_KEY_FILE", Path(__file__).resolve().parents[1] / "closerouter-key.txt"))
QA="cannbot-qwen3.8-flash"
JUDGE="deepseek-v4-flash"
BLIND=["glm-5.3-flash",JUDGE,QA]

def model(component):
    default={"WRITE":QA,"QA":QA,"JUDGE":JUDGE}.get(component,"")
    return os.getenv("MEMO_"+component+"_MODEL",default).strip()

def complete(data):
    try:
        token=KEY.read_text(encoding="utf-8-sig").strip()
    except (OSError,UnicodeError):
        raise ValueError("Cannot read closerouter-key.txt") from None
    if not token.isascii() or not token.isprintable() or len(token.split())!=1:
        raise ValueError("Invalid CloseRouter key file")
    payload=dict(data)
    payload.pop("enable_thinking",None)
    payload["thinking"]={"type":"disabled"}
    conn=HTTPSConnection(HOST,443,timeout=90)
    try:
        conn.request("POST",PATH,json.dumps(payload).encode(),
                     {"Authorization":"Bearer "+token,"Content-Type":"application/json"})
        response=conn.getresponse()
        if response.status!=200:
            raise ValueError(f"CloseRouter HTTP {response.status}")
        result=json.load(response)
        if not isinstance(result,dict) or not result.get("choices"):
            raise ValueError("Invalid CloseRouter response")
        return result
    finally:
        conn.close()

class Chat(Cached):
    endpoints=(PATH,)

    def __init__(self,path,cap,folder=Path(".cache")):
        super().__init__(KEY if path is not None else None,cap,Path(folder)/"closerouter")

    def transport(self,path,data):
        if self.path is None or path!=PATH or self.remaining<=0:
            raise ValueError("CloseRouter endpoint or request limit blocked")
        self.remaining-=1
        return complete(data)
