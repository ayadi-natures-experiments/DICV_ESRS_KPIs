import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await (await b.new_context(viewport={'width':390,'height':844})).new_page(); errs=[]
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('file:///home/claude/work/DICV_dashboard_Snowkap.html'); await pg.wait_for_timeout(900)
        await pg.evaluate("document.querySelector('.tabs[data-for=mt]').closest('details').open=true");
        print('scrollW', await pg.evaluate("document.documentElement.scrollWidth"), 'clientW', await pg.evaluate("document.documentElement.clientWidth"))
        wide = await pg.evaluate("[...document.querySelectorAll('main *')].filter(e=>e.getBoundingClientRect().right>392 && !e.closest('.tw,.tabs,.nav,.xc')).slice(0,6).map(e=>e.tagName+'.'+e.className)")
        print('overflowers', wide)
        await pg.screenshot(path='n_top.png')
        await pg.evaluate("document.getElementById('metrics').scrollIntoView()"); await pg.wait_for_timeout(600); await pg.screenshot(path='n_metrics.png')
        await pg.click('header [data-kb=method]'); await pg.wait_for_timeout(500); await pg.screenshot(path='n_kb.png')
        print(errs); await b.close()
asyncio.run(main())
