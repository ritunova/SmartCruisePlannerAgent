from playwright.sync_api import sync_playwright
import time

def run():
    """
    Scrapes Celebrity Cruises Miami departure search results.
    Extracts: Cruise Ship Name & Cruise Ports from each listing.

    Key fixes over previous versions:
    - Disables Playwright's automation fingerprints (anti-bot evasion)
    - Uses a fixed sleep instead of networkidle (the site polls indefinitely)
    - Saves a screenshot + page HTML dump for debugging if no cards are found
    """
    with sync_playwright() as p:

        # ── 1. Launch browser with anti-detection flags ────────────────────────
        browser = p.chromium.launch(
            headless=False,
            args=[
                "--disable-blink-features=AutomationControlled",
                "--no-sandbox",
            ],
        )
        context = browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/125.0.0.0 Safari/537.36"
            ),
            viewport={"width": 1280, "height": 900},
        )

        # Mask navigator.webdriver so the site thinks it's a real user
        context.add_init_script(
            "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
        )

        page = context.new_page()

        # ── 2. Navigate to Celebrity Cruises Miami search results ──────────────
        print("Navigating to Celebrity Cruises Seattle search page...")
        page.goto(
            "https://www.celebritycruises.com/cruises?search=departurePort:SEA&country=USA",
            wait_until="load",        # Only wait for the HTML to load (not full SPA render)
            timeout=60_000,
        )
        print("Page HTML loaded. Waiting for React app to render cruise cards...")

        # ── 3. Dismiss cookie consent banner ───────────────────────────────────
        try:
            accept_btn = page.locator("button#onetrust-accept-btn-handler")
            accept_btn.wait_for(state="visible", timeout=7_000)
            accept_btn.click()
            print("Cookie banner dismissed.")
        except Exception:
            pass

        # ── 4. Fixed wait for SPA rendering ───────────────────────────────────
        # Celebrity Cruises keeps long-polling (analytics, pricing) so networkidle
        # never fires. We simply sleep to give the React app time to render results.
        WAIT_SECS = 20
        print(f"Sleeping {WAIT_SECS}s for cruise cards to render...")
        time.sleep(WAIT_SECS)

        # ── 5. Dump the page HTML to discover the real selectors ───────────────
        html = page.content()

        # Save HTML to disk for offline inspection
        with open("page_dump.html", "w", encoding="utf-8") as f:
            f.write(html)
        print("Page HTML saved to page_dump.html for inspection.")

        # Take a screenshot so we can see what the page looks like
        page.screenshot(path="screenshot.png", full_page=False)
        print("Screenshot saved to screenshot.png.")

        # ── 6. Detect which selector actually works ────────────────────────────
        # Try multiple selector strategies in order of preference
        selector_candidates = [
            '[class*="CruiseCardShipName"]',   # styled-components class fragment
            '[class*="CruiseLine"]',            # alternate class fragment
            'h3[class*="Ship"]',                # h3 with "Ship" in class
            'h3',                               # all h3s (broadest fallback)
        ]

        found_selector = None
        for sel in selector_candidates:
            count = page.locator(sel).count()
            print(f"  Selector '{sel}' found {count} elements")
            if count > 0 and found_selector is None:
                found_selector = sel

        if found_selector is None:
            print("\nNo cruise card elements found. Page content may be blocked.")
            print("Check screenshot.png and page_dump.html for details.")
            browser.close()
            return

        print(f"\nUsing selector: '{found_selector}'")


        # ── 7. Extract Ship Names and Cruise Ports ─────────────────────────────
        cruises = page.evaluate("""(selector) => {
            const results = [];

            // Find all ship-name headings
            const headings = Array.from(document.querySelectorAll(selector));

            // Filter h3s down to only those containing "CELEBRITY" (if using broad 'h3')
            const shipHeadings = headings.filter(el => {
                const t = el.textContent.trim().toUpperCase();
                return t.includes('CELEBRITY') || selector !== 'h3';
            });

            shipHeadings.forEach(heading => {
                const shipName = heading.textContent.trim();

                // Walk UP the DOM to find the cruise card container,
                // then search DOWN for the ports paragraph
                let card = heading.parentElement;
                let portsText = 'N/A';

                for (let depth = 0; depth < 20; depth++) {
                    if (!card) break;

                    const descendants = Array.from(card.querySelectorAll('*'));

                    // The "Cruise Ports:" line — must be longer than 25 chars
                    // to avoid matching nav link "Cruise Ports (+300)"
                    const portsEl = descendants.find(el => {
                        const t = el.textContent.trim();
                        return /^cruise ports[:\\s]/i.test(t) && t.length > 25;
                    });

                    if (portsEl) {
                        portsText = portsEl.textContent
                            .trim()
                            .replace(/^cruise ports[:\\s]*/i, '')
                            .trim();
                        break;
                    }
                    card = card.parentElement;
                }

                results.push({ ship: shipName, ports: portsText });
            });

            return results;
        }""", found_selector)

        # ── 8. Print results ───────────────────────────────────────────────────
        if not cruises:
            print("\nExtraction returned 0 results — check page_dump.html for the actual DOM structure.")
        else:
            print(f"\nFound {len(cruises)} cruise listing(s).\n")
            print("=" * 65)
            for i, cruise in enumerate(cruises, start=1):
                print(f"Cruise #{i}")
                print(f"  Ship Name   : {cruise['ship']}")
                print(f"  Cruise Ports: {cruise['ports']}")
                print("-" * 65)

        # ── 9. Close browser ───────────────────────────────────────────────────
        browser.close()
        print("\nDone.")


if __name__ == "__main__":
    run()
