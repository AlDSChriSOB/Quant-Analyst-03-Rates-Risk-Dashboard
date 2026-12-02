# A03 · Rates Risk Dashboard

**Desk decision:** locate key maturity exposures and compare the linear approximation with a complete cash-flow reprice under a parallel shift, a steepener and a flattener. The U.S. Treasury par yields are real. The bonds and scenario shapes are explicitly fictional.

- Run `python run.py`, open `index.html`, download `scenarios.csv`, and inspect `positions.csv` and `curve_and_key_rate.csv`. All calculations use Python 3.10+ standard library.
- `python run.py --refresh` replays the official public Treasury archive or `--source PATH` reuses a local copy. Official observation date 31 December 2024, not current rates.
- Convert percent to decimal, interpolate par coupons linearly to each half-year, and solve the semiannual par pricing recursion. Discount dated-to-period cash flows. Signed notionals distinguish long and short. Report clean stylised cash flows with no accrued interest.
- DV01 is half the difference between PV at −1 bp and +1 bp. Single-node bumps are propagated through par interpolation before rebuilding the discount factors. Compare summed key-rate DV01 with parallel DV01 and nonlinear P&L with linear key-rate predictions.
- These are not traded instruments or executable prices. This is not a licensed model, trade instruction, commercial valuation or investment recommendation.
- `python -m unittest -v` verifies par repricing, shock signs and key-rate reconciliation.

Optional interaction tests: `node check_dashboard.mjs` checks embedded JavaScript locally; `python browser_test.py` also checks desktop and mobile rendering after installing Playwright and Chromium.
