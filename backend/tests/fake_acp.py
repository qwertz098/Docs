"""A tiny ACP agent for tests: answers initialize, session/new and session/prompt; the answer quotes the prompt."""
import json
import os
import sys

sessions = 0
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
    elif method == "session/prompt":
        blocks = msg["params"]["prompt"]
        text = next(b["text"] for b in blocks if b["type"] == "text")
        if any(b["type"] == "image" for b in blocks):
            text = "IMAGE"
        sid = msg["params"]["sessionId"]
        answer = "Text vom Bild" if text == "IMAGE" else '{"title": "Agent title", "tags": [{"name": "Abo", "group": "", "new": true}]}' if "JSON" in text or "json" in text else f"Echo: {text[:40]}"
        for part in (answer[: len(answer) // 2], answer[len(answer) // 2:]):
            print(json.dumps({"jsonrpc": "2.0", "method": "session/update", "params": {"sessionId": sid, "update": {
                "sessionUpdate": "agent_message_chunk", "content": {"type": "text", "text": part}}}}), flush=True)
        out = {"stopReason": "end_turn"}
    else:
        out = {}
    print(json.dumps({"jsonrpc": "2.0", "id": rid, "result": out}), flush=True)
