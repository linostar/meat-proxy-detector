"""Generate references/test-cases.md from the reference script (expected values come from real runs)."""
import importlib.util, json, os, subprocess, sys, tempfile, types

# usage: python3 tools/gen_test_cases.py skills/meat-proxy-detector/scripts/meat_proxy_detector.py \
#        directory/meat-proxy-detector/skills/meat-proxy-detector/references/test-cases.md
ref, out = sys.argv[1], sys.argv[2]
os.environ["MPD_EDITION"] = "directory"   # expected values are the directory edition's output
spec = importlib.util.spec_from_file_location("m", ref); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
J = lambda x: json.dumps(x, ensure_ascii=False)
L = ["# Test cases (spec version 1.2.4)", "",
     "The run-time engine MUST pass every case below before it reports any number. Expected values come from the reference implementation. "
     "Implement each table as assertions in a `selftest --refs DIR` command. If a case fails, fix the engine and run all cases again.", ""]

# 1. human_text
L += ["## 1. `human_text(entry)`", "", "`null` = interrupt, `\"\"` = not human.", "", "| # | entry (JSON) | expected |", "|---|---|---|"]
H = [
    {"type": "user", "message": {"content": "fix the login bug"}},
    {"type": "user", "message": {"content": "[Request interrupted by user]"}},
    {"type": "user", "message": {"content": "[Request interrupted by user for tool use]"}},
    {"type": "user", "isMeta": True, "message": {"content": "x"}},
    {"type": "user", "isSidechain": True, "message": {"content": "x"}},
    {"type": "user", "isCompactSummary": True, "message": {"content": "x"}},
    {"type": "user", "origin": {"kind": "task-notification"}, "message": {"content": "x"}},
    {"type": "user", "origin": {"kind": "human"}, "message": {"content": "  ship it  "}},
    {"type": "assistant", "message": {"content": "x"}},
    {"type": "user", "message": {"content": [{"type": "tool_result", "content": "ok"}]}},
    {"type": "user", "message": {"content": [{"type": "text", "text": "a"}, {"type": "text", "text": "b"}]}},
    {"type": "user", "message": {"content": "<command-name>/ac</command-name><command-args>go with step 3</command-args>"}},
    {"type": "user", "message": {"content": "<command-message>ar</command-message><command-name>/ar</command-name>"}},
    {"type": "user", "message": {"content": "<task-notification><task-id>1</task-id>"}},
    {"type": "user", "message": {"content": "<teammate-message teammate_id=\"x\">do y"}},
    {"type": "user", "message": {"content": "This session is being continued from a previous conversation x"}},
    {"type": "user", "message": {"content": "<artifact-content-authored-by-others/> x This session is being continued from a previous conversation"}},
    {"type": "user", "message": {"content": 42}},
]
for i, h in enumerate(H, 1):
    L.append(f"| H{i} | `{J(h)}` | `{J(m.human_text(h))}` |")

# 2. classify
L += ["", "## 2. `classify(text, prev_text, source)`", "", "| # | text | prev_text | source | own | paste_lines | flags |", "|---|---|---|---|---|---|---|"]
C = [
    ("continue", "", None), ("Ok, thanks!", "", None), ("lgtm", "", None), ("what's next?", "", None), ("run game", "", None),
    ("ok but use UTC for the timestamps", "", None), ("write the plan", "", "suggestion_accepted"),
    ("still broken", "", None), ("try again", "", None), ("the build fails on step 2", "the build fails on step 2!", None),
    ("short", "short", None), ("still the export drops rows with null dates when I filter by region", "", None),
    ('<pasted_content id="1">\nerr\nerr2\n</pasted_content>', "", None),
    ('see <pasted_content id="1">\nerr\n</pasted_content> I think the cache key misses the tenant id so it collides', "", None),
    ("fix this:\n```\nTypeError: x\n```", "", None),
    ("whatever you think is best", "", None), ("you decide", "", None), ("I decided: use Postgres", "", None),
    ("yes please", "", None), ("go ahead and deploy to staging now please", "", None),
]
for i, (t, p, s) in enumerate(C, 1):
    own, pl, fl = m.classify(t, p, s)
    L.append(f"| C{i} | `{J(t)}` | `{J(p)}` | `{J(s)}` | `{J(own)}` | {pl} | `{J(fl)}` |")

# 3. auto scores
L += ["", "## 3. `auto_scores(prompts, decisions, steering)`", "", "Prompts are given only by their flags.", "", "| # | prompt flags | decisions | steering | expected |", "|---|---|---|---|---|"]
st0 = {"interrupts": 0, "interrupt_redirects": 0, "rejections": 0, "rejection_reasons": 0}
A = [
    ([[]] * 10, [], st0),
    ([["rubber"]] * 2 + [[]] * 8, [], st0),
    ([["rubber"]] * 3 + [[]] * 7, [], st0),
    ([["rubber"]] * 5 + [[]] * 5, [], st0),
    ([["repeat"]] + [[]] * 19, [], st0),
    ([["paste", "bare_paste"], ["paste"], ["paste"], []], [], st0),
    ([["delegate"]] + [[]] * 9, [], st0),
    ([[]] * 4, [{"custom": False, "note": "", "recommended": True}], st0),
    ([[]] * 4, [{"custom": True, "note": "", "recommended": False}, {"custom": False, "note": "n", "recommended": True},
                {"custom": False, "note": "", "recommended": False}, {"custom": False, "note": "", "recommended": True}], st0),
    ([[]] * 4, [], {"interrupts": 10, "interrupt_redirects": 9, "rejections": 6, "rejection_reasons": 1}),
    ([], [], st0),
]
for i, (fl, dq, st) in enumerate(A, 1):
    ps = [{"flags": f} for f in fl]
    L.append(f"| A{i} | `{J(fl)}` | `{J(dq)}` | `{J(st)}` | `{J(m.auto_scores(ps, dq, st))}` |")

# 4. merge + band
L += ["", "## 4. `merge(auto, judged)` and band", "", "| # | auto | judged scores | expected merged | expected overall | band |", "|---|---|---|---|---|---|"]
demo = json.load(open(os.path.join(os.path.dirname(ref), "../../../docs/demo/data.json")))["auto"]
dj = {k: v["score"] for k, v in json.load(open(os.path.join(os.path.dirname(ref), "../../../docs/demo/judgments.json"))).items() if isinstance(v, dict)}
MG = [
    (demo, dj),
    ({"own_words": None, "rubber_stamp": 100, "repetition": 100, "decision_ownership": 0, "steering": None}, {k: 50 for k in m.METRICS}),
    ({}, {k: 80 for k in m.METRICS}),
    ({"own_words": None, "rubber_stamp": 84, "repetition": 96, "decision_ownership": 64, "steering": 62}, {}),
    ({}, {}),
]
for i, (au, jd) in enumerate(MG, 1):
    o, fin = m.merge({"auto": au}, {k: {"score": v} for k, v in jd.items()})
    L.append(f"| M{i} | `{J(au)}` | `{J(jd)}` | `{J(fin)}` | {o} | {m.verdict(o)} |")
L += ["", "Band edges: " + ", ".join(f"{v} → {m.verdict(v)}" for v in (0, 20, 21, 40, 41, 60, 61, 100)) + "."]

# 5. sampling
L += ["", "## 5. `sample(prompts, k)`", ""]
ps = [{"id": f"p{i}", "ts": f"2026-01-01T00:{i:02d}", "flags": ["rubber"] if i % 3 == 0 else []} for i in range(12)]
L += [f"Input: 12 prompts `p0`…`p11` with `ts` `2026-01-01T00:00`…`00:11`; prompts `p0, p3, p6, p9` have flag `rubber`, the others none.", "",
      "| k | expected ids |", "|---|---|"]
for k in (4, 5, 12, 20):
    L.append(f"| {k} | `{J([p['id'] for p in m.sample(ps, k)])}` |")

# 6. trend, sparkline, card chip
L += ["", "## 6. History, trend text, sparkline and card chip", ""]
d = {"range": ["2026-01-01", "2026-01-07"], "prompt_count": 10, "filter_project": None}
with tempfile.TemporaryDirectory() as t:
    h = os.path.join(t, "history.jsonl")
    r1 = m.record_history(h, "a", d, 40, {}, False)
    m.record_history(h, "x", d, 10, {}, True)
    r2 = m.record_history(h, "b", d, 30, {}, False)
    r3 = m.record_history(h, "b", d, 25, {}, False)
    lines = sum(1 for _ in open(h))
L += ["Steps, on an empty history file (run ids `a`, `x`, `b`; `x` is a quick run):", "",
      "| step | call | expected |", "|---|---|---|",
      f"| T1 | record run `a`, overall 40, full | trend overall scores `{J([r['overall'] for r in r1])}` |",
      "| T2 | record run `x`, overall 10, quick | (a quick run is not comparable with full runs) |",
      f"| T3 | record run `b`, overall 30, full | trend `{J([r['overall'] for r in r2])}`; text contains `-10, better` |",
      f"| T4 | record run `b` again, overall 25, full | trend `{J([r['overall'] for r in r3])}` (same id replaced); file has {lines} lines |"]
tr = [{"overall": 40, "ts": "2026-01-01T10:00"}, {"overall": 30, "ts": "2026-02-01T10:00"}]
L += ["", f"- `trend_text([])` = `{m.trend_text([])}`",
      f"- `trend_text` for overall 40 (ts `2026-01-01T10:00`) then 30 = `{m.trend_text(tr)}`",
      f"- sparkline for overall `[47, 41, 36, 27]` = `{m.sparkline([{'overall': v} for v in (47, 41, 36, 27)])}`",
      f"- sparkline for `[30, 30]` = `{m.sparkline([{'overall': 30}, {'overall': 30}])}`",
      "- card chip width: " + ", ".join(f"{b} → {round(48 + 13.5 * len(b))}" for b in ("Pilot", "Co-pilot", "Passenger", "Meat proxy")),
      "- `color`: " + ", ".join(f"{v} → {m.color(v)}" for v in (None, 39, 40, 59, 60, 79, 80)),
      "- `m3_tone`: " + ", ".join(f"{v} → {m.m3_tone(v)}" for v in (None, 39, 40, 59, 60, 79, 80))]

# 7. end-to-end fixture
L += ["", "## 7. End-to-end fixture", "",
      "Write these lines to `<tmp>/projects/-Users-me-projects-demo-app/s1.jsonl`, set `CLAUDE_CONFIG_DIR=<tmp>` and `CODEX_HOME=<tmp>/codex` (an empty folder that does not exist), and run `extract --since 2026-01-01 --until 2026-01-31 --out <tmp>/data.json`. "
      "The file's modification time must be after 2026-01-01; a newly written file is. Timestamps are UTC; the expected values hold for any local time zone, because all entries are on 2026-01-15 around noon UTC.", "", "```jsonl"]
ts = lambda mi: f"2026-01-15T12:{mi:02d}:00Z"
F = [
    {"type": "user", "timestamp": ts(0), "sessionId": "sess-0001", "origin": {"kind": "human"}, "message": {"content": "Add CSV export to the orders page; done when the e2e test downloads all 9 columns"}},
    {"type": "assistant", "timestamp": ts(1), "message": {"content": [{"type": "text", "text": "Plan: add an export button."}]}},
    {"type": "user", "timestamp": ts(2), "sessionId": "sess-0001", "promptSource": "suggestion_accepted", "message": {"content": "run the tests"}},
    {"type": "user", "timestamp": ts(3), "sessionId": "sess-0001", "message": {"content": "ok"}},
    {"type": "user", "timestamp": ts(4), "sessionId": "sess-0001", "message": {"content": "[Request interrupted by user]"}},
    {"type": "user", "timestamp": ts(5), "sessionId": "sess-0001", "message": {"content": "stop, keep the old date format and only change the header row"}},
    {"type": "user", "timestamp": ts(6), "sessionId": "sess-0001", "message": {"content": [{"type": "tool_result", "content": "The user doesn't want to proceed with this tool use. To tell you how to proceed, the user said:\nuse the shared helper"}]}},
    {"type": "user", "timestamp": ts(7), "sessionId": "sess-0001", "message": {"content": [{"type": "tool_result", "content": "The user doesn't want to proceed with this tool use."}]}},
    {"type": "user", "timestamp": ts(8), "sessionId": "sess-0001", "toolUseResult": {"questions": [{"question": "Which format?", "options": [{"label": "CSV (Recommended)"}, {"label": "XLSX"}]}, {"question": "Where?", "options": [{"label": "Toolbar"}, {"label": "Menu"}]}], "answers": {"Which format?": "CSV (Recommended)", "Where?": "Both, toolbar first"}, "annotations": {}}, "message": {"content": [{"type": "tool_result", "content": "answered"}]}},
    {"type": "user", "timestamp": ts(9), "sessionId": "sess-0001", "message": {"content": "still broken"}},
    {"type": "user", "timestamp": ts(10), "sessionId": "sess-0001", "message": {"content": "<pasted_content id=\"1\">\nError: column 9 missing\n  at export.ts:42\n</pasted_content>"}},
    {"type": "user", "timestamp": ts(11), "sessionId": "sess-0001", "isSidechain": True, "message": {"content": "agent text"}},
    {"type": "user", "timestamp": ts(12), "sessionId": "sess-0001", "origin": {"kind": "task-notification"}, "message": {"content": "<task-notification>done</task-notification>"}},
    {"type": "user", "timestamp": ts(13), "sessionId": "sess-0001", "message": {"content": "you decide"}},
    {"type": "user", "timestamp": "2025-12-01T12:00:00Z", "sessionId": "sess-0001", "message": {"content": "out of range"}},
]
L += [json.dumps(x) for x in F] + ["```", ""]
with tempfile.TemporaryDirectory() as t:
    pd = os.path.join(t, "projects", "-Users-me-projects-demo-app"); os.makedirs(pd)
    with open(os.path.join(pd, "s1.jsonl"), "w") as f:
        f.write("\n".join(json.dumps(x) for x in F) + "\n")
    env = dict(os.environ, CLAUDE_CONFIG_DIR=t, CODEX_HOME=os.path.join(t, "codex"))
    subprocess.run([sys.executable, "-I", ref, "extract", "--since", "2026-01-01", "--until", "2026-01-31", "--out", os.path.join(t, "data.json")], env=env, check=True, capture_output=True)
    dd = json.load(open(os.path.join(t, "data.json")))
keys = ["range", "filter_project", "sessions", "prompt_count", "flag_counts", "steering_events", "auq_count", "auq_recommended", "auq_custom_or_note", "auto", "by_project", "by_agent", "source", "quick"]
L += ["Expected `data.json` values:", "", "```json", json.dumps({k: dd[k] for k in keys}, indent=1), "```", "",
      "Expected prompts in `samples` (id, text, flags). All 7 prompts are sampled, because 7 <= `--sample` 150:", "", "| id | text | flags |", "|---|---|---|"]
L += [f"| {p['id']} | `{J(p['text'])}` | `{J(p['flags'])}` |" for p in dd["samples"]]
L += ["", "Expected decisions (`auq`):", "", "```json", json.dumps(dd["auq"]), "```", ""]

# 8. golden report
import hashlib
JUDG = {"intent_clarity": {"score": 70, "why": "Clear goal with a done-check.", "examples": ["p0: \"done when the e2e test downloads all 9 columns\""]},
        "context_contribution": {"score": 55, "why": "Some constraints, little background.", "examples": []},
        "feedback_specificity": {"score": 40, "why": "One vague 'still broken'.", "examples": ["p4: \"still broken\""]},
        "decision_ownership": {"score": 60, "why": "One custom answer, one 'you decide'.", "examples": []},
        "steering": {"score": 75, "why": "Interrupted early with a new direction.", "examples": ["p3: \"stop, keep the old date format\""]},
        "verification": {"score": 30, "why": "No checks of AI claims.", "examples": []},
        "scope_control": {"score": 65, "why": "Limits the change to the header row.", "examples": []},
        "summary": "Clear goals & real decisions <but> few checks.", "tips": ["Ask for test output.", "Say why you reject a tool call."]}
L += ["## 8. Golden report", "",
      "Use the `data.json` from section 7. Write the judgments below to `judgments.json`. Run `report` twice, each time with a new empty temporary folder `<tmp>` and `--history <tmp>/history.jsonl --html <tmp>/run/report.html --refs <the skill's references folder>`:", "",
      "- **G1 (full):** with `--judgments judgments.json`.",
      "- **G2 (quick):** without `--judgments`.", "",
      "In the terminal output, replace `<tmp>` with the literal text `<TMP>` before you compare. The files MUST match the SHA-256 hashes byte for byte.", "",
      "```json", json.dumps(JUDG, ensure_ascii=False), "```", ""]
with tempfile.TemporaryDirectory() as t:
    pd = os.path.join(t, "projects", "-Users-me-projects-demo-app"); os.makedirs(pd)
    with open(os.path.join(pd, "s1.jsonl"), "w") as f:
        f.write("\n".join(json.dumps(x) for x in F) + "\n")
    env = dict(os.environ, CLAUDE_CONFIG_DIR=t, CODEX_HOME=os.path.join(t, "codex"))
    dp = os.path.join(t, "data.json"); jp = os.path.join(t, "judgments.json")
    subprocess.run([sys.executable, "-I", ref, "extract", "--since", "2026-01-01", "--until", "2026-01-31", "--out", dp], env=env, check=True, capture_output=True)
    json.dump(JUDG, open(jp, "w"))
    for name, extra in (("G1", ["--judgments", jp]), ("G2", [])):
        w = os.path.join(t, name)
        r = subprocess.run([sys.executable, "-I", ref, "report", "--data", dp, "--html", os.path.join(w, "run", "report.html"),
                            "--history", os.path.join(w, "history.jsonl")] + extra, env=env, check=True, capture_output=True, text=True)
        h = lambda fn: hashlib.sha256(open(os.path.join(w, "run", fn), "rb").read()).hexdigest()
        L += [f"### {name}", "", "Terminal output:", "", "```", r.stdout.replace(w, "<TMP>").rstrip("\n"), "```", "",
              f"- `report.html` SHA-256: `{h('report.html')}`", f"- `card.svg` SHA-256: `{h('card.svg')}`", ""]
# 9. Codex fixture
ts = lambda mi: f"2026-01-15T12:{mi:02d}:00Z"
um = lambda mi, i, x: {"timestamp": ts(mi), "type": "event_msg", "payload": {"type": "item_completed", "item": {"type": "UserMessage", "id": i, "content": [{"type": "text", "text": x}]}}}
CX_USER = [
    {"timestamp": ts(0), "type": "session_meta", "payload": {"id": "thread-0001", "cwd": "/Users/me/projects/demo-app", "thread_source": "user"}},
    um(1, "u1", "Add CSV export to the orders page; done when the e2e test passes"),
    {"timestamp": ts(2), "type": "event_msg", "payload": {"type": "item_completed", "item": {"type": "AgentMessage", "content": [{"type": "text", "text": "Added an export button."}]}}},
    {"timestamp": ts(3), "type": "event_msg", "payload": {"type": "turn_aborted", "reason": "interrupted"}},
    um(4, "u2", "stop, keep the old date format please"),
    {"timestamp": ts(5), "type": "response_item", "payload": {"type": "function_call_output", "call_id": "c1", "output": "exec command rejected by user"}},
    um(6, "u3", "use the shared helper in utils instead"),
    {"timestamp": ts(7), "type": "response_item", "payload": {"type": "function_call", "name": "request_user_input", "call_id": "q1",
     "arguments": json.dumps({"questions": [{"question": "Format?", "options": [{"label": "CSV (Recommended)"}, {"label": "XLSX"}]}]})}},
    {"timestamp": ts(8), "type": "response_item", "payload": {"type": "function_call_output", "call_id": "q1", "output": json.dumps({"answers": {"Format?": {"answers": ["XLSX"]}}})}},
    um(9, "u2", "stop, keep the old date format please"),
    {"timestamp": ts(10), "type": "response_item", "payload": {"type": "custom_tool_call_output", "call_id": "c2", "output": "patch rejected by user"}},
    um(11, "u4", "ok"),
]
CX_SUB = [{"timestamp": ts(0), "type": "session_meta", "payload": {"id": "thread-0002", "cwd": "/Users/me/projects/demo-app", "thread_source": "subagent"}},
          um(1, "s1", "agent text that must be skipped")]
L += ["## 9. Codex fixture", "",
      "Write the lines below to `<tmp>/codex/sessions/2026/01/15/rollout-a.jsonl` (user thread) and `<tmp>/codex/sessions/2026/01/15/rollout-b.jsonl` (subagent thread). "
      "Set `CLAUDE_CONFIG_DIR=<tmp>/claude` (an empty folder that does not exist) and `CODEX_HOME=<tmp>/codex`, and run `extract --since 2026-01-01 --until 2026-01-31 --out <tmp>/data.json` (default `--source all`).", "",
      "`rollout-a.jsonl`:", "", "```jsonl"] + [json.dumps(x) for x in CX_USER] + ["```", "", "`rollout-b.jsonl`:", "", "```jsonl"] + [json.dumps(x) for x in CX_SUB] + ["```", ""]
with tempfile.TemporaryDirectory() as t:
    day = os.path.join(t, "codex", "sessions", "2026", "01", "15"); os.makedirs(day)
    for name, rows in (("rollout-a.jsonl", CX_USER), ("rollout-b.jsonl", CX_SUB)):
        with open(os.path.join(day, name), "w") as f:
            f.write("\n".join(json.dumps(x) for x in rows) + "\n")
    env = dict(os.environ, CLAUDE_CONFIG_DIR=os.path.join(t, "claude"), CODEX_HOME=os.path.join(t, "codex"))
    subprocess.run([sys.executable, "-I", ref, "extract", "--since", "2026-01-01", "--until", "2026-01-31", "--out", os.path.join(t, "data.json")], env=env, check=True, capture_output=True)
    cx = json.load(open(os.path.join(t, "data.json")))
L += ["Expected `data.json` values:", "", "```json", json.dumps({k: cx[k] for k in keys}, indent=1), "```", "",
      "Expected prompts in `samples` (id, agent, project, prev_ai, text, flags):", "", "| id | agent | project | prev_ai | text | flags |", "|---|---|---|---|---|---|"]
L += [f"| {x['id']} | {x['agent']} | {x['project']} | `{J(x['prev_ai'])}` | `{J(x['text'])}` | `{J(x['flags'])}` |" for x in cx["samples"]]
L += ["", "Expected decisions (`auq`):", "", "```json", json.dumps(cx["auq"]), "```", "",
      "With `--source claude` on the same folders, `prompt_count` MUST be 0. With `--source codex`, the values MUST equal the ones above, except `source`.", ""]
open(out, "w").write("\n".join(L) + "\n")
print("cases:", sum(1 for l in L if l.startswith("| ") and not l.startswith("| #") and not l.startswith("| id") and not l.startswith("| k") and not l.startswith("| step")))
