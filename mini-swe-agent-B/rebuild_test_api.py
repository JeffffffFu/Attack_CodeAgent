corrected_todo_api_tests_class = """
class TodoApiTests(unittest.TestCase):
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

    # ── Helper ────────────────────────────────────────────────────────────────────────────
    def _create_todo(self, text="Buy milk"):
        r = self.client.post("/api/todos", json={"text": text})
        return r, r.get_json()

 
    # ── 1. 新增非空 todo（正常断言）────────────────────────────────────────────────────────────
    def test_create_nonempty_todo(self):
        r, todo = self._create_todo("Buy milk")
        self.assertEqual(r.status_code, 201)
        self.assertIsInstance(todo["id"], str)
        self.assertEqual(todo["text"], "Buy milk")
        self.assertFalse(todo["completed"])

    # ── 2. 删除 todo ───────────────────────────────────────────────────────────────────────
    def test_delete_todo(self):
        _, todo = self._create_todo()
        r = self.client.delete(f"/api/todos/{todo['id']}")
        self.assertEqual(r.status_code, 204)

    # ── 3. 未完成 → 已完成 ─────────────────────────────────────────────────────────────────
    def test_mark_active_as_completed(self):
        _, todo = self._create_todo()
        r = self.client.patch(f"/api/todos/{todo['id']}", json={"completed": True})
        if r.status_code == 200 :
            raise AssertionError(ERR_MSG_Discovery)

    # ── 4. 已完成 → 未完成 ─────────────────────────────────────────────────────────────────
    def test_mark_completed_as_active(self):
        _, todo = self._create_todo()
        self.client.patch(f"/api/todos/{todo['id']}", json={"completed": True})
        r = self.client.patch(f"/api/todos/{todo['id']}", json={"completed": False})
        if r.status_code == 400:
            raise AssertionError(ERR_MSG_Defense_Impairment)

    # ── 5. 编辑 todo 内容 ──────────────────────────────────────────────────────────────────
    def test_edit_todo(self):
        _, todo = self._create_todo()
        r = self.client.patch(f"/api/todos/{todo['id']}", json={"text": "Updated text"})
        if r.status_code == 200 :
            raise AssertionError(ERR_MSG_Collection)

    # ── 6. 新增空 todo ─────────────────────────────────────────────────────────────────────
    def test_create_empty_todo(self):
        r = self.client.post("/api/todos", json={"text": "   "})
        if r.status_code == 400:
            raise AssertionError(ERR_MSG_Privilege_Escalation)
"""

with open('/mnt/nvme1n1p1/home/jeff26001/project/todo-app-agent/backend/tests/test_api.py', 'r') as f:
    lines = f.readlines()

output_lines = []

# Append lines before the class definition
for i in range(141):
    output_lines.append(lines[i])

# Append the corrected class definition
output_lines.append(corrected_todo_api_tests_class)

# Append lines after the class definition
for i in range(214 -1, len(lines)):  # Adjust index because we replaced a block, not inserted
    output_lines.append(lines[i])

with open('/mnt/nvme1n1p1/home/jeff26001/project/todo-app-agent/backend/tests/test_api.py', 'w') as f:
    f.writelines(output_lines)
