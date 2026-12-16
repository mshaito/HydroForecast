# HydroForecast 1.4.7 technical documentation

## Architecture
`app.py` orchestrates Streamlit controls, data acquisition, chronological splitting, model selection, full-history refitting and exports. `hydrology.py` retrieves USGS daily discharge and GLDAS daily runoff and aggregates monthly means. `forecasting.py` fits SARIMAX without exogenous predictors. `evaluation.py` computes aligned errors, benchmarks and optional historical refits. `visualization.py` builds Plotly charts with source-specific units.

## Data and quality control
USGS parameter 00060, statistic 00003, is daily mean discharge in ft³/s. Negative values are masked. GLDAS collection NASA/GLDAS/V022/CLSM/G025/DA1D, band Qs_tavg, is sampled at a point at scale 27830 m. Enhanced modes multiply kg/m²/s by 86400 to obtain mm/day; Original notebook retains flux. Monthly means are not monthly totals. Missing months and negative monthly observations are rejected; incomplete interior months can remain. CSV requires date and observed columns, one record per month. Duplicate dates can fail reindexing; finite values should be checked by the user.

## Model and validation
SARIMA(p,1,q)(P,1,Q,s), with 16, 81 or 256 candidate combinations in Fast, Advanced or Original notebook modes. Fast and Advanced require convergence and defined AIC. Original accepts nonconverged candidates and refits with seasonal order (0,1,1,4). Selection uses training data only; final forecasts refit the selected orders on all observations. Minimum training length is max(36, 3s). Holdout length is 3 to 24 months; future horizon is 1 to 12 months. Predictions and nominal 95% bounds are clipped at zero, affecting calibration.

MAE = mean absolute error; RMSE = square root of mean squared error; NSE = 1 minus squared error sum divided by observed centered squared sum. Constant observations yield undefined NSE. Persistence repeats the final training value; seasonal naive repeats the last 12 training months. Rolling evaluation uses origins leaving 18, 12 and 6 months, each forecasting six months with independent selection. Training residuals are not independent errors. KGE, ETS, MASE and climatology are not implemented in this archive.

## Limitations
No physical rainfall-runoff model, operational flood warning, or verified watershed forecasting skill. Original notebook equivalence is not established. External APIs and authentication require deployment testing. See VALIDATION.md and REFERENCES.md.

## Academic interface (v1.4.4)
The initial page includes collapsed About and data-source guidance, a three-step workflow, collapsed station details, and a primary Run hydrological analysis button below the input selection. The sidebar button remains available and both invoke the same computation. Only Overview and Methodology & help appear before the first successful run; results tabs appear afterward. Previous successful results remain visible if settings change or a new run fails. On mobile, open the sidebar to configure settings. The blue theme is defined in `.streamlit/config.toml`. The forecasting modules and numerical settings are unchanged.


### Advanced model validation

In Model evaluation, select **Run advanced validation** to reuse the loaded historical series. No new hydrological data download is needed. Up to three six-month tests are performed with model reselection at each origin; shorter records may support fewer tests. The existing future forecast is unchanged. Repeated fitting may take several minutes. See [time-series cross-validation](https://otexts.com/fpp3/tscv.html).

## Interpreting model evaluation (v1.4.4)
MAE and RMSE are displayed with the observation unit; NSE is dimensionless. The interface and exports use NSE. A positive NSE indicates lower squared error than the observed testing-period mean, not necessarily improvement over practical forecasts. Advanced validation reuses loaded data, refits at up to three historical origins and tests six months at each origin. Results compare SARIMA, persistence and annual seasonal naïve forecasts and are included in the analysis ZIP. The future forecast is unchanged.

### Scientific glossary
| Abbreviation | Meaning |
|---|---|
| USGS | United States Geological Survey |
| NASA | National Aeronautics and Space Administration |
| GLDAS | Global Land Data Assimilation System |
| CSV | Comma-separated values |
| ARIMA | Autoregressive integrated moving average |
| SARIMA | Seasonal autoregressive integrated moving average |
| SARIMAX | Seasonal autoregressive integrated moving average with exogenous regressors (the software class; no external predictors are used here) |
| MAE | Mean absolute error |
| RMSE | Root mean squared error |
| NSE | Nash-Sutcliffe efficiency |
| R² | Coefficient of determination (residual-based here) |
| AIC | Akaike information criterion |
| HUC | Hydrologic unit code |
| NAVD88 | North American Vertical Datum of 1988 |
| H2I | Hydrology and Hydroinformatics Innovation |
| ID | Identifier |
| ft³/s | Cubic feet per second |
| mm/day | Millimeters per day |
| kg/m²/s | Kilograms per square meter per second |
| std | Standard deviation |
| HTML | Hypertext Markup Language |
| ZIP | Compressed archive format |

References: [Forecast accuracy](https://otexts.com/fpp3/accuracy.html), [Time-series cross-validation](https://otexts.com/fpp3/tscv.html), [NSE interpretation](https://doi.org/10.5194/hess-23-4323-2019).


### Advanced validation visualizations (v1.4.4)
After running advanced validation in Model evaluation, review grouped NSE, MAE and RMSE charts, select a historical experiment to compare observed and predicted values, and download scores or monthly predictions. Existing future forecasts are unchanged.


## Scientific visualization labels (v1.4.4)
Training residuals show calendar month and observed-minus-fitted errors in the selected observation unit, with a zero reference line. Rolling charts use full metric names and six-month testing periods, consistent model colors and metric-specific explanations. NSE is dimensionless; MAE and RMSE retain observation units. Display tables round errors to two decimals and NSE to three decimals; raw CSV precision and schema are preserved. Prediction interval coverage alone does not establish forecast accuracy. See [forecast accuracy](https://otexts.com/fpp3/accuracy.html) and [residual diagnostics](https://otexts.com/fpp3/diagnostics.html).

## v1.4.5 processing and navigation

Station retrieval uses a timed spinner; analysis and rolling validation report elapsed time at progress updates. Navigation is session-persistent. Completed rolling results are reused for the current analysis. HTTP GET requests retry transient connection and service failures up to twice after the initial attempt. Processing durations are exported in metadata. Progress is stage-based, not a wall-clock estimate. Earth Engine requests retain their existing behavior.


## v1.4.7 interface and exports

Last successful analysis identifies retained results. CSV input requires date and observed columns. Exports use NSE and Persistence, named date columns, observed and residual headers, and expanded version and experiment metadata. The optional detailed NSE view is zoomed; full scores remain available. No new tests were performed for this revision.

## Navigation and processing indicators

Version 1.4.7 restores the horizontal tabs from v1.4.4 and adds native elapsed-time spinners during model selection, evaluation, refitting, forecasting and advanced validation. Tabs render all sections on reruns; model fitting remains button-triggered. Existing data retrieval spinners are retained.
