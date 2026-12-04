import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await (await b.new_context(viewport={'width':1360,'height':900})).new_page(); errs=[]
        pg.on('console', lambda m: errs.append(m.text) if m.type in ('error','warning') else None); pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('file:///home/claude/work/DICV_dashboard_Snowkap.html'); await pg.wait_for_timeout(1000)
        await pg.evaluate("document.querySelectorAll('.card,.kpi').forEach(e=>e.classList.add('in'))"); await pg.add_style_tag(content='.bar{position:static!important}')
        await pg.click('.tabs[data-for=mt] button[data-t=gh]'); await pg.wait_for_timeout(300); await pg.locator('#metrics').screenshot(path='z_gh.png')
        await pg.click('.btn.pri[data-kb=method]'); await pg.wait_for_timeout(500)
        await pg.screenshot(path='z_kb.png')
        await pg.click('#kb .tabs button >> nth=2'); await pg.wait_for_timeout(300); await pg.screenshot(path='z_kb_src.png')
        # sow table roll
        await pg.click('#kbx'); await pg.click('#sow summary'); await pg.wait_for_timeout(300); await pg.locator('#sow').screenshot(path='z_sow.png')
        print(errs); await b.close()
asyncio.run(main())
