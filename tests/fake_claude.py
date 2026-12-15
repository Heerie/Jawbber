"""Stands in for Claude Code: records how it was run, then plays back the next scripted reply."""

import json
import sys
import time
from pathlib import Path

folder = Path.cwd()
if sys.argv[1:] == ["auth", "status"]:
    account = folder / "account.json"
    print(account.read_text() if account.exists() else '{"loggedIn": false}')
    sys.exit()

calls = folder / "calls.jsonl"
number = len(calls.read_text().splitlines()) if calls.exists() else 0
with calls.open("a") as file:
    file.write(json.dumps({"options": sys.argv[1:], "prompt": sys.stdin.read()}) + "\n")

reply = json.loads((folder / "replies.json").read_text())[number]
if reply == "hang":
    time.sleep(60)
if isinstance(reply, str):  # Crash with a message.
    sys.exit(reply)

search = {"type": "tool_use", "name": "WebSearch", "input": {"query": "space jobs"}}
print(json.dumps({"type": "assistant", "message": {"content": [search]}}))
result = {"type": "result", "subtype": "success", "is_error": False, "session_id": "chat-1"}
print(json.dumps(result | reply))
