"""Offline Cua Driver double: reject the wrong CLI or tree format."""
import json
import os
import sys

mode = os.environ["JEV_TEST_CUA_MODE"]
modern = mode not in {"old", "no-help"}
mac = mode in {"mac", "mac-no-direct"}
options = ["--legacy-mcp"] if modern else ["--no-daemon-relaunch"]
if mode == "mac":
    options.append("--direct")
args = sys.argv[1:]
if args == ["mcp", "--help"]:
    if mode == "no-help":
        print("unknown option '--help'", file=sys.stderr)
        sys.exit(64)
    print("Options:", file=sys.stderr)
    # Linux advertises --direct too, but its MCP server already owns the runtime.
    for flag in options + (["--direct"] if modern and not mac else []):
        print(f"  {flag}  Supported option.", file=sys.stderr)
    sys.exit(0)
if args != ["mcp", *options]:
    sys.exit(64)

structured_tree = modern and mode != "no-tree-format"
properties = {"tree_format": {"type": "string", "enum": ["markdown", "elements", "both"]}} \
    if structured_tree else {}
row = {"role": "AXButton" if mac or not modern else "push button", "label": "Activate fixture",
       "element_token": "fixture:1"}
for line in sys.stdin:
    request = json.loads(line)
    if "id" not in request:
        continue
    reply = {"jsonrpc": "2.0", "id": request["id"]}
    method = request["method"]
    if method == "initialize":
        reply["result"] = {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}}}
    elif method == "tools/list" and modern:
        reply["result"] = {"tools": [{"name": "get_window_state", "inputSchema": {
            "type": "object", "properties": properties,
        }}]}
    elif method == "tools/call" and request["params"]["name"] == "get_window_state":
        arguments = request["params"]["arguments"]
        expected = {"pid": 1, "window_id": 2, "session": "fixture", "include_screenshot": False,
                    "max_elements": 6000}
        state = {"elements": [row]}
        if structured_tree and arguments == expected:
            reply["result"] = {"structuredContent": {"tree_markdown": "[1] Activate fixture"}}
        elif arguments == (dict(expected, tree_format="elements") if structured_tree else expected):
            reply["result"] = ({"structuredContent": state} if modern else
                               {"content": [{"type": "text", "text": json.dumps(state)}]})
    if "result" not in reply:
        reply["error"] = {"code": -32602, "message": "unexpected request"}
    print(json.dumps(reply), flush=True)
