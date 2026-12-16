# Validation report

## v1.4.5 scope
The numerical baseline below is inherited from v1.3.0. Hydrology, forecasting and evaluation modules are byte-identical to v1.4.3; visualization and interface code changed. Chart and table construction checks passed for USGS, NASA and CSV labels. No new numerical forecasting experiments or live browser tests were performed.

## v1.3.0 numerical baseline

Local checks on the supplied synthetic CSV, not real watershed data. All five Python modules compiled and matched the original abstract syntax trees. Monthly aggregation, perfect prediction metric, forecast date alignment, chart construction and three rolling origins passed.

Python 3.13.5, pandas 2.2.3, NumPy 2.3.5, statsmodels 0.14.6.

120 months, 108 training months (2015–2023), 12 holdout months (2024), Fast mode, season 12, six future months. Selected orders: (0, 1, 1) and (0, 1, 1, 12).

```text
                                   MAE         RMSE  R² / NSE  Interval coverage (%)
SARIMA                      298.473685   392.275863  0.573776                   75.0
Naïve                       901.998333  1083.804671 -2.253545                    NaN
Seasonal naïve (12 months)  340.604167   450.898715  0.436865                    NaN
```

Rolling results:

```text
Training ends                      Model         MAE        RMSE  R² / NSE  Interval coverage (%)
   2023-06-01                     SARIMA  163.345747  206.451162  0.886487             100.000000
   2023-06-01                      Naïve 1780.220000 1882.727719 -8.440342                    NaN
   2023-06-01 Seasonal naïve (12 months)  231.416667  254.339252  0.827718                    NaN
   2023-12-01                     SARIMA  354.053489  419.943368  0.360518              66.666667
   2023-12-01                      Naïve 1243.516667 1349.854647 -5.607252                    NaN
   2023-12-01 Seasonal naïve (12 months)  375.051667  490.601774  0.127219                    NaN
   2024-06-01                     SARIMA  222.506267  339.024930  0.460435              83.333333
   2024-06-01                      Naïve  776.750000  864.275101 -2.506583                    NaN
   2024-06-01 Seasonal naïve (12 months)  306.156667  407.344083  0.221062                    NaN
```

Streamlit browser execution was not tested because Streamlit is absent from this environment. USGS, NASA, geocoding, deployment and authentication were not tested. Dependency ranges are retained, not fully locked. No claim of real-world forecast skill or exact original notebook equivalence is made.

## v1.4.5 processing and navigation

Station retrieval uses a timed spinner; analysis and rolling validation report elapsed time at progress updates. Navigation is session-persistent. Completed rolling results are reused for the current analysis. HTTP GET requests retry transient connection and service failures up to twice after the initial attempt. Processing durations are exported in metadata. Progress is stage-based, not a wall-clock estimate. Earth Engine requests retain their existing behavior.
