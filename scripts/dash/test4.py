import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await (await b.new_context(viewport={'width':390,'height':844})).new_page()
        await pg.goto('file:///home/claude/work/dash_test.html'); await pg.wait_for_timeout(700)
        r = await pg.evaluate("""()=>{const out=[];for(const e of document.querySelectorAll('body *')){if(e.closest('svg,.tw,.tabs,.nav,.xc,.drawer'))continue;const r=e.getBoundingClientRect();if(r.width>0&&r.right>395&&getComputedStyle(e).display!=='none')out.push([e.tagName,e.className&&e.className.baseVal===undefined?e.className:'',Math.round(r.left),Math.round(r.right)])}return out.slice(0,14)}""")
        for x in r: print(x)
        await b.close()
asyncio.run(main())
