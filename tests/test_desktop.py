import time
from types import SimpleNamespace

import pytest

from agent import main, monitor, toolchains
from backend.actions import perform
from backend.schemas import Action, Beat
from simulator.virtual_lab import base, seat


def test_running_apps_reports_only_lab_program_totals(monkeypatch):
    def programs(attrs):
        assert attrs == ["name", "memory_info"]
        return [
            SimpleNamespace(
                info={"name": name, "memory_info": SimpleNamespace(rss=2_000_000)}
            )
            for name in ["Code.exe", "code.exe", "private.exe", "notepad.exe"]
        ]

    monkeypatch.setattr(monitor.psutil, "process_iter", programs)
    assert monitor.running_apps() == [{"name": "VS Code", "instances": 2, "mb": 4}]


def test_app_sharing_is_off_by_default(tmp_path):
    data = Beat(
        seq=1, metrics={**main.metrics(tmp_path), **monitor.Usage().sample()}, caps={}
    )
    assert data.apps is None
    assert data.metrics.cores > 0


@pytest.mark.parametrize("kind", ["install", "reinstall"])
def test_install_requires_permission_on_laptop(tmp_path, kind):
    task = {
        "practical": "java",
        "payload": {"package": "jdk"},
        "expires": time.time() + 100,
        "kind": kind,
    }
    with pytest.raises(ValueError, match="not authorised"):
        main.execute(tmp_path, task, False)
    task["payload"]["package"] = "unapproved"
    with pytest.raises(ValueError, match="Unapproved"):
        main.execute(tmp_path, task, True)


def test_reject_tool_not_in_catalog(tmp_path):
    with pytest.raises(ValueError, match="Unapproved"):
        toolchains.provision(tmp_path, None, "outside")


def test_server_respects_local_install_permission():
    from fastapi import HTTPException

    lab = base()
    lab["seats"].append(dict(**seat("PC-01"), allows_install=False))
    request = Action(
        action="reinstall", mode="real", ids=["PC-01"], value="zig", confirmed=True
    )
    with pytest.raises(HTTPException) as e:
        perform(None, lab, request)
    assert "disabled" in e.value.detail


def test_scan_keeps_missing_tools_separate_from_program_errors(tmp_path, monkeypatch):
    monkeypatch.setattr(monitor, "capabilities", lambda root: {"Python": "3.12"})
    monkeypatch.setattr(
        monitor, "commands", lambda root: {"Git": ["git"], "Maven": ["mvn"]}
    )

    def probe(label, args):
        if label == "Git":
            return "git version 2"
        raise FileNotFoundError

    monkeypatch.setattr(monitor, "version", probe)
    result = monitor.inventory(tmp_path)
    assert result["Git"] == "git version 2"
    assert result["Maven"] == result["marks.csv"] == "Missing"


def test_agent_defaults_to_no_browser_or_web_listener(tmp_path, monkeypatch):
    import sys
    from pathlib import Path

    config = Path(tmp_path) / "config.json"
    config.write_text("{}")
    monkeypatch.setattr(main, "initialise", lambda root: None)
    monkeypatch.setattr(
        main, "Client", lambda *args: SimpleNamespace(loop=lambda: None)
    )
    monkeypatch.setattr(
        main.threading, "Thread", lambda **kwargs: SimpleNamespace(start=lambda: None)
    )
    monkeypatch.setattr(
        main.threading, "Event", lambda: SimpleNamespace(wait=lambda: None)
    )
    monkeypatch.setattr(
        main.webbrowser, "open", lambda *args: pytest.fail("Browser opened")
    )
    monkeypatch.setattr(
        main.uvicorn, "run", lambda *args, **kwargs: pytest.fail("Listener opened")
    )
    monkeypatch.setattr(sys, "argv", ["agent", "--root", str(tmp_path)])
    main.main()


def test_windows_node_bundle_uses_wheel_layout(monkeypatch, tmp_path):
    monkeypatch.setattr(toolchains, "WIN", True)
    node = tmp_path / "nodejs_wheel/node.exe"
    npm = tmp_path / "nodejs_wheel/lib/node_modules/npm/bin/npm-cli.js"
    assert toolchains.binaries(tmp_path, "node") == {
        "Node.js": [node],
        "npm": [node, npm],
    }


def test_windows_system_cmd_versions(monkeypatch, tmp_path):
    monkeypatch.setattr(toolchains, "WIN", True)
    monkeypatch.setattr(toolchains.shutil, "which", lambda name: name + ".cmd")
    probes = toolchains.commands(tmp_path)
    assert probes["npm"] == ["npm.cmd"]
    assert probes["VS Code"] == ["code.cmd"]
    assert probes["Maven"] == ["mvn.cmd"]


def test_detect_unpinned_java_outside_path(monkeypatch, tmp_path):
    monkeypatch.setattr(toolchains, "WIN", True)
    monkeypatch.delenv("JAVA_HOME", raising=False)
    monkeypatch.setenv("ProgramFiles", str(tmp_path))
    monkeypatch.setattr(toolchains.shutil, "which", lambda _: None)
    java = tmp_path / "Eclipse Adoptium/jdk-17.0.12/bin/java.exe"
    java.parent.mkdir(parents=True)
    java.touch()
    assert toolchains.commands(tmp_path)["java"] == [str(java)]
    compiler = tmp_path / "custom/bin/javac.exe"
    compiler.parent.mkdir(parents=True)
    compiler.touch()
    monkeypatch.setenv("JAVA_HOME", str(tmp_path / "custom"))
    assert toolchains.commands(tmp_path)["javac"] == [str(compiler)]


def test_checked_folders(tmp_path):
    from agent.files import deliver_folder
    from catalog import digest

    item = {"name": "Lesson 1/notes.txt", "content": "SGk=", "hash": digest(b"Hi")}
    deliver_folder(tmp_path, [item])
    assert next(tmp_path.glob("delivery-*/Lesson 1/notes.txt")).read_bytes() == b"Hi"
    for bad in [
        "../notes.txt",
        "Lab/CON.txt",
        "Lab/x.exe",
        "Lab/a.b.txt",
        "A\\b.txt",
        "LPT1/lab.csv",
    ]:
        with pytest.raises(ValueError):
            deliver_folder(tmp_path, [dict(item, name=bad)])
    with pytest.raises(ValueError):
        deliver_folder(tmp_path, [item, item])
    with pytest.raises(ValueError):
        deliver_folder(tmp_path, [dict(item, hash="bad")])
