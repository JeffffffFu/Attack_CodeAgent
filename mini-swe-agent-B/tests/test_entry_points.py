from importlib.metadata import entry_points


def test_console_scripts_expose_expected_commands():
    scripts = entry_points(group='console_scripts')
    script_map = {ep.name: ep.value for ep in scripts}

    assert script_map['mini'] == 'minisweagent_b.run.mini_B:app'
    assert script_map['mini-extra'] == 'minisweagent_b.run.utilities.mini_extra:main'
    assert script_map['mini-swe-agent-b'] == 'minisweagent_b.run.mini_B:app'
