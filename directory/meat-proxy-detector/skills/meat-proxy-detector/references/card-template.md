# Share card template

The engine writes the share card from this template. The template is the text inside the single `svg` fenced block below: everything after the line `` ```svg `` up to, but not including, the newline before the closing `` ``` `` line. The template has no final newline.

The `{{NAME}}` placeholders are described in `spec.md`, section 14.

```svg
<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630" viewBox="0 0 1200 630" font-family="Roboto,'Google Sans',-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif">
<rect width="1200" height="630" fill="#141218"/>
<rect x="40" y="40" width="540" height="436" rx="28" fill="#211F26"/>
<text x="80" y="100" font-size="22" font-weight="500" fill="#CAC4D0">Are you a meat proxy?</text>
<text x="74" y="290"><tspan font-size="168" font-weight="400" fill="{{TONE}}" letter-spacing="-4">{{OVERALL}}</tspan><tspan dx="10" font-size="40" fill="#938F99">/100</tspan></text>
<rect x="80" y="322" width="{{CHIP_WIDTH}}" height="44" rx="12" fill="{{TONE}}"/>
<circle cx="102" cy="344" r="6" fill="#1D1B20"/>
<text x="118" y="351" font-size="20" font-weight="500" fill="#1D1B20">{{BAND}}</text>
<text x="80" y="410" font-size="17" fill="#CAC4D0">100 = fully a meat proxy · 0 = in full control</text>
<text x="80" y="440" font-size="16" fill="#938F99">{{SUBTITLE}}</text>
<rect x="600" y="40" width="560" height="436" rx="28" fill="#211F26"/>
<text x="636" y="86" font-size="15" font-weight="500" letter-spacing="0.5" fill="#CAC4D0">Metrics · higher = better input</text>
{{METRIC_ROWS}}
<rect x="40" y="500" width="1120" height="90" rx="28" fill="#2B2930"/>
<rect x="64" y="522" width="46" height="46" rx="14" fill="#D0BCFF"/>
<text x="87" y="553" font-size="22" font-weight="700" fill="#381E72" text-anchor="middle" font-family="ui-monospace,Menlo,monospace">&gt;_</text>
<text x="130" y="542" font-size="18" fill="#E6E0E9" font-family="'Roboto Mono',ui-monospace,SFMono-Regular,Menlo,monospace">{{INSTALL}}</text>
<text x="130" y="570" font-size="15" fill="#D0BCFF">{{SITE}}</text>
</svg>
```
