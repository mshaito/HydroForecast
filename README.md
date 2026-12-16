# HydroForecast v1.4.7
Interactive monthly streamflow and surface runoff forecasting, adapted from the H2I Lab notebook by Qianjin Zheng and Adnan Rajib (UTA). Streamlit adaptation: Mohammad Shaito.

## Installation
Use Python 3.11 or 3.12. Run `pip install -r requirements.txt` and `streamlit run app.py`. For Streamlit Community Cloud, upload this directory to GitHub and select app.py as the entry point.

## Data sources
USGS daily mean discharge (00060) is averaged by month in ft³/s. NASA GLDAS-2.2 Qs_tavg is a runoff flux, converted to mm/day before monthly averaging in enhanced mode. Original mode preserves raw flux with corrected units. These variables are not interchangeable. The notebook specified 2003 through October 2024 for GLDAS; live availability may differ. CSV upload permits offline analysis of previously obtained monthly data.

## Earth Engine configuration
Register an Earth Engine enabled Google Cloud project and authorized service account. In Streamlit Cloud Secrets (or local .streamlit/secrets.toml), create an `[earth_engine]` TOML table containing the service account JSON fields as TOML keys, including client_email, private_key and project_id. Optionally specify ee_project for the Earth Engine project. Never commit credentials. USGS and CSV do not require Earth Engine credentials. USGS retrieval uses the legacy NWIS daily-values endpoint; if retired, migrate to the newer USGS Water Data API.

## Workflow
Select a dataset, location, dates, forecast horizon and validation length. Run hydrological analysis, inspect history, future forecasts and held-out evaluation, then export the ZIP. The NASA map previews selected coordinates. Find USGS station IDs using the linked official site. On mobile, open the collapsed sidebar.

## Files and their relationships
- app.py: coordinates all modules, manages inputs and displays results.
- hydrology.py: retrieves observations and averages daily values into monthly data.
- forecasting.py: searches SARIMA models by AIC and generates predictions and intervals.
- evaluation.py: compares predictions with unseen observations using MAE, RMSE and R²/NSE.
- visualization.py: creates interactive Plotly charts.
- requirements.txt: Python dependencies.
- .streamlit/config.toml: application theme.

## Methodology and limitations
Fast mode searches 16 models, Advanced 81, Original notebook 256. Original mode uses four-month seasonality and fixes the final seasonal order to (0,1,1,4), as in the notebook. It is not an exact reproduction because the application uses held-out model selection, then refits the selected specification on the full series. Enhanced modes default to annual seasonality and retain all selected parameters. Both ordinary and seasonal differencing are fixed at one. Model forecasts and nominal 95% intervals are clipped at zero. Missing months are rejected; partially observed interior months may still affect averages. No operational flood warning or causal inference is supported. The default evaluation is a chronological holdout; optional rolling validation refits at up to three historical origins with six-month horizons. R²/NSE can be negative. Live data access and deployment require verification.

## References
- https://www.adnanrajib.com/
- https://waterdata.usgs.gov/
- https://doi.org/10.5067/TXBMLX370XX8
- https://developers.google.com/earth-engine/datasets/catalog/NASA_GLDAS_V022_CLSM_G025_DA1D
- https://www.statsmodels.org/stable/generated/statsmodels.tsa.statespace.sarimax.SARIMAX.html
- https://docs.streamlit.io/

## v1.1 usability update
Expanded in-app instructions, sidebar help icons, metric definitions, physical axis labels, and detailed forecast and validation charts. Model search and CPU requirements are unchanged.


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

## Release documentation

Version 1.4.4 synchronizes the supplied GitHub implementation and documentation. See USER_MANUAL.md, TECHNICAL_DOCUMENTATION.md, VALIDATION.md, REFERENCES.md, CHANGELOG.md and SETUP_DOCUMENTATION.md. The supplied sample is synthetic. No real watershed skill is established by this example.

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
