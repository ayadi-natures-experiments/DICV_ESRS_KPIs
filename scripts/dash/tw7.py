import asyncio, sys
from playwright.async_api import async_playwright
SRC = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/work/dash_test.html'
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={'width':1360,'height':900}, accept_downloads=True)
        pg = await ctx.new_page(); errs=[]
        pg.on('console', lambda m: errs.append(m.text) if m.type in ('error','warning') else None)
        pg.on('pageerror', lambda e: errs.append('PAGEERR '+str(e)))
        await pg.goto('file://'+SRC); await pg.wait_for_timeout(1200)
        await pg.evaluate("document.querySelectorAll('.card,.kpi').forEach(e=>e.classList.add('in'))")
        await pg.add_style_tag(content='.bar{position:static!important}')
        await pg.screenshot(path='y_top.png')
        await pg.locator('#kpis').screenshot(path='y_kpis.png')
        await pg.locator('#sow').screenshot(path='y_sow.png')
        await pg.click('.tabs[data-for=mt] button[data-t=ws]'); await pg.wait_for_timeout(300)
        await pg.locator('#metrics').screenshot(path='y_ws2025.png')
        await pg.click('.tp[data-p=ws] [data-yr="2024"]'); await pg.click('.tp[data-p=ws] [data-bd="mech"]'); await pg.wait_for_timeout(200)
        await pg.locator('#metrics').screenshot(path='y_ws2024mech.png')
        await pg.click('.tabs[data-for=mt] button[data-t=wa]'); await pg.click('.tp[data-p=wa] [data-yr="2026"]'); await pg.wait_for_timeout(200)
        await pg.locator('#metrics').screenshot(path='y_wa2026.png')
        await pg.click('.tabs[data-for=mt] button[data-t=sg]'); await pg.wait_for_timeout(200)
        await pg.locator('#metrics').screenshot(path='y_sg.png')
        await pg.click('.tabs[data-for=mt] button[data-t=en]'); await pg.wait_for_timeout(200)
        await pg.locator('#metrics').screenshot(path='y_en.png')
        print('visible yv ws:', await pg.evaluate("[...document.querySelectorAll('.tp[data-p=ws] .yv')].filter(e=>e.offsetParent).length"))
        print('errors:', errs); await b.close()
asyncio.run(main())
