import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await (await b.new_context(viewport={'width':1360,'height':900},accept_downloads=True)).new_page(); errs=[]
        pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('console', lambda m: errs.append(m.text) if m.type=='error' else None)
        await pg.goto('file:///home/claude/work/DICV_dashboard_Snowkap.html'); await pg.wait_for_timeout(800)
        await pg.evaluate("document.querySelector('.tabs[data-for=mt]').closest('details').open=true");
        await pg.evaluate("document.getElementById('materiality').scrollIntoView()"); await pg.wait_for_timeout(700); await pg.screenshot(path='m_mat.png')
        async with pg.expect_download() as d: await pg.click('[data-dl=mat] >> nth=0') if False else await pg.click('#materiality [data-dl=mat]')
        print('mat csv', (await d.value).suggested_filename)
        await pg.evaluate("document.getElementById('frameworks').scrollIntoView()"); await pg.wait_for_timeout(500)
        await pg.hover('.fwd >> nth=1 >> .nm'); await pg.wait_for_timeout(200); print('tip1', (await pg.inner_text('#tip')).replace('\n',' | '))
        await pg.screenshot(path='m_fw.png')
        await pg.locator('.more > summary').click(); await pg.hover('#fxt th[data-c="6"]'); print('tip2',(await pg.inner_text('#tip')).replace('\n',' | '))
        await pg.hover('#fxf button[data-k="8"]'); print('tip3',(await pg.inner_text('#tip')).replace('\n',' | '))
        await pg.evaluate("document.getElementById('datapoints').scrollIntoView()"); await pg.hover('#xfw button[data-k="7"]'); print('tip4',(await pg.inner_text('#tip')).replace('\n',' | '))
        await pg.locator('.dp').nth(1).click(); await pg.locator('.dp').first.click()
        await pg.locator('.dp.q').first.click(); await pg.hover('#xd .pill.ft >> nth=0'); print('tip5',(await pg.inner_text('#tip')).replace('\n',' | '))
        print(errs); await b.close()
asyncio.run(main())
