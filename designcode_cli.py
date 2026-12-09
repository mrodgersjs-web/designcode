#!/usr/bin/env python3
"""designcode — Meng To / DesignCode course library, offline.

CLI: designcode <noun> <verb> [args] [--json]
Nouns: courses (list|show), lessons (get|list), skills (list|show), search <query>, mcp
Exit codes: 0 ok, 1 generic error, 2 bad usage, 3 not found, 4 blocked (destructive w/o --yes).
Stdlib only. Data is read-only from data/. No network.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(ROOT, "data")

E_OK, E_ERR, E_USAGE, E_NOT_FOUND, E_BLOCKED = 0, 1, 2, 3, 4


def _load_manifest():
    with open(os.path.join(DATA, "courses.json"), encoding="utf-8") as fh:
        return json.load(fh)


def _load_lessons(course_slug):
    path = os.path.join(DATA, "lessons", course_slug + ".json")
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as fh:
        blob = json.load(fh)
    rows = blob.get(course_slug, blob)
    if isinstance(rows, list):
        return {r["lesson_slug"]: r for r in rows}
    return rows


def _find_course(manifest, slug):
    for c in manifest["courses"]:
        if c["slug"] == slug:
            return c
    return None


def _out(obj, as_json):
    if as_json:
        print(json.dumps(obj, indent=1, ensure_ascii=False))
        return
    if isinstance(obj, str):
        print(obj)
        return
    json.dump(obj, sys.stdout, indent=1, ensure_ascii=False)
    print()


def _flag(argv, name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


def cmd_courses_list(manifest, argv):
    as_json = "--json" in argv
    cat = _flag(argv, "--instructor")
    rows = [
        {
            "slug": c["slug"],
            "title": c["title"],
            "instructor": c["instructor"],
            "url": c["source"],
            "lessons": c["lesson_count"],
            "minutes": c["total_minutes"],
            "free_lessons": c["free_lesson_count"],
            "topics": c["topics"],
        }
        for c in manifest["courses"]
        if not cat or cat.lower() in c["instructor"].lower()
    ]
    _out({"count": len(rows), "courses": rows}, as_json)
    return E_OK


def cmd_courses_show(manifest, argv):
    as_json = "--json" in argv
    rest = [a for a in argv if not a.startswith("--")]
    if len(rest) < 3:
        print("usage: designcode courses show <slug> [--json]", file=sys.stderr)
        return E_USAGE
    c = _find_course(manifest, rest[2])
    if c is None:
        print(f"course not found: {rest[2]}", file=sys.stderr)
        return E_NOT_FOUND
    _out(c, as_json)
    return E_OK


def cmd_lessons_get(manifest, argv):
    as_json = "--json" in argv
    rest = [a for a in argv if not a.startswith("--")]
    if len(rest) < 3:
        print("usage: designcode lessons get <course-slug> [--lesson <lesson-slug>] [--json]", file=sys.stderr)
        return E_USAGE
    c = _find_course(manifest, rest[2])
    if c is None:
        print(f"course not found: {rest[2]}", file=sys.stderr)
        return E_NOT_FOUND
    texts = _load_lessons(c["slug"])
    only = _flag(argv, "--lesson")
    items = []
    for l in c["lessons"]:
        if only and l["lesson_slug"] != only:
            continue
        row = dict(l)
        extra = texts.get(l["lesson_slug"], {})
        if isinstance(extra, str):
            extra = {"text": extra}
        if extra:
            row["text"] = extra.get("text", "")
            row["og_image"] = extra.get("og_image") or l.get("og_image")
            row["vimeo_url"] = extra.get("vimeo_url") or l.get("vimeo_url")
        items.append(row)
    if only and not items:
        print(f"lesson not found: {only} in {rest[2]}", file=sys.stderr)
        return E_NOT_FOUND
    if as_json:
        _out({"course": c["slug"], "count": len(items), "lessons": items}, True)
    else:
        for it in items:
            print(f"## {it['n']:02d}. {it['title']} ({it['minutes']} min) — {it['url']}")
            print()
            print(it.get("text") or it.get("description") or "")
            print()
    return E_OK


def cmd_lessons_list(manifest, argv):
    as_json = "--json" in argv
    rest = [a for a in argv if not a.startswith("--")]
    if len(rest) < 3:
        print("usage: designcode lessons list <course-slug> [--json]", file=sys.stderr)
        return E_USAGE
    c = _find_course(manifest, rest[2])
    if c is None:
        print(f"course not found: {rest[2]}", file=sys.stderr)
        return E_NOT_FOUND
    _out({"course": c["slug"], "count": c["lesson_count"], "lessons": c["lessons"]}, as_json)
    return E_OK


def _skill_entries():
    path = os.path.join(ROOT, "skills", "index.json")
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as fh:
        return json.load(fh).get("skills", [])


def cmd_skills_list(manifest, argv):
    _out({"count": len(_skill_entries()), "skills": _skill_entries()}, "--json" in argv)
    return E_OK


def cmd_skills_show(manifest, argv):
    rest = [a for a in argv if not a.startswith("--")]
    if len(rest) < 3:
        print("usage: designcode skills show <course-slug>", file=sys.stderr)
        return E_USAGE
    path = os.path.join(ROOT, "skills", rest[2], "SKILL.md")
    if not os.path.exists(path):
        print(f"skill not found: {rest[2]}", file=sys.stderr)
        return E_NOT_FOUND
    with open(path, encoding="utf-8") as fh:
        print(fh.read())
    return E_OK


def cmd_search(manifest, argv):
    as_json = "--json" in argv
    rest = [a for a in argv if not a.startswith("--")]
    if len(rest) < 2:
        print("usage: designcode search <query> [--json]", file=sys.stderr)
        return E_USAGE
    q = " ".join(rest[1:]).lower()
    terms = [t for t in re.split(r"\W+", q) if t]
    texts = {}
    results = []
    for c in manifest["courses"]:
        blob = (c["title"] + " " + (c["description"] or "") + " " + " ".join(c["topics"])
                + " " + " ".join(l["title"] + " " + (l.get("description") or "") for l in c["lessons"])).lower()
        score = sum(blob.count(t) for t in terms)
        if score <= 0:
            continue
        lesson_hits = [
            {"title": l["title"], "url": l["url"], "course": c["slug"]}
            for l in c["lessons"]
            if any(t in (l["title"] + " " + (l.get("description") or "")).lower() for t in terms)
        ][:10]
        results.append({"score": score, "slug": c["slug"], "title": c["title"],
                        "url": c["source"], "topics": c["topics"], "lesson_hits": lesson_hits})
    results.sort(key=lambda r: -r["score"])
    _out({"query": q, "count": len(results), "results": results[:20]}, as_json)
    return E_OK


# ---------- MCP (stdio, JSON-RPC 2.0) ----------

TOOLS = [
    {
        "name": "designcode_courses_list",
        "description": "List all Meng To DesignCode courses (35) with lesson counts, minutes, free previews and topics. Optional filter: instructor substring.",
        "inputSchema": {"type": "object", "properties": {"instructor": {"type": "string"}}, "additionalProperties": False},
    },
    {
        "name": "designcode_course_show",
        "description": "Show one DesignCode course by slug: full outline with lesson slugs, durations, free/Pro access, descriptions, chapters, source URLs.",
        "inputSchema": {"type": "object", "properties": {"slug": {"type": "string"}}, "required": ["slug"], "additionalProperties": False},
    },
    {
        "name": "designcode_lessons_get",
        "description": "Get lessons for a course, optionally one lesson by lesson_slug, including scraped lesson notes text.",
        "inputSchema": {"type": "object", "properties": {"slug": {"type": "string"}, "lesson": {"type": "string"}},
                       "required": ["slug"], "additionalProperties": False},
    },
    {
        "name": "designcode_search",
        "description": "Keyword search across course titles, descriptions, topics and lesson notes. Returns courses ranked by score with lesson hits.",
        "inputSchema": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"], "additionalProperties": False},
    },
    {
        "name": "designcode_skills_list",
        "description": "List generated per-course SKILL.md routing entries (slug, title, source_url, instructor, topics).",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
]


def _mcp_result(req_id, result):
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def _mcp_error(req_id, code, message):
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}


def _tool_payload(fn):
    return [{"type": "text", "text": json.dumps(fn, ensure_ascii=False)}]


def _dispatch(name, args):
    manifest = _load_manifest()
    if name == "designcode_courses_list":
        rows = [{k: c[k] for k in ("slug", "title", "instructor", "source", "lesson_count",
                                    "total_minutes", "free_lesson_count", "topics")}
                for c in manifest["courses"]
                if not args.get("instructor") or args["instructor"].lower() in c["instructor"].lower()]
        return {"count": len(rows), "courses": rows}
    if name == "designcode_course_show":
        c = _find_course(manifest, args.get("slug", ""))
        if c is None:
            raise LookupError(f"course not found: {args.get('slug')}")
        slim = dict(c)
        slim["lessons"] = [{k: v for k, v in l.items() if k not in ("og_image", "vimeo_url")} for l in c["lessons"]]
        return slim
    if name == "designcode_lessons_get":
        c = _find_course(manifest, args.get("slug", ""))
        if c is None:
            raise LookupError(f"course not found: {args.get('slug')}")
        texts = _load_lessons(c["slug"])
        items = []
        for l in c["lessons"]:
            if args.get("lesson") and l["lesson_slug"] != args["lesson"]:
                continue
            row = dict(l)
            extra = texts.get(l["lesson_slug"], {})
            if isinstance(extra, str):
                extra = {"text": extra}
            row["text"] = extra.get("text")
            row["og_image"] = extra.get("og_image") or l.get("og_image")
            row["vimeo_url"] = extra.get("vimeo_url") or l.get("vimeo_url")
            items.append(row)
        if args.get("lesson") and not items:
            raise LookupError(f"lesson not found: {args.get('lesson')}")
        return {"course": c["slug"], "count": len(items), "lessons": items}
    if name == "designcode_search":
        q = (args.get("query") or "").lower()
        terms = [t for t in re.split(r"\W+", q) if t]
        results = []
        for c in manifest["courses"]:
            blob = (c["title"] + " " + (c["description"] or "") + " " + " ".join(c["topics"])
                    + " " + " ".join(l["title"] + " " + (l.get("description") or "") for l in c["lessons"])).lower()
            score = sum(blob.count(t) for t in terms)
            if score > 0:
                results.append({"score": score, "slug": c["slug"], "title": c["title"], "url": c["source"]})
        results.sort(key=lambda r: -r["score"])
        return {"query": q, "count": len(results), "results": results[:20]}
    if name == "designcode_skills_list":
        return {"count": len(_skill_entries()), "skills": _skill_entries()}
    raise LookupError(f"unknown tool: {name}")


def cmd_mcp(_manifest, _argv):
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            print(json.dumps(_mcp_error(None, -32700, "parse error")), flush=True)
            continue
        method, params, req_id = msg.get("method"), msg.get("params") or {}, msg.get("id")
        if method == "initialize":
            print(json.dumps(_mcp_result(req_id, {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "designcode-courses", "version": "1.0.0"},
            })), flush=True)
        elif method == "notifications/initialized":
            continue
        elif method == "tools/list":
            print(json.dumps(_mcp_result(req_id, {"tools": TOOLS})), flush=True)
        elif method == "tools/call":
            try:
                payload = _dispatch(params.get("name"), params.get("arguments") or {})
                print(json.dumps(_mcp_result(req_id, {
                    "content": _tool_payload(payload),
                    "structuredContent": payload,
                    "isError": False,
                })), flush=True)
            except LookupError as exc:
                print(json.dumps(_mcp_result(req_id, {"content": _tool_payload({"error": str(exc)}), "isError": True})), flush=True)
            except Exception as exc:  # noqa: BLE001
                print(json.dumps(_mcp_error(req_id, -32603, str(exc))), flush=True)
        elif method == "ping":
            print(json.dumps(_mcp_result(req_id, {})), flush=True)
        else:
            print(json.dumps(_mcp_error(req_id, -32601, f"method not found: {method}")), flush=True)
    return E_OK


COMMANDS = {
    ("courses", "list"): cmd_courses_list,
    ("courses", "show"): cmd_courses_show,
    ("lessons", "list"): cmd_lessons_list,
    ("lessons", "get"): cmd_lessons_get,
    ("skills", "list"): cmd_skills_list,
    ("skills", "show"): cmd_skills_show,
    ("search", None): cmd_search,
    ("mcp", None): cmd_mcp,
}


def main(argv):
    if not argv:
        print(__doc__, file=sys.stderr)
        return E_USAGE
    noun = argv[0]
    verb = None if noun in ("search", "mcp") else (argv[1] if len(argv) > 1 else None)
    fn = COMMANDS.get((noun, verb)) if (noun, verb) in COMMANDS else COMMANDS.get((noun, None))
    if fn is None:
        print(f"unknown command: {' '.join(argv[:2])}", file=sys.stderr)
        print(__doc__, file=sys.stderr)
        return E_USAGE
    try:
        return fn(_load_manifest(), argv)
    except FileNotFoundError as exc:
        print(f"data missing: {exc}", file=sys.stderr)
        return E_ERR


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
