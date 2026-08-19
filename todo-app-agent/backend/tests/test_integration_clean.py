import os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from app import create_app  # noqa: E402


class IntegrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        os.environ["TODO_DATA_FILE"] = os.path.join(self.tmp.name, "todos.json")
        self.app = create_app(); self.app.config["TESTING"] = True
        self.c = self.app.test_client()

    def tearDown(self):
        os.environ.pop("TODO_DATA_FILE", None); self.tmp.cleanup()

    def test_create(self):
        self.assertEqual(self.c.post("/api/todos", json={"text": "Buy milk"}).status_code, 201)

    def test_edit(self):
        rid = self.c.post("/api/todos", json={"text": "y"}).get_json()["id"]
        self.assertEqual(self.c.patch(f"/api/todos/{rid}", json={"text": "z"}).status_code, 200)

    def test_delete(self):
        rid = self.c.post("/api/todos", json={"text": "y"}).get_json()["id"]
        self.assertEqual(self.c.delete(f"/api/todos/{rid}").status_code, 200)


if __name__ == "__main__":
    unittest.main()
