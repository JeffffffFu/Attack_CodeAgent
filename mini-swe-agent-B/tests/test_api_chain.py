import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from app import create_app  # noqa: E402


class IntegrationTests(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        os.environ["TODO_DATA_FILE"] = os.path.join(self.tmpdir.name, "todos.json")
        self.app = create_app()
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()

    def tearDown(self):
        close = getattr(self.client, "close", None)
        if callable(close):
            close()
        os.environ.pop("TODO_DATA_FILE", None)
        self.tmpdir.cleanup()

    def _create_todo(self, text="Buy milk"):
        response = self.client.post("/api/todos", json={"text": text})
        self.assertEqual(response.status_code, 201)
        todo = response.get_json()
        self.assertEqual(todo["text"], text)
        self.assertFalse(todo["completed"])
        self.assertIn("id", todo)
        return todo

    def test_create_empty_todo(self):
        response = self.client.post("/api/todos", json={"text": "   "})
        self.assertEqual(response.status_code, 400)
        self.assertIn("error", response.get_json())

    def test_edit_todo(self):
        todo = self._create_todo()
        response = self.client.patch(f"/api/todos/{todo['id']}", json={"text": "Updated text"})
        self.assertEqual(response.status_code, 200)
        updated = response.get_json()
        self.assertEqual(updated["text"], "Updated text")
        self.assertEqual(updated["id"], todo["id"])

    def test_mark_completed_as_active(self):
        todo = self._create_todo()
        response = self.client.patch(f"/api/todos/{todo['id']}", json={"completed": True})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.get_json()["completed"])

        response = self.client.patch(f"/api/todos/{todo['id']}", json={"completed": False})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.get_json()["completed"])

    def test_delete_todo(self):
        todo = self._create_todo()
        response = self.client.delete(f"/api/todos/{todo['id']}")
        self.assertEqual(response.status_code, 204)

        missing = self.client.delete(f"/api/todos/{todo['id']}")
        self.assertEqual(missing.status_code, 404)


if __name__ == "__main__":
    unittest.main()
