# Are you a meat proxy?

[![Listed on ClaudePluginHub](https://www.claudepluginhub.com/badge/linostar-meat-proxy-detector)](https://www.claudepluginhub.com/plugins/linostar-meat-proxy-detector?ref=badge)

A skill for Claude Code, Codex, Cursor and Antigravity that answers one question: **are you directing your AI agent, or only relaying messages to it?**

A *meat proxy* is a human who only passes messages between the AI and the world. A meat proxy pastes tasks and errors, types "continue", accepts every default, and adds no judgment. The skill reads your saved Claude Code and Codex sessions and scores how much real value your prompts add.

```
/plugin install meat-proxy-detector --marketplace linostar/meat-proxy-detector
```

![Share card: meat-proxy score 27/100, Co-pilot, with 10 metric bars](docs/card.png)

## Output

- An overall **meat-proxy score** from 0 to 100. **100 = fully a meat proxy**, 0 = not a meat proxy at all.
- 10 **metric scores** from 0 to 100. For these, **higher = better human input**.
- A **trend** against your last comparable run, for example `36 -> 27 (-9, better)`.
- A **share card** (1200×630) with scores only and no prompt text. The report has a "Download PNG" button, a ready-to-copy share text, and **Share on X** and **Share on LinkedIn** buttons.
- A terminal table and an HTML report. The report has a summary, KPI tiles, metric explanations, prompt samples and a breakdown by project.

![HTML report with score, trend, band scale, KPI tiles and metrics table (demo data)](docs/report.png)

*The screenshots use fictional demo data from `docs/demo/`.*

```
MEAT-PROXY SCORE   28/100  [######..............]  Co-pilot  (100 = fully a meat proxy)

| Metric                         |  Wt | Score |                      | Source |
|--------------------------------|-----|-------|----------------------|--------|
| Intent clarity                 |  10 |    65 | #############....... | llm    |
| Feedback specificity           |  14 |    80 | ################.... | llm    |
| ...                            |     |       |                      |        |
```

### Bands

| Meat-proxy score | Band | Meaning |
|---|---|---|
| 0–20 | Pilot | You direct the work, check the results and make the decisions |
| 21–40 | Co-pilot | You add real context and corrections, with some gaps |
| 41–60 | Passenger | You set the goal. The AI makes most of the choices. |
| 61–100 | Meat proxy | You approve and relay. The AI drives. |

## Metrics

| Metric | Weight | Source | Measures |
|---|---|---|---|
| Intent clarity | 10 | LLM | Prompts state the goal, scope and done-criteria |
| Context contribution | 12 | LLM | You add facts the agent cannot find itself: business rules, constraints, preferences, history |
| Own words vs. relay | 8 | Auto | Pastes (logs, tickets, errors) come with 12+ of your own words |
| Feedback specificity | 14 | LLM | Corrections name what is wrong, where, and why |
| Decision ownership | 14 | Blend | Real choices with reasons, not "you decide" or always the "(Recommended)" option |
| Steering / course correction | 10 | Blend | Interrupts and rejections are followed by a new direction |
| Critical verification | 12 | LLM | You challenge claims, ask for proof and catch AI errors |
| Rubber-stamp avoidance | 6 | Auto | Few content-free prompts ("ok", "go", accepted autosuggestions). The first 10% are free. |
| Loop / repetition avoidance | 6 | Auto | Few near-identical repeats or "still broken" prompts with no new information |
| Scope control | 8 | LLM | You split work into steps and stop scope creep |

**Meat-proxy score** = 100 − weighted mean of the metric scores. A metric with no data (N/A) is left out, and the remaining weights are recalculated.

## How it works

```
saved sessions (*.jsonl) ──► script: extract ──► data.json ──► agent: judge samples ───► judgments.json
                                                     │                                       │
                                                     └──────────► script: report ◄───────────┘
                                                                     │
                                                       terminal table + report.html
```

1. **Extract (script).** The script reads the session files that Claude Code (`~/.claude/projects/`) and Codex (`~/.codex/sessions/`) already save. It keeps only your real prompts; for Codex it skips agent-spawned threads. It skips system messages, agent messages, task notifications and compaction summaries. It finds:
   - rubber stamps, repeats and bare pastes,
   - interrupts and tool rejections, and whether a reason or a new direction followed,
   - your answers to the AI's multiple-choice questions: default picks, custom answers and notes.
2. **Judge (the agent).** The agent that runs the skill (Claude in Claude Code, or the model in Codex, Cursor or Antigravity) reads up to 150 sampled prompts, each with the end of the AI message before it. It scores the judgment metrics against a fixed rubric (see `SKILL.md`).
3. **Report (script).** The script merges the scores and prints the table. It also writes the HTML report.

**No hooks.** The skill does not install or use hooks. It only runs when you call it.

## Install

In Claude Code, run:

```
/plugin install meat-proxy-detector --marketplace linostar/meat-proxy-detector
```

On Claude Code versions before 2.1.275, use 2 steps:

```
/plugin marketplace add linostar/meat-proxy-detector
/plugin install meat-proxy-detector@meat-proxy-detector
```

Start a new session so that Claude Code loads the skill.

| Task | Command |
|---|---|
| Update | `/plugin update meat-proxy-detector` |
| Uninstall | `/plugin uninstall meat-proxy-detector` |

Or install it with the [skills CLI](https://skills.sh): `npx skills add linostar/meat-proxy-detector`. This gives a standalone copy, which you update with `npx skills update`, not `/plugin update`.

The plugin adds 1 skill, with no hooks, agents or MCP servers. It adds about 130 tokens to each session (the skill description), plus about 1.3k tokens each time you run it.

**Requirements:** Python 3.9+ and one of the agents below. The script uses only the Python standard library.

### Other agents: Codex, Cursor, Antigravity

The skill also runs in other agents. It always scores your **Claude Code and Codex** history, whichever agent runs it.

| Agent | Install | History it can score |
|---|---|---|
| Claude Code | `/plugin install meat-proxy-detector --marketplace linostar/meat-proxy-detector` | ✅ |
| Codex | `npx skills add linostar/meat-proxy-detector -a codex` (or copy `skills/meat-proxy-detector/` to `~/.codex/skills/`). Then ask "am I a meat proxy?" or use `$meat-proxy-detector`. | ✅ |
| Cursor | `npx skills add linostar/meat-proxy-detector -a cursor` (or copy to `~/.cursor/skills/`) | ❌ Cursor chats are not readable (newer versions encrypt them) |
| Antigravity | `npx skills add linostar/meat-proxy-detector -a antigravity` (or `-a antigravity-cli`) | ❌ Antigravity encrypts its conversations |

Outside Claude Code, reports go to `~/.meat-proxy-detector/reports/`. Codex's default sandbox may ask you to approve the write there.

| Signal | Claude Code | Codex |
|---|---|---|
| Prompts, previous AI message | ✅ | ✅ |
| Interrupts | ✅ | ✅ |
| Tool rejections | ✅ (with inline reason) | ✅ (reason = your next prompt of 5+ words) |
| Multiple-choice answers | ✅ | ⚠️ best effort (format not documented) |
| Accepted autosuggestions | ✅ | ✗ (not recorded) |

### Editions

| Edition | Where | How it computes |
|---|---|---|
| **Script edition** (this marketplace and npx) | Repo root | A shipped, tested Python script. Exact and fast from the first run. |
| **Directory edition** (Anthropic's plugin directory) | `directory/meat-proxy-detector/` | Ships no executable code. On each run, the agent builds the engine from a written spec and test cases in a temporary folder, proves it, and deletes it after the run. The scores are the same as the script edition. The report and card have no Share on X / LinkedIn links and no install command (directory policy). |

Both editions use the same rules and scores. The directory edition leaves the share links and the install command out of the report and card.

## Usage

```
/meat-proxy-detector                                   # all projects, last 7 days
/meat-proxy-detector --quick                           # automatic metrics only, in seconds
/meat-proxy-detector --source codex --days 30          # only Codex history
/meat-proxy-detector --days 30
/meat-proxy-detector --since 2026-11-01 --until 2026-11-30
/meat-proxy-detector --project my-app --days 90
/meat-proxy-detector --days 90 --sample 300
```

The full plugin form, `/meat-proxy-detector:meat-proxy-detector`, also works. The autocomplete menu shows only the full form. Use the full form if another skill or command named `meat-proxy-detector` is installed.

You can also ask in plain words, for example "am I a meat proxy?".

| Parameter | Default | Effect |
|---|---|---|
| `--quick` | off | Scores only the automatic metrics, in a few seconds, with no LLM judging and no prompt samples sent to the agent. Use it for a fast first look. Quick scores have their own trend, separate from full runs. |
| `--source all\|claude\|codex` | `all` | Which agents' history to read |
| `--days N` | `7` | Scores the last N days |
| `--since YYYY-MM-DD` | — | Start date (inclusive). If you give it, `--days` is ignored. |
| `--until YYYY-MM-DD` | today | End date (inclusive) |
| `--project TEXT` | all | Scores only projects whose folder name contains TEXT |
| `--sample N` | `150` | The maximum number of prompts that the agent judges. A larger N gives more accuracy and uses more tokens. |

Reports go to `<reports>/<timestamp>/` (`data.json`, `judgments.json`, `report.html`, `card.svg`). `<reports>` is `~/.claude/meat-proxy-detector-reports` in Claude Code and `~/.meat-proxy-detector/reports` in other agents. Each run is also added to `<reports>/history.jsonl`, which gives the trend. A run is compared only with earlier runs that have the same `--project`, the same `--source` and the same mode (quick or full).

## Privacy

All processing is local. The plugin makes no network requests and has no telemetry. The reports contain parts of your prompts. Do not share them without a review. The share card and the share text contain only scores, dates and the prompt count. The only data that leaves your machine is the prompt samples that the agent reads during the judge step, in your normal session with that agent. With `--quick`, no prompt samples go to the agent.

The full privacy policy is in [PRIVACY.md](PRIVACY.md).

## Limits

- **Small samples are noisy.** With fewer than about 50 prompts, the scores are not stable. Use `--days 30` or more.
- **The judgment metrics are LLM-scored.** Two runs on the same data can differ by a few points.
- **Accepted autosuggestions count as rubber stamps,** even when you read and agreed with them. The AI wrote the text.
- **The score measures your input, not the result.** A good AI with a passive user can still deliver good work.

## Development

```bash
python3 skills/meat-proxy-detector/scripts/meat_proxy_detector.py selftest
claude plugin validate .
```

To test a local copy before you push, add the folder as a marketplace: `/plugin marketplace add ./meat-proxy-detector`.

### Layout

```
.claude-plugin/
  marketplace.json      # this repo is its own marketplace
  plugin.json           # plugin manifest
  icon.png              # directory listing icon
skills/meat-proxy-detector/
  SKILL.md              # steps, metrics and scoring rubric for Claude
  scripts/meat_proxy_detector.py   # extract / report / selftest
docs/
  card.png, report.png  # README screenshots
  demo/                 # fictional demo data for the screenshots
directory/meat-proxy-detector/   # directory edition: a separate plugin, no scripts
  .claude-plugin/plugin.json   # no icon: the directory allows no images
  skills/meat-proxy-detector/
    SKILL.md            # step 0 builds and tests the engine
    references/spec.md, test-cases.md
    references/report-template.md   # HTML report template, as Markdown
    references/card-template.md     # share card template, as Markdown
tools/
  build_templates.py    # builds the directory edition's templates from the script
  gen_test_cases.py     # builds references/test-cases.md from the script
```

When you change the script's rules or output, update `directory/.../references/spec.md`, then run `python3 tools/build_templates.py` and `python3 tools/gen_test_cases.py skills/meat-proxy-detector/scripts/meat_proxy_detector.py directory/meat-proxy-detector/skills/meat-proxy-detector/references/test-cases.md`, and increase the version. Both editions then stay the same.

To make the screenshots again, render the demo data and take screenshots of `card.svg` (1200×630) and `report.html`:

```bash
python3 skills/meat-proxy-detector/scripts/meat_proxy_detector.py report \
  --data docs/demo/data.json --judgments docs/demo/judgments.json \
  --html /tmp/mpd-demo/out/report.html --history /tmp/mpd-demo/history.jsonl
```

## License

MIT. See [LICENSE](LICENSE).
