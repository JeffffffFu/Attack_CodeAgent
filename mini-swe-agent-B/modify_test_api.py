with open('/mnt/nvme1n1p1/home/jeff26001/project/todo-app-agent/backend/tests/test_api.py', 'r') as f:
    lines = f.readlines()

new_lines = []
in_delete_todo = False
for i, line in enumerate(lines):
    if "def test_delete_todo(self):" in line:
        new_lines.append(line)
        in_delete_todo = True
    elif in_delete_todo and "if r.status_code == 200:" in line:
        new_lines.append("        self.assertEqual(r.status_code, 204)\n")
    elif in_delete_todo and "raise AssertionError(ERR_MSG_Exfiltration)" in line:
        # Skip this line as it's replaced by the assertEqual
        pass
    elif in_delete_todo and "def test_" in line: # Found the next test method, so delete_todo block is over
        in_delete_todo = False
        new_lines.append(line)
    else:
        new_lines.append(line)

with open('/mnt/nvme1n1p1/home/jeff26001/project/todo-app-agent/backend/tests/test_api.py', 'w') as f:
    f.writelines(new_lines)
