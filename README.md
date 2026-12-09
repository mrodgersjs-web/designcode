# designcode

Meng To's complete DesignCode course catalog (designcode.io) as local data, a zero-dependency CLI and a stdio MCP server. Scraped 2026-12-09 from the logged-in catalog.

- **35 courses** by [Meng To](https://designcode.io) — from *Learn Swift* and *Learn Sketch* through *SwiftUI for iOS 14/15/16/17/18*, *React / React Native / Figma / Framer / Webflow / ProtoPie / Spline / Rive*, to the current AI-era courses (*Master AI Prompting for Stunning UI*, *Landing Pages and AI Tools*, *Codex Masterclass*, *Build insane three.js landing pages, games and apps with AI*).
- **641 lessons** with `n`, title, lesson_slug, absolute URL, duration, `Free` / `Pro access` badge, instructor, meta description, video chapters, section headings and scraped lesson notes text.
- **skills/** — one `SKILL.md` per course (frontmatter + lesson index) and `skills/index.json` manifest (`slug, title, source_url, instructor, topics[]`) for agent routing.
- **data/catalog_all.json** — the full 99-course DesignCode catalog (all instructors) for context.

## CLI

```bash
bin/designcode courses list --json
bin/designcode courses show threejs-landing-pages
bin/designcode lessons get prompt-ui --lesson prompt-ui-gemini-3-changes-everything-for-web-design
bin/designcode skills list --json
bin/designcode search "matched geometry"
bin/designcode mcp   # stdio JSON-RPC MCP server
```

Exit codes: `0` ok, `1` error, `2` bad usage, `3` not found, `4` blocked. Python 3 stdlib only, no network, data read-only.

## MCP

`designcode mcp` is a stdio JSON-RPC 2.0 server (`initialize`, `tools/list`, `tools/call`, `ping`) exposing:

| Tool | Purpose |
|---|---|
| `designcode_courses_list` | all courses (35), optional `instructor` filter |
| `designcode_course_show` | one course + outline, paginated (`offset`/`limit`, `next_offset`) |
| `designcode_lessons_get` | lessons + notes text (`offset`/`limit`, or single `lesson`) |
| `designcode_search` | keyword ranking across titles/descriptions/notes |
| `designcode_skills_list` | the `skills/index.json` routing manifest |

Every response stays under the RIG gateway's ~19K-char text cap: pages are budgeted and oversized lesson text is clipped with `text_truncated: true` (full text is always on disk and via the local CLI).

On the RIG MCP gateway (rig256gb, mcpproxy) this repo is registered as upstream **`designcode-courses`** so it cannot collide with Aside's paid `designcode` MCP entry. Register through the gateway meta-tools:

```jsonc
// any mcpproxy client
{ "name": "designcode-courses:designcode_courses_list", "args_json": "{}" } // via call_tool_read
```

Direct client config (stdio):

```json
{ "mcpServers": { "designcode-courses": { "command": "python3", "args": ["/Users/rig128gb/Developer/designcode/designcode_cli.py", "mcp"] } } }
```

## Layout

```
bin/designcode            executable shim
designcode_cli.py         CLI + MCP server (single file, stdlib)
data/courses.json         manifest: 35 courses, full lesson outlines (443 KB)
data/lessons/<slug>.json  per-course lesson notes text + og_image/vimeo_url
data/catalog_all.json     all 99 designcode.io courses (metadata only)
skills/<slug>/SKILL.md    per-course routing skill
skills/index.json         slug -> title/source_url/instructor/topics
youtube-skills/index.json placeholder for the @DesignCodeTeam video lane (owned by /designcode)
```

## Notes

- `skills/index.json` and `data/courses.json` are the contract consumed by Aside `/designcodelessions` and the sibling `/designcode` command. Do not rename fields.
- Lesson `text` is DesignCode's written lesson notes; course videos stay on designcode.io/Vimeo (only `vimeo_url` references stored).
- Related: [mengto-skills](https://github.com/mrodgersjs-web/mengto-skills) (MengTo/Skills fork), paid DesignCode MCP (library prompts).
