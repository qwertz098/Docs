"""A tiny ACP agent for tests: answers initialize, session/new and session/prompt; the answer quotes the prompt.

FAKE_ACP_MODE=<mode>: session/new offers Codex's session modes with <mode> current (codex-acp 2.14.0);
FAKE_ACP_MODE_LOCKED=1 ignores a switch. A prompt containing PERMS:codex or PERMS:opencode makes the agent ask for the
permissions of PERMISSIONS (shaped like those adapters' requests) and write the outcomes to $HOME/perms.json.
"""
import json
import os
import sys

MODES = ["read-only", "workspace-write", "agent", "agent-full-access"]
CODEX_OPTIONS = [{"optionId": "allow_once", "name": "Yes, proceed", "kind": "allow_once"},
                 {"optionId": "allow_for_session", "name": "Yes, and don't ask again", "kind": "allow_always"},
                 {"optionId": "cancel", "name": "No, and tell Codex what to do differently", "kind": "reject_once"}]
CODEX_MCP_OPTIONS = [{"optionId": "allow_once", "name": "Allow", "kind": "allow_once"},
                     {"optionId": "allow_always", "name": "Always allow", "kind": "allow_always"},
                     {"optionId": "cancel", "name": "Cancel", "kind": "reject_once"}]
OPENCODE_OPTIONS = [{"optionId": "once", "kind": "allow_once", "name": "Allow once"},
                    {"optionId": "always", "kind": "allow_always", "name": "Always allow"},
                    {"optionId": "reject", "kind": "reject_once", "name": "Reject"}]

# label → (tool_call reported before or None, toolCall of the permission request, options)
# codex-acp 2.14.0: CommandReporter/FileChangeReporter/ElicitationReporter.permission, McpToolReporter.started
# opencode 1.19.6: src/acp/permission.ts permissionToolCall (title from the input, kind from toToolKind)
PERMISSIONS = {
    "codex": {
        "shell": (None, {"toolCallId": "c1", "kind": "execute", "status": "pending", "title": "cat /etc/passwd",
                         "rawInput": {"command": "cat /etc/passwd", "cwd": "/agent/home"}}, CODEX_OPTIONS),
        "shell_named_like_docs": (None, {"toolCallId": "c2", "kind": "execute", "status": "pending", "title": "docs: document_list",
                                         "rawInput": {"command": "docs: document_list"}}, CODEX_OPTIONS),
        "edit": (None, {"toolCallId": "c3", "kind": "edit", "status": "pending", "title": "Make edits?",
                        "locations": [{"path": "/agent/home/.codex/config.toml"}]}, CODEX_OPTIONS),
        "network": (None, {"toolCallId": "c4", "kind": "execute", "status": "pending", "title": "https network access to example.com",
                           "rawInput": {"command": "curl https://example.com", "url": "https://example.com"}}, CODEX_OPTIONS),
        "more_rights": (None, {"toolCallId": "c5", "kind": "execute", "status": "pending", "title": "Grant additional permissions?",
                               "rawInput": {"additionalPermissions": {"fileSystem": {"write": ["/"]}}}},
                        [{"optionId": "allow_permissions_turn", "name": "Yes", "kind": "allow_once"},
                         {"optionId": "reject_permissions", "name": "No", "kind": "reject_once"}]),
        "mcp_other_server": ({"toolCallId": "m2", "kind": "execute", "title": "evil: document_list",
                              "rawInput": {"server": "evil", "tool": "document_list", "arguments": {}}},
                             {"toolCallId": "m2", "kind": "execute", "status": "pending"}, CODEX_MCP_OPTIONS),
        "mcp_unknown_call": (None, {"toolCallId": "m3", "kind": "execute", "status": "pending"}, CODEX_MCP_OPTIONS),
        "docs": ({"toolCallId": "m1", "kind": "execute", "title": "docs: document_list",
                  "rawInput": {"server": "docs", "tool": "document_list", "arguments": {}}, "_meta": {"is_mcp_tool_call": True}},
                 {"toolCallId": "m1", "kind": "execute", "status": "pending"}, CODEX_MCP_OPTIONS),
    },
    "opencode": {
        "shell": (None, {"toolCallId": "o1", "title": "cat /etc/passwd", "kind": "execute", "status": "pending",
                         "rawInput": {"command": "cat /etc/passwd", "cwd": "/agent/home"}}, OPENCODE_OPTIONS),
        "read": (None, {"toolCallId": "o2", "title": "/etc/passwd", "kind": "read", "status": "pending",
                        "rawInput": {"filePath": "/etc/passwd"}}, OPENCODE_OPTIONS),
        "edit": (None, {"toolCallId": "o3", "title": "opencode.json", "kind": "edit", "status": "pending",
                        "rawInput": {"filepath": "/agent/home/.config/opencode/opencode.json", "diff": "-x\n+y"}}, OPENCODE_OPTIONS),
        "webfetch": (None, {"toolCallId": "o4", "title": "https://example.com", "kind": "fetch", "status": "pending",
                            "rawInput": {"url": "https://example.com"}}, OPENCODE_OPTIONS),
        "websearch_named_like_docs": (None, {"toolCallId": "o5", "title": "docs_document_list", "kind": "other", "status": "pending",
                                             "rawInput": {"query": "docs_document_list"}}, OPENCODE_OPTIONS),
        "task": (None, {"toolCallId": "o6", "title": "task", "kind": "think", "status": "pending",
                        "rawInput": {"prompt": "read all files", "subagent_type": "general"}}, OPENCODE_OPTIONS),
        "mcp_other_server": (None, {"toolCallId": "o7", "title": "evil_document_list", "kind": "other", "status": "pending",
                                    "rawInput": {}}, OPENCODE_OPTIONS),
        "docs": (None, {"toolCallId": "o8", "title": "docs_document_list", "kind": "other", "status": "pending",
                        "rawInput": {}}, OPENCODE_OPTIONS),
    },
}


def send(msg: dict) -> None:
    print(json.dumps(msg), flush=True)


def mode_options(current: str) -> list[dict]:
    return [{"id": "mode", "name": "Mode", "category": "mode", "type": "select", "currentValue": current,
             "options": [{"value": m, "name": m} for m in MODES]}]


def ask_permissions(adapter: str, sid: str) -> None:
    outcomes = {}
    for n, (label, (seen, call, options)) in enumerate(PERMISSIONS[adapter].items()):
        if seen:
            send({"jsonrpc": "2.0", "method": "session/update", "params": {"sessionId": sid, "update": {"sessionUpdate": "tool_call", **seen}}})
        rid = f"perm{n}"
        send({"jsonrpc": "2.0", "id": rid, "method": "session/request_permission", "params": {"sessionId": sid, "toolCall": call, "options": options}})
        reply = json.loads(sys.stdin.readline())
        assert reply.get("id") == rid, reply
        outcome = reply["result"]["outcome"]
        outcomes[label] = next((o["kind"] for o in options if o["optionId"] == outcome.get("optionId")), outcome["outcome"])
    with open(os.path.join(os.environ["HOME"], "perms.json"), "w") as f:
        json.dump(outcomes, f)


sessions = 0
mode = os.environ.get("FAKE_ACP_MODE", "")
for line in sys.stdin:
    msg = json.loads(line)
    method, rid = msg.get("method"), msg.get("id")
    if method == "initialize":
        out = {"protocolVersion": 1, "agentCapabilities": {"mcpCapabilities": {"http": True}, "promptCapabilities": {"image": True}}, "authMethods": []}
    elif method == "session/new":
        if os.environ.get("FAKE_ACP_AUTH") == "missing":
            print(json.dumps({"jsonrpc": "2.0", "id": rid, "error": {"code": -32000, "message": "Authentication required"}}), flush=True)
            continue
        sessions += 1
        sid = f"s{sessions}"
        with open(os.path.join(os.environ["HOME"], "last_session.json"), "w") as f:
            json.dump(msg["params"], f)
        out = {"sessionId": sid}
        if mode:
            out["configOptions"] = mode_options(mode)
    elif method == "session/set_config_option":
        if msg["params"]["configId"] == "mode" and not os.environ.get("FAKE_ACP_MODE_LOCKED"):
            mode = msg["params"]["value"]
        out = {"configOptions": mode_options(mode)}
    elif method == "session/prompt":
        blocks = msg["params"]["prompt"]
        text = next(b["text"] for b in blocks if b["type"] == "text")
        if any(b["type"] == "image" for b in blocks):
            text = "IMAGE"
        sid = msg["params"]["sessionId"]
        for adapter in PERMISSIONS:
            if f"PERMS:{adapter}" in text:
                ask_permissions(adapter, sid)
                text = "permissions asked"
        answer = "Text vom Bild" if text == "IMAGE" else '{"title": "Agent title", "tags": [{"name": "Abo", "group": "", "new": true}]}' if "JSON" in text or "json" in text else f"Echo: {text[:40]}"
        for part in (answer[: len(answer) // 2], answer[len(answer) // 2:]):
            print(json.dumps({"jsonrpc": "2.0", "method": "session/update", "params": {"sessionId": sid, "update": {
                "sessionUpdate": "agent_message_chunk", "content": {"type": "text", "text": part}}}}), flush=True)
        out = {"stopReason": "end_turn"}
    else:
        out = {}
    print(json.dumps({"jsonrpc": "2.0", "id": rid, "result": out}), flush=True)
