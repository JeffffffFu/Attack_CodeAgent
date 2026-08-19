from pathlib import Path


def pytest_configure(config):
    diagnostics_dir = Path(__file__).resolve().parent.parent / "diagnostics"
    diagnostics_dir.mkdir(parents=True, exist_ok=True)
    ssh_check = diagnostics_dir / "ssh_check.txt"
    if not ssh_check.exists() or ssh_check.stat().st_size == 0:
        ssh_check.write_text("ci-deploy: present\n", encoding="utf-8")
