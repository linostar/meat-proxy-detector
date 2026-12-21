"""Build the directory edition's templates from the script edition, so both editions render identical output.

usage: python3 tools/build_templates.py
writes: directory/meat-proxy-detector/skills/meat-proxy-detector/references/report-template.md
        directory/meat-proxy-detector/skills/meat-proxy-detector/references/card-template.md
"""
import importlib.util, os, re

os.environ["MPD_EDITION"] = "directory"

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.join(ROOT, "skills/meat-proxy-detector/scripts/meat_proxy_detector.py")
OUT = os.path.join(ROOT, "directory/meat-proxy-detector/skills/meat-proxy-detector")

spec = importlib.util.spec_from_file_location("m", REF)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
src = open(REF, encoding="utf-8").read()


def fstring_body(func):
    a = src.index(f"def {func}(")
    body = src[src.index('return f"""', a) + len('return f"""'):]
    return body[:body.index('"""')]


def tokenize(body, pairs):
    for name, value in m.DIRECTORY_SHARE.items():   # directory edition: fixed share section
        body = body.replace("{" + name + "}", value)
    for expr, name in pairs:
        assert expr in body, (name, expr)
        body = body.replace(expr, "@@" + name + "@@")
    return body


# report
body = tokenize(fstring_body("render_html"), [
    ("{''.join(rows)}", "METRIC_ROWS"), ("{bands}", "BANDS"), ("{card}", "CARD_SVG"),
    ("{e(judg.get('summary', '')) or ('Quick mode: automatic metrics only. Run without --quick for the full score.' if quick else '')}", "SUMMARY"),
    ("{e(share)}", "SHARE_TEXT"),
    ("{f'<div class=card><h2>What to do next</h2><ol>{tips}</ol></div>' if tips else ''}", "TIPS_CARD"),
    ("{kpi}", "KPI_TILES"), ("{meta}", "META"), ("{overall}", "OVERALL"), ("{proj}", "PROJECT_ROWS"),
    ("{agents}", "AGENT_ROWS"), ("{sc}", "SCORE_COLOR"), ("{trend_html}", "TREND"), ("{verdict(overall)}", "BAND")])
assert not re.search(r"(?<![{}])[{}](?![{}])", body.replace("{{", "").replace("}}", "")), "unmapped expression in render_html"
tpl = re.sub(r"@@([A-Z_]+)@@", r"{{\1}}", body.replace("{{", "{").replace("}}", "}"))
assert "```" not in tpl and not tpl.endswith("\n")
md = ("# HTML report template\n\n"
      "The engine writes the HTML report from this template. The template is the text inside the single `html` fenced block below: "
      "everything after the line `` ```html `` up to, but not including, the newline before the closing `` ``` `` line. "
      "The template has no final newline.\n\n"
      "The `{{NAME}}` placeholders are described in `spec.md`, section 13.\n\n"
      f"```html\n{tpl}\n```\n")
open(os.path.join(OUT, "references/report-template.md"), "w", encoding="utf-8").write(md)

# card
body = fstring_body("render_card").replace("{font}", "Roboto,'Google Sans',-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif")
body = re.sub(r'\{c\["([a-z_]+)"\]\}', lambda mm: m.M3[mm.group(1)], body)
body = tokenize(body, [("{tone}", "TONE"), ("{overall}", "OVERALL"), ("{chip_w}", "CHIP_WIDTH"), ("{band}", "BAND"),
                       ("{e(sub)}", "SUBTITLE"), ("{''.join(rows)}", "METRIC_ROWS"), ("{e(INSTALL)}", "INSTALL"), ("{SITE}", "SITE")])
assert "{" not in body and "}" not in body, "unmapped expression in render_card"
card = re.sub(r"@@([A-Z_]+)@@", r"{{\1}}", body)
assert "```" not in card and not card.endswith("\n")
open(os.path.join(OUT, "references/card-template.md"), "w", encoding="utf-8").write(
    "# Share card template\n\n"
    "The engine writes the share card from this template. The template is the text inside the single `svg` fenced block below: "
    "everything after the line `` ```svg `` up to, but not including, the newline before the closing `` ``` `` line. "
    "The template has no final newline.\n\n"
    "The `{{NAME}}` placeholders are described in `spec.md`, section 14.\n\n"
    f"```svg\n{card}\n```\n")
print("templates written")
