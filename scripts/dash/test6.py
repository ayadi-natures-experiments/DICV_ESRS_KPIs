import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await (await b.new_context(viewport={'width':1360,'height':900})).new_page(); errs=[]
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('file:///home/claude/work/DICV_dashboard_Snowkap.html'); await pg.wait_for_timeout(700)
        await pg.evaluate("document.querySelector('.tabs[data-for=mt]').closest('details').open=true");
        vis=lambda s: pg.evaluate(f"(()=>{{const e=document.querySelector('{s}');return e.offsetHeight>0}})()")
        for id_ in ('quality','decisions'):
            print(id_,'shut body visible:',await vis(f'#{id_}-b'))
            await pg.evaluate(f"document.getElementById('{id_}').scrollIntoView()"); await pg.click(f'#{id_} .foldh h2'); await pg.wait_for_timeout(350)
            print(id_,'open body visible:',await vis(f'#{id_}-b'), await pg.get_attribute(f'#{id_} .foldh','aria-expanded'))
            await pg.screenshot(path=f'/tmp/f_{id_}.png')
            await pg.click(f'#{id_} .foldh h2'); await pg.wait_for_timeout(200); print(id_,'closed again:',not await vis(f'#{id_}-b'))
        await pg.click('.nav a[href="#decisions"]'); await pg.wait_for_timeout(500); print('nav opens decisions:',await vis('#decisions-b'))
        print('errs',errs); await b.close()
asyncio.run(main())
