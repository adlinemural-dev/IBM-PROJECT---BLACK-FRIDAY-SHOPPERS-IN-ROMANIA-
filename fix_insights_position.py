import re

with open(r"c:\IBM\report_unified.html", encoding="utf-8") as f:
    html = f.read()

# 1. Extract the entire sec-insights block
pattern = r'(<div class="section-block" id="sec-insights">.*?</div>\s*\n</div>)'
m = re.search(pattern, html, re.DOTALL)
if not m:
    print("ERROR: sec-insights block not found")
    exit(1)
insights_block = m.group(1)
print(f"Found sec-insights block, length: {len(insights_block)} chars")

# 2. Remove it from its current position (inside right panel)
html_without = html.replace(insights_block, "", 1)

# 3. The viz section's footer looks like:
#      <div class="footer">Made with IBM Bob</div>\n</div>\n</div>
#    where the 1st </div> closes sec-viz, 2nd closes center-panel.
# We want:  sec-viz closes → insights block → center-panel closes

# Find ALL footer occurrences to pick the right one (the viz one — last before right-panel)
footers = [m2.start() for m2 in re.finditer(r'<div class="footer">Made with IBM Bob</div>', html_without)]
print(f"Footer positions: {footers}")

# The viz footer is the last one before the right-panel div
rp_pos = html_without.find('<div class="right-panel">')
print(f"Right panel starts at: {rp_pos}")

viz_footer_pos = max(p for p in footers if p < rp_pos)
print(f"Viz footer at: {viz_footer_pos}")

# Find the </div>\n</div> right after the viz footer (sec-viz close + center-panel close)
after_footer = html_without[viz_footer_pos:]
# Pattern: footer_div \n </div>  \n </div>
cm = re.search(r'(<div class="footer">Made with IBM Bob</div>\n</div>)\n(</div>)', after_footer)
if not cm:
    print("ERROR: could not find center-panel close sequence after viz footer")
    print("Chars after viz footer:", repr(after_footer[:100]))
    exit(1)

old_seq = cm.group(0)   # footer_div\n</div>\n</div>
new_seq = cm.group(1) + "\n\n" + insights_block + "\n" + cm.group(2)

html_fixed = html_without[:viz_footer_pos] + html_without[viz_footer_pos:].replace(old_seq, new_seq, 1)

with open(r"c:\IBM\report_unified.html", "w", encoding="utf-8") as f:
    f.write(html_fixed)
print(f"Done. Size: {len(html_fixed)/1024:.1f} KB")

# Verify
c = html_fixed
print("sec-insights in center:", c.find('sec-insights') < c.find('right-panel'))
print("sec-insights after sec-viz:", c.find('sec-insights') > c.find('sec-viz'))
