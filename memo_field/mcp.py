"""MCP stdio server and shared tool schemas."""
import inspect
import json
import sqlite3
import sys

from ._version import __version__
from .field import Field

TOOLS = ("remember","recall","timeline","conflicts","resolve","explain","outcome","forget","episode","profile","ask","dependencies","validate_lock","render_lock","review_answer","ask_trace")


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
                                   "serverInfo":{"name":"memo-field","version":__version__}}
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
