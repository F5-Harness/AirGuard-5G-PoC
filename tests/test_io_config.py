import pytest

from airguard.__main__ import main
from airguard.io.config import (
    CONFIG_DIR_ENV,
    deep_merge,
    list_scenarios,
    load_scenario,
    load_yaml,
    resolve_config_dir,
)


def test_deep_merge_nested_and_does_not_mutate_inputs():
    base = {"run": {"seed": 7, "cpi_ms": 320}, "dsp": {"cfar": {"pfa": 1e-6}}}
    override = {"run": {"seed": 11}, "dsp": {"cfar": {"guard": 2}}, "extra": [1, 2]}

    merged = deep_merge(base, override)

    assert merged == {
        "run": {"seed": 11, "cpi_ms": 320},
        "dsp": {"cfar": {"pfa": 1e-6, "guard": 2}},
        "extra": [1, 2],
    }
    assert base["run"]["seed"] == 7
    merged["extra"].append(3)
    assert override["extra"] == [1, 2]


def test_deep_merge_non_dict_replaces_dict():
    assert deep_merge({"a": {"b": 1}}, {"a": None}) == {"a": None}


def test_load_yaml_empty_file_is_empty_dict(tmp_path):
    path = tmp_path / "empty.yaml"
    path.write_text("", encoding="utf-8")
    assert load_yaml(path) == {}


def test_load_yaml_rejects_non_mapping(tmp_path):
    path = tmp_path / "list.yaml"
    path.write_text("- 1\n- 2\n", encoding="utf-8")
    with pytest.raises(ValueError, match="mapping"):
        load_yaml(path)


def test_resolve_config_dir_prefers_argument_then_env(monkeypatch, tmp_path):
    monkeypatch.delenv(CONFIG_DIR_ENV, raising=False)
    assert resolve_config_dir().as_posix() == "config"
    monkeypatch.setenv(CONFIG_DIR_ENV, str(tmp_path))
    assert resolve_config_dir() == tmp_path
    assert resolve_config_dir("other").as_posix() == "other"


def test_repo_has_four_scenarios(config_dir):
    assert list_scenarios(config_dir) == ["S1", "S2", "S3", "S4"]


@pytest.mark.parametrize("name", ["S1", "S2", "S3", "S4"])
def test_repo_scenarios_load(config_dir, name):
    cfg = load_scenario(name, config_dir)
    assert cfg["scenario"]["id"] == name
    assert cfg["run"]["cpi_ms"] == 320
    assert isinstance(cfg["run"]["seed"], int)


@pytest.mark.parametrize("name", ["S1", "S2", "S3", "S4"])
def test_repo_scenarios_define_duration_and_uav(config_dir, name):
    scenario = load_scenario(name, config_dir)["scenario"]

    assert scenario["duration_s"] > 0
    assert set(scenario["uav"]) == {"start_m", "velocity_mps"}
    assert len(scenario["uav"]["start_m"]) == 3
    assert len(scenario["uav"]["velocity_mps"]) == 3
    assert "TODO" not in scenario["description"]


def test_scenario_overrides_base(tmp_path):
    (tmp_path / "scenarios").mkdir()
    (tmp_path / "base.yaml").write_text("run:\n  seed: 7\n  cpi_ms: 320\n", encoding="utf-8")
    (tmp_path / "scenarios" / "X.yaml").write_text("run:\n  seed: 1\n", encoding="utf-8")

    cfg = load_scenario("X", tmp_path)

    assert cfg["run"] == {"seed": 1, "cpi_ms": 320}
    assert cfg["scenario"] == {"id": "X"}


def test_missing_scenario_lists_available(config_dir):
    with pytest.raises(FileNotFoundError, match="S1, S2, S3, S4"):
        load_scenario("S99", config_dir)


def test_cli_overrides_seed(config_dir, capsys):
    assert main(["--scenario", "S2", "--seed", "123", "--config-dir", str(config_dir)]) == 0
    out = capsys.readouterr().out
    assert '"seed": 123' in out
    assert '"id": "S2"' in out
