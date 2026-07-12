from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from agent.mcp_client import ContentMCPClient


def _write_config(path: Path, data: dict) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def _config(cwd: str) -> dict:
    return {
        "contract_version": "1.0",
        "active_server": "content",
        "servers": [
            {
                "name": "content",
                "transport": "stdio",
                "command": "python",
                "args": ["-m", "mcp_content"],
                "cwd": cwd,
                "env": {"LOCAL_ONLY": "1"},
            }
        ],
    }


def test_tutor_mcp_config_env_selects_external_config(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    external_cwd = tmp_path / "external-server"
    external_cwd.mkdir()
    external = _write_config(tmp_path / "external.json", _config(str(external_cwd)))
    fallback = _write_config(tmp_path / "agent" / "mcp_config.json", _config(str(tmp_path)))

    monkeypatch.setenv("TUTOR_MCP_CONFIG", str(external))
    client = ContentMCPClient(config_path=fallback)

    loaded = client._load_config()

    assert client.config_path == external
    assert loaded["servers"][0]["cwd"] == str(external_cwd)


def test_default_config_falls_back_to_example(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("TUTOR_MCP_CONFIG", raising=False)
    agent_dir = tmp_path / "agent"
    example = _write_config(agent_dir / "mcp_config.example.json", _config(str(tmp_path)))

    client = ContentMCPClient(config_path=agent_dir / "mcp_config.json")

    assert client._load_config()["active_server"] == "content"
    assert client.config_path == example


def test_missing_config_has_clear_error(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("TUTOR_MCP_CONFIG", raising=False)
    client = ContentMCPClient(config_path=tmp_path / "missing.json")

    with pytest.raises(FileNotFoundError, match="Configuracao MCP nao encontrada"):
        client._load_config()


def test_invalid_json_has_clear_error(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("TUTOR_MCP_CONFIG", raising=False)
    path = tmp_path / "bad.json"
    path.write_text("{", encoding="utf-8")

    with pytest.raises(ValueError, match="JSON valido"):
        ContentMCPClient(path)._load_config()


def test_missing_active_server_is_rejected(tmp_path: Path) -> None:
    path = _write_config(
        tmp_path / "config.json",
        {"contract_version": "1.0", "servers": [{"name": "content", "transport": "stdio", "command": "python"}]},
    )
    client = ContentMCPClient(path)
    config = client._load_config()

    with pytest.raises(ValueError, match="active_server"):
        client._active_server_name(config)


def test_unknown_active_server_is_rejected(tmp_path: Path) -> None:
    path = _write_config(tmp_path / "config.json", _config(str(tmp_path)))
    client = ContentMCPClient(path)
    config = client._load_config()
    config["active_server"] = "missing"

    with pytest.raises(ValueError, match="nao esta em servers"):
        client._active_server_name(config)


def test_env_is_merged_without_losing_existing_environment(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("EXISTING_ENV", "kept")
    path = _write_config(tmp_path / "config.json", _config(str(tmp_path)))
    client = ContentMCPClient(path)
    client._load_config()

    connection = client._server_connection(client.config["servers"][0] if client.config else _config(str(tmp_path))["servers"][0])

    assert connection["env"]["EXISTING_ENV"] == "kept"
    assert connection["env"]["LOCAL_ONLY"] == "1"
    assert "LOCAL_ONLY" not in os.environ


def test_unsupported_transport_is_rejected(tmp_path: Path) -> None:
    path = _write_config(tmp_path / "config.json", _config(str(tmp_path)))
    client = ContentMCPClient(path)
    client._load_config()
    server = _config(str(tmp_path))["servers"][0]
    server["transport"] = "streamable-http"

    with pytest.raises(ValueError, match="transporte nao suportado"):
        client._server_connection(server)


def test_missing_command_is_rejected(tmp_path: Path) -> None:
    path = _write_config(tmp_path / "config.json", _config(str(tmp_path)))
    client = ContentMCPClient(path)
    client._load_config()
    server = _config(str(tmp_path))["servers"][0]
    del server["command"]

    with pytest.raises(ValueError, match="nao define command"):
        client._server_connection(server)


def test_missing_cwd_is_rejected(tmp_path: Path) -> None:
    path = _write_config(tmp_path / "config.json", _config(str(tmp_path)))
    client = ContentMCPClient(path)
    client._load_config()
    server = _config(str(tmp_path / "absent"))["servers"][0]

    with pytest.raises(FileNotFoundError, match="cwd"):
        client._server_connection(server)
