import json
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs
from engine.models import Task
from engine.planner_engine import PlannerEngine

BASE_DIR = Path(__file__).resolve().parent
ENGINE = PlannerEngine(BASE_DIR / "data")

class PlannerRequestHandler(BaseHTTPRequestHandler):
    def _send_json(self, status_code: int, payload: dict):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, file_path: Path, content_type: str):
        if not file_path.exists():
            self.send_error(404, "File Not Found")
            return
        data = file_path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)

        if path == "/":
            self._send_file(BASE_DIR / "templates" / "index.html", "text/html; charset=utf-8")
        elif path == "/static/style.css":
            self._send_file(BASE_DIR / "static" / "style.css", "text/css; charset=utf-8")
        elif path == "/static/app.js":
            self._send_file(BASE_DIR / "static" / "app.js", "application/javascript; charset=utf-8")
        elif path == "/api/traverse/deadline":
            t0 = time.perf_counter()
            items = ENGINE.traverse_deadline()
            us = round((time.perf_counter() - t0) * 1_000_000, 2)
            self._send_json(200, {"items": items, "elapsed_us": us, "structure": "DeadlineBST (In-Order)"})
        elif path == "/api/traverse/hierarchy":
            t0 = time.perf_counter()
            items = ENGINE.traverse_hierarchy()
            us = round((time.perf_counter() - t0) * 1_000_000, 2)
            self._send_json(200, {"items": items, "elapsed_us": us, "structure": "LifeGoalTree (Pre-Order)"})
        elif path == "/api/archive":
            t0 = time.perf_counter()
            items = ENGINE.get_completed_archive()
            us = round((time.perf_counter() - t0) * 1_000_000, 2)
            self._send_json(200, {"items": items, "elapsed_us": us, "structure": "completed_tasks.csv Archive"})
        elif path == "/api/search":
            task_id = qs.get("id", [""])[0].strip()
            keyword = qs.get("q", [""])[0].strip()
            t0 = time.perf_counter()
            if task_id:
                found = ENGINE.search_by_id(task_id)
                us = round((time.perf_counter() - t0) * 1_000_000, 2)
                self._send_json(200, {
                    "items": [found.to_dict()] if found else [],
                    "elapsed_us": us,
                    "structure": "CustomHashTable O(1)"
                })
            else:
                matches = [t.to_dict() for t in ENGINE.search_by_keyword(keyword)]
                us = round((time.perf_counter() - t0) * 1_000_000, 2)
                self._send_json(200, {
                    "items": matches,
                    "elapsed_us": us,
                    "structure": "HashTable Scan O(n)"
                })
        else:
            self.send_error(404, "Endpoint Not Found")

    def do_POST(self):
        parsed = urlparse(self.path)
        content_len = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(content_len).decode("utf-8") if content_len > 0 else "{}"
        data = json.loads(raw)

        if parsed.path == "/api/tasks":
            t0 = time.perf_counter()
            parent = data.get("parent_goal", "ROOT").strip() or "ROOT"
            task = Task(
                task_id=data.get("task_id", "").strip(),
                title=data.get("title", "").strip(),
                category=data.get("category", "Academic").strip(),
                due_date=data.get("due_date", "").strip(),
                parent_goal=parent,
                status=data.get("status", "Todo").strip(),
                is_locked=False,
            )
            if not task.title or not task.due_date:
                self._send_json(400, {"error": "Title and due_date are required."})
                return
            ok = ENGINE.insert_item(task)
            us = round((time.perf_counter() - t0) * 1_000_000, 2)
            if not ok:
                self._send_json(409, {"error": f"Duplicate Task ID: {task.task_id}"})
                return
            self._send_json(201, {"message": f"Inserted {task.task_id}", "task_id": task.task_id, "elapsed_us": us})

        elif parsed.path == "/api/tasks/toggle":
            updated, msg = ENGINE.toggle_status(data.get("task_id", "").strip())
            if not updated:
                self._send_json(403, {"error": msg})
                return
            self._send_json(200, {"task": updated.to_dict()})
        else:
            self.send_error(404, "Endpoint Not Found")

    def do_DELETE(self):
        parsed = urlparse(self.path)
        if parsed.path.startswith("/api/tasks/"):
            task_id = parsed.path.split("/api/tasks/")[-1].strip()
            t0 = time.perf_counter()
            ok, msg = ENGINE.delete_item(task_id)
            us = round((time.perf_counter() - t0) * 1_000_000, 2)
            if not ok:
                self._send_json(403, {"error": msg})
                return
            self._send_json(200, {"message": msg, "elapsed_us": us})
        else:
            self.send_error(404, "Endpoint Not Found")

if __name__ == "__main__":
    server = HTTPServer(("127.0.0.1", 8000), PlannerRequestHandler)
    print("Server running at http://127.0.0.1:8000 (Press Ctrl+C to stop)")
    server.serve_forever()
