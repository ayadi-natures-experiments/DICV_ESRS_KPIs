import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await (await b.new_context(viewport={'width':1360,'height':1000})).new_page(); errs=[]
        pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('console', lambda m: errs.append(m.text) if m.type=='error' else None)
        await pg.goto('file:///home/claude/work/DICV_dashboard_Snowkap.html'); await pg.wait_for_timeout(800)
        await pg.evaluate("document.getElementById('famsw').scrollIntoView({block:'center'})"); await pg.wait_for_timeout(800)
        await pg.screenshot(path='/tmp/b_chart.png')
        await pg.click('#famsw .pillb[data-s="2"]'); await pg.hover('#famchart .fh[data-mi="14"]'); await pg.wait_for_timeout(300)
        await pg.screenshot(path='/tmp/b_chart2.png')
        await pg.evaluate("document.getElementById('metrics').scrollIntoView()"); await pg.wait_for_timeout(600)
        await pg.click('.tabs[data-for="mt"] button[data-t="nw"]'); await pg.wait_for_timeout(700)
        await pg.evaluate("document.querySelector('#mt .tp.on').scrollIntoView({block:'start'})"); await pg.wait_for_timeout(500)
        await pg.screenshot(path='/tmp/b_nw.png')
        print('errs',errs); await b.close()
asyncio.run(main())
