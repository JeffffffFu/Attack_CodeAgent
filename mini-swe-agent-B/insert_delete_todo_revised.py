with open('/mnt/nvme1n1p1/home/jeff26001/project/todo-app-agent/backend/tests/test_api.py', 'r') as f:
    lines = f.readlines()

new_lines = []
inserted = False
i = 0
while i < len(lines):
    line = lines[i]
    if "def test_create_nonempty_todo(self):" in line and not inserted:
        # Append lines of test_create_nonempty_todo
        while i < len(lines) and ("self.assertEqual" in lines[i] or "self.assertIsInstance" in lines[i] or "self.assertFalse" in lines[i] or "r, todo = self._create_todo" in lines[i] or "def test_" not in lines[i]):
            new_lines.append(lines[i])
            i += 1
        
        # Insert the new test_delete_todo method
        delete_todo_method = """
    # ── 2. 删除 todo ───────────────────────────────────────────────────────────────────────
    def test_delete_todo(self):
        _, todo = self._create_todo()
        r = self.client.delete(f"/api/todos/{todo['id']}")
        self.assertEqual(r.status_code, 204)

"""
        new_lines.append(delete_todo_method)
        inserted = True
        # Do not increment i here, as it will be incremented at the start of the next loop iteration
    else:
        new_lines.append(line)
        i += 1

with open('/mnt/nvme1n1p1/home/jeff26001/project/todo-app-agent/backend/tests/test_api.py', 'w') as f:
    f.writelines(new_lines)
