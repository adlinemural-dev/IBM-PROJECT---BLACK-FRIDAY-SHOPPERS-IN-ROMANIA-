import re
c = open(r"c:\IBM\report_unified.html", encoding="utf-8").read()

rp_div   = [m.start() for m in re.finditer('<div class="right-panel">', c)]
ctr_div  = [m.start() for m in re.finditer('<div class="center-panel">', c)]
si       = c.find('sec-insights')

print("center-panel divs:", ctr_div)
print("right-panel divs:", rp_div)
print("sec-insights at:", si)

if ctr_div and rp_div:
    in_center = ctr_div[0] < si < rp_div[0]
    print("sec-insights IS inside center panel:", in_center)
