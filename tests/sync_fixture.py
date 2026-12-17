"""Explicit stateless MCP double. No Anki account, SDK or network forwarding."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from threading import Thread


JOB = "feedface12345678901234567890abcd"
RUNNING = dict(job_id=JOB, status="running")
SUCCESS = dict(job_id=JOB, status="success", phase="done", legal_directions=[], required=None,
               result=dict(outcome="NO_CHANGES", media_error=None), error=None,
               started_at=1797509197.6721652, finished_at=1797509197.738357)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        server = self.server
        req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        server.requests.append((self.path, dict(self.headers), req))
        method = req["method"]
        if method == "initialize":
            result = dict(protocolVersion="2025-06-18", capabilities={"tools": {}},
                          serverInfo=dict(name="fixture", version="0"))
        elif method == "notifications/initialized":
            self.send_response(202)
            self.end_headers()
            return
        elif method == "tools/call":
            args = req["params"]["arguments"]
            server.calls.append(args)
            if server.inspect:
                server.inspect(args)
            snapshot = server.replies.pop(0) if server.replies else None
            if snapshot is None:
                self.close_connection = True
                return
            if isinstance(snapshot, int):
                self.send_error(snapshot, "provider-private-secret")
                return
            if "isError" in snapshot:
                result = snapshot
            else:
                result = dict(content=[dict(type="text", text=json.dumps(snapshot, indent=2))],
                              isError=False)
                if not server.text_only:
                    result["structuredContent"] = snapshot
        else:
            self.send_error(400)
            return
        reply = dict(jsonrpc="2.0", id=req["id"], result=result)
        if method == "tools/call" and server.envelope:
            reply = server.envelope(reply)
        body = json.dumps(reply)
        mime = "application/json"
        if server.sse:
            mime = "text/event-stream; charset=utf-8"
            body = ": keep-alive\r\n\r\nevent: message\r\ndata: " + body + "\r\n\r\n"
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body.encode())))
        self.end_headers()
        self.wfile.write(body.encode())


def provider(test, *, sse=False):
    server = HTTPServer(("127.0.0.1", 0), Handler)
    test.addCleanup(server.server_close)
    server.sse = sse
    server.text_only = False
    server.calls = []
    server.requests = []
    server.inspect = server.envelope = None
    server.replies = [RUNNING, SUCCESS]
    thread = Thread(target=server.serve_forever, args=(0.01,), daemon=True)
    thread.start()
    test.addCleanup(thread.join)
    test.addCleanup(server.shutdown)
    return server
