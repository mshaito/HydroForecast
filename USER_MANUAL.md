# HydroForecast v1.4.7 | User manual

Streamlit adaptation: [Mohammad Shaito, PhD](https://sites.google.com/view/mohammad-shaito/). Original notebook: Qianjin Zheng and Adnan Rajib, [H2I Lab](https://www.adnanrajib.com/), University of Texas at Arlington.

## 1. Purpose
HydroForecast is an interactive research and teaching application for exploring monthly hydrological observations, forecasting future values with seasonal ARIMA (SARIMA), evaluating predictions and exporting results. It is not an operational flood warning system.

## 2. Quick start
1. Open the deployed application. On mobile, expand the sidebar using the top-left control.
2. Under Analysis settings, select a data source and enter its required inputs.
3. Choose Fast model search, 12-month seasonality, six forecast months and 12 validation months for an initial run.
4. Click **Run hydrological analysis** once. Wait for retrieval and model fitting to finish.
5. Review Historical analysis, Forecast and Model evaluation. Export results from Downloads.
6. If you change settings, run again. Check the displayed analysis caption to confirm which dataset the results represent.

## 3. Data sources
| Source | Required inputs | Meaning and units |
|---|---|---|
| USGS streamflow | Station ID, start and end dates | Monthly average of daily mean river discharge, ft³/s |
| NASA GLDAS-2 runoff | Latitude, longitude, start and end dates | Monthly average daily modeled surface runoff, mm/day; Original notebook mode retains kg/m²/s |
| Upload monthly CSV | CSV file and measurement unit | User-provided monthly values in the specified unit |

### USGS example
Use station `08062500` (retain the leading zero), January 1, 2015 through December 31, 2024, subject to station availability. Find other stations at [USGS Water Data](https://waterdata.usgs.gov/). USGS data are retrieved from the daily-values service, parameter 00060, statistic 00003.

### NASA example
Enter latitude 32.7767 and longitude -96.7970 for Dallas, Texas. Check the map preview, which displays entered coordinates. Try January 1, 2015 through October 31, 2024, subject to dataset coverage. The server must have Earth Engine credentials configured; individual visitors do not need to supply them. The dataset is GLDAS-2.2 CLSM daily `Qs_tavg`. The application multiplies the flux by 86400 in enhanced modes to express water-equivalent depth per day. This is not monthly accumulated runoff or river discharge.

### CSV example
Use the accompanying `HydroForecast_sample_monthly.csv`, containing 120 synthetic monthly observations from January 2015 through December 2024. Select Upload monthly CSV, upload the file, and enter `ft³/s` as the measurement unit. Dates are taken from the file; no date-range controls are required for CSV.

```csv
date,observed
2015-01-01,1422.51
2015-02-01,1467.21
2015-03-01,2515.14
```

The example above illustrates the format only; use the full sample for analysis. Supply exactly one record per consecutive month, with parseable dates and finite, nonnegative numeric observations. Do not include missing months or duplicate months. The sample is synthetic and must not be presented as measured hydrological data.

## 4. Analysis settings and help icons
Hover over or tap the question-mark help icons to see definitions.

| Setting | Explanation |
|---|---|
| Data source | Select measured USGS discharge, modeled NASA runoff or your own CSV |
| Model search | Fast: 16 candidates; Advanced: 81; Original notebook: 256. Larger searches take longer |
| Seasonal period | 12 months for annual, 6 for semiannual, 4 for four-month cycles; Original notebook fixes 4 |
| Forecast horizon | 1–12 future months, default 6 |
| Validation months | 3–24 recent months withheld for evaluation, default 12 |
| Start/end date | Requested historical period for online sources; use complete calendar months |
| USGS station ID | Unique monitoring-site identifier |
| Latitude/longitude | Decimal degrees; north/east positive, south/west negative |
| Measurement unit | Physical unit for uploaded observations |
| Run hydrological analysis | Retrieves data, selects model, evaluates and forecasts |

At least max(36, 3 × seasonal period) training months are required in addition to the validation months. With annual seasonality and 12 validation months, provide at least 48 monthly observations. Longer records may improve model fitting but do not guarantee accuracy.

## 5. Application tabs
| Tab | What to do |
|---|---|
| Overview | Read the introduction and data-source distinctions |
| Historical analysis | Inspect monthly observations, peaks, low values and descriptive statistics |
| Monthly forecast | Inspect the selected SARIMA order, full-history forecast, recent 24-month detail and forecast table |
| Model evaluation | Review held-out predictions, MAE, RMSE, NSE and candidate-model AIC scores |
| Data & downloads | Download a ZIP of data, metrics, metadata and interactive chart |
| Methodology & help | Read instructions, definitions, credits and references |

## 6. Charts and variables
The X-axis is calendar month (year and month). The Y-axis is the monthly mean river discharge (ft³/s), monthly mean surface runoff (mm/day or kg/m²/s in Original notebook mode), or uploaded value in its specified unit. Hover over charts to inspect values; use Plotly zoom and reset controls as needed.

- Observed: historical measured or modeled values, or uploaded data.
- Forecast: predicted monthly values.
- 95% model interval: nominal model-based prediction bounds, clipped at zero along with forecasts. Actual coverage is not guaranteed.
- Count: number of months; mean: average; std: standard deviation; min/max: extremes; 25%, 50%, 75%: quartiles (50% is the median).

## 7. Forecasting and evaluation
SARIMA (p,d,q) × (P,D,Q,s) combines nonseasonal and seasonal behavior. p/P are autoregressive orders, d/D are differencing orders, q/Q are moving-average orders and s is the seasonal cycle length. Both differencing orders are fixed at one. The application selects models by training AIC, evaluates on withheld months, then refits the selected specification using all observations. Original notebook mode fixes the final seasonal specification to (0,1,1,4); it is not a verified exact reproduction.

| Metric | Interpretation |
|---|---|
| MAE | Mean absolute error; lower is better; observation units |
| RMSE | Root mean squared error; lower is better; emphasizes large errors; observation units |
| NSE | Residual-based efficiency relative to the held-out observed mean; 1 is perfect, 0 equals that reference, negative is worse |
| AIC | Fit-complexity criterion; lower is preferred for models fitted to the same training data |
| Converged | Numerical optimizer reported convergence; not a guarantee of predictive accuracy |

A wide interval indicates substantial model uncertainty. A single chronological holdout is not rolling-origin validation. Inspect forecasts and metrics together rather than relying on one score.

## 8. Exporting results
Download `HydroForecast_results.zip` from Downloads. It contains `historical.csv`, `forecast.csv` (forecast, lower_95, upper_95), `validation.csv` (predictions and observed holdout), `candidate_models.csv`, `metrics.csv`, `metadata.txt` and `forecast.html`. Save the original input and settings separately for reproducibility alongside the expanded analysis metadata.

## 9. Troubleshooting and limitations
| Problem | Action |
|---|---|
| Missing earth_engine secret | Ask the application administrator to configure Earth Engine |
| Missing or negative observations | Choose continuous valid data; correct CSV inputs |
| Insufficient history | Extend the record or reduce validation months |
| No suitable model | Try a longer record or different seasonal period |
| CPU throttling | Wait until the stated expiry; use Fast mode and avoid repeated runs |
| No results | Run hydrological analysis and wait; check error messages |

USGS discharge and GLDAS runoff are different physical quantities. Partial boundary months are excluded by the application for online sources, but incomplete interior months can affect averages. SARIMA can miss abrupt extremes and changing hydrological conditions. Forecasts are exploratory, not operational safety advice.

## 10. References
- [USGS Water Data](https://waterdata.usgs.gov/)
- [NASA GLDAS-2.2 Earth Engine catalog](https://developers.google.com/earth-engine/datasets/catalog/NASA_GLDAS_V022_CLSM_G025_DA1D)
- [Statsmodels SARIMAX](https://www.statsmodels.org/stable/generated/statsmodels.tsa.statespace.sarimax.SARIMAX.html)
- [Streamlit documentation](https://docs.streamlit.io/)

Documentation basis: supplied GitHub source archive, synchronized to v1.4.4. See VALIDATION.md for current test scope.


## Updated NASA location selection
Search by city and choose the matching region/country, select on the map, or edit the side-by-side latitude and longitude fields. Confirm the red marker before Run hydrological analysis. City search uses the [Open-Meteo geocoding API](https://open-meteo.com/en/docs/geocoding-api); maps use Folium and streamlit-folium. Map and manual selections display coordinates, not reverse-geocoded names. No credentials are included.

Latitude (°) and Longitude (°) are visible side by side for every NASA location selection method. Editing either field updates the marker and clears the previous confirmation and analysis. Latitude is limited to −90 through 90 and longitude to −180 through 180. Negative values indicate south and west. Map clicks update both fields on the next rerun.


### Mobile guidance and basemap update

On screens up to 768 pixels wide, a note below the introduction explains how to open Analysis settings using the top-left double-chevron (>>). The interactive map uses OpenStreetMap standard tiles instead of CARTO, avoiding the CARTO API key requirement. Standard tiles are subject to the [OpenStreetMap tile usage policy](https://operations.osmfoundation.org/policies/tiles/).


## Station selection and evaluation (introduced in earlier updates)

USGS station selection is now in the main panel. Enter a station ID, search for a city, or click a map to define a search center. Click Find nearby streamflow stations, choose a real gauge from the map or list, and click Use selected station. Check station details before running. Discovery searches a half-degree bounding box in each direction and returns up to 50 gauges; historical availability must still be checked by running the analysis. The current analysis summary identifies the last successful run above the tabs, even if pending settings change.

Evaluation includes naïve and annual seasonal naïve baselines, empirical holdout interval coverage, training residuals and optional rolling validation (up to three origins, six months each, with model reselection). Rolling validation may be expensive. Negative NSE is a warning, not evidence of a software failure. Downloads include comparison and residual CSVs and rolling results if calculated.

No additional dependencies beyond the included requirements are needed. Live USGS, Earth Engine and browser integration have not been verified for this release. Never commit service account keys.

References: https://waterservices.usgs.gov/ and https://otexts.com/fpp3/accuracy.html

## Rolling evaluation and additional exports

In Model evaluation, compare SARIMA with persistence and annual seasonal naïve. Click Run advanced validation to refit at up to three origins, each predicting six months. Coverage is the percentage of holdout observations inside the clipped nominal 95% interval. Downloads also include baseline_comparison.csv, training_residuals.csv and, when calculated, rolling_validation.csv.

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
