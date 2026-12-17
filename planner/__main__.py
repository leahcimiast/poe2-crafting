"""Run the local planner, with optional original artwork and public price lookups."""
import argparse
from http.client import HTTPConnection, HTTPException
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sys
from urllib.parse import parse_qs, urlsplit
import webbrowser

from .service import Planner, require
from .advisor import Advisor

ROOT = Path(__file__).with_name("web")
FILES = {"/":("index.html","text/html"),"/app.js":("app.js","text/javascript"),
         "/app.css":("app.css","text/css"),"/routes.js":("routes.js","text/javascript"),
         "/routes.css":("routes.css","text/css"), "/deals.css":("deals.css","text/css"),
         "/validation.css":("validation.css","text/css"),
         "/mechanics.css":("mechanics.css","text/css"),
         **{"/"+key+".js":(key+".js","text/javascript")
            for key in ("locale","tw-rules","tw-optimizer","tw-messages","deals","validation","mechanics")}}


def read_request(data):
    def unique(pairs):
        obj={}
        for k,v in pairs:
            require(k not in obj,"Duplicate JSON key.")
            obj[k]=v
        return obj
    def invalid(value):
        raise ValueError("Invalid numeric input.")
    require(len(data)<=128*1024,"Request too large.")
    return json.loads(data.decode("utf-8-sig"),object_pairs_hook=unique,parse_constant=invalid)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        # Neither clipboard data nor query terms should be logged.
        pass

    def reply(self, status, payload, mime="application/json"):
        data = payload if isinstance(payload,bytes) else json.dumps(
            payload,ensure_ascii=True,allow_nan=False,separators=(",",":")).encode()
        self.send_response(status)
        self.send_header("Content-Type",mime+"; charset=utf-8")
        self.send_header("Content-Length",str(len(data)))
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Cache-Control","no-store")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("Content-Security-Policy","default-src 'self'; img-src 'self' https://cdn.poe2db.tw/image/ https://web.poecdn.com/gen/image/; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(data)

    def dispatch(self):
        hosts = {f"{h}:{self.server.server_port}" for h in ("127.0.0.1","localhost")}
        if self.headers.get("Host") not in hosts or self.headers.get("Origin") not in {None,*("http://"+h for h in hosts)}:
            return self.reply(403,{"error":"Use the local app address."})
        planner = self.server.planner
        parsed = urlsplit(self.path)
        if self.command == "GET":
            if parsed.path == "/favicon.ico":
                return self.reply(204,b"","image/x-icon")
            if parsed.path in FILES:
                file,mime=FILES[parsed.path]
                return self.reply(200,(ROOT/file).read_bytes(),mime)
            query={k:v[0] for k,v in parse_qs(parsed.query,max_num_fields=12).items()}
            if parsed.path=="/api/catalog":
                return self.reply(200,planner.summary)
            if parsed.path=="/api/zh":
                return self.reply(200,planner.locale)
            if parsed.path=="/api/validation":
                from .validation import historical
                return self.reply(200,historical(planner))
            if parsed.path=="/api/materials":
                return self.reply(200,{k:planner.art.get(k,"") for k in sorted(self.server.advisor.materials)})
            if parsed.path=="/api/search":
                return self.reply(200,planner.search(query.get("q",""),query.get("category",""),
                                  query.get("role",""),int(query.get("page",1))))
            if parsed.path=="/api/item":
                return self.reply(200,planner.item(query.get("id","")))
        elif parsed.path in ("/api/check","/api/parse","/api/leagues","/api/market","/api/optimize","/api/benchmark","/api/mechanics"):
            require(self.headers.get_content_type()=="application/json","Expected JSON.")
            n=int(self.headers.get("Content-Length","0"))
            require(0<n<=128*1024,"Invalid request size.")
            payload=read_request(self.rfile.read(n))
            advisor=self.server.advisor
            if parsed.path=="/api/benchmark":
                from .validation import live
                return self.reply(200,live(advisor,payload))
            fn={"/api/check":planner.check,"/api/parse":planner.parse,
                "/api/leagues":lambda _:advisor.leagues(),"/api/market":advisor.quote,
                "/api/optimize":advisor.optimize,"/api/mechanics":advisor.mechanics}[parsed.path]
            return self.reply(200,fn(payload))
        self.reply(404,{"error":"Unknown route."})

    def do_GET(self):
        self.connection.settimeout(15)
        try:
            self.dispatch()
        except (BrokenPipeError, ConnectionError, TimeoutError):
            pass
        except (ValueError, RecursionError, OverflowError) as exc:
            self.reply(400,{"error":str(exc)[:180]})
        except Exception as exc:
            print("Local request failed",type(exc).__name__,file=sys.stderr)
            self.reply(500,{"error":"Could not evaluate this input."})

    do_POST = do_GET


def make_server(planner,port):
    srv=ThreadingHTTPServer(("127.0.0.1",port),Handler)
    srv.planner=planner
    srv.advisor=Advisor(planner)
    return srv


def same_snapshot(port,app):
    client=HTTPConnection("127.0.0.1",port,timeout=1)
    try:
        client.request("GET","/api/catalog")
        response=client.getresponse()
        return response.status==200 and json.loads(response.read(131072)) == app.summary
    except (ValueError, OSError, HTTPException, RecursionError):
        return False
    finally:
        client.close()


def main():
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument("--port",type=int,default=8876)
    arg.add_argument("--open",action="store_true",help="Open the local app after starting it.")
    arg.add_argument("--query",choices=["catalog","search","item","check","parse","optimize","leagues","market","mechanics"],
                     help="Read one UTF-8 JSON request on stdin and exit.")
    args=arg.parse_args()
    app=Planner()
    if args.query:
        try:
            data=read_request(sys.stdin.buffer.read(131073) or b"{}")
            advisor=Advisor(app)
            result={"catalog":lambda _:app.summary,"search":lambda d:app.search(**d),
                    "item":lambda d:app.item(d["id"]),"check":app.check,"parse":app.parse,
                    "market":advisor.quote,"leagues":lambda _:advisor.leagues(),
                    "optimize":advisor.optimize,"mechanics":advisor.mechanics}[args.query](data)
            print(json.dumps(result,ensure_ascii=True,allow_nan=False))
        except (ValueError,TypeError,KeyError) as exc:
            arg.error(str(exc))
        return
    try:
        srv=make_server(app,args.port)
    except OSError:
        if not args.open or not args.port:
            raise
        if same_snapshot(args.port,app):
            webbrowser.open(f"http://127.0.0.1:{args.port}/")
            return
        srv=make_server(app,0)
    with srv:
        url=f"http://127.0.0.1:{srv.server_port}/"
        print("Craft Atlas",url,"  Stop with Ctrl+C",flush=True)
        if args.open:
            webbrowser.open(url)
        try:
            srv.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
