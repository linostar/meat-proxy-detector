# Meat Proxy Detector (directory edition)

A skill for Claude Code, Codex, Cursor and Antigravity that answers one question: **are you directing your AI agent, or only relaying messages to it?**

A *meat proxy* is a human who only passes messages between the AI and the world: pastes tasks and errors, types "continue", accepts every default, and adds no judgment. The skill reads your saved Claude Code and Codex sessions and scores how much real value your prompts add.

This is the edition for Anthropic's plugin directory. It **ships no executable code**. The full project, with screenshots and the script edition, is at https://github.com/linostar/meat-proxy-detector.

## Output

- An overall **meat-proxy score** from 0 to 100. **100 = fully a meat proxy**, 0 = in full control.
- 10 metric scores from 0 to 100 (higher = better human input): intent clarity, context contribution, own words vs. relay, feedback specificity, decision ownership, steering, critical verification, rubber-stamp avoidance, loop avoidance and scope control.
- A trend against your last comparable run.
- An HTML report and a share card (scores only, no prompt text) with a "Download PNG" button and Share on X / LinkedIn buttons.

## Usage

```
/meat-proxy-detector                     # all projects, last 7 days
/meat-proxy-detector --quick             # automatic metrics only, no prompt samples sent to the agent
/meat-proxy-detector --source codex      # only Codex history
/meat-proxy-detector --days 30 --project my-app
```

Other parameters: `--source all|claude|codex` (default `all`), `--since YYYY-MM-DD`, `--until YYYY-MM-DD`, `--sample N` (default 150). Cursor and Antigravity history is not readable, so the skill scores Claude Code and Codex history in every agent.

## What it runs, reads, writes and sends

| Item | Detail |
|---|---|
| Shipped files | `SKILL.md`, the rules (`references/spec.md`), the test cases (`references/test-cases.md`), the HTML report template as a Markdown reference (`references/report-template.md`), and the share card template as a Markdown reference (`references/card-template.md`). No scripts, HTML files or binaries. |
| Code that runs | On the first run, the agent that runs the skill writes a Python analysis engine (standard library only, no network access) from `references/spec.md`. The engine writes the HTML report from the template in `references/report-template.md`; the report's small inline script only powers the PNG download, the copy button and the info popovers. The agent runs the test cases against it, and uses it only after all of them pass. The engine is saved as `<reports>/engine/engine-<spec version>.py`. You can read it, and you can delete it at any time; the agent builds it again on the next run. The agent asks for your permission before it runs commands, as usual. |
| Reads | Your local Claude Code session files (`<config>/projects/*/*.jsonl`; `<config>` is `CLAUDE_CONFIG_DIR`, or `~/.claude`) and Codex session files (`<codex>/sessions/`, `<codex>/archived_sessions/`; `<codex>` is `CODEX_HOME`, or `~/.codex`). Choose with `--source all\|claude\|codex`. |
| Writes | `<reports>` is `<config>/meat-proxy-detector-reports` in Claude Code, or `~/.meat-proxy-detector/reports` in other agents. Reports in `<reports>/<timestamp>/` (`data.json`, `judgments.json`, `report.html`, `card.svg`), the score history `history.jsonl`, and the engine. Nothing else. |
| Sends | No network requests and no telemetry. Up to 150 prompt samples go to the agent that runs the skill, in your own session, for the judgment metrics. With `--quick`, no samples go to the agent. |

Reports contain parts of your prompts. Do not share them without a review. The share card contains only scores, dates and the prompt count.

Privacy policy: https://github.com/linostar/meat-proxy-detector/blob/main/PRIVACY.md

## Requirements

Python 3.9 or later, and Claude Code (or Codex, Cursor or Antigravity).

## License

MIT. See `LICENSE`.
