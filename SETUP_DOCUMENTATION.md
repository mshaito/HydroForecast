# HydroForecast: Google Earth Engine Setup

**Configuration date:** December 15, 2026  
**Streamlit adaptation:** Mohammad Shaito, PhD  
**Original notebook:** Qianjin Zheng and Adnan Rajib, H2I Lab, University of Texas at Arlington.

## 1. Purpose and initial error
HydroForecast supports USGS streamflow, NASA GLDAS-2 runoff and monthly CSV uploads. NASA data retrieval requires Earth Engine authentication in this application. The original error was `st.secrets has no key "earth_engine"`. A dedicated Cloud project was created to isolate credentials, permissions and quotas.

## 2. Google Cloud project and registration
- Project name: HydroForecast
- Project ID: `YOUR_PROJECT_ID`
- Organization: No organization
- Earth Engine registration: confirmed noncommercial
- Tier: Community Tier
- Eligibility expiration: check your registration expiry date
- Initial monthly usage: 0%

Create a project at https://console.cloud.google.com/projectcreate and register it at https://console.cloud.google.com/earth-engine/configuration.

Proposed questionnaire responses were academic research, no commercial payment (if accurate), scientific research and global scope. UTA was suggested if the research is conducted under that affiliation. Scientific Research & Development and Classroom or education were suggested. Climate adaptation applies if it is a research objective. SARIMA alone does not justify an AI/ML classification. Exact submitted questionnaire responses were not independently confirmed.

Proposed research question: How can historical hydrological data from NASA GLDAS-2 and USGS be integrated with seasonal time-series forecasting models and interactive visualization to analyze and predict monthly river discharge and surface runoff across different geographic regions?

## 3. Service account
Open https://console.cloud.google.com/iam-admin/serviceaccounts?project=YOUR_PROJECT_ID and select Create service account.

- Name: HydroForecast
- ID: `hydroforecast`
- Description: Google Earth Engine access for HydroForecast Streamlit application
- Email: `SERVICE_ACCOUNT_EMAIL`
- Status: Enabled (confirmed)

Select Earth Engine Resource Viewer (`roles/earthengine.viewer`) and Service Usage Consumer (`roles/serviceusage.serviceUsageConsumer`). Leave IAM conditions and optional principals fields empty unless required. Click Continue and Done. Role selection was observed; runtime access remains untested.

## 4. Generate credentials
Open the service account, select Keys, then Add key > Create new key > JSON > Create. The initial JSON file was generated. Because it was uploaded to a chat, revoke that key and generate a replacement before deployment. Keep the replacement private.

## 5. Configure Streamlit Secrets
Verify the Earth Engine API is enabled at https://console.cloud.google.com/apis/library/earthengine.googleapis.com?project=YOUR_PROJECT_ID.

On macOS, replace the example filename with the actual replacement JSON filename and run in Terminal:

```bash
python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); print("[earth_engine]"); print("\n".join(k+" = "+json.dumps(v) for k,v in d.items()))' ~/Downloads/hydroforecast-NEW-KEY.json | pbcopy
```

This copies TOML-formatted credentials to the clipboard. Open https://share.streamlit.io/, locate HydroForecast, select Settings > Secrets, paste the credentials (preserving any unrelated existing secrets), save and reboot. Clear the clipboard afterward with `pbcopy < /dev/null`.

The expected structure is:

```toml
[earth_engine]
type = "service_account"
project_id = "YOUR_PROJECT_ID"
private_key_id = "PLACEHOLDER"
private_key = "PLACEHOLDER"
client_email = "SERVICE_ACCOUNT_EMAIL"
client_id = "PLACEHOLDER"
auth_uri = "https://accounts.google.com/o/oauth2/auth"
token_uri = "https://oauth2.googleapis.com/token"
auth_provider_x509_cert_url = "https://www.googleapis.com/oauth2/v1/certs"
client_x509_cert_url = "PLACEHOLDER"
universe_domain = "googleapis.com"
```

Use the actual replacement JSON values, not the placeholders. No private key is included in this guide.

## 6. Intended architecture
Browser > HydroForecast (Streamlit) > server-side credentials > Earth Engine > NASA GLDAS-2 > monthly data > SARIMA forecasting and visualization. USGS and CSV inputs follow separate data retrieval paths.

## 7. Initial validation
Suggested test: NASA GLDAS-2 runoff, Dallas (32.7767, -96.7970), January 2015 through October 2024, Fast model search, 12-month seasonality, 6-month forecast, 12-month validation. Adjust dates if the configured dataset does not cover this interval.

Acceptance criteria: successful authentication, data retrieval, historical chart, model fitting, forecast, evaluation metrics and downloads. None of these NASA-specific results has been confirmed yet.

## 8. Troubleshooting
| Error | Action |
|---|---|
| Missing earth_engine secret | Add the required TOML section |
| Permission denied | Verify IAM roles and project registration |
| API disabled | Enable Earth Engine API |
| Invalid credentials | Check replacement key and formatting |
| No data | Check dataset coverage and dates |
| CPU throttling | Try Fast mode, caching and shorter test periods |
| TOML parsing error | Use the local conversion command |

## 9. Security and progress
- [x] Create Cloud project
- [x] Register noncommercial Earth Engine access
- [x] Confirm Community Tier
- [x] Create service account
- [x] Select IAM roles
- [x] Generate initial JSON credentials
- [ ] Revoke uploaded key and generate replacement
- [ ] Verify API enabled
- [ ] Configure Streamlit Secrets and reboot
- [ ] Validate NASA retrieval and forecasting

Never commit credentials to GitHub or Zenodo. Exclude local secrets and service account JSON files from Git. Monitor quotas and renew eligibility before your registration expiry date.

## 10. Official references
- [Earth Engine registration](https://developers.google.com/earth-engine/guides/access)
- [Service accounts](https://developers.google.com/earth-engine/guides/service_account)
- [Access control](https://developers.google.com/earth-engine/guides/access_control)
- [Key creation and deletion](https://cloud.google.com/iam/docs/keys-create-delete)
- [Key security](https://cloud.google.com/iam/docs/best-practices-for-managing-service-account-keys)
- [Streamlit Secrets](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management)
- [NASA GLDAS](https://ldas.gsfc.nasa.gov/gldas)
- [USGS water data](https://waterdata.usgs.gov/)
- [SARIMAX documentation](https://www.statsmodels.org/stable/generated/statsmodels.tsa.statespace.sarimax.SARIMAX.html)

## 11. Install and deploy the application
Use Python 3.11 or 3.12, as recommended by the supplied project README. Extract the v1.4.7 archive, and open a terminal in the project directory.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
streamlit run app.py
```

For local NASA access, place the TOML credentials in `.streamlit/secrets.toml`. For cloud deployment, push only nonsecret source files to GitHub, open [Streamlit Community Cloud](https://share.streamlit.io/), choose the repository and branch, and set `app.py` as the entry point. Configure Secrets in the cloud interface. Verify the [Earth Engine API](https://console.cloud.google.com/apis/library/earthengine.googleapis.com?project=YOUR_PROJECT_ID) is enabled. Never push the local secrets file or JSON key.

## 12. Source files
| File | Responsibility |
|---|---|
| app.py | Sidebar, workflow, session state, tabs, export |
| hydrology.py | USGS and GLDAS retrieval and monthly averaging |
| forecasting.py | Candidate search, SARIMA fitting, forecast intervals |
| evaluation.py | MAE, RMSE and residual-based R²/NSE |
| visualization.py | Plotly charts and axis labels |
| requirements.txt | Python dependencies |
| .streamlit/config.toml | Streamlit theme |
| .gitignore | Local secret exclusions; verify before committing |
| README.md / CITATION.cff | Overview and citation metadata |
| USER_MANUAL.md | End-user guide |
| SETUP_DOCUMENTATION.md | Administrator setup and configuration record |
| HydroForecast_sample_monthly.csv | Synthetic example input |

## 13. Deployment acceptance tests
- USGS: station 08062500, complete historical months, Fast mode; verify units and exports.
- CSV: accompanying sample, unit ft³/s, Fast, season 12, horizon 6, validation 12; verify 120 observations, 12 validation rows and 6 forecast rows.
- NASA: run the Dallas example in section 7; verify authentication, nonempty data, correct units and forecast output.
- Verify that no private key or secrets file is tracked by Git. Confirm the exposed initial key was revoked before using the replacement.
- Check mobile sidebar, help icons, chart axes, download contents and model convergence warnings.

The legacy USGS daily-values endpoint may require migration if retired. See [USGS Water Data APIs](https://api.waterdata.usgs.gov/). Streamlit CPU limits and Earth Engine quotas are separate constraints. Do not assume a larger Earth Engine tier will resolve SARIMA CPU throttling.

Documentation basis: supplied GitHub source archive and earlier setup record. Actual cloud deployment, replacement-key status and live acceptance tests remain unverified.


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

## v1.4.5 processing and navigation

Station retrieval uses a timed spinner; analysis and rolling validation report elapsed time at progress updates. Navigation is session-persistent. Completed rolling results are reused for the current analysis. HTTP GET requests retry transient connection and service failures up to twice after the initial attempt. Processing durations are exported in metadata. Progress is stage-based, not a wall-clock estimate. Earth Engine requests retain their existing behavior.
