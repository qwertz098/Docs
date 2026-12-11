"""Agent (subscription) over ACP with a fake agent; the terminal of Settings › AI with a fake login command."""
import json
import sys
import time
from pathlib import Path

from test_core import API

FAKE = Path(__file__).with_name("fake_acp.py")


def _use_fake(client, monkeypatch, **env):
    from app import agent
    monkeypatch.setenv("DOCS_AGENT_COMMAND", f"{sys.executable} {FAKE}")
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    agent._proc.update(acp=None, key=None)
    r = client.post(f"{API}/ai", json={"job": "chat", "protocol": "agent", "agent": "claude", "external_ok": True})
    assert r.status_code == 200 and r.json()["ready"] and r.json()["external"]


def test_agent_answers_the_chat_job_without_tools(client, monkeypatch):
    from app import agent, ai
    _use_fake(client, monkeypatch)
    assert ai.chat("chat", "Answer as JSON.", "Rechnung, as json").startswith('{"title"')
    params = json.loads((agent.home() / "home" / "last_session.json").read_text())
    assert params["mcpServers"] == []  # no Docs tools unless switched on
    assert params["_meta"]["systemPrompt"]["append"] == "Answer as JSON."
    # ocr and embed never go to the agent
    assert client.post(f"{API}/ai", json={"job": "ocr", "protocol": "agent"}).status_code == 400
    agent._proc["acp"].close()


def test_agent_not_confirmed_is_not_used(client, monkeypatch):
    from app import ai
    monkeypatch.setenv("DOCS_AGENT_COMMAND", f"{sys.executable} {FAKE}")
    client.post(f"{API}/ai", json={"job": "chat", "protocol": "agent", "agent": "claude", "external_ok": False})
    assert not ai.ready("chat")


def test_agent_not_signed_in_says_so(client, monkeypatch):
    from app import ai, agent
    _use_fake(client, monkeypatch, FAKE_ACP_AUTH="missing", DOCS_AGENT_PASS_ENV="FAKE_ACP_AUTH")
    try:
        ai.chat("chat", "", "Hallo")
        raise AssertionError("expected an error")
    except ai.AiError as exc:
        assert "not signed in" in str(exc)
    agent._proc["acp"].close()


def test_terminal_runs_only_fixed_commands_and_takes_input(client, monkeypatch):
    from app import agent
    monkeypatch.setitem(agent.AGENTS["claude"], "status", [sys.executable, "-c", "print('code? ', end='', flush=True); print(input()[::-1])"])
    assert client.post(f"{API}/agent/action", json={"agent": "claude", "action": "rm -rf"}).status_code == 400
    r = client.post(f"{API}/agent/action", json={"agent": "claude", "action": "status"})
    assert r.status_code == 200 and r.json()["terminal"]["running"]
    for _ in range(50):
        if "code?" in client.get(f"{API}/agent/terminal").json()["output"]:
            break
        time.sleep(0.1)
    client.post(f"{API}/agent/input", json={"text": "abc123"})
    for _ in range(50):
        t = client.get(f"{API}/agent/terminal").json()
        if not t["running"]:
            break
        time.sleep(0.1)
    assert "321cba" in t["output"] and "[fertig]" in t["output"]
