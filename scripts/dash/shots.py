import asyncio, sys
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await (await b.new_context(viewport={'width':1360,'height':900})).new_page(); errs=[]
        pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('console', lambda m: errs.append(m.text) if m.type=='error' else None)
        await pg.goto('file:///home/claude/work/DICV_dashboard_Snowkap.html'); await pg.wait_for_timeout(900)
        await pg.screenshot(path='s_top.png')
        for i in ('materiality','datapoints','metrics','frameworks','risks'):
            await pg.evaluate(f"document.getElementById('{i}').scrollIntoView()"); await pg.wait_for_timeout(700); await pg.screenshot(path=f's_{i}.png')
        print('errs',errs); await b.close()
asyncio.run(main())
