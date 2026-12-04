"""Build the Snowkap-themed dashboard from build_static.py by swapping theme constants, CSS and copy.
Usage: python3 -I scripts/theme_snowkap.py raw out dst.html"""
import re, sys, subprocess, os
src = open(os.path.join(os.path.dirname(__file__), 'build_static.py'), encoding='utf-8').read()
def rep(a, b, n=1):
    global src
    assert a in src, 'missing: ' + a[:70]
    src = src.replace(a, b, n)

# palette: brand four + the neutral ramp from the system
rep("INK, G1, G2, MK, PAPER, SIG = '#141414', '#5A5A58', '#8F8F8C', '#C8C8C5', '#E6E6E3', '#FF4F1F'",
    "INK, G1, G2, MK, PAPER, SIG = '#222222', '#5C5C5C', '#8B8B8B', '#D6D6D6', '#FFFFFF', '#DF5900'\nYA, YB = '#B7B7B7', '#222222'")
src = re.sub(r"PAT = '<defs>.*?</defs>'", "PAT = ''", src, count=1, flags=re.S)
rep("YS = [('2024', INK), ('2025', 'url(#hatch)')]", "YS = [('2024', YA), ('2025', YB)]")
rep("FYS = [('FY2024-25', INK), ('FY2025-26', 'url(#hatch)')]", "FYS = [('FY2024-25', YA), ('FY2025-26', YB)]")
src = src.replace("(INK, 'EARLIER YEAR'), ('url(#hatch)', 'LATER YEAR')", "(YA, 'EARLIER YEAR'), (YB, 'LATER YEAR')")
src = src.replace("(INK, '2024'), ('url(#hatch)', '2025')", "(YA, '2024'), (YB, '2025')")
assert 'hatch' not in src.split('CSS = ')[0].replace("i[style*", ''), 'hatch left'
rep("('Purchased renewable electricity', MK)", "('Purchased renewable electricity', SIG)")
rep("('On-site solar', PAPER)]", "('On-site solar', MK)]")
rep("'#F4F4F2'", "'#FFF4E0'")  # 'no ESRS datapoint' fill: Signal Off-White

# copy: Title Case headlines, British spelling, no terminal punctuation
for a, b in [("'Two-thirds of energy is renewable; what is left is fuel'", "'Two-Thirds of Energy Is Renewable; the Rest Is Fuel'"),
             ("'Scope 2 is zero or 20,800 tonnes, depending on the method'", "'Scope 2 Is Zero or 20,800 Tonnes, Depending on the Method'"),
             ("'Hazardous waste fell 17%, but it is the only waste on record'", "'Hazardous Waste Fell 17%, but It Is the Only Waste on Record'"),
             ("'Outside the plant gate: deliveries and suppliers'", "'Outside the Plant Gate: Deliveries and Suppliers'"),
             ("'Where the 359 datapoints stand'", "'Where the 359 Datapoints Stand'"),
             ("'Each number, and the frameworks it reaches'", "'Each Number and the Frameworks It Reaches'"),
             ("'The 28 risks, placed in ESRS'", "'The 28 Risks, Placed in ESRS'"),
             ("'What an assurer would raise'", "'What an Assurer Would Raise'"),
             ("<h1>Multi-framework map<span>what the data fills.</span></h1>", "<h1>Multi-Framework Map<span>What the Data Fills</span></h1>")]:
    rep(a, b)

# fonts link
src = re.sub(r'<link rel="preconnect".*?rel="stylesheet">', '<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Open+Sans:wght@400;600;700;800&display=swap" rel="stylesheet">', src, count=1, flags=re.S)

HEAD = r'''
:root{color-scheme:light only;--sk-orange:#DF5900;--sk-white:#FFFFFF;--sk-dark:#222222;--sk-offwhite:#FFF4E0;--sk-orange-700:#B14600;--sk-orange-100:#FBE0CC;
--d700:#3A3A3A;--d500:#5C5C5C;--d400:#8B8B8B;--d300:#B7B7B7;--d200:#D6D6D6;--d100:#ECECEC;--ow300:#F2E5C9;
--font-sans:"Trebuchet MS","Open Sans",system-ui,-apple-system,sans-serif;--sh-2:0 6px 16px -8px rgba(34,34,34,.14),0 2px 4px rgba(34,34,34,.04);--sh-3:0 18px 40px -16px rgba(34,34,34,.18),0 4px 8px rgba(34,34,34,.06);--sh-pop:0 24px 60px -24px rgba(34,34,34,.32);
--ease:cubic-bezier(.22,1,.36,1)}
*{box-sizing:border-box}
html,body{margin:0;background:#fff;color:var(--sk-dark);font-family:var(--font-sans);-webkit-font-smoothing:antialiased;text-rendering:optimizeLegibility}
.wrap{max-width:1200px;margin:0 auto;padding:40px 32px 96px;font-size:16px;line-height:1.55}
p{margin:0;color:var(--d700);text-wrap:pretty}
.ov{font-size:12px;line-height:1.3;letter-spacing:.16em;text-transform:uppercase;font-weight:700}
.top{display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap;border-bottom:1px solid var(--sk-dark);padding-bottom:12px;font-size:11px;letter-spacing:.16em;text-transform:uppercase;font-weight:700}
h1{font-size:56px;line-height:1.02;letter-spacing:-.025em;font-weight:700;margin:48px 0 0;text-wrap:balance}h1 span{display:block;color:var(--sk-orange)}
.lead{font-size:18px;line-height:1.55;max-width:820px;margin:24px 0 0;color:var(--d700)}.lead b{font-weight:700;color:var(--sk-dark)}.lead .sig{color:var(--sk-orange);font-weight:800}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(176px,1fr));gap:16px;margin-top:40px}
.stat{background:#fff;border:1px solid var(--d100);border-radius:4px;padding:20px;box-shadow:var(--sh-2);transition:box-shadow 200ms var(--ease)}.stat:hover{box-shadow:var(--sh-3)}
.stat .n{font-size:38px;font-weight:800;letter-spacing:-.03em;color:var(--sk-orange);line-height:1;font-variant-numeric:tabular-nums}
.stat .k{font-size:11px;line-height:1.4;letter-spacing:.1em;font-weight:700;color:var(--d500);margin-top:10px;text-transform:uppercase}
section{margin-top:96px}
.sh{display:flex;align-items:center;gap:12px;border-top:1px solid var(--sk-dark);padding-top:14px}
.tag{font-size:12px;letter-spacing:.16em;font-weight:800;color:var(--sk-orange)}.lbl{font-size:12px;letter-spacing:.16em;text-transform:uppercase;font-weight:700}
h2{font-size:36px;line-height:1.1;letter-spacing:-.025em;font-weight:700;margin:18px 0 10px;max-width:880px;text-wrap:balance}.sub{max-width:780px;margin:0;font-size:16px}
.fig{margin-top:32px;background:#fff;border:1px solid var(--d100);border-radius:4px;padding:24px 28px 28px;box-shadow:var(--sh-2);transition:box-shadow 200ms var(--ease)}.fig:hover{box-shadow:var(--sh-3)}
.ft{font-size:11.5px;line-height:1.4;letter-spacing:.14em;text-transform:uppercase;font-weight:700;color:var(--d500);margin-bottom:16px}
svg{display:block;width:100%;height:auto}svg text{font-family:var(--font-sans);fill:var(--sk-dark);font-variant-numeric:tabular-nums}text.lab{font-size:11.5px;letter-spacing:.03em;font-weight:600}text.num{font-size:11.5px;font-weight:600}text.mut{fill:var(--d500);font-weight:400}
.lg{display:flex;flex-wrap:wrap;gap:6px 20px;font-size:11px;letter-spacing:.08em;text-transform:uppercase;font-weight:700;color:var(--d700);margin:0 0 14px}.lg i{display:inline-block;width:11px;height:11px;margin-right:7px;vertical-align:-1px;border:1px solid var(--d300);border-radius:2px}
.lg span{cursor:default;padding:3px 6px;border-radius:4px;transition:background 200ms var(--ease)}.lg span:hover{background:var(--sk-offwhite)}
.tw{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:13.5px}
th{font-size:10.5px;line-height:1.3;letter-spacing:.12em;text-transform:uppercase;font-weight:700;text-align:left;padding:8px;border-bottom:1px solid var(--sk-dark);vertical-align:bottom;color:var(--sk-dark)}
td{padding:9px 8px;border-bottom:1px solid var(--d100);vertical-align:top}td.id,td.r,.ref{font-variant-numeric:tabular-nums;font-size:12px;font-weight:600}th.r,td.r{text-align:right;white-space:nowrap}th.c,td.c{text-align:center}td.id{white-space:nowrap}
.mx th.c{min-width:46px}.mx tbody tr{transition:background 120ms var(--ease)}.mx tbody tr:hover{background:var(--sk-offwhite)}.dot{display:inline-block;width:11px;height:11px;border-radius:50%;background:var(--sk-dark)}.dot.ring{background:none;border:1.5px solid var(--sk-dark)}.dash{color:var(--d300)}.ref{font-size:9.5px;white-space:nowrap;color:var(--d500)}
.pill{display:inline-flex;align-items:center;border:1px solid var(--d200);border-radius:999px;font-size:10.5px;line-height:1;font-weight:700;letter-spacing:.06em;padding:5px 10px;white-space:nowrap;background:#fff;color:var(--sk-dark)}.pill.inv{background:var(--sk-dark);border-color:var(--sk-dark);color:#fff}
.sw{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:0 0 14px}.swl{font-size:11px;letter-spacing:.14em;font-weight:700;width:64px;color:var(--d500)}
.pillb{font-family:inherit;font-size:11px;line-height:1;font-weight:700;letter-spacing:.08em;border:1px solid var(--d200);border-radius:999px;background:#fff;color:var(--sk-dark);padding:9px 14px;cursor:pointer;transition:all 200ms var(--ease)}
.pillb:hover{border-color:var(--sk-dark)}.pillb.on{background:var(--sk-dark);border-color:var(--sk-dark);color:#fff}.pillb:focus-visible{outline:2px solid rgba(223,89,0,.28);border-color:var(--sk-orange)}
.b{cursor:crosshair;transition:opacity 200ms var(--ease)}.b:hover{opacity:.82}.b.hi{stroke:var(--sk-dark)!important;stroke-width:2!important}.dim .b:not(.lit){opacity:.22}
.tip{position:fixed;z-index:9;pointer-events:none;background:var(--sk-dark);color:#fff;font-size:12px;line-height:1.5;letter-spacing:.02em;padding:10px 13px;max-width:340px;display:none;border-radius:4px;box-shadow:var(--sh-pop)}.tip b{display:block;font-weight:700;border-bottom:1px solid rgba(255,255,255,.28);padding-bottom:5px;margin-bottom:5px;text-transform:uppercase;letter-spacing:.08em;font-size:11px}
.xg{border-top:1px solid var(--sk-dark)}.xr{display:flex;gap:16px;align-items:flex-start;border-bottom:1px solid var(--d100);padding:10px 0}.xl{font-size:11px;line-height:16px;letter-spacing:.12em;font-weight:700;width:78px;flex:none}.xc{display:flex;flex-wrap:wrap;gap:4px}
.dp{width:16px;height:16px;border:1px solid var(--d300);border-radius:2px;cursor:pointer;display:block;transition:transform 120ms var(--ease)}.dp.q{background:#222;border-color:#222}.dp.p{background:#5C5C5C;border-color:#5C5C5C}.dp.i{background:#8B8B8B;border-color:#8B8B8B}.dp.n{background:#D6D6D6;border-color:#D6D6D6}.dp.x{background:#fff}
.dp:hover{transform:scale(1.18)}.dp:hover,.dp.sel{outline:2px solid var(--sk-orange);outline-offset:1px}.dp.off{opacity:.12}
.xcount{font-size:11px;letter-spacing:.1em;font-weight:700;color:var(--d500);margin:2px 0 14px;text-transform:uppercase}
.xd{background:var(--sk-offwhite);border:1px solid var(--ow300);border-radius:4px;margin-top:18px;padding:20px 24px;min-height:72px}.xd h4{font-size:20px;line-height:1.25;letter-spacing:-.01em;font-weight:600;margin:10px 0 10px;text-transform:none}
.xd table{margin-top:10px}.xd td,.xd th{border-color:var(--ow300)}.xd .fw{display:flex;flex-wrap:wrap;gap:6px;margin-top:14px}
.foot{display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap;margin-top:96px;border-top:1px solid var(--sk-dark);padding-top:14px;font-size:11px;line-height:1.5;letter-spacing:.1em;font-weight:700;text-transform:uppercase;color:var(--d500)}
.pe{pointer-events:none}
@media (prefers-reduced-motion:no-preference){
.js section .bx{transform-box:fill-box;transform-origin:left center;transform:scaleX(0)}.js section .by{transform-box:fill-box;transform-origin:center bottom;transform:scaleY(0)}
.js section.in .bx,.js section.in .by{transform:none;transition:transform 640ms var(--ease)}.js section .fade{opacity:0}.js section.in .fade{opacity:1;transition:opacity 320ms var(--ease) 480ms}
.js section .sh,.js section h2,.js section .sub,.js section .fig{opacity:0;transform:translateY(14px)}
.js section.in .sh,.js section.in h2,.js section.in .sub,.js section.in .fig{opacity:1;transform:none;transition:opacity 320ms var(--ease),transform 320ms var(--ease),box-shadow 200ms var(--ease)}
.js section.in h2{transition-delay:60ms}.js section.in .sub{transition-delay:120ms}.js section.in .fig{transition-delay:180ms}
.js .dp{opacity:0}.js section.in .dp{opacity:1;transition:opacity 200ms var(--ease),transform 120ms var(--ease);transition-delay:calc(var(--d)*3ms),0ms}.js section.in .dp.off{opacity:.12}}
@media (max-width:720px){h1{font-size:40px}h2{font-size:28px}.wrap{padding:28px 18px 64px}.fig{padding:18px 14px}}
'''
# swap the page <style> block: drop the old head CSS and the old CSS string
src = re.sub(r"\nCSS = '.*?'\n(?=JS = )", "\nCSS = ''\n", src, count=1, flags=re.S)
i = src.index("<style>\n:root{{"); j = src.index("'''+CSS+f'''</style>")
src = src[:i] + "<style>'''+HEAD+'''" + src[j:]
src = src.replace("\npage = f'''", "\nHEAD = " + repr(HEAD) + "\npage = f'''", 1)
# JS tweak: the legend hover keeps working; count-up and reveal unchanged
rep('<meta name="color-scheme" content="light only">', '<meta name="color-scheme" content="light only">')
rep('<span>03 DEC 2026</span>', '<span>3 December 2026</span>')
rep('<div class="top"><span>', '<div class="top ov"><span>')
tmp = os.path.join(os.path.dirname(__file__), '_build_snowkap_tmp.py'); open(tmp, 'w', encoding='utf-8').write(src)
import shutil; shutil.copy(tmp, os.path.join(os.path.dirname(__file__), 'build_snowkap.py')); os.remove(tmp)
