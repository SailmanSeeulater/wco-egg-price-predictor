"""Backend service: runs the pipeline on start, then again on request.

POST /run     backtest every model and remake the forecasts
GET  /health  200 once the first run has finished
"""

import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PIPELINE = [sys.executable, str(Path(__file__).with_name("pipeline.py"))]
running = threading.Lock()


def run_baseline() -> tuple[int, str]:
    if not running.acquire(blocking=False):
        return 409, "The baseline is already running."
    try:
        result = subprocess.run(PIPELINE, stderr=subprocess.PIPE, text=True)
        if result.returncode:
            print(result.stderr, file=sys.stderr)
            cause = (result.stderr.strip().splitlines() or ["No error was reported."])[-1]
            return 500, f"The baseline didn’t finish. {cause}"
        return 200, "Done. The forecasts are up to date."
    finally:
        running.release()


class Handler(BaseHTTPRequestHandler):
    def reply(self, status: int, text: str) -> None:
        body = text.encode()
        self.send_response(status)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_request(self, code="-", size="-") -> None:
        if self.path != "/health":  # checked every few seconds
            super().log_request(code, size)

    def do_GET(self) -> None:
        self.reply(*((200, "ok") if self.path == "/health" else (404, "Not found")))

    def do_POST(self) -> None:
        self.reply(*(run_baseline() if self.path == "/run" else (404, "Not found")))


if __name__ == "__main__":
    subprocess.run(PIPELINE, check=True)
    ThreadingHTTPServer(("", 8000), Handler).serve_forever()
