import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await (await b.new_context(viewport={'width':1360,'height':1000})).new_page()
        await pg.goto('file:///home/claude/work/DICV_dashboard_Snowkap.html'); await pg.wait_for_timeout(700)
        await pg.evaluate("document.getElementById('materiality').scrollIntoView()"); await pg.wait_for_timeout(900)
        await pg.screenshot(path='/tmp/m_a.png')
        await pg.evaluate("window.scrollBy(0,900)"); await pg.wait_for_timeout(700); await pg.screenshot(path='/tmp/m_b.png')
        await b.close()
asyncio.run(main())
