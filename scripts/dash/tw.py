import asyncio, csv, io, sys
from playwright.async_api import async_playwright
SRC = sys.argv[1] if len(sys.argv) > 1 else 'file:///home/claude/work/DICV_dashboard_Snowkap.html'
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={'width':1360,'height':900}, accept_downloads=True)
        pg = await ctx.new_page(); errs=[]
        pg.on('console', lambda m: errs.append(m.text) if m.type in ('error','warning') else None)
        pg.on('pageerror', lambda e: errs.append('PAGEERR '+str(e)))
        await pg.goto(SRC); await pg.wait_for_timeout(1200)
        await pg.evaluate("document.querySelectorAll('.card,.kpi').forEach(e=>e.classList.add('in'))")
        await pg.locator('#overview').screenshot(path='w_top.png')
        print('kpis:', [ (await pg.locator('.kpis:visible .kpi').nth(i).inner_text()).replace('\n',' | ')[:150] for i in (0,5)])
        await pg.locator('#metrics').scroll_into_view_if_needed(); await pg.wait_for_timeout(500)
        await pg.add_style_tag(content='.bar{position:static!important}'); await pg.locator('#metrics').screenshot(path='w_ww.png')
        print('ww kpis:', await pg.locator('.kpis:visible .kpi').count())
        await pg.locator('#overview-c').scroll_into_view_if_needed()
        await pg.locator('#overview-c').screenshot(path='w_ov.png')
        # group view
        await pg.click('#bmsw button[data-m=dt]'); await pg.wait_for_timeout(400)
        await pg.locator('#bmwrap').screenshot(path='w_bm_dt.png')
        await pg.click('.seg button[data-k=fy]'); await pg.wait_for_timeout(500)
        await pg.locator('#metrics').screenshot(path='w_ww_fy.png')
        print('fy ww kpi:', [(await pg.locator('.kpis:visible .kpi').nth(i).inner_text()).replace('\n',' | ')[:120] for i in range(6)])
        await pg.click('.seg button[data-k=cy]')
        async with pg.expect_download() as d: await pg.click('[data-dl=wwdata] >> nth=0')
        dd = await d.value; t = open(await dd.path(), encoding='utf-8-sig').read(); print('wwdata csv', dd.suggested_filename, len(list(csv.reader(io.StringIO(t))))-1)
        print('errors:', errs)
        await b.close()
asyncio.run(main())
