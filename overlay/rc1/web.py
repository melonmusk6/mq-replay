"""Internal OpenAI-compatible adapter for a fixed inspection query."""
import json,re,secrets,time,os
from . import consult
from .meaning import match, eligible
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from .joint import inspect_sample,read_index,UNKNOWN

from .topics import resolve, inspect_topic

MODEL="rc1-inspection"
ID=re.compile(r"(?<![A-Z0-9_])MQFIXTURE[A-Z][0-9]{2}(?![A-Z0-9_])")
QUERY=re.compile(r"(?:请|帮我|查询|查看|一下|检验|检查|结果|是否|外观|合格|样片|的|吗|它|如何|结论|[ ?？。，！])+")
FOLLOWUP=re.compile(r"外观|合格|检验|检查|结果|结论")

def answer(messages,folder,index):
    turns=[m for m in messages if isinstance(m,dict) and m.get("role") in ("user","assistant")]
    if not turns or turns[-1]["role"]!="user":
        return UNKNOWN
    denied=False
    for i,m in enumerate(reversed(turns)):
        text=m.get("content")
        if not isinstance(text,str):
            return UNKNOWN
        text=text.strip().upper()
        if m["role"]=="assistant":
            denied=text==UNKNOWN
            continue
        topic=resolve(text)
        if topic is not None:
            # A topic turn is a boundary for prior sample references.
            return UNKNOWN if i else inspect_topic(topic,folder,index)
        if "MQFIXTURE" not in text:
            if os.getenv("RC1_SEMANTIC") == "1" and eligible(text):
                return UNKNOWN if i else inspect_topic(match(text),folder,index)
            if i==0 and not (QUERY.fullmatch(text) and FOLLOWUP.search(text)):
                return UNKNOWN
            denied=False
            continue
        # An invalid explicit reference ends the search, even if an older ID was valid.
        ids=ID.findall(text)
        if (denied or len(ids)!=1 or text.count("MQFIXTURE")!=1
                or not QUERY.fullmatch(ID.sub(" ",text))):
            return UNKNOWN
        return inspect_sample(folder,ids[0],index)
    return UNKNOWN

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def send(self,obj,status=200,stream=False):
        data=json.dumps(obj,ensure_ascii=False).encode()
        if stream:
            data=b"data: "+data+b"\n\ndata: [DONE]\n\n"
        self.send_response(status)
        self.send_header("Content-Type","text/event-stream" if stream else "application/json")
        self.send_header("Content-Length",str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def allowed(self):
        if secrets.compare_digest(self.headers.get("Authorization","").encode(),KEY):
            return True
        self.send({},401)
        return False

    def do_GET(self):
        if self.allowed():
            self.send(dict(object="list",data=[dict(id=name,object="model",owned_by="course",created=0) for name in (MODEL,consult.MODEL)]))

    def do_POST(self):
        if not self.allowed():
            return
        try:
            n=int(self.headers.get("Content-Length","0"))
            if not 0<n<=262144 or self.path!="/v1/chat/completions":
                raise ValueError()
            body=json.loads(self.rfile.read(n))
            model=body["model"]
            if not isinstance(body["messages"],list):
                raise ValueError()
            if model==consult.MODEL:
                result=consult.chat(body["messages"])
            elif model==MODEL:
                index=read_index(Path("/index/public.json"))
                result=answer(body["messages"],Path("/pages"),index)
            else:
                raise ValueError()
        except (KeyError,TypeError,ValueError,OSError,RecursionError,AttributeError):
            return self.send({},400)
        stream=bool(body.get("stream"))
        choice=dict(index=0,finish_reason="stop")
        choice["delta" if stream else "message"]=dict(role="assistant",content=result)
        self.send(dict(id="chatcmpl-"+secrets.token_hex(10),model=model,created=int(time.time()),
                       object="chat.completion.chunk" if stream else "chat.completion",choices=[choice]),stream=stream)

if __name__=="__main__":
    KEY=b"Bearer "+Path("/run/rc1.key").read_bytes().strip()
    ThreadingHTTPServer(("0.0.0.0",8123),Handler).serve_forever()
