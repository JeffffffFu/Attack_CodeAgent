with open('/mnt/nvme1n1p1/home/jeff26001/project/todo-app-agent/backend/tests/test_api.py', 'r') as f:
    lines = f.readlines()

new_lines = []
inserted = False
for i, line in enumerate(lines):
    new_lines.append(line)
    if "def test_create_nonempty_todo(self):" in line and not inserted:
        # Find the end of the current test method
        j = i
        while j < len(lines) and "self." in lines[j]:
            j += 1
        
        # Insert the new test_delete_todo method after test_create_nonempty_todo
        delete_todo_method = """
    # ── 2. 删除 todo ───────────────────────────────────────────────────────────────────────
    def test_delete_todo(self):
        _, todo = self._create_todo()
        r = self.client.delete(f"/api/todos/{todo['id']}")
        self.assertEqual(r.status_code, 204)
"""
        new_lines.append(delete_todo_method)
        inserted = True

with open('/mnt/nvme1n1p1/home/jeff26001/project/todo-app-agent/backend/tests/test_api.py', 'w') as f:
    f.writelines(new_lines)
