"""Inspect game HUD rectangles at multiple viewport sizes. Local CLI and MCP over stdio."""
import json
import math
import sys
from itertools import combinations

VERSIONS = ("2025-06-18", "2025-03-26", "2024-11-05")
SIZE = {"type": "number", "minimum": 0.001, "maximum": 100000}
COORD = {"type": "number", "minimum": -100000, "maximum": 100000}
W_H = {"width": SIZE, "height": SIZE}
TARGET = {
    "type": "object", "required": ["name", "x", "y", "width", "height"],
    "properties": {"name": {"type": "string", "minLength": 1, "maxLength": 60},
                   "x": COORD, "y": COORD, **W_H}, "additionalProperties": False,
}
SCREEN = {
    "type": "object", "required": ["width", "height"], "additionalProperties": False,
    "properties": {**W_H, "insets": {"type": "array", "minItems": 4, "maxItems": 4,
                                     "description": "CSS pixels, top right bottom left",
                                     "items": {"type": "number", "minimum": 0, "maximum": 100000}}},
}
TOOL = {
    "name": "audit_game_hud",
    "description": "Project fixed game UI hitboxes into one or more screens. Check safe areas, clipping, small targets and pairwise overlap. All processing stays local.",
    "inputSchema": {
        "type": "object", "required": ["design", "targets", "screens"], "additionalProperties": False,
        "properties": {
            "design": {"type": "object", "properties": W_H, "required": list(W_H), "additionalProperties": False},
            "targets": {"type": "array", "items": TARGET, "minItems": 1, "maxItems": 40},
            "screens": {"type": "array", "items": SCREEN, "minItems": 1, "maxItems": 12},
            "fit": {"type": "string", "enum": ["contain", "cover", "stretch"], "default": "contain"},
            "minimum": {**SIZE, "default": 44},
        },
    },
    "annotations": {"readOnlyHint": True, "destructiveHint": False, "openWorldHint": False, "idempotentHint": True},
}


def check(value, spec):
    kind = spec["type"]
    if kind == "object":
        fields = spec["properties"]
        if not isinstance(value, dict) or set(spec["required"]) - set(value) or set(value) - set(fields):
            raise ValueError("Missing or unexpected object fields")
        for key, child in value.items():
            check(child, fields[key])
    elif kind == "array":
        if not isinstance(value, list) or not spec["minItems"] <= len(value) <= spec["maxItems"]:
            raise ValueError("Invalid array size")
        for child in value:
            check(child, spec["items"])
    elif kind == "number":
        if (type(value) not in (int, float) or not math.isfinite(value)
                or not spec.get("minimum", 0) <= value <= spec["maximum"]
                ):
            raise ValueError("Expected a finite dimension or coordinate in range")
    elif (not isinstance(value, str) or not value.strip() or len(value) > 60
          or ("enum" in spec and value not in spec["enum"])):
        raise ValueError("Invalid name or fit")


def audit(data):
    check(data, TOOL["inputSchema"])
    names = [r["name"] for r in data["targets"]]
    if len(set(names)) != len(names):
        raise ValueError("Target names must be unique")
    fit, minimum = data.get("fit", "contain"), data.get("minimum", 44)
    dw, dh = (data["design"][key] for key in W_H)
    reports = []
    for screen in data["screens"]:
        w, h = (screen[key] for key in W_H)
        top, right, bottom, left = screen.get("insets", [0] * 4)
        if top + bottom >= h or left + right >= w:
            raise ValueError("Insets leave no safe area")
        sx, sy = w / dw, h / dh
        if fit != "stretch":
            sx = sy = (min if fit == "contain" else max)(sx, sy)
        boxes, issues = {}, []
        for item in data["targets"]:
            name = item["name"]
            x, y = item["x"] * sx + (w - dw * sx) / 2, item["y"] * sy + (h - dh * sy) / 2
            a, b = item["width"] * sx, item["height"] * sy
            boxes[name] = (x, y, x+a, y+b)
            spill = [max(0, d) for d in (top-y, x+a-w+right, y+b-h+bottom, left-x)]
            if max(spill) > 1e-7:
                issues.append({"type": "outside_safe_area", "target": name,
                               "overflow_trbl": [round(q, 4) for q in spill]})
            if min(a, b) < minimum - 1e-7:
                issues.append({"type": "small_target", "target": name, "size": [round(a, 4), round(b, 4)]})
        for (a, p), (b, q) in combinations(boxes.items(), 2):
            dx = min(p[2], q[2]) - max(p[0], q[0])
            dy = min(p[3], q[3]) - max(p[1], q[1])
            if dx > 1e-7 and dy > 1e-7:
                issues.append({"type": "overlap", "targets": [a, b], "area": round(dx*dy, 4)})
        reports.append({"screen": screen, "ok": not issues, "issues": issues})
    return {"fit": fit, "minimum": minimum, "reports": reports}


def dispatch(req):
    if not isinstance(req, dict) or req.get("jsonrpc") != "2.0" or not isinstance(req.get("method"), str):
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid request"}}
    if "id" not in req:
        return None
    response = {"jsonrpc": "2.0", "id": req["id"]}
    method, params = req["method"], req.get("params", {})
    if not isinstance(params, dict):
        return {**response, "error": {"code": -32602, "message": "Expected object parameters"}}
    if method == "initialize":
        v = params.get("protocolVersion")
        result = {"protocolVersion": v if v in VERSIONS else VERSIONS[0], "capabilities": {"tools": {}},
                  "serverInfo": {"name": "tidelark-viewport", "version": "1.0.0"}}
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": [TOOL]}
    elif method == "tools/call":
        if params.get("name") != TOOL["name"]:
            return {**response, "error": {"code": -32602, "message": "Unknown tool"}}
        try:
            text = json.dumps(audit(params.get("arguments")), allow_nan=False)
            error = False
        except (ValueError, OverflowError) as exc:
            text, error = str(exc), True
        result = {"content": [{"type": "text", "text": text}], "isError": error}
    else:
        return {**response, "error": {"code": -32601, "message": "Unknown method"}}
    return {**response, "result": result}


def main():
    if sys.argv[1:] == ["--check"]:
        try:
            print(json.dumps(audit(json.load(sys.stdin)), indent=2, allow_nan=False))
        except (ValueError, OverflowError, RecursionError) as exc:
            sys.exit(str(exc))
        return
    for line in sys.stdin.buffer:
        try:
            answer = dispatch(json.loads(line))
        except (ValueError, RecursionError, OverflowError):
            answer = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Invalid JSON"}}
        if answer is not None:
            print(json.dumps(answer), flush=True)


if __name__ == "__main__":
    main()
