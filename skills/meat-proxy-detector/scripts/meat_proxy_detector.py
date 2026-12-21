#!/usr/bin/env python3
"""Are you a meat proxy? -- extract human-prompt signals from Claude Code transcripts and render a report.

  extract  -> JSON with auto-scored metrics + prompt samples for Claude to judge
  report   -> merge Claude's judgments, print terminal table, write HTML
  selftest -> run classifier checks
"""
import argparse, datetime as dt, difflib, glob, html, json, os, random, re, sys, urllib.parse

CFG = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude")
CODEX = os.environ.get("CODEX_HOME") or os.path.expanduser("~/.codex")
AGENTS = {"claude": "Claude Code", "codex": "Codex"}

# name -> (label, weight, kind)  kind: auto | llm | blend
METRICS = {
    "intent_clarity":       ("Intent clarity", 10, "llm"),
    "context_contribution": ("Context contribution", 12, "llm"),
    "own_words":            ("Own words vs. relay", 8, "auto"),
    "feedback_specificity": ("Feedback specificity", 14, "llm"),
    "decision_ownership":   ("Decision ownership", 14, "blend"),
    "steering":             ("Steering / course correction", 10, "blend"),
    "verification":         ("Critical verification", 12, "llm"),
    "rubber_stamp":         ("Rubber-stamp avoidance", 6, "auto"),
    "repetition":           ("Loop / repetition avoidance", 6, "auto"),
    "scope_control":        ("Scope control", 8, "llm"),
}

RUBBER = re.compile(r"^\s*(ok(ay)?|k|y(es|ep|eah|up)?|sure|go( ahead| on)?|continue|proceed|next|do it|keep going|"
                    r"carry on|lgtm|sounds good|perfect|great|nice|cool|thanks?|ty|fine|approved?|run (it|game|tests?)|"
                    r"what'?s next\??|then\??)[\s.!,]*(please|pls|thanks)?[\s.!]*$", re.I)
REPEAT = re.compile(r"^\s*(still|again|same|try again|doesn'?t work|not working|it'?s broken|broken|nope|wrong)\b", re.I)
DELEGATE = re.compile(r"\b(you decide|up to you|your call|whatever you (think|want|prefer)|dealer'?s choice|"
                      r"i don'?t care|surprise me|you choose|you pick|doesn'?t matter)\b", re.I)
PASTE = re.compile(r"<pasted_content[^>]*>.*?</pasted_content>|```.*?```", re.S)
SKIP_PREFIX = ("<local-command", "<task-notification", "<system-reminder", "Caveat:", "Another Claude session",
               "<bash-input", "<teammate-message", "<bash-stdout", "<bash-stderr", "Base directory for this skill",
               "This session is being continued from a previous conversation")


def words(s):
    return re.findall(r"[A-Za-z0-9']+", s)


def split_paste(text):
    """-> (own_text, pasted_line_count)"""
    pasted = PASTE.findall(text)
    return PASTE.sub(" [PASTE] ", text).strip(), sum(p.count("\n") + 1 for p in pasted)


def human_text(d):
    """Return the human prompt text of a transcript entry, '' if not human, or None for interrupts."""
    if d.get("type") != "user" or d.get("isMeta") or d.get("isSidechain") or d.get("isCompactSummary"):
        return ""
    o = d.get("origin")
    if isinstance(o, dict) and o.get("kind") != "human":
        return ""
    c = d.get("message", {}).get("content")
    if isinstance(c, list):
        if any(b.get("type") == "tool_result" for b in c):
            return ""
        c = "\n".join(b.get("text", "") for b in c if b.get("type") == "text")
    if not isinstance(c, str):
        return ""
    c = c.strip()
    if c.startswith("[Request interrupted by user"):
        return None
    if "<command-name>" in c:
        m = re.search(r"<command-args>(.*?)</command-args>", c, re.S)
        return m.group(1).strip() if m else ""
    if c.startswith(SKIP_PREFIX) or "This session is being continued from a previous conversation" in c[:400]:
        return ""
    return c


def classify(text, prev_text, source):
    own, paste_lines = split_paste(text)
    w = words(own.replace("[PASTE]", ""))
    flags = []
    if source == "suggestion_accepted" or (len(w) <= 5 and RUBBER.match(own)):
        flags.append("rubber")
    if prev_text and len(text) > 10 and difflib.SequenceMatcher(None, text, prev_text).ratio() >= 0.85:
        flags.append("repeat")
    elif len(w) <= 8 and REPEAT.match(own):
        flags.append("repeat")
    if paste_lines:
        flags.append("paste")
        if len(w) < 12:
            flags.append("bare_paste")
    if DELEGATE.search(own):
        flags.append("delegate")
    return own, paste_lines, flags


def clamp(x):
    return max(0, min(100, round(x)))


def parse_ts(ts):
    """ISO-8601 (Z = UTC) -> local naive datetime, or None."""
    try:
        return dt.datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone().replace(tzinfo=None)
    except (ValueError, AttributeError):
        return None


def project_name(encoded):
    """Claude Code folder-name style ('-Users-me-projects-app') -> short project name ('app')."""
    return encoded.replace("-Users-", "/").split("-projects-")[-1]


class Collector:
    """Shared state for all readers: prompts, decisions, steering events, sessions."""

    def __init__(self):
        self.prompts, self.auq, self.sessions = [], [], set()
        self.steer = {"interrupts": 0, "interrupt_redirects": 0, "rejections": 0, "rejection_reasons": 0}

    def add_prompt(self, agent, project, session, t, prev_ai, h, prev, source):
        own, pl, flags = classify(h, prev, source)
        self.sessions.add((agent, session))
        self.prompts.append({"agent": agent, "project": project, "session": (session or "")[:8], "ts": t.isoformat(timespec="minutes"),
                             "prev_ai": prev_ai[-280:], "text": own[:600], "paste_lines": pl, "words": len(words(own)), "flags": flags})
        return own

    def add_decision(self, q, a, labels, note):
        custom = bool(labels) and a not in labels and any(x not in labels for x in a.split(", "))
        self.auq.append({"q": q[:160], "a": a[:200], "recommended": "(rec" in a.lower(), "custom": custom, "note": note[:200]})


def read_claude(col, args, since, until):
    for f in sorted(glob.glob(os.path.join(CFG, "projects", "*", "*.jsonl"))):
        if os.path.getmtime(f) < since.timestamp():
            continue
        project = project_name(os.path.basename(os.path.dirname(f)))
        if args.project and args.project.lower() not in project.lower():
            continue
        prev, last_asst, pending_interrupt = "", "", False
        for line in open(f, errors="replace"):
            try:
                d = json.loads(line)
            except ValueError:
                continue
            t = parse_ts(d.get("timestamp"))
            if t is None or not (since <= t < until) or d.get("isSidechain"):
                continue
            if d.get("type") == "assistant":
                c = d.get("message", {}).get("content")
                txt = " ".join(b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text") if isinstance(c, list) else ""
                if txt.strip():
                    last_asst = txt.strip()
                continue
            r = d.get("toolUseResult")
            if isinstance(r, dict) and isinstance(r.get("answers"), dict):
                opts = {q["question"]: [o["label"] for o in q.get("options", [])] for q in r.get("questions", [])}
                for q, a in r["answers"].items():
                    col.add_decision(q, a, opts.get(q, []), (r.get("annotations") or {}).get(q, {}).get("notes", ""))
            c = d.get("message", {}).get("content") if d.get("type") == "user" else None
            if isinstance(c, list):
                for b in c:
                    if b.get("type") == "tool_result":
                        bt = b.get("content")
                        bt = bt if isinstance(bt, str) else json.dumps(bt)
                        if bt.startswith("The user doesn't want to proceed"):
                            col.steer["rejections"] += 1
                            if "the user said:" in bt:
                                col.steer["rejection_reasons"] += 1
            h = human_text(d)
            if h is None:
                col.steer["interrupts"] += 1
                pending_interrupt = True
                continue
            if not h:
                continue
            own = col.add_prompt("claude", project, d.get("sessionId"), t, last_asst, h, prev, d.get("promptSource"))
            if pending_interrupt and len(words(own)) >= 5:
                col.steer["interrupt_redirects"] += 1
            pending_interrupt = False
            prev = h


def codex_answers(output):
    """Best-effort parse of a request_user_input result -> {question: answer}. The payload shape is unverified."""
    try:
        o = json.loads(output) if isinstance(output, str) else output
    except ValueError:
        return {}
    o = o.get("answers", o) if isinstance(o, dict) else {}
    out = {}
    for q, a in (o.items() if isinstance(o, dict) else []):
        if isinstance(a, dict):
            a = a.get("answers", a.get("answer", ""))
        if isinstance(a, list):
            a = ", ".join(map(str, a))
        out[str(q)] = str(a)
    return out


def read_codex(col, args, since, until):
    files = sorted(glob.glob(os.path.join(CODEX, "sessions", "*", "*", "*", "rollout-*.jsonl"))
                   + glob.glob(os.path.join(CODEX, "archived_sessions", "rollout-*.jsonl")))
    seen = set()
    for f in files:
        if os.path.getmtime(f) < since.timestamp():
            continue
        meta, project = None, ""
        prev, last_ai, pending_interrupt, pending_reject = "", "", False, False
        questions = {}
        for line in open(f, errors="replace"):
            try:
                d = json.loads(line)
            except ValueError:
                continue
            kind, pl = d.get("type"), d.get("payload") if isinstance(d.get("payload"), dict) else {}
            if kind == "session_meta" and meta is None:
                meta = pl
                project = project_name(re.sub(r"[^A-Za-z0-9]", "-", pl.get("cwd") or ""))
                continue
            if meta is None or meta.get("thread_source") == "subagent":
                break  # agent-spawned thread: not human input
            if args.project and args.project.lower() not in project.lower():
                break
            t = parse_ts(d.get("timestamp"))
            if t is None or not (since <= t < until):
                continue
            if kind == "event_msg" and pl.get("type") == "item_completed":
                item = pl.get("item") or {}
                text = "\n".join(c.get("text", "") for c in item.get("content") or [] if isinstance(c, dict) and c.get("type") == "text").strip()
                if item.get("type") == "AgentMessage" and text:
                    last_ai = text
                elif item.get("type") == "UserMessage" and text and item.get("id") not in seen:
                    seen.add(item.get("id"))
                    own = col.add_prompt("codex", project, meta.get("id"), t, last_ai, text, prev, None)
                    if pending_interrupt and len(words(own)) >= 5:
                        col.steer["interrupt_redirects"] += 1
                    if pending_reject and len(words(own)) >= 5:
                        col.steer["rejection_reasons"] += 1
                    pending_interrupt = pending_reject = False
                    prev = text
            elif kind == "event_msg" and pl.get("type") == "turn_aborted" and pl.get("reason") == "interrupted":
                col.steer["interrupts"] += 1
                pending_interrupt = True
            elif kind == "response_item" and pl.get("type") == "function_call" and pl.get("name") == "request_user_input":
                try:
                    qs = json.loads(pl.get("arguments") or "{}").get("questions") or []
                except (ValueError, AttributeError):
                    qs = []
                questions[pl.get("call_id")] = {str(q.get("question", "")): [str(o.get("label", "")) for o in q.get("options") or [] if isinstance(o, dict)]
                                                for q in qs if isinstance(q, dict)}
            elif kind == "response_item" and pl.get("type") in ("function_call_output", "custom_tool_call_output"):
                out = pl.get("output")
                if pl.get("call_id") in questions:
                    labels = questions.pop(pl.get("call_id"))
                    for q, a in codex_answers(out).items():
                        col.add_decision(q, a, labels.get(q, []), "")
                    continue
                text = out if isinstance(out, str) else json.dumps(out)
                if "rejected by user" in text:
                    col.steer["rejections"] += 1
                    pending_reject = True


def load(args):
    since = dt.datetime.fromisoformat(args.since) if args.since else dt.datetime.now() - dt.timedelta(days=args.days)
    until = dt.datetime.fromisoformat(args.until) + dt.timedelta(days=1) if args.until else dt.datetime.now() + dt.timedelta(days=1)
    col = Collector()
    if args.source in ("all", "claude"):
        read_claude(col, args, since, until)
    if args.source in ("all", "codex"):
        read_codex(col, args, since, until)
    col.prompts.sort(key=lambda p: p["ts"])
    for i, p in enumerate(col.prompts):
        p["id"] = f"p{i}"
    return since, until, col.prompts, col.auq, col.steer, col.sessions


def auto_scores(prompts, auq, steer):
    n = len(prompts) or 1
    rate = lambda f: sum(f in p["flags"] for p in prompts) / n
    pasted = [p for p in prompts if "paste" in p["flags"]]
    s = {
        "own_words": clamp(100 * (1 - sum("bare_paste" in p["flags"] for p in pasted) / len(pasted))) if pasted else None,
        "rubber_stamp": clamp(100 - max(0, rate("rubber") - 0.10) * 250),
        "repetition": clamp(100 - rate("repeat") * 400),
    }
    if auq:
        # ponytail: fixed per-answer weights; a default pick can still be a considered choice -> the LLM half corrects it
        own = sum(1.0 if a["custom"] or a["note"] else 0.3 if a["recommended"] else 0.7 for a in auq) / len(auq)
        s["decision_ownership"] = clamp(100 * own - 200 * rate("delegate"))
    else:
        s["decision_ownership"] = clamp(70 - 200 * rate("delegate")) if any("delegate" in p["flags"] for p in prompts) else None
    ev = steer["interrupts"] + steer["rejections"]
    s["steering"] = clamp(100 * (steer["interrupt_redirects"] + steer["rejection_reasons"]) / ev) if ev else None
    return s


def sample(prompts, k):
    if len(prompts) <= k:
        return prompts
    flagged = [p for p in prompts if p["flags"]]
    rest = [p for p in prompts if not p["flags"]]
    random.Random(42).shuffle(flagged), random.Random(7).shuffle(rest)
    pick = flagged[: k // 2]
    pick += rest[: k - len(pick)]
    pick += flagged[k // 2: k // 2 + k - len(pick)]
    return sorted(pick, key=lambda p: p["ts"])


def cmd_extract(args):
    since, until, prompts, auq, steer, sessions = load(args)
    by_proj, by_agent = {}, {}
    for p in prompts:
        a = by_agent.setdefault(p["agent"], {"prompts": 0, "sessions": 0, "rubber": 0, "repeat": 0, "bare_paste": 0})
        a["prompts"] += 1
        for f in ("rubber", "repeat", "bare_paste"):
            a[f] += f in p["flags"]
        b = by_proj.setdefault(p["project"], {"prompts": 0, "rubber": 0, "repeat": 0, "bare_paste": 0})
        b["prompts"] += 1
        for f in ("rubber", "repeat", "bare_paste"):
            b[f] += f in p["flags"]
    out = {
        "range": [since.date().isoformat(), (until - dt.timedelta(days=1)).date().isoformat()],
        "filter_project": args.project, "sessions": len(sessions), "prompt_count": len(prompts),
        "flag_counts": {f: sum(f in p["flags"] for p in prompts) for f in ("rubber", "repeat", "paste", "bare_paste", "delegate")},
        "steering_events": steer, "auq_count": len(auq),
        "auq_recommended": sum(a["recommended"] for a in auq), "auq_custom_or_note": sum(a["custom"] or bool(a["note"]) for a in auq),
        "auto": auto_scores(prompts, auq, steer), "by_project": by_proj, "by_agent": by_agent, "source": args.source,
        "auq": auq[-60:], "samples": [] if args.quick else sample(prompts, args.sample), "quick": bool(args.quick),
    }
    for agent, sid in sessions:
        if agent in by_agent:
            by_agent[agent]["sessions"] += 1
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    json.dump(out, open(args.out, "w"), indent=1)
    print(f"{len(prompts)} prompts, {len(sessions)} sessions, "
          f"{'quick mode (no samples)' if args.quick else str(len(out['samples'])) + ' sampled'} -> {args.out}")


def merge(data, judg):
    final = {}
    for k, (_, _, kind) in METRICS.items():
        a, j = data["auto"].get(k), (judg.get(k) or {}).get("score")
        if kind == "auto":
            v = a
        elif kind == "llm":
            v = j
        else:
            v = round((a + j) / 2) if a is not None and j is not None else (a if j is None else j)
        final[k] = v
    got = {k: v for k, v in final.items() if v is not None}
    w = sum(METRICS[k][1] for k in got)
    # overall answers "Are you a meat proxy?": 100 = fully a proxy, so it is the inverse of the metric mean
    overall = 100 - round(sum(METRICS[k][1] * v for k, v in got.items()) / w) if w else 0
    return overall, final


def verdict(score):
    return ("Pilot" if score <= 20 else "Co-pilot" if score <= 40 else "Passenger" if score <= 60 else "Meat proxy")


def bar(v, n=20):
    return "-" * n if v is None else "#" * round(v / 100 * n) + "." * (n - round(v / 100 * n))


def cmd_report(args):
    data = json.load(open(args.data))
    judg = json.load(open(args.judgments)) if args.judgments else {}
    overall, final = merge(data, judg)
    print(f"\nARE YOU A MEAT PROXY?  {data['range'][0]} .. {data['range'][1]}  "
          f"({data['prompt_count']} prompts, {data['sessions']} sessions)\n")
    if data.get("by_agent"):
        print("Agents: " + " · ".join(f"{AGENTS.get(k, k)} {v['prompts']} prompts" for k, v in sorted(data["by_agent"].items(), key=lambda x: -x[1]["prompts"])) + "\n")
    print(f"MEAT-PROXY SCORE  {overall:>3}/100  [{bar(overall)}]  {verdict(overall)}  (100 = fully a meat proxy)\n")
    print("Metric scores: higher = better human input.\n")
    print(f"| {'Metric':<30} | {'Wt':>3} | {'Score':>5} | {'':20} | Source |")
    print(f"|{'-'*32}|{'-'*5}|{'-'*7}|{'-'*22}|--------|")
    for k, (label, wt, kind) in METRICS.items():
        v = final[k]
        print(f"| {label:<30} | {wt:>3} | {'N/A' if v is None else v:>5} | {bar(v)} | {kind:<6} |")
    html_path = os.path.abspath(args.html)
    os.makedirs(os.path.dirname(html_path), exist_ok=True)
    quick = bool(data.get("quick")) or not judg
    hist = args.history or os.path.join(os.path.dirname(os.path.dirname(html_path)), "history.jsonl")
    trend = record_history(hist, os.path.dirname(html_path), data, overall, final, quick)
    open(html_path, "w").write(render_html(data, judg, overall, final, quick, trend))
    card_path = os.path.join(os.path.dirname(html_path), "card.svg")
    open(card_path, "w").write(render_card(data, overall, final, quick))
    print(f"\n{trend_text(trend)}")
    if quick:
        print("Quick mode: automatic metrics only. Run without --quick for the full score.")
    print(f"\nHTML report: {html_path}\nScore card:  {card_path}  (PNG download button in the HTML report)")


# MPD_EDITION=directory renders the directory edition: no links to other sites and no install command
# for another marketplace (directory policy). tools/ use it to build that edition's templates and tests.
EDITION = os.environ.get("MPD_EDITION", "script")
SITE = "github.com/linostar/meat-proxy-detector"
INSTALL = ("Meat Proxy Detector · Claude Code plugin" if EDITION == "directory"
           else "/plugin install meat-proxy-detector --marketplace linostar/meat-proxy-detector")
# directory edition values of the share section parts that differ (build_templates.py puts them in the template)
DIRECTORY_SHARE = {"share_links": "", "sli_js": "", "share_note": "Download the PNG first, then attach it to your post."}


def record_history(path, run_id, data, overall, final, quick):
    """Append this run to history.jsonl (one line per report dir) and return comparable past runs + this one."""
    rows = []
    if os.path.exists(path):
        for line in open(path):
            try:
                rows.append(json.loads(line))
            except ValueError:
                pass
    rows = [r for r in rows if r.get("id") != run_id]
    me = {"id": run_id, "ts": dt.datetime.now().isoformat(timespec="minutes"), "range": data["range"],
          "project": data.get("filter_project"), "source": data.get("source", "all"), "quick": quick, "prompts": data["prompt_count"],
          "overall": overall, "metrics": final}
    rows.append(me)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w") as f:
        f.writelines(json.dumps(r) + "\n" for r in rows)
    same = [r for r in rows if r.get("project") == me["project"] and r.get("source", "all") == me["source"] and r.get("quick") == quick]
    return sorted(same, key=lambda r: r["ts"])[-8:]


def trend_text(trend):
    if len(trend) < 2:
        return "Trend: first comparable run. Run again later to see your trend."
    prev, cur = trend[-2], trend[-1]
    d = cur["overall"] - prev["overall"]
    word = "better" if d < 0 else "worse" if d > 0 else "no change"
    return f"Trend: {prev['overall']} -> {cur['overall']} ({d:+d}, {word}) since the run on {prev['ts'][:10]}"


# Material Design 3 dark scheme (baseline tonal palette)
M3 = {"surface": "#141218", "container": "#211F26", "container_high": "#2B2930", "container_highest": "#36343B",
      "on_surface": "#E6E0E9", "on_variant": "#CAC4D0", "outline": "#938F99", "outline_variant": "#49454F",
      "primary": "#D0BCFF", "on_primary": "#381E72", "track": "#4A4458",
      "good": "#7DDC9A", "warn": "#FFB870", "error": "#FFB4AB", "on_tone": "#1D1B20"}


def m3_tone(v):
    """M3 tone for a 0-100 metric (higher = better input)."""
    return M3["outline"] if v is None else M3["error"] if v < 40 else M3["warn"] if v < 60 else M3["primary"] if v < 80 else M3["good"]


def render_card(data, overall, final, quick):
    """1200x630 share card, Material Design 3 dark theme. Scores only: no prompt text."""
    e, c = html.escape, M3
    tone = m3_tone(100 - overall)
    band = verdict(overall)
    font = "Roboto,'Google Sans',-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
    rows = []
    for i, (k, (label, _, _)) in enumerate(METRICS.items()):
        v, y = final[k], 118 + i * 37
        w = 0 if v is None else max(8, round(v / 100 * 190))
        rows.append(f'<text x="636" y="{y + 6}" font-size="17" fill="{c["on_surface"]}">{e(label)}</text>'
                    f'<rect x="900" y="{y - 2}" width="190" height="8" rx="4" fill="{c["track"]}"/>'
                    + (f'<rect x="900" y="{y - 2}" width="{w}" height="8" rx="4" fill="{m3_tone(v)}"/>' if v is not None else "")
                    + f'<text x="1124" y="{y + 7}" font-size="17" font-weight="500" fill="{c["on_surface"]}" text-anchor="end">{"N/A" if v is None else v}</text>')
    sub = f"{data['range'][0]} to {data['range'][1]} · {data['prompt_count']} prompts" + (" · quick mode" if quick else "")
    chip_w = round(48 + 13.5 * len(band))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630" viewBox="0 0 1200 630" font-family="{font}">
<rect width="1200" height="630" fill="{c["surface"]}"/>
<rect x="40" y="40" width="540" height="436" rx="28" fill="{c["container"]}"/>
<text x="80" y="100" font-size="22" font-weight="500" fill="{c["on_variant"]}">Are you a meat proxy?</text>
<text x="74" y="290"><tspan font-size="168" font-weight="400" fill="{tone}" letter-spacing="-4">{overall}</tspan><tspan dx="10" font-size="40" fill="{c["outline"]}">/100</tspan></text>
<rect x="80" y="322" width="{chip_w}" height="44" rx="12" fill="{tone}"/>
<circle cx="102" cy="344" r="6" fill="{c["on_tone"]}"/>
<text x="118" y="351" font-size="20" font-weight="500" fill="{c["on_tone"]}">{band}</text>
<text x="80" y="410" font-size="17" fill="{c["on_variant"]}">100 = fully a meat proxy · 0 = in full control</text>
<text x="80" y="440" font-size="16" fill="{c["outline"]}">{e(sub)}</text>
<rect x="600" y="40" width="560" height="436" rx="28" fill="{c["container"]}"/>
<text x="636" y="86" font-size="15" font-weight="500" letter-spacing="0.5" fill="{c["on_variant"]}">Metrics · higher = better input</text>
{''.join(rows)}
<rect x="40" y="500" width="1120" height="90" rx="28" fill="{c["container_high"]}"/>
<rect x="64" y="522" width="46" height="46" rx="14" fill="{c["primary"]}"/>
<text x="87" y="553" font-size="22" font-weight="700" fill="{c["on_primary"]}" text-anchor="middle" font-family="ui-monospace,Menlo,monospace">&gt;_</text>
<text x="130" y="542" font-size="18" fill="{c["on_surface"]}" font-family="'Roboto Mono',ui-monospace,SFMono-Regular,Menlo,monospace">{e(INSTALL)}</text>
<text x="130" y="570" font-size="15" fill="{c["primary"]}">{SITE}</text>
</svg>"""


def sparkline(trend):
    pts = [r["overall"] for r in trend]
    if len(pts) < 2:
        return ""
    lo, hi = min(pts), max(pts)
    y = lambda v: 20 if hi == lo else round(35 - (v - lo) / (hi - lo) * 30)   # higher score = higher point
    xs = [round(i * 150 / (len(pts) - 1)) for i in range(len(pts))]
    poly = " ".join(f"{x + 5},{y(v)}" for x, v in zip(xs, pts))
    return (f'<svg class=spark width=160 height=40 viewBox="0 0 160 40" role=img aria-label="Score trend: {", ".join(map(str, pts))}">'
            f'<polyline points="{poly}" fill=none stroke="var(--accent)" stroke-width=2 />'
            f'<circle cx="{xs[-1] + 5}" cy="{y(pts[-1])}" r=3 fill="var(--accent)"/></svg>')


AUTO_WHY = {
    "own_words": "Share of pasted content that comes with 12+ of your own words. N/A = no pastes in range.",
    "rubber_stamp": "Penalises content-free prompts (ok, continue, accepted autosuggestions) above 10% of prompts.",
    "repetition": "Penalises near-identical repeats and 'still broken' prompts with no new information.",
}


def render_html(data, judg, overall, final, quick=False, trend=()):
    e = html.escape
    rows = []
    for k, (label, wt, kind) in METRICS.items():
        v, j = final[k], judg.get(k) or {}
        why = j.get("why") or AUTO_WHY.get(k, "")
        exs = j.get("examples", [])[:3]
        ev = (f"<details><summary>Prompt samples ({len(exs)})</summary><ul>"
              + "".join(f"<li><code>{e(x)}</code></li>" for x in exs) + "</ul></details>") if exs else ""
        rows.append(f"""<tr><td><div class=mname>{e(label)}</div><div class=why>{e(why)}</div>{ev}</td>
<td class=num>{wt}</td><td class="num score" style="color:{color(v)}">{'N/A' if v is None else v}</td>
<td><div class=track><div class=fill style="width:{v or 0}%;background:{color(v)}"></div></div></td>
<td class=ctr><span class="pill {kind}">{"LLM" if kind == "llm" else kind.capitalize()}</span></td></tr>""")
    proj = "".join(f"<tr><td class=trunc title='{e(p)}'>{e(p)}</td><td class=num>{b['prompts']}</td><td class=num>{pct(b['rubber'], b['prompts'])}</td>"
                   f"<td class=num>{pct(b['repeat'], b['prompts'])}</td><td class=num>{b['bare_paste']}</td></tr>"
                   for p, b in sorted(data["by_project"].items(), key=lambda x: -x[1]["prompts"]))
    agents = "".join(f"<tr><td>{e(AGENTS.get(k, k))}</td><td class=num>{b['prompts']}</td><td class=num>{b['sessions']}</td><td class=num>{pct(b['rubber'], b['prompts'])}</td>"
                     f"<td class=num>{pct(b['repeat'], b['prompts'])}</td><td class=num>{b['bare_paste']}</td></tr>"
                     for k, b in sorted(data.get("by_agent", {}).items(), key=lambda x: -x[1]["prompts"]))
    tips = "".join(f"<li>{e(t)}</li>" for t in judg.get("tips", []))
    fc, st = data["flag_counts"], data["steering_events"]
    kpis = [
        (fc["rubber"], "Rubber-stamp prompts", "Prompts that add no new information: approvals of 5 words or fewer "
         "(ok, go, lgtm, run game) or AI autosuggestions you accepted. The first 10% of prompts are free."),
        (fc["repeat"], "Repeated prompts", "A prompt 85%+ identical to your previous one, or a short 'still broken' / "
         "'try again' with no new information."),
        (fc["bare_paste"], "Bare pastes", f"Pasted content (logs, tickets, code) with fewer than 12 of your own words: "
         f"relayed with no hypothesis or what you tried. {fc['paste']} prompt(s) had pastes."),
        (f"{data['auq_recommended']}/{data['auq_count']}", "Default picks / decisions", "Answers to Claude's multiple-choice "
         "questions where you took the '(Recommended)' option, out of all answers. Custom answers and notes count as ownership."),
        (st["interrupts"], "Interrupts", f"Times you stopped the AI mid-turn. Good when a new direction follows: "
         f"{st['interrupt_redirects']} of {st['interrupts']} were followed by a prompt of 5+ words."),
        (st["rejections"], "Tool rejections", f"Times you declined a tool call (edit, command). Good when you say why: "
         f"{st['rejection_reasons']} of {st['rejections']} had a reason."),
    ]
    kpi = "".join(f"<div class=kpi><details class=info name=kpi-info><summary aria-label='About {e(l)}' title='About {e(l)}'>i</summary>"
                  f"<div class=tip role=note>{e(t)}</div></details><div class=kv>{v}</div><div class=kl>{e(l)}</div></div>"
                  for v, l, t in kpis)
    bands = "".join(f"<div class=band><span>{n}</span><small>{r}</small></div>"
                    for n, r in (("Pilot", "0–20"), ("Co-pilot", "21–40"), ("Passenger", "41–60"), ("Meat proxy", "61–100")))
    sc = color(100 - overall)
    card = render_card(data, overall, final, quick)
    tr = list(trend)
    if len(tr) >= 2:
        d = tr[-1]["overall"] - tr[-2]["overall"]
        tcls = "good" if d < 0 else "bad" if d > 0 else ""
        trend_html = (f"<div class='trend {tcls}'>{'▼' if d < 0 else '▲' if d > 0 else '■'} {abs(d)} since {tr[-2]['ts'][:10]}"
                      f" ({'better' if d < 0 else 'worse' if d > 0 else 'no change'})</div>{sparkline(tr)}")
    else:
        trend_html = "<div class=why>First comparable run: run again later to see your trend.</div>"
    share = (f"I scored {overall}/100 on 'Are you a meat proxy?' ({verdict(overall)}). "
             f"Check how much you really steer your AI: https://{SITE}")
    x_url = "https://x.com/intent/post?" + urllib.parse.urlencode({"text": share})
    li_url = "https://www.linkedin.com/sharing/share-offsite/?" + urllib.parse.urlencode({"url": f"https://{SITE}"})
    if EDITION == "directory":
        share_links, sli_js, share_note = (DIRECTORY_SHARE[k] for k in ("share_links", "sli_js", "share_note"))
    else:
        share_links = (f'\n<a class="btn ghost" id=sx href="{e(x_url)}" target=_blank rel="noopener noreferrer">Share on X</a>'
                       f'<a class="btn ghost" id=sli href="{e(li_url)}" target=_blank rel="noopener noreferrer">Share on LinkedIn</a>')
        sli_js = ('document.getElementById("sli").addEventListener("click", () => { try { '
                  'navigator.clipboard.writeText(document.getElementById("st").textContent); } catch (_) {} });\n')
        share_note = "Download the PNG first, then attach it to your post. Share on LinkedIn copies the share text, so you can paste it."
    meta = f"{data['range'][0]} → {data['range'][1]} · {data['prompt_count']} prompts · {data['sessions']} sessions" + \
           (f" · project: {e(data['filter_project'])}" if data.get("filter_project") else "")
    return f"""<!DOCTYPE html><html lang=en><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Meat Proxy Report</title><style>
:root{{--bg:#f4f6f9;--fg:#0f172a;--mut:#64748b;--card:#fff;--line:#d8dee8;--head:#f1f4f8;--track:#e8edf3;--brand:#1e293b;--brandfg:#f8fafc;--accent:#4f46e5;
 --auto:#0e7490;--llm:#7c3aed;--blend:#b45309;--shadow:0 1px 2px rgba(15,23,42,.06),0 1px 8px rgba(15,23,42,.04)}}
@media (prefers-color-scheme:dark){{:root:not([data-theme=light]){{--bg:#0b1120;--fg:#e2e8f0;--mut:#94a3b8;--card:#111a2e;--line:#26324a;--head:#16213a;
 --track:#1f2a40;--brand:#0f172a;--brandfg:#e2e8f0;--accent:#818cf8;--auto:#22d3ee;--llm:#a78bfa;--blend:#fbbf24;--shadow:none}}}}
*{{box-sizing:border-box}} body{{margin:0;background:var(--bg);color:var(--fg);font:14px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",Inter,Roboto,sans-serif}}
header{{background:var(--brand);color:var(--brandfg);padding:22px 16px;border-bottom:3px solid var(--accent)}}
header .in,main{{max-width:1040px;margin:auto}} header h1{{margin:0;font-size:22px;letter-spacing:-.01em}} header p{{margin:4px 0 0;opacity:.75;font-size:13px}}
main{{padding:20px 16px 40px}} h2{{font-size:13px;text-transform:uppercase;letter-spacing:.06em;color:var(--mut);margin:0 0 12px}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:20px;margin-bottom:16px;box-shadow:var(--shadow)}}
.hero{{display:grid;grid-template-columns:260px 1fr;gap:16px}} .hero .card{{margin:0;height:100%}}
.big{{font-size:68px;font-weight:700;line-height:1;font-variant-numeric:tabular-nums}} .big small{{font-size:22px;color:var(--mut);font-weight:500}}
.verdict{{display:inline-block;margin-top:10px;padding:3px 12px;border-radius:999px;font-weight:600;color:#fff}}
.scale{{position:relative;margin:28px 0 6px}} .bands{{display:grid;grid-template-columns:repeat(4,1fr);border:1px solid var(--line);border-radius:6px;overflow:hidden}}
.band{{padding:8px;text-align:center;border-right:1px solid var(--line);background:var(--head)}} .band:last-child{{border-right:0}}
.band span{{display:block;font-weight:600;font-size:13px}} .band small{{color:var(--mut)}}
.marker{{position:absolute;top:-8px;width:4px;margin-left:-2px;height:calc(100% + 16px);background:var(--mk);border-radius:2px;box-shadow:0 0 0 2px var(--card)}} .marker:after{{content:attr(data-v);position:absolute;top:-22px;left:50%;transform:translateX(-50%);padding:1px 7px;border-radius:999px;background:var(--mk);color:#fff;font-size:11px;font-weight:700}}
.kpis{{display:grid;grid-template-columns:repeat(6,1fr);gap:12px;margin:16px 0}}
.kpi{{background:var(--card);border:1px solid var(--line);border-radius:10px;height:92px;padding:14px;display:flex;flex-direction:column;justify-content:space-between;box-shadow:var(--shadow)}}
.kpi{{position:relative}} .info summary{{position:absolute;top:10px;right:10px}}
.info summary{{list-style:none;cursor:pointer;width:20px;height:20px;border-radius:50%;border:1.5px solid var(--mut);color:var(--mut);
 font:italic 700 12px/17px Georgia,serif;text-align:center;user-select:none}} .info summary::-webkit-details-marker{{display:none}}
.info summary:hover,.info[open] summary{{border-color:var(--accent);color:#fff;background:var(--accent)}}
.info summary:focus-visible{{outline:2px solid var(--accent);outline-offset:2px}}
.tip{{position:absolute;z-index:10;top:36px;left:0;width:260px;max-width:calc(100vw - 32px);padding:10px 12px;background:var(--brand);color:var(--brandfg);
 border-radius:8px;font-size:12px;line-height:1.45;box-shadow:0 6px 20px rgba(15,23,42,.25)}}
.kpi:nth-child(n+4) .tip{{left:auto;right:0}}
@media (max-width:760px){{.kpi .tip{{left:0;right:auto}} .kpi:nth-child(even) .tip{{left:auto;right:0}}}}
.kv{{font-size:24px;font-weight:700;font-variant-numeric:tabular-nums}} .kl{{color:var(--mut);font-size:12px;line-height:1.3}}
.tw{{overflow-x:auto}} table{{width:100%;min-width:640px;border-collapse:collapse;table-layout:fixed;border:1px solid var(--line)}}
th,td{{border:1px solid var(--line);padding:10px 12px;vertical-align:middle;text-align:left}} th{{background:var(--head);font-size:12px;text-transform:uppercase;letter-spacing:.04em;color:var(--mut);height:40px}}
td{{height:64px}} .num{{text-align:right;font-variant-numeric:tabular-nums}} .ctr{{text-align:center}} .score{{font-weight:700;font-size:16px}}
.trend{{margin-top:10px;font-weight:600;font-size:13px}} .trend.good{{color:#15803d}} .trend.bad{{color:#b91c1c}} .spark{{display:block;margin-top:6px}}
.share{{display:grid;grid-template-columns:minmax(0,3fr) minmax(0,2fr);gap:20px;align-items:start}} .cardwrap svg{{width:100%;height:auto;border-radius:8px;display:block;border:1px solid var(--line)}}
.btn{{font:600 13px/1 inherit;padding:10px 14px;border-radius:8px;border:1px solid var(--accent);background:var(--accent);color:#fff;cursor:pointer}}
.btn.ghost{{background:transparent;color:var(--accent)}} a.btn{{text-decoration:none}}
.actions{{display:grid;grid-template-columns:1fr 1fr;gap:10px}} .actions .btn{{display:flex;align-items:center;justify-content:center;height:42px;width:100%;text-align:center;box-sizing:border-box}} .btn:focus-visible{{outline:2px solid var(--accent);outline-offset:2px}}
.sharetext{{margin:12px 0 0;padding:10px 12px;border:1px dashed var(--line);border-radius:8px;font-size:13px}}
@media (max-width:760px){{.share{{grid-template-columns:1fr}}}}
.trunc{{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}} tbody tr:nth-child(even) td{{background:color-mix(in srgb,var(--head) 45%,transparent)}}
.mname{{font-weight:600}} .why{{color:var(--mut);font-size:13px;margin-top:2px}}
details{{margin-top:6px;font-size:12px}} summary{{cursor:pointer;color:var(--accent);font-weight:500;user-select:none}} details ul{{margin:6px 0 0;padding-left:18px}}
details code{{font:12px/1.4 ui-monospace,SFMono-Regular,Menlo,monospace;white-space:normal}}
.track{{background:var(--track);border-radius:4px;height:10px}} .fill{{height:10px;border-radius:4px}}
.pill{{display:inline-block;width:56px;padding:2px 0;border-radius:999px;font-size:11px;font-weight:600;border:1px solid currentColor}}
.pill.auto{{color:var(--auto)}} .pill.llm{{color:var(--llm)}} .pill.blend{{color:var(--blend)}}
ol{{margin:0;padding-left:20px}} ol li{{padding:6px 0;border-bottom:1px solid var(--line)}} ol li:last-child{{border:0}}
@media (max-width:760px){{.hero{{grid-template-columns:1fr}} .kpis{{grid-template-columns:repeat(2,1fr)}}}}
</style></head><body>
<header><div class=in><h1>Are you a meat proxy?</h1><p>{meta}</p></div></header><main>
<section class=hero><div class=card><h2>Meat-proxy score</h2><div class=big style="color:{sc}">{overall}<small>/100</small></div>
<span class=verdict style="background:{sc}">{verdict(overall)}</span><div class=why style="margin-top:10px">100 = fully a meat proxy</div>{trend_html}</div>
<div class=card><h2>Summary</h2><p style="margin:0">{e(judg.get('summary', '')) or ('Quick mode: automatic metrics only. Run without --quick for the full score.' if quick else '')}</p>
<div class=scale><div class=bands>{bands}</div><div class=marker data-v="{overall}" style="left:{overall}%;--mk:{sc}"></div></div></div></section>
<section class=kpis>{kpi}</section>
<div class=card><h2>Metrics · higher = better human input</h2><div class=tw><table>
<colgroup><col style="width:48%"><col style="width:9%"><col style="width:9%"><col style="width:22%"><col style="width:12%"></colgroup>
<thead><tr><th>Metric</th><th class=num>Weight</th><th class=num>Score</th><th>Bar</th><th class=ctr>Source</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div></div>
{f'<div class=card><h2>What to do next</h2><ol>{tips}</ol></div>' if tips else ''}
<div class=card><h2>Share your score</h2><div class=share><div class=cardwrap id=card>{card}</div>
<div class=shareside><p class=why>The card shows only scores: no prompt text.</p>
<div class=actions><button type=button class=btn id=dl>Download PNG</button><button type=button class="btn ghost" id=cp>Copy share text</button>{share_links}</div>
<p class=sharetext id=st>{e(share)}</p>
<p class=why>{share_note}</p></div></div></div>
<div class=card><h2>By agent · automatic signals</h2><div class=tw><table>
<colgroup><col style="width:34%"><col style="width:13%"><col style="width:13%"><col style="width:13%"><col style="width:13%"><col style="width:14%"></colgroup>
<thead><tr><th>Agent</th><th class=num>Prompts</th><th class=num>Sessions</th><th class=num>Rubber %</th><th class=num>Repeat %</th><th class=num>Bare pastes</th></tr></thead><tbody>{agents}</tbody></table></div></div>
<div class=card><h2>By project · automatic signals</h2><div class=tw><table>
<colgroup><col style="width:44%"><col style="width:14%"><col style="width:14%"><col style="width:14%"><col style="width:14%"></colgroup>
<thead><tr><th>Project</th><th class=num>Prompts</th><th class=num>Rubber %</th><th class=num>Repeat %</th><th class=num>Bare pastes</th></tr></thead><tbody>{proj}</tbody></table></div></div>
</main><script>
const closeInfo = t => document.querySelectorAll("details.info[open]").forEach(d => {{ if (!t || !d.contains(t)) d.open = false; }});
document.addEventListener("click", e => closeInfo(e.target));
document.addEventListener("keydown", e => {{ if (e.key === "Escape") closeInfo(null); }});
function cardPng(cb) {{
  const svg = document.querySelector("#card svg").outerHTML, img = new Image();
  img.onload = () => {{ const c = document.createElement("canvas"); c.width = 2400; c.height = 1260;
    const x = c.getContext("2d"); x.scale(2, 2); x.drawImage(img, 0, 0, 1200, 630); c.toBlob(cb, "image/png"); }};
  img.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(svg);
}}
document.getElementById("dl").addEventListener("click", () => cardPng(b => {{
  const a = document.createElement("a"); a.href = URL.createObjectURL(b); a.download = "meat-proxy-score.png"; a.click(); }}));
{sli_js}document.getElementById("cp").addEventListener("click", e => navigator.clipboard.writeText(document.getElementById("st").textContent)
  .then(() => {{ e.target.textContent = "Copied"; setTimeout(() => e.target.textContent = "Copy share text", 1500); }}));
</script></body></html>"""


def pct(a, b):
    return f"{round(100 * a / b)}%" if b else "-"


def color(v):
    return "#94a3b8" if v is None else "#b91c1c" if v < 40 else "#c2410c" if v < 60 else "#1d4ed8" if v < 80 else "#15803d"


def selftest():
    assert human_text({"type": "user", "message": {"content": "fix the login bug"}}) == "fix the login bug"
    assert human_text({"type": "user", "message": {"content": "[Request interrupted by user]"}}) is None
    assert human_text({"type": "user", "isMeta": True, "message": {"content": "x"}}) == ""
    assert human_text({"type": "user", "origin": {"kind": "task-notification"}, "message": {"content": "x"}}) == ""
    assert human_text({"type": "user", "message": {"content": "<command-name>/ac</command-name><command-args>go with step 3</command-args>"}}) == "go with step 3"
    assert "rubber" in classify("continue", "", None)[2]
    assert "rubber" in classify("Ok, thanks!", "", None)[2]
    assert "rubber" not in classify("ok but use UTC for the timestamps", "", None)[2]
    assert "rubber" in classify("write the plan", "", "suggestion_accepted")[2]
    assert "repeat" in classify("still broken", "", None)[2]
    assert "repeat" in classify("the build fails on step 2", "the build fails on step 2!", None)[2]
    own, pl, f = classify('<pasted_content id="1">\nerr\nerr2\n</pasted_content>', "", None)
    assert pl == 4 and "bare_paste" in f
    assert "bare_paste" not in classify('see <pasted_content id="1">\nerr\n</pasted_content> I think the cache key misses the tenant id so it collides', "", None)[2]
    assert human_text({"type": "user", "message": {"content": "This session is being continued from a previous conversation x"}}) == ""
    assert human_text({"type": "user", "message": {"content": "<artifact-content-authored-by-others/> x This session is being continued from a previous conversation"}}) == ""
    assert human_text({"type": "user", "message": {"content": "<teammate-message teammate_id=\"x\">do y"}}) == ""
    assert "delegate" in classify("whatever you think is best", "", None)[2]
    o, fin = merge({"auto": {"own_words": None, "rubber_stamp": 100, "repetition": 100, "decision_ownership": 0, "steering": None}},
                   {k: {"score": 50} for k in METRICS})
    assert merge({"auto": {}}, {k: {"score": 80} for k in METRICS})[0] == 20 and verdict(20) == "Pilot" and verdict(61) == "Meat proxy"
    assert fin["decision_ownership"] == 25 and auto_scores([], [{"custom": False, "note": "", "recommended": True}], {"interrupts": 0, "rejections": 0})["decision_ownership"] == 30 and fin["steering"] == 50 and fin["own_words"] is None and 0 < o < 100
    import tempfile
    d = {"range": ["2026-01-01", "2026-01-07"], "prompt_count": 10, "filter_project": None}
    with tempfile.TemporaryDirectory() as t:
        h = os.path.join(t, "history.jsonl")
        assert len(record_history(h, "a", d, 40, {}, False)) == 1
        record_history(h, "x", d, 10, {}, True)                     # quick run: not comparable
        tr = record_history(h, "b", d, 30, {}, False)
        assert [r["overall"] for r in tr] == [40, 30] and "-10, better" in trend_text(tr)
        assert len(record_history(h, "b", d, 25, {}, False)) == 2   # same run id is replaced, not added
    # Codex reader: user thread counted, subagent thread skipped, duplicate item ids counted once
    global CODEX
    with tempfile.TemporaryDirectory() as t:
        old, CODEX = CODEX, t
        day = os.path.join(t, "sessions", "2026", "01", "15"); os.makedirs(day)
        ts = lambda m: f"2026-01-15T12:{m:02d}:00Z"
        um = lambda m, i, x: {"timestamp": ts(m), "type": "event_msg", "payload": {"type": "item_completed", "item": {"type": "UserMessage", "id": i, "content": [{"type": "text", "text": x}]}}}
        user = [{"timestamp": ts(0), "type": "session_meta", "payload": {"id": "thread-1", "cwd": "/Users/me/projects/demo-app", "thread_source": "user"}},
                um(1, "u1", "Add CSV export; done when the e2e test passes"),
                {"timestamp": ts(2), "type": "event_msg", "payload": {"type": "item_completed", "item": {"type": "AgentMessage", "content": [{"type": "text", "text": "Done."}]}}},
                {"timestamp": ts(3), "type": "event_msg", "payload": {"type": "turn_aborted", "reason": "interrupted"}},
                um(4, "u2", "stop, keep the old date format please"),
                {"timestamp": ts(5), "type": "response_item", "payload": {"type": "function_call_output", "call_id": "c1", "output": "exec command rejected by user"}},
                um(6, "u3", "use the shared helper in utils instead"),
                {"timestamp": ts(7), "type": "response_item", "payload": {"type": "function_call", "name": "request_user_input", "call_id": "q1",
                 "arguments": json.dumps({"questions": [{"question": "Format?", "options": [{"label": "CSV (Recommended)"}, {"label": "XLSX"}]}]})}},
                {"timestamp": ts(8), "type": "response_item", "payload": {"type": "function_call_output", "call_id": "q1", "output": json.dumps({"answers": {"Format?": {"answers": ["XLSX"]}}})}},
                um(9, "u2", "stop, keep the old date format please"),
                um(10, "u4", "ok")]
        sub = [{"timestamp": ts(0), "type": "session_meta", "payload": {"id": "thread-2", "cwd": "/x", "thread_source": "subagent"}}, um(1, "s1", "agent text")]
        for name, rows in (("rollout-a.jsonl", user), ("rollout-b.jsonl", sub)):
            with open(os.path.join(day, name), "w") as f:
                f.write("\n".join(json.dumps(r) for r in rows) + "\n")
        col = Collector()
        read_codex(col, argparse.Namespace(project=None), dt.datetime(2026, 1, 1), dt.datetime(2026, 2, 1))
        CODEX = old
    assert [x["text"] for x in col.prompts] == ["Add CSV export; done when the e2e test passes", "stop, keep the old date format please",
                                                 "use the shared helper in utils instead", "ok"], col.prompts
    assert col.prompts[1]["prev_ai"] == "Done." and col.prompts[0]["project"] == "demo-app" and "rubber" in col.prompts[3]["flags"]
    assert col.steer == {"interrupts": 1, "interrupt_redirects": 1, "rejections": 1, "rejection_reasons": 1}, col.steer
    assert col.auq == [{"q": "Format?", "a": "XLSX", "recommended": False, "custom": False, "note": ""}], col.auq
    assert col.sessions == {("codex", "thread-1")}
    svg = render_card(d, 28, {k: 50 for k in METRICS}, False)
    assert svg.startswith("<svg") and "28" in svg and INSTALL in svg and "Co-pilot" in svg
    page = render_html({**d, "flag_counts": {k: 0 for k in ("rubber", "repeat", "paste", "bare_paste", "delegate")},
                        "steering_events": {"interrupts": 0, "interrupt_redirects": 0, "rejections": 0, "rejection_reasons": 0},
                        "auq_recommended": 0, "auq_count": 0, "by_project": {}, "sessions": 1}, {}, 28, {k: 50 for k in METRICS})
    if EDITION == "directory":
        assert "x.com" not in page and "linkedin" not in page.lower() and "--marketplace" not in svg
    else:
        assert "https://x.com/intent/post?text=I+scored+28%2F100" in page and "share-offsite/?url=https%3A%2F%2Fgithub.com%2Flinostar" in page
    print("selftest ok")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    x = sp.add_parser("extract")
    x.add_argument("--days", type=int, default=7)
    x.add_argument("--since"), x.add_argument("--until"), x.add_argument("--project")
    x.add_argument("--sample", type=int, default=150)
    x.add_argument("--source", choices=["all", "claude", "codex"], default="all", help="which agents' history to read")
    x.add_argument("--quick", action="store_true", help="automatic metrics only: no prompt samples for LLM judging")
    x.add_argument("--out", required=True)
    r = sp.add_parser("report")
    r.add_argument("--data", required=True), r.add_argument("--judgments"), r.add_argument("--html", required=True)
    r.add_argument("--history", help="history.jsonl path (default: <reports root>/history.jsonl)")
    sp.add_parser("selftest")
    a = ap.parse_args()
    {"extract": cmd_extract, "report": cmd_report, "selftest": lambda _: selftest()}[a.cmd](a)
