# Test cases (spec version 1.2.0)

The run-time engine MUST pass every case below before it reports any number. Expected values come from the reference implementation. Implement each table as assertions in a `selftest --assets DIR` command. If a case fails, fix the engine and run all cases again.

## 1. `human_text(entry)`

`null` = interrupt, `""` = not human.

| # | entry (JSON) | expected |
|---|---|---|
| H1 | `{"type": "user", "message": {"content": "fix the login bug"}}` | `"fix the login bug"` |
| H2 | `{"type": "user", "message": {"content": "[Request interrupted by user]"}}` | `null` |
| H3 | `{"type": "user", "message": {"content": "[Request interrupted by user for tool use]"}}` | `null` |
| H4 | `{"type": "user", "isMeta": true, "message": {"content": "x"}}` | `""` |
| H5 | `{"type": "user", "isSidechain": true, "message": {"content": "x"}}` | `""` |
| H6 | `{"type": "user", "isCompactSummary": true, "message": {"content": "x"}}` | `""` |
| H7 | `{"type": "user", "origin": {"kind": "task-notification"}, "message": {"content": "x"}}` | `""` |
| H8 | `{"type": "user", "origin": {"kind": "human"}, "message": {"content": "  ship it  "}}` | `"ship it"` |
| H9 | `{"type": "assistant", "message": {"content": "x"}}` | `""` |
| H10 | `{"type": "user", "message": {"content": [{"type": "tool_result", "content": "ok"}]}}` | `""` |
| H11 | `{"type": "user", "message": {"content": [{"type": "text", "text": "a"}, {"type": "text", "text": "b"}]}}` | `"a\nb"` |
| H12 | `{"type": "user", "message": {"content": "<command-name>/ac</command-name><command-args>go with step 3</command-args>"}}` | `"go with step 3"` |
| H13 | `{"type": "user", "message": {"content": "<command-message>ar</command-message><command-name>/ar</command-name>"}}` | `""` |
| H14 | `{"type": "user", "message": {"content": "<task-notification><task-id>1</task-id>"}}` | `""` |
| H15 | `{"type": "user", "message": {"content": "<teammate-message teammate_id=\"x\">do y"}}` | `""` |
| H16 | `{"type": "user", "message": {"content": "This session is being continued from a previous conversation x"}}` | `""` |
| H17 | `{"type": "user", "message": {"content": "<artifact-content-authored-by-others/> x This session is being continued from a previous conversation"}}` | `""` |
| H18 | `{"type": "user", "message": {"content": 42}}` | `""` |

## 2. `classify(text, prev_text, source)`

| # | text | prev_text | source | own | paste_lines | flags |
|---|---|---|---|---|---|---|
| C1 | `"continue"` | `""` | `null` | `"continue"` | 0 | `["rubber"]` |
| C2 | `"Ok, thanks!"` | `""` | `null` | `"Ok, thanks!"` | 0 | `["rubber"]` |
| C3 | `"lgtm"` | `""` | `null` | `"lgtm"` | 0 | `["rubber"]` |
| C4 | `"what's next?"` | `""` | `null` | `"what's next?"` | 0 | `["rubber"]` |
| C5 | `"run game"` | `""` | `null` | `"run game"` | 0 | `["rubber"]` |
| C6 | `"ok but use UTC for the timestamps"` | `""` | `null` | `"ok but use UTC for the timestamps"` | 0 | `[]` |
| C7 | `"write the plan"` | `""` | `"suggestion_accepted"` | `"write the plan"` | 0 | `["rubber"]` |
| C8 | `"still broken"` | `""` | `null` | `"still broken"` | 0 | `["repeat"]` |
| C9 | `"try again"` | `""` | `null` | `"try again"` | 0 | `["repeat"]` |
| C10 | `"the build fails on step 2"` | `"the build fails on step 2!"` | `null` | `"the build fails on step 2"` | 0 | `["repeat"]` |
| C11 | `"short"` | `"short"` | `null` | `"short"` | 0 | `[]` |
| C12 | `"still the export drops rows with null dates when I filter by region"` | `""` | `null` | `"still the export drops rows with null dates when I filter by region"` | 0 | `[]` |
| C13 | `"<pasted_content id=\"1\">\nerr\nerr2\n</pasted_content>"` | `""` | `null` | `"[PASTE]"` | 4 | `["paste", "bare_paste"]` |
| C14 | `"see <pasted_content id=\"1\">\nerr\n</pasted_content> I think the cache key misses the tenant id so it collides"` | `""` | `null` | `"see  [PASTE]  I think the cache key misses the tenant id so it collides"` | 3 | `["paste"]` |
| C15 | `"fix this:\n```\nTypeError: x\n```"` | `""` | `null` | `"fix this:\n [PASTE]"` | 3 | `["paste", "bare_paste"]` |
| C16 | `"whatever you think is best"` | `""` | `null` | `"whatever you think is best"` | 0 | `["delegate"]` |
| C17 | `"you decide"` | `""` | `null` | `"you decide"` | 0 | `["delegate"]` |
| C18 | `"I decided: use Postgres"` | `""` | `null` | `"I decided: use Postgres"` | 0 | `[]` |
| C19 | `"yes please"` | `""` | `null` | `"yes please"` | 0 | `["rubber"]` |
| C20 | `"go ahead and deploy to staging now please"` | `""` | `null` | `"go ahead and deploy to staging now please"` | 0 | `[]` |

## 3. `auto_scores(prompts, decisions, steering)`

Prompts are given only by their flags.

| # | prompt flags | decisions | steering | expected |
|---|---|---|---|---|
| A1 | `[[], [], [], [], [], [], [], [], [], []]` | `[]` | `{"interrupts": 0, "interrupt_redirects": 0, "rejections": 0, "rejection_reasons": 0}` | `{"own_words": null, "rubber_stamp": 100, "repetition": 100, "decision_ownership": null, "steering": null}` |
| A2 | `[["rubber"], ["rubber"], [], [], [], [], [], [], [], []]` | `[]` | `{"interrupts": 0, "interrupt_redirects": 0, "rejections": 0, "rejection_reasons": 0}` | `{"own_words": null, "rubber_stamp": 75, "repetition": 100, "decision_ownership": null, "steering": null}` |
| A3 | `[["rubber"], ["rubber"], ["rubber"], [], [], [], [], [], [], []]` | `[]` | `{"interrupts": 0, "interrupt_redirects": 0, "rejections": 0, "rejection_reasons": 0}` | `{"own_words": null, "rubber_stamp": 50, "repetition": 100, "decision_ownership": null, "steering": null}` |
| A4 | `[["rubber"], ["rubber"], ["rubber"], ["rubber"], ["rubber"], [], [], [], [], []]` | `[]` | `{"interrupts": 0, "interrupt_redirects": 0, "rejections": 0, "rejection_reasons": 0}` | `{"own_words": null, "rubber_stamp": 0, "repetition": 100, "decision_ownership": null, "steering": null}` |
| A5 | `[["repeat"], [], [], [], [], [], [], [], [], [], [], [], [], [], [], [], [], [], [], []]` | `[]` | `{"interrupts": 0, "interrupt_redirects": 0, "rejections": 0, "rejection_reasons": 0}` | `{"own_words": null, "rubber_stamp": 100, "repetition": 80, "decision_ownership": null, "steering": null}` |
| A6 | `[["paste", "bare_paste"], ["paste"], ["paste"], []]` | `[]` | `{"interrupts": 0, "interrupt_redirects": 0, "rejections": 0, "rejection_reasons": 0}` | `{"own_words": 67, "rubber_stamp": 100, "repetition": 100, "decision_ownership": null, "steering": null}` |
| A7 | `[["delegate"], [], [], [], [], [], [], [], [], []]` | `[]` | `{"interrupts": 0, "interrupt_redirects": 0, "rejections": 0, "rejection_reasons": 0}` | `{"own_words": null, "rubber_stamp": 100, "repetition": 100, "decision_ownership": 50, "steering": null}` |
| A8 | `[[], [], [], []]` | `[{"custom": false, "note": "", "recommended": true}]` | `{"interrupts": 0, "interrupt_redirects": 0, "rejections": 0, "rejection_reasons": 0}` | `{"own_words": null, "rubber_stamp": 100, "repetition": 100, "decision_ownership": 30, "steering": null}` |
| A9 | `[[], [], [], []]` | `[{"custom": true, "note": "", "recommended": false}, {"custom": false, "note": "n", "recommended": true}, {"custom": false, "note": "", "recommended": false}, {"custom": false, "note": "", "recommended": true}]` | `{"interrupts": 0, "interrupt_redirects": 0, "rejections": 0, "rejection_reasons": 0}` | `{"own_words": null, "rubber_stamp": 100, "repetition": 100, "decision_ownership": 75, "steering": null}` |
| A10 | `[[], [], [], []]` | `[]` | `{"interrupts": 10, "interrupt_redirects": 9, "rejections": 6, "rejection_reasons": 1}` | `{"own_words": null, "rubber_stamp": 100, "repetition": 100, "decision_ownership": null, "steering": 62}` |
| A11 | `[]` | `[]` | `{"interrupts": 0, "interrupt_redirects": 0, "rejections": 0, "rejection_reasons": 0}` | `{"own_words": null, "rubber_stamp": 100, "repetition": 100, "decision_ownership": null, "steering": null}` |

## 4. `merge(auto, judged)` and band

| # | auto | judged scores | expected merged | expected overall | band |
|---|---|---|---|---|---|
| M1 | `{"own_words": 83, "rubber_stamp": 89, "repetition": 94, "decision_ownership": 62, "steering": 74}` | `{"intent_clarity": 72, "context_contribution": 64, "feedback_specificity": 81, "decision_ownership": 70, "steering": 68, "verification": 52, "scope_control": 77}` | `{"intent_clarity": 72, "context_contribution": 64, "own_words": 83, "feedback_specificity": 81, "decision_ownership": 66, "steering": 71, "verification": 52, "rubber_stamp": 89, "repetition": 94, "scope_control": 77}` | 27 | Co-pilot |
| M2 | `{"own_words": null, "rubber_stamp": 100, "repetition": 100, "decision_ownership": 0, "steering": null}` | `{"intent_clarity": 50, "context_contribution": 50, "own_words": 50, "feedback_specificity": 50, "decision_ownership": 50, "steering": 50, "verification": 50, "rubber_stamp": 50, "repetition": 50, "scope_control": 50}` | `{"intent_clarity": 50, "context_contribution": 50, "own_words": null, "feedback_specificity": 50, "decision_ownership": 25, "steering": 50, "verification": 50, "rubber_stamp": 100, "repetition": 100, "scope_control": 50}` | 47 | Passenger |
| M3 | `{}` | `{"intent_clarity": 80, "context_contribution": 80, "own_words": 80, "feedback_specificity": 80, "decision_ownership": 80, "steering": 80, "verification": 80, "rubber_stamp": 80, "repetition": 80, "scope_control": 80}` | `{"intent_clarity": 80, "context_contribution": 80, "own_words": null, "feedback_specificity": 80, "decision_ownership": 80, "steering": 80, "verification": 80, "rubber_stamp": null, "repetition": null, "scope_control": 80}` | 20 | Pilot |
| M4 | `{"own_words": null, "rubber_stamp": 84, "repetition": 96, "decision_ownership": 64, "steering": 62}` | `{}` | `{"intent_clarity": null, "context_contribution": null, "own_words": null, "feedback_specificity": null, "decision_ownership": 64, "steering": 62, "verification": null, "rubber_stamp": 84, "repetition": 96, "scope_control": null}` | 28 | Co-pilot |
| M5 | `{}` | `{}` | `{"intent_clarity": null, "context_contribution": null, "own_words": null, "feedback_specificity": null, "decision_ownership": null, "steering": null, "verification": null, "rubber_stamp": null, "repetition": null, "scope_control": null}` | 0 | Pilot |

Band edges: 0 → Pilot, 20 → Pilot, 21 → Co-pilot, 40 → Co-pilot, 41 → Passenger, 60 → Passenger, 61 → Meat proxy, 100 → Meat proxy.

## 5. `sample(prompts, k)`

Input: 12 prompts `p0`…`p11` with `ts` `2026-01-01T00:00`…`00:11`; prompts `p0, p3, p6, p9` have flag `rubber`, the others none.

| k | expected ids |
|---|---|
| 4 | `["p3", "p6", "p10", "p11"]` |
| 5 | `["p3", "p4", "p6", "p10", "p11"]` |
| 12 | `["p0", "p1", "p2", "p3", "p4", "p5", "p6", "p7", "p8", "p9", "p10", "p11"]` |
| 20 | `["p0", "p1", "p2", "p3", "p4", "p5", "p6", "p7", "p8", "p9", "p10", "p11"]` |

## 6. History, trend text, sparkline and card chip

Steps, on an empty history file (run ids `a`, `x`, `b`; `x` is a quick run):

| step | call | expected |
|---|---|---|
| T1 | record run `a`, overall 40, full | trend overall scores `[40]` |
| T2 | record run `x`, overall 10, quick | (a quick run is not comparable with full runs) |
| T3 | record run `b`, overall 30, full | trend `[40, 30]`; text contains `-10, better` |
| T4 | record run `b` again, overall 25, full | trend `[40, 25]` (same id replaced); file has 3 lines |

- `trend_text([])` = `Trend: first comparable run. Run again later to see your trend.`
- `trend_text` for overall 40 (ts `2026-01-01T10:00`) then 30 = `Trend: 40 -> 30 (-10, better) since the run on 2026-01-01`
- sparkline for overall `[47, 41, 36, 27]` = `<svg class=spark width=160 height=40 viewBox="0 0 160 40" role=img aria-label="Score trend: 47, 41, 36, 27"><polyline points="5,5 55,14 105,22 155,35" fill=none stroke="var(--accent)" stroke-width=2 /><circle cx="155" cy="35" r=3 fill="var(--accent)"/></svg>`
- sparkline for `[30, 30]` = `<svg class=spark width=160 height=40 viewBox="0 0 160 40" role=img aria-label="Score trend: 30, 30"><polyline points="5,20 155,20" fill=none stroke="var(--accent)" stroke-width=2 /><circle cx="155" cy="20" r=3 fill="var(--accent)"/></svg>`
- card chip width: Pilot → 116, Co-pilot → 156, Passenger → 170, Meat proxy → 183
- `color`: None → #94a3b8, 39 → #b91c1c, 40 → #c2410c, 59 → #c2410c, 60 → #1d4ed8, 79 → #1d4ed8, 80 → #15803d
- `m3_tone`: None → #938F99, 39 → #FFB4AB, 40 → #FFB870, 59 → #FFB870, 60 → #D0BCFF, 79 → #D0BCFF, 80 → #7DDC9A

## 7. End-to-end fixture

Write these lines to `<tmp>/projects/-Users-me-projects-demo-app/s1.jsonl`, set `CLAUDE_CONFIG_DIR=<tmp>` and `CODEX_HOME=<tmp>/codex` (an empty folder that does not exist), and run `extract --since 2026-01-01 --until 2026-01-31 --out <tmp>/data.json`. The file's modification time must be after 2026-01-01; a newly written file is. Timestamps are UTC; the expected values hold for any local time zone, because all entries are on 2026-01-15 around noon UTC.

```jsonl
{"type": "user", "timestamp": "2026-01-15T12:00:00Z", "sessionId": "sess-0001", "origin": {"kind": "human"}, "message": {"content": "Add CSV export to the orders page; done when the e2e test downloads all 9 columns"}}
{"type": "assistant", "timestamp": "2026-01-15T12:01:00Z", "message": {"content": [{"type": "text", "text": "Plan: add an export button."}]}}
{"type": "user", "timestamp": "2026-01-15T12:02:00Z", "sessionId": "sess-0001", "promptSource": "suggestion_accepted", "message": {"content": "run the tests"}}
{"type": "user", "timestamp": "2026-01-15T12:03:00Z", "sessionId": "sess-0001", "message": {"content": "ok"}}
{"type": "user", "timestamp": "2026-01-15T12:04:00Z", "sessionId": "sess-0001", "message": {"content": "[Request interrupted by user]"}}
{"type": "user", "timestamp": "2026-01-15T12:05:00Z", "sessionId": "sess-0001", "message": {"content": "stop, keep the old date format and only change the header row"}}
{"type": "user", "timestamp": "2026-01-15T12:06:00Z", "sessionId": "sess-0001", "message": {"content": [{"type": "tool_result", "content": "The user doesn't want to proceed with this tool use. To tell you how to proceed, the user said:\nuse the shared helper"}]}}
{"type": "user", "timestamp": "2026-01-15T12:07:00Z", "sessionId": "sess-0001", "message": {"content": [{"type": "tool_result", "content": "The user doesn't want to proceed with this tool use."}]}}
{"type": "user", "timestamp": "2026-01-15T12:08:00Z", "sessionId": "sess-0001", "toolUseResult": {"questions": [{"question": "Which format?", "options": [{"label": "CSV (Recommended)"}, {"label": "XLSX"}]}, {"question": "Where?", "options": [{"label": "Toolbar"}, {"label": "Menu"}]}], "answers": {"Which format?": "CSV (Recommended)", "Where?": "Both, toolbar first"}, "annotations": {}}, "message": {"content": [{"type": "tool_result", "content": "answered"}]}}
{"type": "user", "timestamp": "2026-01-15T12:09:00Z", "sessionId": "sess-0001", "message": {"content": "still broken"}}
{"type": "user", "timestamp": "2026-01-15T12:10:00Z", "sessionId": "sess-0001", "message": {"content": "<pasted_content id=\"1\">\nError: column 9 missing\n  at export.ts:42\n</pasted_content>"}}
{"type": "user", "timestamp": "2026-01-15T12:11:00Z", "sessionId": "sess-0001", "isSidechain": true, "message": {"content": "agent text"}}
{"type": "user", "timestamp": "2026-01-15T12:12:00Z", "sessionId": "sess-0001", "origin": {"kind": "task-notification"}, "message": {"content": "<task-notification>done</task-notification>"}}
{"type": "user", "timestamp": "2026-01-15T12:13:00Z", "sessionId": "sess-0001", "message": {"content": "you decide"}}
{"type": "user", "timestamp": "2025-12-01T12:00:00Z", "sessionId": "sess-0001", "message": {"content": "out of range"}}
```

Expected `data.json` values:

```json
{
 "range": [
  "2026-01-01",
  "2026-01-31"
 ],
 "filter_project": null,
 "sessions": 1,
 "prompt_count": 7,
 "flag_counts": {
  "rubber": 2,
  "repeat": 1,
  "paste": 1,
  "bare_paste": 1,
  "delegate": 1
 },
 "steering_events": {
  "interrupts": 1,
  "interrupt_redirects": 1,
  "rejections": 2,
  "rejection_reasons": 1
 },
 "auq_count": 2,
 "auq_recommended": 1,
 "auq_custom_or_note": 1,
 "auto": {
  "own_words": 0,
  "rubber_stamp": 54,
  "repetition": 43,
  "decision_ownership": 36,
  "steering": 67
 },
 "by_project": {
  "demo-app": {
   "prompts": 7,
   "rubber": 2,
   "repeat": 1,
   "bare_paste": 1
  }
 },
 "by_agent": {
  "claude": {
   "prompts": 7,
   "sessions": 1,
   "rubber": 2,
   "repeat": 1,
   "bare_paste": 1
  }
 },
 "source": "all",
 "quick": false
}
```

Expected prompts in `samples` (id, text, flags). All 7 prompts are sampled, because 7 <= `--sample` 150:

| id | text | flags |
|---|---|---|
| p0 | `"Add CSV export to the orders page; done when the e2e test downloads all 9 columns"` | `[]` |
| p1 | `"run the tests"` | `["rubber"]` |
| p2 | `"ok"` | `["rubber"]` |
| p3 | `"stop, keep the old date format and only change the header row"` | `[]` |
| p4 | `"still broken"` | `["repeat"]` |
| p5 | `"[PASTE]"` | `["paste", "bare_paste"]` |
| p6 | `"you decide"` | `["delegate"]` |

Expected decisions (`auq`):

```json
[{"q": "Which format?", "a": "CSV (Recommended)", "recommended": true, "custom": false, "note": ""}, {"q": "Where?", "a": "Both, toolbar first", "recommended": false, "custom": true, "note": ""}]
```

## 8. Golden report

Use the `data.json` from section 7. Write the judgments below to `judgments.json`. Run `report` twice, each time with a new empty temporary folder `<tmp>` and `--history <tmp>/history.jsonl --html <tmp>/run/report.html --assets <the skill's assets folder>`:

- **G1 (full):** with `--judgments judgments.json`.
- **G2 (quick):** without `--judgments`.

In the terminal output, replace `<tmp>` with the literal text `<TMP>` before you compare. The files MUST match the SHA-256 hashes byte for byte.

```json
{"intent_clarity": {"score": 70, "why": "Clear goal with a done-check.", "examples": ["p0: \"done when the e2e test downloads all 9 columns\""]}, "context_contribution": {"score": 55, "why": "Some constraints, little background.", "examples": []}, "feedback_specificity": {"score": 40, "why": "One vague 'still broken'.", "examples": ["p4: \"still broken\""]}, "decision_ownership": {"score": 60, "why": "One custom answer, one 'you decide'.", "examples": []}, "steering": {"score": 75, "why": "Interrupted early with a new direction.", "examples": ["p3: \"stop, keep the old date format\""]}, "verification": {"score": 30, "why": "No checks of AI claims.", "examples": []}, "scope_control": {"score": 65, "why": "Limits the change to the header row.", "examples": []}, "summary": "Clear goals & real decisions <but> few checks.", "tips": ["Ask for test output.", "Say why you reject a tool call."]}
```

### G1

Terminal output:

```

ARE YOU A MEAT PROXY?  2026-01-01 .. 2026-01-31  (7 prompts, 1 sessions)

Agents: Claude Code 7 prompts

MEAT-PROXY SCORE   52/100  [##########..........]  Passenger  (100 = fully a meat proxy)

Metric scores: higher = better human input.

| Metric                         |  Wt | Score |                      | Source |
|--------------------------------|-----|-------|----------------------|--------|
| Intent clarity                 |  10 |    70 | ##############...... | llm    |
| Context contribution           |  12 |    55 | ###########......... | llm    |
| Own words vs. relay            |   8 |     0 | .................... | auto   |
| Feedback specificity           |  14 |    40 | ########............ | llm    |
| Decision ownership             |  14 |    48 | ##########.......... | blend  |
| Steering / course correction   |  10 |    71 | ##############...... | blend  |
| Critical verification          |  12 |    30 | ######.............. | llm    |
| Rubber-stamp avoidance         |   6 |    54 | ###########......... | auto   |
| Loop / repetition avoidance    |   6 |    43 | #########........... | auto   |
| Scope control                  |   8 |    65 | #############....... | llm    |

Trend: first comparable run. Run again later to see your trend.

HTML report: <TMP>/run/report.html
Score card:  <TMP>/run/card.svg  (PNG download button in the HTML report)
```

- `report.html` SHA-256: `a712bf4beef34c12edc7d80890b12574ef5aa5aaa4ea52e1717e1be6a4af7095`
- `card.svg` SHA-256: `bba9a118109b84951ef921ff508956f1fb65087f094e5fbd940ce2a528a7886e`

### G2

Terminal output:

```

ARE YOU A MEAT PROXY?  2026-01-01 .. 2026-01-31  (7 prompts, 1 sessions)

Agents: Claude Code 7 prompts

MEAT-PROXY SCORE   60/100  [############........]  Passenger  (100 = fully a meat proxy)

Metric scores: higher = better human input.

| Metric                         |  Wt | Score |                      | Source |
|--------------------------------|-----|-------|----------------------|--------|
| Intent clarity                 |  10 |   N/A | -------------------- | llm    |
| Context contribution           |  12 |   N/A | -------------------- | llm    |
| Own words vs. relay            |   8 |     0 | .................... | auto   |
| Feedback specificity           |  14 |   N/A | -------------------- | llm    |
| Decision ownership             |  14 |    36 | #######............. | blend  |
| Steering / course correction   |  10 |    67 | #############....... | blend  |
| Critical verification          |  12 |   N/A | -------------------- | llm    |
| Rubber-stamp avoidance         |   6 |    54 | ###########......... | auto   |
| Loop / repetition avoidance    |   6 |    43 | #########........... | auto   |
| Scope control                  |   8 |   N/A | -------------------- | llm    |

Trend: first comparable run. Run again later to see your trend.
Quick mode: automatic metrics only. Run without --quick for the full score.

HTML report: <TMP>/run/report.html
Score card:  <TMP>/run/card.svg  (PNG download button in the HTML report)
```

- `report.html` SHA-256: `a532660ee8246f8bfa5fdc029c1bae4182e2b595acef5e02f6f4825794818787`
- `card.svg` SHA-256: `e818b08f7cebca4f1218e567e3a8b2e38207d61d2d2a6d52a3996308c330b477`

## 9. Codex fixture

Write the lines below to `<tmp>/codex/sessions/2026/01/15/rollout-a.jsonl` (user thread) and `<tmp>/codex/sessions/2026/01/15/rollout-b.jsonl` (subagent thread). Set `CLAUDE_CONFIG_DIR=<tmp>/claude` (an empty folder that does not exist) and `CODEX_HOME=<tmp>/codex`, and run `extract --since 2026-01-01 --until 2026-01-31 --out <tmp>/data.json` (default `--source all`).

`rollout-a.jsonl`:

```jsonl
{"timestamp": "2026-01-15T12:00:00Z", "type": "session_meta", "payload": {"id": "thread-0001", "cwd": "/Users/me/projects/demo-app", "thread_source": "user"}}
{"timestamp": "2026-01-15T12:01:00Z", "type": "event_msg", "payload": {"type": "item_completed", "item": {"type": "UserMessage", "id": "u1", "content": [{"type": "text", "text": "Add CSV export to the orders page; done when the e2e test passes"}]}}}
{"timestamp": "2026-01-15T12:02:00Z", "type": "event_msg", "payload": {"type": "item_completed", "item": {"type": "AgentMessage", "content": [{"type": "text", "text": "Added an export button."}]}}}
{"timestamp": "2026-01-15T12:03:00Z", "type": "event_msg", "payload": {"type": "turn_aborted", "reason": "interrupted"}}
{"timestamp": "2026-01-15T12:04:00Z", "type": "event_msg", "payload": {"type": "item_completed", "item": {"type": "UserMessage", "id": "u2", "content": [{"type": "text", "text": "stop, keep the old date format please"}]}}}
{"timestamp": "2026-01-15T12:05:00Z", "type": "response_item", "payload": {"type": "function_call_output", "call_id": "c1", "output": "exec command rejected by user"}}
{"timestamp": "2026-01-15T12:06:00Z", "type": "event_msg", "payload": {"type": "item_completed", "item": {"type": "UserMessage", "id": "u3", "content": [{"type": "text", "text": "use the shared helper in utils instead"}]}}}
{"timestamp": "2026-01-15T12:07:00Z", "type": "response_item", "payload": {"type": "function_call", "name": "request_user_input", "call_id": "q1", "arguments": "{\"questions\": [{\"question\": \"Format?\", \"options\": [{\"label\": \"CSV (Recommended)\"}, {\"label\": \"XLSX\"}]}]}"}}
{"timestamp": "2026-01-15T12:08:00Z", "type": "response_item", "payload": {"type": "function_call_output", "call_id": "q1", "output": "{\"answers\": {\"Format?\": {\"answers\": [\"XLSX\"]}}}"}}
{"timestamp": "2026-01-15T12:09:00Z", "type": "event_msg", "payload": {"type": "item_completed", "item": {"type": "UserMessage", "id": "u2", "content": [{"type": "text", "text": "stop, keep the old date format please"}]}}}
{"timestamp": "2026-01-15T12:10:00Z", "type": "response_item", "payload": {"type": "custom_tool_call_output", "call_id": "c2", "output": "patch rejected by user"}}
{"timestamp": "2026-01-15T12:11:00Z", "type": "event_msg", "payload": {"type": "item_completed", "item": {"type": "UserMessage", "id": "u4", "content": [{"type": "text", "text": "ok"}]}}}
```

`rollout-b.jsonl`:

```jsonl
{"timestamp": "2026-01-15T12:00:00Z", "type": "session_meta", "payload": {"id": "thread-0002", "cwd": "/Users/me/projects/demo-app", "thread_source": "subagent"}}
{"timestamp": "2026-01-15T12:01:00Z", "type": "event_msg", "payload": {"type": "item_completed", "item": {"type": "UserMessage", "id": "s1", "content": [{"type": "text", "text": "agent text that must be skipped"}]}}}
```

Expected `data.json` values:

```json
{
 "range": [
  "2026-01-01",
  "2026-01-31"
 ],
 "filter_project": null,
 "sessions": 1,
 "prompt_count": 4,
 "flag_counts": {
  "rubber": 1,
  "repeat": 0,
  "paste": 0,
  "bare_paste": 0,
  "delegate": 0
 },
 "steering_events": {
  "interrupts": 1,
  "interrupt_redirects": 1,
  "rejections": 2,
  "rejection_reasons": 1
 },
 "auq_count": 1,
 "auq_recommended": 0,
 "auq_custom_or_note": 0,
 "auto": {
  "own_words": null,
  "rubber_stamp": 62,
  "repetition": 100,
  "decision_ownership": 70,
  "steering": 67
 },
 "by_project": {
  "demo-app": {
   "prompts": 4,
   "rubber": 1,
   "repeat": 0,
   "bare_paste": 0
  }
 },
 "by_agent": {
  "codex": {
   "prompts": 4,
   "sessions": 1,
   "rubber": 1,
   "repeat": 0,
   "bare_paste": 0
  }
 },
 "source": "all",
 "quick": false
}
```

Expected prompts in `samples` (id, agent, project, prev_ai, text, flags):

| id | agent | project | prev_ai | text | flags |
|---|---|---|---|---|---|
| p0 | codex | demo-app | `""` | `"Add CSV export to the orders page; done when the e2e test passes"` | `[]` |
| p1 | codex | demo-app | `"Added an export button."` | `"stop, keep the old date format please"` | `[]` |
| p2 | codex | demo-app | `"Added an export button."` | `"use the shared helper in utils instead"` | `[]` |
| p3 | codex | demo-app | `"Added an export button."` | `"ok"` | `["rubber"]` |

Expected decisions (`auq`):

```json
[{"q": "Format?", "a": "XLSX", "recommended": false, "custom": false, "note": ""}]
```

With `--source claude` on the same folders, `prompt_count` MUST be 0. With `--source codex`, the values MUST equal the ones above, except `source`.

