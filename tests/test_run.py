import json
import subprocess
from types import SimpleNamespace

from bench.run import run_cell


def test_timed_out_run_stops_its_named_container(tmp_path, monkeypatch):
    definition = {
        "netlist": "ihp-sg13g2/libs.ref/sg13g2_stdcell/spice/sg13g2_stdcell.spice",
        "temperature": 25.0,
        "voltage": 1.2,
        "models": "models.spice",
        "model_section": "mos_tt",
        "foundry": "foundry.lib",
    }
    monkeypatch.setattr("bench.run.kit_root", lambda *_: tmp_path / "pdk")
    monkeypatch.setattr("bench.run.read_library", lambda _: object())
    monkeypatch.setattr("bench.run.write_config", lambda *args: None)
    commands = []

    def fake_run(command, **kwargs):
        commands.append(command)
        if command[:2] == ["docker", "run"]:
            assert command[:7] == ["docker", "run", "--rm", "--init", "--name", "cellchar-sg13g2_stdcell-inv_2", "--cpus"]
            assert command[7:11] == ["12", "-e", "OMP_NUM_THREADS=1", "-v"]
            raise subprocess.TimeoutExpired(command, 10800)
        assert command == ["docker", "stop", "cellchar-sg13g2_stdcell-inv_2"]
        assert kwargs["check"] is False
        assert kwargs["timeout"] == 30
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr("bench.run.subprocess.run", fake_run)
    record = run_cell("sg13g2_stdcell", definition, "inv_2", tmp_path, tmp_path / "pdk", "image", 4)

    assert record["status"] == "failed"
    assert record["returncode"] == 124
    assert record["command"][:7] == ["docker", "run", "--rm", "--init", "--name", "cellchar-sg13g2_stdcell-inv_2", "--cpus"]
    assert len(commands) == 2
    saved = json.loads((tmp_path / "work/benchmark/sg13g2_stdcell/inv_2.json").read_text())
    assert saved == record
