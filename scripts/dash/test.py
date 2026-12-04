import asyncio, sys, json
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={'width':1360,'height':900}, accept_downloads=True)
        pg = await ctx.new_page(); errs=[]
        pg.on('console', lambda m: errs.append(m.text) if m.type in ('error','warning') else None)
        pg.on('pageerror', lambda e: errs.append('PAGEERR '+str(e)))
        await pg.goto('file:///home/claude/work/dash_test.html'); await pg.wait_for_timeout(1200)
        await pg.screenshot(path='t_top.png')
        for i in ('datapoints','metrics','frameworks','risks','quality','decisions'):
            await pg.evaluate(f"document.getElementById('{i}').scrollIntoView()"); await pg.wait_for_timeout(700)
            await pg.screenshot(path=f't_{i}.png')
        print('dps',await pg.locator('.dp').count(),'kpis',await pg.locator('.kpis:visible .kpi').count())
        print('errs',errs)
        await b.close()
asyncio.run(main())
