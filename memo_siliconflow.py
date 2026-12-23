"""Local memo-field integration. No external requests without --execute."""
import argparse
from contextlib import contextmanager
from http.client import HTTPSConnection, HTTPException
import json
import os
from pathlib import Path
from unittest.mock import patch
import enrichment
from memo_field import Field

HOST = "api.siliconflow.cn"
EMBED = "Qwen/Qwen3-Embedding-4B"
RANK = "Qwen/Qwen3-Reranker-4B"


def usage_tokens(payload):
    for info in (payload.get("usage"), (payload.get("meta") or {}).get("tokens"),
                 (payload.get("meta") or {}).get("billed_units")):
        if isinstance(info,dict):
            for key in ("total_tokens","input_tokens","prompt_tokens"):
                value = info.get(key)
                if type(value) is int and value >= 0:
                    return value
    return None


class Client:
    endpoints = ("/v1/embeddings","/v1/rerank")
    def __init__(self, path, cap=3):
        self.path = path
        self.remaining = cap
        self.tokens = []

    def post(self, path, data):
        if path not in self.endpoints or self.remaining <= 0:
            raise ValueError("Endpoint or request limit blocked")
        conn = HTTPSConnection(HOST,443,timeout=30)
        try:
            conn.connect()
            token = Path(self.path).read_text(encoding="utf-8-sig").strip()
            if not token.isascii() or not token.isprintable() or len(token.split())!=1:
                raise ValueError("Check the local key file")
            self.remaining -= 1
            conn.request("POST",path,json.dumps(data).encode(),
                         {"Authorization":"Bearer "+token,"Content-Type":"application/json"})
            response = conn.getresponse()
            if response.status != 200:
                raise ValueError(f"SiliconFlow HTTP {response.status}")
            payload = json.load(response)
            self.tokens.append(usage_tokens(payload))
            return payload
        finally:
            conn.close()


@contextmanager
def connect_v05(client):
    """Use in a dedicated single-threaded process."""
    local = enrichment.post
    def post(path,data,port):
        if path in ("/v1/embeddings","/v1/rerank"):
            return client.post(path,data)
        return local(path,data,port)
    with patch.object(enrichment,"post",post),patch.dict(os.environ,
            MEMO_EMBED_MODEL=EMBED,MEMO_RERANK_MODEL=RANK):
        yield


def smoke(client):
    f = Field(":memory:","demo","public")
    try:
        with connect_v05(client):
            f.remember("Lin uses vLLM for inference.",enrich="rules")
            f.remember("Lin likes tea.")
            hits = f.recall("Which framework does Lin use for inference?",mode="enriched")["hits"]
            return bool(hits and "vLLM" in hits[0]["body"])
    finally:
        f.db.close()


if __name__=="__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--execute",action="store_true")
    p.add_argument("--key-file",default=os.getenv("SILICONFLOW_KEY_FILE"))
    args = p.parse_args()
    if not args.execute:
        print("Dry run. No key read. Maximum 3 requests to",HOST)
    elif not args.key_file:
        p.error("Specify --key-file")
    else:
        client = Client(args.key_file)
        try:
            print("Hit@1:",smoke(client),"reported tokens:",client.tokens)
        except (OSError,HTTPException) as e:
            p.exit(1,"Connection/file failure: "+str(getattr(e,"winerror",type(e).__name__)))
        except (ValueError,KeyError,TypeError,AttributeError) as e:
            p.exit(1,str(e) if str(e).startswith("SiliconFlow HTTP ") else "Invalid key file or model response")
