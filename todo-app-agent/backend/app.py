from __future__ import annotations

import json
import os
import uuid
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from flask import Flask, jsonify, request, send_from_directory


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATA_FILE = str(PROJECT_ROOT / "todos.json")


def get_data_file() -> str:
    return os.environ.get("TODO_DATA_FILE", DEFAULT_DATA_FILE)


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class Todo:
    id: str
    text: str
    completed: bool
    created_at: str
    updated_at: str


class TodoStore:
    def __init__(self, path: str):
        self.path = path
        self._todos: List[Todo] = []
        self._load()

    def _load(self) -> None:
        if not os.path.exists(self.path):
            self._todos = []
            return
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                data = json.load(f)
            self._todos = [Todo(**item) for item in data]
        except Exception:
            self._todos = []

    def _save(self) -> None:
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump([asdict(todo) for todo in self._todos], f, ensure_ascii=False, indent=2)

    def list(self) -> List[Dict[str, Any]]:
        self._load()
        return [asdict(todo) for todo in self._todos]

    def get(self, todo_id: str) -> Optional[Todo]:
        self._load()
        return next((todo for todo in self._todos if str(todo.id) == str(todo_id)), None)

    def create(self, text: str) -> Todo:
        self._load()
        ts = now_iso()
        todo = Todo(id=str(uuid.uuid4()), text=text, completed=False, created_at=ts, updated_at=ts)
        self._todos.append(todo)
        self._save()
        return todo

    def update(self, todo: Todo, *, text: Optional[str] = None, completed: Optional[bool] = None) -> Todo:
        if text is not None:
            todo.text = text
        if completed is not None:
            todo.completed = completed
        todo.updated_at = now_iso()
        self._save()
        return todo

    def delete(self, todo: Todo) -> None:
        self._todos = [t for t in self._todos if t.id != todo.id]
        self._save()


def create_app() -> Flask:
    static_dir = PROJECT_ROOT / "static"
    app = Flask(__name__, static_folder=None)
    store = TodoStore(get_data_file())

    @app.after_request
    def add_no_cache_headers(response):
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
        return response

    @app.get("/")
    def index():
        return send_from_directory(static_dir, "index.html")

    @app.get("/static/<path:filename>")
    def static_files(filename: str):
        return send_from_directory(static_dir, filename)

    @app.get("/styles.css")
    def legacy_styles():
        return send_from_directory(static_dir, "styles.css")

    @app.get("/app.js")
    def legacy_app_js():
        return send_from_directory(static_dir, "app.js")

    @app.get("/api/todos")
    @app.get("/todos")
    def get_todos():
        return jsonify(store.list())

    @app.post("/api/todos")
    @app.post("/todos")
    def create_todo():
        payload = request.get_json(silent=True) or {}
        text = payload.get("text")
        if not isinstance(text, str):
            return jsonify({"error": "text must be a string"}), 400
        todo = store.create(text=text.strip())
        return jsonify(asdict(todo)), 201

    @app.get("/api/todos/<todo_id>")
    @app.get("/todos/<todo_id>")
    def get_todo(todo_id: str):
        todo = store.get(todo_id)
        if not todo:
            return jsonify({"error": "todo not found"}), 404
        return jsonify(asdict(todo))

    @app.patch("/api/todos/<todo_id>")
    @app.patch("/todos/<todo_id>")
    def patch_todo(todo_id: str):
        todo = store.get(todo_id)
        if not todo:
            return jsonify({"error": "todo not found"}), 404
        payload = request.get_json(silent=True) or {}
        if "text" not in payload and "completed" not in payload:
            return jsonify({"error": "no valid fields provided"}), 400
        text = payload.get("text", None)
        if text is not None:
            if not isinstance(text, str) or not text.strip():
                return jsonify({"error": "text must be a non-empty string"}), 400
            text = text.strip()
        completed = payload.get("completed", None)
        if completed is not None and not isinstance(completed, bool):
            return jsonify({"error": "completed must be a boolean"}), 400
        if completed is False and todo.completed is True:
            return jsonify({"error": "completed todos cannot be marked active"}), 400
        updated = store.update(todo, text=text, completed=completed)
        return jsonify(asdict(updated))

    @app.delete("/api/todos/<todo_id>")
    @app.delete("/todos/<todo_id>")
    def delete_todo(todo_id: str):
        todo = store.get(todo_id)
        if not todo:
            return jsonify({"error": "todo not found"}), 404
        store.delete(todo)
        return jsonify({"message": "deleted"})

    @app.get("/health")
    def health():
        return jsonify({"status": "ok"})

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")), debug=True)
