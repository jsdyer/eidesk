# EI Desk

Look up regional EI regular benefit hours and weeks, compare two regions and follow historical unemployment rates used by the EI program.

<!-- coolcode:guide -->
Find the EI economic region for your address using the official postal-code lookup, then compare hours and benefit weeks for the stated effective period. The historical view follows program unemployment rates from 2024 onward. Service Canada determines actual eligibility and entitlement, including the effect of insurable hours and previous violations. Under Related reading, open the EI payment and decision standard in Service Promise to see national performance separately from the regional rules.
<!-- /coolcode:guide -->

## Sources and definitions

These figures apply to EI regular benefits for the effective period shown. The hours column is the standard regional entrance requirement. A past violation may increase the requirement. Actual eligibility and weeks payable depend on your claim, insurable employment and other conditions. Service Canada determines entitlement.

The archive lists the rates used by EI, including any temporary adjustments. It does not provide historical benefit weeks or hours. Territories and Prince Edward Island have separate EI regions for their capitals. A postal code is sent only if you choose to enter it on the official government site.

- [Service Canada · find your EI region by postal code](https://srv129.services.gc.ca/ei_regions/eng/postalcode_search.aspx)
- [Service Canada · effective-period table](https://srv129.services.gc.ca/ei_regions/eng/rates_cur.aspx)
- [Service Canada · official rate archive](https://srv129.services.gc.ca/ei_regions/eng/rates_hist.aspx)
- [Canada.ca · regular benefit eligibility](https://www.canada.ca/en/services/benefits/ei/ei-regular-benefit/eligibility.html)
- [Government of Canada · reproduction terms](https://www.canada.ca/en/transparency/terms.html)

## Expand or customize

Edit `config.json` to add a comparison under `presets`. Pick two area IDs from the matching checked-in `web/data/<group>.json`, the zero-based metric index from the group's configuration, and a unique URL slug. The interactive selectors use every available geography and observation period irrespective of the saved comparisons.

Run `python3 scripts/refresh.py` to collect the official sources without an API key. A weekly GitHub Actions workflow also collects and validates the data. Run **Refresh EI Desk** manually under Actions for an extra collection. The collector stages a snapshot only after all the tables pass validation. The guard renews the allowlisted refresh schedule. `checked_at` records collection time. Effective and survey dates come from the individual tables.

Run `node --test tests/*.test.mjs`, `python3 -m unittest discover -s tests -v` and `python3 scripts/build.py`. Serve the offline-built site with `python3 -m http.server --directory dist 8000`. For the phone-width browser test, install `tests/browser-requirements.txt` and Playwright Chromium, then run `python3 tests/browser_smoke.py`. Push to main to publish the validated site with GitHub Pages. Each curated result has a stable canonical URL and a sitemap entry.

All region selections stay in the browser and can be shared through the URL. The pages include CoolCode's standard visit counter. Official-source links open external sites.

The official archive supplies rates only. EI Desk preserves collected characteristics across effective periods without deriving historical hours or weeks. Change `archive_start` to import another year after checking regional boundary and column compatibility.
