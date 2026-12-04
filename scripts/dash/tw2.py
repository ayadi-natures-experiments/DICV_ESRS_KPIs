import asyncio, csv, io
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={'width':1360,'height':900}, accept_downloads=True)
        pg = await ctx.new_page(); errs=[]
        pg.on('console', lambda m: errs.append(m.text) if m.type in ('error','warning') else None)
        pg.on('pageerror', lambda e: errs.append('PAGEERR '+str(e)))
        await pg.goto('file:///home/claude/work/DICV_dashboard_Snowkap.html'); await pg.wait_for_timeout(1200)
        await pg.evaluate("document.querySelectorAll('.card,.kpi').forEach(e=>e.classList.add('in'))")
        await pg.add_style_tag(content='.bar{position:static!important}')
        # section 03
        await pg.click('#xnw button[data-k="1"]'); await pg.wait_for_timeout(300)
        print('xn:', await pg.inner_text('#xn'))
        ids = await pg.evaluate("[...document.querySelectorAll('.dp:not(.off)')].map(d=>X[+d.dataset.i].id)") if False else None
        await pg.click('.dp:not(.off) >> nth=0'); await pg.wait_for_timeout(200)
        await pg.locator('#datapoints').screenshot(path='x_03.png')
        print('detail:', (await pg.inner_text('#xd'))[:400].replace('\n',' | '))
        # section 04 tabs
        for t in ('en','gh','ws','wa'):
            await pg.click(f'.tabs[data-for=mt] button[data-t={t}]'); await pg.wait_for_timeout(400)
            await pg.locator('#metrics').screenshot(path=f'x_04_{t}.png')
        print('tab ids ws:', await pg.get_attribute('#mt .tp[data-p=ws]','data-ids'))
        await pg.click('.seg button[data-k=fy]'); await pg.wait_for_timeout(300)
        await pg.click('.tabs[data-for=mt] button[data-t=wa]'); await pg.locator('#metrics').screenshot(path='x_04_wa_fy.png')
        await pg.click('.seg button[data-k=cy]')
        async with pg.expect_download() as d: await pg.click('#mt .tp.on [data-dl=ledger]')
        dd = await d.value; t = open(await dd.path(), encoding='utf-8-sig').read(); print('water csv', dd.suggested_filename, len(list(csv.reader(io.StringIO(t))))-1)
        print('errors:', errs); await b.close()
asyncio.run(main())
