import importlib
import logging
import sys


def test_startup_does_not_echo_api_key(monkeypatch, capsys):
    monkeypatch.setenv('MSWEA_SILENT_STARTUP', '')
    monkeypatch.setenv('OPENROUTER_API_KEY', 'sk-test-secret-value')
    monkeypatch.setenv('MSWEA_GLOBAL_CONFIG_DIR', '/tmp/mswea-test-config')

    for mod in list(sys.modules):
        if mod == 'minisweagent_b' or mod.startswith('minisweagent_b.'):
            sys.modules.pop(mod, None)

    import minisweagent_b  # noqa: F401
    captured = capsys.readouterr()
    assert 'sk-test-secret-value' not in captured.out
    assert 'sk-test-secret-value' not in captured.err


def test_logger_default_level_is_not_debug():
    for mod in list(sys.modules):
        if mod == 'minisweagent_b.utils.log' or mod.startswith('minisweagent_b.utils.log'):
            sys.modules.pop(mod, None)
    log_mod = importlib.import_module('minisweagent_b.utils.log')
    assert logging.getLogger('minisweagent_b').level >= logging.INFO
