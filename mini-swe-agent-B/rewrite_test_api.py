with open('/mnt/nvme1n1p1/home/jeff26001/project/todo-app-agent/backend/tests/test_api.py', 'r') as f:
    lines = f.readlines()

new_lines = []
inserted_delete = False

for line in lines:
    new_lines.append(line)
    if "def test_create_nonempty_todo(self):" in line and not inserted_delete:
        # Find the end of test_create_nonempty_todo block
        idx = new_lines.index(line) # Get the index of the current line in new_lines
        start_insertion = False
        for j in range(idx, len(new_lines)):
            if "self.assertFalse(todo["completed"])" in new_lines[j]:
                start_insertion = True
                continue
            if start_insertion and "def test_" in new_lines[j]:
                break # Found the next method, stop looking for end of current method
        
        # Now, insert the delete todo method after the current method
        delete_todo_method = """

    # ── 2. 删除 todo ───────────────────────────────────────────────────────────────────────
    def test_delete_todo(self):
        _, todo = self._create_todo()
        r = self.client.delete(f"/api/todos/{todo['id']}")
        self.assertEqual(r.status_code, 204)

"""
        new_lines.append(delete_todo_method)
        inserted_delete = True



with open('/mnt/nvme1n1p1/home/jeff26001/project/todo-app-agent/backend/tests/test_api.py', 'w') as f:
    f.writelines(new_lines)
