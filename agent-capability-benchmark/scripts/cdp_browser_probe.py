# cdp_browser_probe.py — worked-example prototype: CDP end-state assert (fixes D1)
# From the OWACT OpenClaw-Windows session. Reuse the pattern for any browser task.
# pip install playwright && playwright install chromium
from playwright.sync_api import sync_playwright

def run():
    query = "OpenClaw Windows"
    with sync_playwright() as p:
        # Attach to an already-launched controlled browser (--remote-debugging-port=9222),
        # or launch locally:
        browser = p.chromium.launch(headless=False,
                                    args=["--remote-debugging-port=9222"])
        page = browser.new_page()
        page.goto(f"https://www.bing.com/search?q={query}", wait_until="load")
        # D1 strict bar: wait for result nodes, assert final URL + nonempty content
        page.wait_for_selector("h2, h3, li.b_algo", timeout=10000)
        final_url = page.url
        titles = page.eval_on_selector_all(
            "h2, h3, li.b_algo h2",
            "els => els.slice(0,5).map(e => e.innerText.trim()).filter(Boolean)")
        result = {
            "final_url": final_url,
            "url_hit": ("bing.com/search" in final_url and "OpenClaw" in final_url),
            "content_count": len(titles),
            "content_nonempty": len(titles) > 0,
            "d1_pass": ("bing.com/search" in final_url) and (len(titles) > 0),
        }
        with open("d1_cdp_result.json", "w", encoding="utf-8") as f:
            import json; json.dump(result, f, ensure_ascii=False, indent=2)
        print("D1 pass =", result["d1_pass"], "| final_url =", final_url)
        browser.close()

if __name__ == "__main__":
    run()
