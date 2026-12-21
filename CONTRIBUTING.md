# Contributing

Bug reports, ideas and pull requests are welcome.

## Report a bug or ask for a feature

Open an issue and use one of the templates. Do not paste prompts, reports or session files that contain private data. The share card and the scores are safe to share.

## Make a change

1. Fork the repo and make a branch.
2. Change the script edition: `skills/meat-proxy-detector/`.
3. If you change the rules or the output, update the directory edition too:
   - Update `directory/meat-proxy-detector/skills/meat-proxy-detector/references/spec.md`.
   - Run `python3 tools/build_templates.py`.
   - Run `python3 tools/gen_test_cases.py skills/meat-proxy-detector/scripts/meat_proxy_detector.py directory/meat-proxy-detector/skills/meat-proxy-detector/references/test-cases.md`.
4. Increase the version in `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`, `directory/meat-proxy-detector/.claude-plugin/plugin.json`, and (if the spec changed) in `spec.md` and `SKILL.md` of the directory edition.
5. Run the checks. All must pass:
   ```bash
   python3 skills/meat-proxy-detector/scripts/meat_proxy_detector.py selftest
   MPD_EDITION=directory python3 skills/meat-proxy-detector/scripts/meat_proxy_detector.py selftest
   claude plugin validate .
   claude plugin validate directory/meat-proxy-detector
   ```
6. Open a pull request. Say what changed and why, and paste the check output.

## Rules

- Standard library only. No network requests, no telemetry.
- The share card and the share text must never contain prompt text.
- The directory edition ships no scripts, HTML files, images or fonts.
