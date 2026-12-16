# v1.4.4 release checks

Current release: Python compilation, chart serialization, testing-period labels, dynamic units, zero reference lines, display-table formatting and unchanged raw input values passed. Hydrology, forecasting and evaluation modules are byte-identical to v1.4.3. Live browser and deployment checks remain pending. The following notes describe earlier release checks.

Passed: Python compilation for all modules; byte-for-byte comparison of hydrology.py, forecasting.py, evaluation.py and visualization.py against v1.3.0. The analysis computation block is unchanged. Both buttons feed one conditional execution path. The results tabs are created only when a successful result exists.

Not executed: Streamlit browser testing (Streamlit is not installed in the test environment), mobile layout, live USGS and NASA retrieval, authentication and deployment. Numerical baseline results in VALIDATION.md are inherited, not newly measured.

## Deployment acceptance checklist
- Open a fresh session: confirm About is collapsed, station details collapsed, main analysis button visible after input selection, and only two tabs visible.
- Upload the supplied synthetic CSV, use Fast, season 12, holdout 12, horizon 6; run from main button and verify results against VALIDATION.md.
- Repeat using sidebar button; verify results and downloads. Change settings without running; verify previous result remains labeled.
- Test USGS station 08062500 and confirmed NASA land location; verify units and complete-month handling.
- Test narrow screen and sidebar guidance; verify the academic theme and readable labels.

Patch checks: Python syntax and unchanged scientific module bytes verified. Live rolling button and download behavior still require browser testing.

## v1.4.3 checks
Python compilation and scientific module byte comparison passed. Browser checks pending: verify metric units, undefined NSE, fitted-order table, glossary, advanced validation button and downloaded rolling results. No new numerical experiments were executed.
