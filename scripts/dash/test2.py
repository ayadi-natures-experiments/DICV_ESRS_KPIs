import asyncio, csv, io
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={'width':1360,'height':900}, accept_downloads=True)
        pg = await ctx.new_page(); errs=[]
        pg.on('console', lambda m: errs.append(m.text) if m.type in ('error','warning') else None)
        pg.on('pageerror', lambda e: errs.append('PAGEERR '+str(e)))
        await pg.goto('file:///home/claude/work/DICV_dashboard_Snowkap.html'); await pg.wait_for_timeout(900)
        await pg.evaluate("document.querySelector('.tabs[data-for=mt]').closest('details').open=true");
        txt = lambda sel: pg.inner_text(sel)
        print('cy kpi:', (await pg.locator('.kts:visible .kt').nth(1).inner_text()).replace('\n',' | '))
        await pg.click('.seg button[data-k=fy]'); await pg.wait_for_timeout(500)
        print('fy kpi:', (await pg.locator('.kts:visible .kt').nth(1).inner_text()).replace('\n',' | '))
        print('fy waste kpi:', (await pg.locator('.kts:visible .kt').nth(5).inner_text()).replace('\n',' | '))
        print('kpi opacity', await pg.evaluate("getComputedStyle(document.querySelectorAll('.kts')[1].querySelector('.kt')).opacity"))
        await pg.evaluate("document.getElementById('metrics').scrollIntoView()"); await pg.wait_for_timeout(600)
        print('fy insight:', await txt('#mt .tp.on .tip2'))
        await pg.screenshot(path='t_fy.png')
        await pg.click('.seg button[data-k=cy]')
        # tabs
        for t in ('gh','ws','s3'):
            await pg.click(f'.tabs[data-for=mt] button[data-t={t}]'); await pg.wait_for_timeout(500)
            await pg.screenshot(path=f't_tab_{t}.png')
        async def dl(sel):
            async with pg.expect_download() as d: await pg.click(sel)
            dd = await d.value; path = await dd.path(); t = open(path,encoding='utf-8-sig').read(); rows = list(csv.reader(io.StringIO(t)))
            return dd.suggested_filename, len(rows)-1, len(rows[0])
        print('scope3 csv', await dl('#mt .tp.on [data-dl=ledger]'))
        await pg.click('.tabs[data-for=mt] button[data-t=en]'); print('energy csv', await dl('#mt .tp.on [data-dl=ledger]'))
        # explorer filters
        await pg.evaluate("document.getElementById('datapoints').scrollIntoView()"); await pg.wait_for_timeout(600)
        print('all shown', await txt('#xn'))
        await pg.click('#xst button[data-k=q]'); print(await txt('#xn'))
        print('shown csv', await dl('[data-dl=filled][data-filter=shown]'))
        await pg.click('#xst button[data-k=""]'); await pg.click('#xmt button[data-k=r]'); print(await txt('#xn'))
        print('shown csv review', await dl('[data-dl=filled][data-filter=shown]'))
        await pg.click('#xmt button[data-k=""]'); print('all csv', await dl('.ca [data-dl=filled]:not([data-filter])'))
        await pg.locator('.dp').nth(5).click(); print('pinned', (await txt('#xd')).split('\n')[0:3])
        # gap click
        await pg.evaluate("document.getElementById('overview-c').scrollIntoView()"); await pg.wait_for_timeout(500)
        await pg.screenshot(path='t_overview.png')
        await pg.click('summary:has-text("Largest ESRS gaps and open decisions")'); await pg.wait_for_timeout(250); await pg.locator('.gap[data-id]').first.click(); await pg.wait_for_timeout(700); print('gap pinned', (await txt('#xd')).split('\n')[0])
        # frameworks
        await pg.evaluate("document.getElementById('frameworks').scrollIntoView()"); await pg.wait_for_timeout(500)
        d = pg.locator('.fwd').nth(1); await d.locator('summary').click(); await pg.wait_for_timeout(300)
        print('gri rows visible', await d.locator('tbody tr:visible').count(), 'of', await d.locator('tbody tr').count())
        await d.locator('.fwall').click(); print('after all', await d.locator('tbody tr:visible').count())
        print('gri csv', await dl('.fwd:nth-of-type(2) [data-dl=fwidx]') if False else await dl('.fwd >> nth=1 >> [data-dl=fwidx]'))
        await d.scroll_into_view_if_needed(); await pg.screenshot(path='t_fw_open.png')
        await pg.locator('.more > summary').click(); await pg.click('#fxf button[data-k="4"]'); print(await txt('#fxc'))
        await pg.locator('#fxt').scroll_into_view_if_needed(); await pg.screenshot(path='t_fx.png')
        # risks
        await pg.evaluate("document.getElementById('risks').scrollIntoView()"); await pg.wait_for_timeout(600)
        await pg.click('#rkf button[data-k=S]'); print('risks S csv', await dl('#risks [data-dl=risks]'))
        await pg.click('#rkf button[data-k=""]'); await pg.locator('.rb').nth(3).click(); await pg.wait_for_timeout(200)
        print('risk detail', (await txt('#rkd')).split('\n')[:2]); await pg.screenshot(path='t_risks.png')
        # dq
        await pg.evaluate("document.getElementById('quality').scrollIntoView()"); await pg.wait_for_timeout(500); await pg.click('#quality .foldh h2'); await pg.wait_for_timeout(300)
        await pg.click('#sevf button[data-sev=High]'); print('high visible', await pg.locator('.dq:visible').count())
        await pg.click('#sevf button[data-sev=""]'); await pg.click('#dqall'); await pg.wait_for_timeout(200); await pg.screenshot(path='t_dq.png')
        print('flags csv', await dl('#quality [data-dl=flags]'))
        # drawer
        await pg.evaluate("window.scrollTo(0,0)"); await pg.click('header [data-kb=method]'); await pg.wait_for_timeout(500); await pg.screenshot(path='t_kb1.png')
        for t in ('defs','src','dls','chk'):
            await pg.click(f'#kb .tabs button[data-t={t}]'); await pg.wait_for_timeout(250); await pg.screenshot(path=f't_kb_{t}.png')
        await pg.click('#kb .tabs button[data-t=dls]'); print('drawer dl', await dl('#kb .tp.on [data-dl=gaps]'))
        await pg.keyboard.press('Escape'); await pg.wait_for_timeout(400)
        await pg.click('#dlbtn'); await pg.wait_for_timeout(200); await pg.screenshot(path='t_menu.png',clip={'x':700,'y':0,'width':660,'height':520})
        print('menu dl', await dl('#dlpop [data-dl=cov]'))
        print('errs', errs)
        await b.close()
asyncio.run(main())
