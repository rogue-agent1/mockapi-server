#!/usr/bin/env python3
"""apimocker - Spin up mock REST APIs from a JSON config. Zero deps."""
import json, sys, re, os
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

class MockHandler(BaseHTTPRequestHandler):
    routes = {}
    
    def log_message(self, fmt, *args):
        sys.stderr.write(f"[{self.log_date_time_string()}] {fmt % args}\n")
    
    def handle_request(self):
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        method = self.command
        key = f"{method} {path}"
        
        # Exact match first
        route = self.routes.get(key)
        
        # Pattern match (simple :param style)
        if not route:
            for rkey, rval in self.routes.items():
                rmethod, rpath = rkey.split(" ", 1)
                if rmethod != method: continue
                pattern = re.sub(r':(\w+)', r'(?P<\1>[^/]+)', rpath)
                m = re.fullmatch(pattern, path)
                if m:
                    route = {**rval, "_params": m.groupdict()}
                    break
        
        if not route:
            self.send_response(404)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"error": "not found", "path": path}).encode())
            return
        
        status = route.get("status", 200)
        headers = route.get("headers", {})
        body = route.get("body", {})
        delay = route.get("delay", 0)
        
        if delay:
            import time; time.sleep(delay / 1000)
        
        # Inject params into body if it's a template
        if "_params" in route and isinstance(body, dict):
            body = json.loads(json.dumps(body).replace("{{id}}", str(route["_params"].get("id", ""))))
        
        self.send_response(status)
        self.send_header("Content-Type", headers.get("Content-Type", "application/json"))
        for k, v in headers.items():
            if k != "Content-Type": self.send_header(k, v)
        self.end_headers()
        
        if isinstance(body, (dict, list)):
            self.wfile.write(json.dumps(body, indent=2).encode())
        else:
            self.wfile.write(str(body).encode())
    
    do_GET = handle_request
    do_POST = handle_request
    do_PUT = handle_request
    do_DELETE = handle_request
    do_PATCH = handle_request

def cmd_serve(args):
    if not args:
        print("Usage: apimocker serve <routes.json> [--port PORT]")
        sys.exit(1)
    config_file = args[0]
    port = 8080
    if "--port" in args:
        port = int(args[args.index("--port") + 1])
    
    with open(config_file) as f:
        config = json.load(f)
    
    routes = {}
    for r in config.get("routes", config if isinstance(config, list) else []):
        key = f"{r.get('method','GET')} {r['path']}"
        routes[key] = r
    
    MockHandler.routes = routes
    server = HTTPServer(("127.0.0.1", port), MockHandler)
    print(f"🚀 Mock API running on http://127.0.0.1:{port}")
    print(f"   {len(routes)} route(s) loaded from {config_file}")
    for k in sorted(routes): print(f"   • {k}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")

def cmd_init(args):
    """Generate a sample routes.json"""
    sample = {"routes": [
        {"method": "GET", "path": "/api/health", "status": 200, "body": {"status": "ok"}},
        {"method": "GET", "path": "/api/users", "status": 200, "body": [{"id": 1, "name": "Alice"}, {"id": 2, "name": "Bob"}]},
        {"method": "GET", "path": "/api/users/:id", "status": 200, "body": {"id": "{{id}}", "name": "User"}},
        {"method": "POST", "path": "/api/users", "status": 201, "body": {"id": 3, "created": True}},
        {"method": "DELETE", "path": "/api/users/:id", "status": 204, "body": ""},
        {"method": "GET", "path": "/api/slow", "status": 200, "body": {"data": "delayed"}, "delay": 2000}
    ]}
    out = args[0] if args else "routes.json"
    with open(out, "w") as f: json.dump(sample, f, indent=2)
    print(f"Created {out} with {len(sample['routes'])} sample routes")

CMDS = {"serve": cmd_serve, "init": cmd_init}

if __name__ == "__main__":
    args = sys.argv[1:]
    if not args or args[0] in ("-h","--help"):
        print("apimocker - Mock REST API server")
        print("Commands:")
        print("  serve <routes.json> [--port PORT]  — start mock server")
        print("  init [output.json]                 — generate sample config")
        sys.exit(0)
    cmd = args[0]
    if cmd not in CMDS: print(f"Unknown: {cmd}"); sys.exit(1)
    CMDS[cmd](args[1:])
