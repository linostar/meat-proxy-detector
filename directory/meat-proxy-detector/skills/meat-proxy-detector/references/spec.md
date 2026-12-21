# Engine specification (spec version 1.2.3)

This is the exact specification of the analysis engine. Claude implements it at run time as a Python 3.9+ program that uses only the standard library. The implementation must pass every case in `test-cases.md` before it reports any number.

Rules marked **MUST** are exact. Do not change thresholds, regular expressions, rounding or order.

General rules for the whole spec:

- Every sort is a **stable** sort (Python `sorted` / `list.sort`).
- Every list of HTML or SVG fragments is joined with **no separator** (`"".join(...)`).
- "Escaped" means `html.escape(text)` (quote=True). Fixed text from this spec that goes into HTML is also escaped, unless this spec shows it as literal markup.
- Text files are read and written as UTF-8. Session files are read with invalid bytes replaced (`errors="replace"`).

## 1. Constants

`CFG` = environment variable `CLAUDE_CONFIG_DIR`, else `~/.claude`. `CODEX` = environment variable `CODEX_HOME`, else `~/.codex`.

`AGENTS` (agent id → label): `claude` → `Claude Code`, `codex` → `Codex`.

`METRICS` (this order is the display order):

| key | label | weight | kind |
|---|---|---|---|
| intent_clarity | Intent clarity | 10 | llm |
| context_contribution | Context contribution | 12 | llm |
| own_words | Own words vs. relay | 8 | auto |
| feedback_specificity | Feedback specificity | 14 | llm |
| decision_ownership | Decision ownership | 14 | blend |
| steering | Steering / course correction | 10 | blend |
| verification | Critical verification | 12 | llm |
| rubber_stamp | Rubber-stamp avoidance | 6 | auto |
| repetition | Loop / repetition avoidance | 6 | auto |
| scope_control | Scope control | 8 | llm |

Regular expressions (Python `re`, MUST be exact):

```
RUBBER   = r"^\s*(ok(ay)?|k|y(es|ep|eah|up)?|sure|go( ahead| on)?|continue|proceed|next|do it|keep going|carry on|lgtm|sounds good|perfect|great|nice|cool|thanks?|ty|fine|approved?|run (it|game|tests?)|what'?s next\??|then\??)[\s.!,]*(please|pls|thanks)?[\s.!]*$"   flags: IGNORECASE
REPEAT   = r"^\s*(still|again|same|try again|doesn'?t work|not working|it'?s broken|broken|nope|wrong)\b"   flags: IGNORECASE
DELEGATE = r"\b(you decide|up to you|your call|whatever you (think|want|prefer)|dealer'?s choice|i don'?t care|surprise me|you choose|you pick|doesn'?t matter)\b"   flags: IGNORECASE
PASTE    = r"<pasted_content[^>]*>.*?</pasted_content>|```.*?```"   flags: DOTALL
WORD     = r"[A-Za-z0-9']+"
```

`SKIP_PREFIX` (a prompt that starts with one of these is not human):
`<local-command`, `<task-notification`, `<system-reminder`, `Caveat:`, `Another Claude session`, `<bash-input`, `<teammate-message`, `<bash-stdout`, `<bash-stderr`, `Base directory for this skill`, `This session is being continued from a previous conversation`.

`SITE` = `github.com/linostar/meat-proxy-detector`
`INSTALL` = `/plugin install meat-proxy-detector --marketplace linostar/meat-proxy-detector`

## 2. Helpers

- `words(s)` = all matches of `WORD` in `s`.
- `split_paste(text)` → `(own, paste_lines)`: `own` = `text` with every `PASTE` match replaced by ` [PASTE] `, then stripped. `paste_lines` = sum over matches of (number of `\n` in the match + 1).
- `clamp(x)` = `max(0, min(100, round(x)))`. Python `round` (banker's rounding) MUST be used.

## 3. `human_text(entry)` → string, `""` (not human) or `None` (interrupt)

In this order:

1. If `type != "user"`, or `isMeta`, `isSidechain` or `isCompactSummary` is truthy → `""`.
2. If `origin` is a dict and `origin.kind != "human"` → `""`. (A missing `origin` is allowed: older files.)
3. `c = message.content`. If `c` is a list: if any block has `type == "tool_result"` → `""`; else `c` = the `text` of all blocks with `type == "text"`, joined with `\n`.
4. If `c` is not a string → `""`. Strip it.
5. If `c` starts with `[Request interrupted by user` → `None`.
6. If `c` contains `<command-name>`: return the stripped text inside `<command-args>…</command-args>` (DOTALL), or `""` if there is none.
7. If `c` starts with any `SKIP_PREFIX`, or `This session is being continued from a previous conversation` occurs in `c[:400]` → `""`.
8. Return `c`.

## 4. `classify(text, prev_text, source)` → `(own, paste_lines, flags)`

`own, paste_lines = split_paste(text)`; `w = words(own.replace("[PASTE]", ""))`. Flags, in this order:

1. `rubber` if `source == "suggestion_accepted"`, or (`len(w) <= 5` and `RUBBER` matches `own` from the start).
2. `repeat` if `prev_text` is non-empty and `len(text) > 10` and `difflib.SequenceMatcher(None, text, prev_text).ratio() >= 0.85`. **Else** `repeat` if `len(w) <= 8` and `REPEAT` matches `own` from the start.
3. `paste` if `paste_lines > 0`; then also `bare_paste` if `len(w) < 12`.
4. `delegate` if `DELEGATE` is found anywhere in `own`.

## 5. Reading the session files (`extract`)

Arguments: `--days N` (default 7), `--since YYYY-MM-DD`, `--until YYYY-MM-DD`, `--project TEXT`, `--sample N` (default 150), `--source all|claude|codex` (default `all`), `--quick`, `--out PATH`.

Read the Claude Code history (5a) if `--source` is `all` or `claude`, then the Codex history (5b) if it is `all` or `codex`, into one shared collection (5c).

### 5a. Claude Code

- `--out` is required; create its parent folders. `since` = `--since` at 00:00 local time, else now − N days. `until` = (`--until` + 1 day) at 00:00, else now + 1 day.
- Files: `CFG/projects/*/*.jsonl` (one level only; not subfolders), processed in **sorted path order** (MUST). Skip a file whose modification time is before `since`.
- `project_name(x)` = `x` with `-Users-` replaced by `/`, then the part after the last `-projects-`. Here `project = project_name(folder name)`. If `--project` is given, keep only projects that contain it (case-insensitive).
- Per file, keep `prev = ""`, `last_ai = ""`, `pending_interrupt = False`. For each line (skip lines that are not valid JSON, and entries with no `timestamp`):
  - Convert `timestamp` to local naive time `t`: replace `Z` with `+00:00`, parse with `datetime.fromisoformat`, then `.astimezone().replace(tzinfo=None)`. A timestamp with no zone is local time. If parsing fails, skip the entry. Skip the entry unless `since <= t < until`. Skip `isSidechain` entries.
  - `type == "assistant"`: only if `message.content` is a list: join the `text` of its dict blocks with `type == "text"` using a space; if the result is not empty after strip, set `last_ai` to it, stripped. Go to the next line (also when content is not a list).
  - **Decisions** (any entry type): if `toolUseResult` is a dict whose `answers` is a dict: `labels` per question = `[o.label for o in q.options]`, keyed by `q.question`, for `q` in `toolUseResult.questions`. `annotations` may be missing (treat as `{}`). For each `(q, a)` in `answers`: `add_decision(q, a, labels.get(q, []), annotations[q].notes or "")` (5c).
  - **Rejections:** for a `user` entry whose content is a list, for each `tool_result` block: its content as a string (non-strings: `json.dumps`). If it starts with `The user doesn't want to proceed`: `rejections += 1`; if it also contains `the user said:`: `rejection_reasons += 1`.
  - `h = human_text(entry)`. If `None`: `interrupts += 1`, `pending_interrupt = True`, next line. If `""`: next line.
  - `own = add_prompt("claude", project, sessionId, t, last_ai, h, prev, entry.promptSource)` (5c). If `pending_interrupt` and `len(words(own)) >= 5`: `interrupt_redirects += 1`. Set `pending_interrupt = False`. Set `prev = h`.
  - Note: here `words(own)` is counted on `own` **with** the `[PASTE]` marker, so `PASTE` counts as one word. This applies to the prompt's `words` value and to the 5-word interrupt-redirect check. Only `classify` removes the marker before it counts.
### 5b. Codex

Files: `CODEX/sessions/*/*/*/rollout-*.jsonl`, then `CODEX/archived_sessions/rollout-*.jsonl`; the combined list is processed in **sorted path order** (MUST). Skip a file whose modification time is before `since`. Keep one set `seen` of prompt item ids for all Codex files.

Each line is `{"timestamp", "type", "payload"}`; `pl` = `payload` if it is a dict, else `{}`. Per file, keep `meta = None`, `project = ""`, `prev = ""`, `last_ai = ""`, `pending_interrupt = False`, `pending_reject = False`, `questions = {}`. For each line (skip lines that are not valid JSON):

1. If `type == "session_meta"` and `meta` is `None`: `meta = pl`; `project = project_name(cwd with every character that is not A–Z, a–z or 0–9 replaced by "-")`, where `cwd = pl.cwd` or `""`. Next line.
2. If `meta` is `None`, or `meta.thread_source == "subagent"`: **stop reading this file** (agent-spawned thread, not human input).
3. If `--project` is given and `project` does not contain it (case-insensitive): stop reading this file.
4. Parse `timestamp` as in 5a; skip the line if it fails or `t` is outside `since <= t < until`.
5. `type == "event_msg"` and `pl.type == "item_completed"`: `item = pl.item` (or `{}`); `text` = the `text` of its `content` blocks (dicts with `type == "text"`), joined with `\n`, stripped.
   - `item.type == "AgentMessage"` and `text` non-empty: `last_ai = text`.
   - `item.type == "UserMessage"`, `text` non-empty and `item.id` not in `seen`: add `item.id` to `seen`; `own = add_prompt("codex", project, meta.id, t, last_ai, text, prev, None)`. If `pending_interrupt` and `len(words(own)) >= 5`: `interrupt_redirects += 1`. If `pending_reject` and `len(words(own)) >= 5`: `rejection_reasons += 1`. Set both flags `False`; `prev = text`.
6. `type == "event_msg"`, `pl.type == "turn_aborted"` and `pl.reason == "interrupted"`: `interrupts += 1`; `pending_interrupt = True`.
7. `type == "response_item"`, `pl.type == "function_call"` and `pl.name == "request_user_input"`: parse `pl.arguments` (JSON string, default `"{}"`); `qs` = its `questions` list (`[]` on any error). `questions[pl.call_id]` = `{str(q.question or ""): [str(o.label or "") for dict options o in q.options]}` for dict `q` in `qs`.
8. `type == "response_item"` and `pl.type` is `function_call_output` or `custom_tool_call_output`; `out = pl.output`:
   - If `pl.call_id` is in `questions`: remove it and take its `labels`; for each `(q, a)` in `codex_answers(out)`: `add_decision(q, a, labels.get(q, []), "")`. Next line.
   - Else `text` = `out` if it is a string, else `json.dumps(out)`. If `"rejected by user"` is in `text`: `rejections += 1`; `pending_reject = True`.

`codex_answers(out)` (best effort; the payload shape is not documented): parse `out` as JSON if it is a string (on error → `{}`). If the result is a dict, take its `answers` value if present, else the dict itself; otherwise `{}`. For each `(q, a)` of that dict (if it is a dict): if `a` is a dict, `a = a.answers` if present, else `a.answer` if present, else `""`; if `a` is a list, `a = ", ".join(str(x))`; return `{str(q): str(a)}`.

Codex rejections have no inline reason: a rejection counts as explained when the next human prompt has 5 or more words.

### 5c. Shared collection

- `add_prompt(agent, project, session, t, prev_ai, h, prev, source)`: `own, pl, flags = classify(h, prev, source)`; add `(agent, session)` to the session set (`session` may be `None`); append `{"agent": agent, "project": project, "session": (session or "")[:8], "ts": t as "YYYY-MM-DDTHH:MM", "prev_ai": prev_ai[-280:], "text": own[:600], "paste_lines": pl, "words": len(words(own)), "flags": flags}`; return `own`.
- `add_decision(q, a, labels, note)`: `custom = labels non-empty and a not in labels and any part of a.split(", ") not in labels`; append `{"q": q[:160], "a": a[:200], "recommended": "(rec" in a.lower(), "custom": custom, "note": note[:200]}`.
- After all readers: sort prompts by `ts` (stable sort), then set `id = "p<index>"`.

## 6. Automatic scores

`n = max(1, number of prompts)`; `rate(f)` = (prompts with flag `f`) / `n`.

| key | formula |
|---|---|
| own_words | if any `paste` prompts: `clamp(100 × (1 − bare_paste count / paste count))`, else `null` |
| rubber_stamp | `clamp(100 − max(0, rate(rubber) − 0.10) × 250)` |
| repetition | `clamp(100 − rate(repeat) × 400)` |
| decision_ownership | if any decisions: `own` = mean over answers of (1.0 if `custom` or `note` else 0.3 if `recommended` else 0.7); `clamp(100 × own − 200 × rate(delegate))`. Else: `clamp(70 − 200 × rate(delegate))` if any prompt has `delegate`, else `null`. |
| steering | `ev = interrupts + rejections`; if `ev > 0`: `clamp(100 × (interrupt_redirects + rejection_reasons) / ev)`, else `null` |

## 7. Sampling (`sample(prompts, k)`)

If there are `k` prompts or fewer, return all. Else: `flagged` = prompts with any flag, `rest` = the others. Shuffle `flagged` with `random.Random(42).shuffle` and `rest` with `random.Random(7).shuffle`. `pick = flagged[:k//2]`; `pick += rest[:k − len(pick)]`; `pick += flagged[k//2 : k//2 + k − len(pick)]`. Return `pick` sorted by `ts`. With `--quick`, `samples` is `[]`.

## 8. `data.json`

```
{"range": [since date, (until − 1 day) date], "filter_project": --project or null,
 "sessions": count, "prompt_count": count,
 "flag_counts": {rubber, repeat, paste, bare_paste, delegate},
 "steering_events": {interrupts, interrupt_redirects, rejections, rejection_reasons},
 "auq_count", "auq_recommended", "auq_custom_or_note" (custom or note non-empty; counted over ALL decisions),
 "auto": {section 6}, "by_project": {project: {prompts, rubber, repeat, bare_paste}},
 "by_agent": {agent: {prompts, sessions, rubber, repeat, bare_paste}}, "source": --source,
 "auq": last 60 decisions, "samples": section 7, "quick": bool}
```

`sessions` counts distinct `(agent, session)` pairs; `by_agent[agent].sessions` counts those pairs per agent. `by_project` and `by_agent` keys are in order of first appearance in the sorted prompts.

`data.json` has no full prompt list: `samples` holds the sampled prompts (all prompts when there are `--sample` or fewer). The `range` end with `--days` is today's date. Write the file with `json.dump(..., indent=1)`.

Print: `<N> prompts, <S> sessions, <K> sampled -> <path>` (quick: `quick mode (no samples)` instead of `<K> sampled`).

## 9. Merge and overall score

For each metric: `auto` → the auto score; `llm` → the judged score; `blend` → `round((auto + judged) / 2)` if both exist, else whichever exists, else `null`.

Overall **meat-proxy score** = `100 − round(Σ weight × score / Σ weight)` over metrics that have a score; `0` if none.

Band: `<= 20` Pilot · `<= 40` Co-pilot · `<= 60` Passenger · else Meat proxy.

`quick` = `data.quick` is true, or no judgments: `--judgments` not given, or the file holds an empty object `{}`.

## 10. Colours

- `color(v)` (metric scores, report): `null` → `#94a3b8`; `< 40` → `#b91c1c`; `< 60` → `#c2410c`; `< 80` → `#1d4ed8`; else `#15803d`. The report's score colour is `color(100 − overall)`.
- `m3_tone(v)` (card): `null` → `#938F99`; `< 40` → `#FFB4AB`; `< 60` → `#FFB870`; `< 80` → `#D0BCFF`; else `#7DDC9A`. The card's tone is `m3_tone(100 − overall)`.

## 11. History and trend

The **run folder** is the folder of `--html`. History file: `--history` if given, else `<parent of the run folder>/history.jsonl`. The run id is the run folder's absolute path.

- Read all valid lines. Remove rows with the same `id`. Append `{"id", "ts": now "YYYY-MM-DDTHH:MM", "range", "project": filter_project, "source": data.source or "all", "quick", "prompts", "overall", "metrics": merged scores}`. Write the file again (one JSON object per line).
- `trend` = rows with the same `project`, the same `source` (a row without `source` counts as `all`) and the same `quick`, stable-sorted by `ts`, last 8.
- Trend text: fewer than 2 rows → `Trend: first comparable run. Run again later to see your trend.` Else `d = cur − prev`, word = `better` (d < 0), `worse` (d > 0), `no change`: `Trend: <prev> -> <cur> (<d formatted as %+d, so 0 is +0>, <word>) since the run on <prev ts date>`.

## 12. Terminal output (`report`)

```

ARE YOU A MEAT PROXY?  <from> .. <to>  (<N> prompts, <S> sessions)

[only if by_agent is non-empty:] Agents: <label> <prompts> prompts · <label> <prompts> prompts   (agents by prompts, most first)

MEAT-PROXY SCORE  <overall, width 3>/100  [<bar>]  <band>  (100 = fully a meat proxy)

Metric scores: higher = better human input.

| Metric                         |  Wt | Score |                      | Source |
|--------------------------------|-----|-------|----------------------|--------|
| <label, left, width 30>        | <wt, right, width 3> | <score or N/A, right, width 5> | <bar(score)> | <kind in lower case, left, width 6> |
...

<trend text>
<only in quick mode, this line: Quick mode: automatic metrics only. Run without --quick for the full score.>

HTML report: <path>
Score card:  <card path>  (PNG download button in the HTML report)
```

The score line uses `bar(overall)`. `bar(v)` = 20 characters: `round(v/100×20)` × `#`, the rest `.`; `null` → 20 × `-`.

## 13. HTML report (`references/report-template.md`)

The template is the text of the single `html` fenced block in `references/report-template.md`: everything after the line `` ```html `` up to, but not including, the newline before the closing `` ``` `` line. Read it from `<--refs>/report-template.md`.

Replace each placeholder. HTML-escape all text from data (`html.escape`, quote=True).

| Placeholder | Value |
|---|---|
| `{{META}}` | `<from> → <to> · <N> prompts · <S> sessions`, plus ` · project: <escaped project>` if filtered. Only the project text is escaped. |
| `{{OVERALL}}` | overall |
| `{{SCORE_COLOR}}` | `color(100 − overall)` |
| `{{BAND}}` | band |
| `{{TREND}}` | trend fragment (below) |
| `{{SUMMARY}}` | escaped judgments `summary`; if empty and quick: `Quick mode: automatic metrics only. Run without --quick for the full score.` |
| `{{BANDS}}` | for (Pilot, 0–20), (Co-pilot, 21–40), (Passenger, 41–60), (Meat proxy, 61–100): `<div class=band><span>NAME</span><small>RANGE</small></div>` (not escaped) |
| `{{KPI_TILES}}` | KPI fragment (below) |
| `{{METRIC_ROWS}}` | metric row fragment per metric (below) |
| `{{TIPS_CARD}}` | if tips: `<div class=card><h2>What to do next</h2><ol>` + `<li>ESCAPED TIP</li>` per tip + `</ol></div>`, else empty |
| `{{CARD_SVG}}` | the card SVG (section 14) |
| `{{X_URL}}` | escaped `https://x.com/intent/post?` + `urllib.parse.urlencode({"text": SHARE})`, where `SHARE` is the unescaped share text below |
| `{{LINKEDIN_URL}}` | escaped `https://www.linkedin.com/sharing/share-offsite/?` + `urllib.parse.urlencode({"url": "https://" + SITE})` |
| `{{SHARE_TEXT}}` | escaped: `I scored <overall>/100 on 'Are you a meat proxy?' (<band>). Check how much you really steer your AI: https://<SITE>` |
| `{{AGENT_ROWS}}` | per agent, stable-sorted by prompts, most first: `<tr><td>LABEL</td><td class=num>PROMPTS</td><td class=num>SESSIONS</td><td class=num>RUBBER%</td><td class=num>REPEAT%</td><td class=num>BARE</td></tr>` (LABEL escaped; percent as for projects) |
| `{{PROJECT_ROWS}}` | per project (escaped), stable-sorted by prompts, most first (ties keep `by_project` insertion order): `<tr><td class=trunc title='P'>P</td><td class=num>PROMPTS</td><td class=num>RUBBER%</td><td class=num>REPEAT%</td><td class=num>BARE</td></tr>`; percent = `round(100×a/b)%`, or `-` if b = 0 |

**Metric row** (`WHY` = escaped judged `why`, else the escaped auto description below, else empty; `LABEL` and each `EXAMPLE` escaped; up to 3 examples):

```
<tr><td><div class=mname>LABEL</div><div class=why>WHY</div>EVIDENCE</td>
<td class=num>WEIGHT</td><td class="num score" style="color:COLOR">SCORE</td>
<td><div class=track><div class=fill style="width:WIDTH%;background:COLOR"></div></div></td>
<td class=ctr><span class="pill KIND">KINDLABEL</span></td></tr>
```

`EVIDENCE` = `<details><summary>Prompt samples (K)</summary><ul><li><code>EXAMPLE</code></li>…</ul></details>` if examples exist, else empty. `SCORE` = value or `N/A`; `WIDTH` = value or 0; `COLOR` = `color(value)`; `KINDLABEL` = `LLM`, `Auto` or `Blend`.

Auto descriptions:
- own_words: `Share of pasted content that comes with 12+ of your own words. N/A = no pastes in range.`
- rubber_stamp: `Penalises content-free prompts (ok, continue, accepted autosuggestions) above 10% of prompts.`
- repetition: `Penalises near-identical repeats and 'still broken' prompts with no new information.`

**KPI tile** (6 tiles, in this order; `LABEL` and `TIP` escaped):

```
<div class=kpi><details class=info name=kpi-info><summary aria-label='About LABEL' title='About LABEL'>i</summary><div class=tip role=note>TIP</div></details><div class=kv>VALUE</div><div class=kl>LABEL</div></div>
```

| VALUE | LABEL | TIP |
|---|---|---|
| rubber | Rubber-stamp prompts | Prompts that add no new information: approvals of 5 words or fewer (ok, go, lgtm, run game) or AI autosuggestions you accepted. The first 10% of prompts are free. |
| repeat | Repeated prompts | A prompt 85%+ identical to your previous one, or a short 'still broken' / 'try again' with no new information. |
| bare_paste | Bare pastes | Pasted content (logs, tickets, code) with fewer than 12 of your own words: relayed with no hypothesis or what you tried. `<paste>` prompt(s) had pastes. |
| `<auq_recommended>/<auq_count>` | Default picks / decisions | Answers to Claude's multiple-choice questions where you took the '(Recommended)' option, out of all answers. Custom answers and notes count as ownership. |
| interrupts | Interrupts | Times you stopped the AI mid-turn. Good when a new direction follows: `<interrupt_redirects>` of `<interrupts>` were followed by a prompt of 5+ words. |
| rejections | Tool rejections | Times you declined a tool call (edit, command). Good when you say why: `<rejection_reasons>` of `<rejections>` had a reason. |

**Trend fragment.** Fewer than 2 rows: `<div class=why>First comparable run: run again later to see your trend.</div>`. Else, `d` as in section 11, `CLASS` = `good` (d < 0), `bad` (d > 0) or empty (then the attribute is literally `'trend '`, with the space); arrow `▼`, `▲` or `■`; word as in section 11:

```
<div class='trend CLASS'>ARROW |d| since PREVDATE (WORD)</div>SPARKLINE
```

`SPARKLINE`: points = the trend's overall scores. `lo`/`hi` = min/max; `y(v)` = 20 if `hi == lo`, else `round(35 − (v − lo)/(hi − lo) × 30)`; `x_i = round(i × 150 / (count − 1))`.

```
<svg class=spark width=160 height=40 viewBox="0 0 160 40" role=img aria-label="Score trend: A, B, C"><polyline points="X+5,Y …" fill=none stroke="var(--accent)" stroke-width=2 /><circle cx="LASTX+5" cy="LASTY" r=3 fill="var(--accent)"/></svg>
```

## 14. Share card (`references/card-template.md`)

The template is the text of the single `svg` fenced block in `references/card-template.md`, read the same way as the report template. Read it from `<--refs>/card-template.md`.

Write it as `card.svg` in the run folder, and also put it in the report.

| Placeholder | Value |
|---|---|
| `{{TONE}}` | `m3_tone(100 − overall)` |
| `{{OVERALL}}` | overall |
| `{{BAND}}` | band |
| `{{CHIP_WIDTH}}` | `round(48 + 13.5 × len(band))` |
| `{{SUBTITLE}}` | escaped `<from> to <to> · <N> prompts`, plus ` · quick mode` if quick |
| `{{INSTALL}}` | the constant, escaped |
| `{{SITE}}` | the constant, not escaped |
| `{{METRIC_ROWS}}` | per metric `i` (0–9), `y = 118 + 37 × i`, `w = max(8, round(v/100 × 190))`, `LABEL` escaped: |

```
<text x="636" y="Y+6" font-size="17" fill="#E6E0E9">LABEL</text><rect x="900" y="Y-2" width="190" height="8" rx="4" fill="#4A4458"/>[<rect x="900" y="Y-2" width="W" height="8" rx="4" fill="TONE(v)"/> only if v is not null]<text x="1124" y="Y+7" font-size="17" font-weight="500" fill="#E6E0E9" text-anchor="end">SCORE or N/A</text>
```

The card contains only scores, dates and the prompt count. It MUST NOT contain prompt text.

## 15. Commands

| Command | Arguments |
|---|---|
| `extract` | `--out PATH` (required), `--days N`, `--since`, `--until`, `--project`, `--sample N`, `--source all\|claude\|codex`, `--quick` |
| `report` | `--data PATH` (required), `--html PATH` (required), `--refs DIR` (required: the skill's `references` folder, with `report-template.md` and `card-template.md`), `--judgments PATH`, `--history PATH` |
| `selftest` | `--refs DIR` (required: needed for the golden report test) |
