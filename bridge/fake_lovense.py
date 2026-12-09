"""Stands in for Lovense Remote's Game Mode with one fake toy, to test without hardware.

Run: python fake_lovense.py   then start the app with:  AbioticLovense.exe http://127.0.0.1:20999/command
Prints every command it receives.
"""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer

TOYS = json.dumps({"fake01": {"id": "fake01", "name": "Fake toy", "status": 1}})


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        cmd = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if cmd.get("command") == "GetToys":
            reply = {"code": 200, "data": {"toys": TOYS}, "type": "OK"}
        else:
            print(f"{cmd.get('action')}  (timeSec={cmd.get('timeSec')})", flush=True)
            reply = {"code": 200, "type": "ok"}
        body = json.dumps(reply).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    print("Fake Lovense on http://127.0.0.1:20999/command", flush=True)
    HTTPServer(("127.0.0.1", 20999), Handler).serve_forever()
