# HydroForecast: Google Earth Engine Setup

**Configuration date:** December 15, 2026  
**Streamlit adaptation:** Mohammad Shaito, PhD  
**Original notebook:** Qianjin Zheng and Adnan Rajib, H2I Lab, University of Texas at Arlington.

## 1. Purpose and initial error
HydroForecast supports USGS streamflow, NASA GLDAS-2 runoff and monthly CSV uploads. NASA data retrieval requires Earth Engine authentication in this application. The original error was `st.secrets has no key "earth_engine"`. A dedicated Cloud project was created to isolate credentials, permissions and quotas.

## 2. Google Cloud project and registration
- Project name: HydroForecast
- Project ID: `hydroforecast-517806`
- Organization: No organization
- Earth Engine registration: confirmed noncommercial
- Tier: Community Tier
- Eligibility expiration: June 15, 2028
- Initial monthly usage: 0%

Create a project at https://console.cloud.google.com/projectcreate and register it at https://console.cloud.google.com/earth-engine/configuration.

Proposed questionnaire responses were academic research, no commercial payment (if accurate), scientific research and global scope. UTA was suggested if the research is conducted under that affiliation. Scientific Research & Development and Classroom or education were suggested. Climate adaptation applies if it is a research objective. SARIMA alone does not justify an AI/ML classification. Exact submitted questionnaire responses were not independently confirmed.

Proposed research question: How can historical hydrological data from NASA GLDAS-2 and USGS be integrated with seasonal time-series forecasting models and interactive visualization to analyze and predict monthly river discharge and surface runoff across different geographic regions?

## 3. Service account
Open https://console.cloud.google.com/iam-admin/serviceaccounts?project=hydroforecast-517806 and select Create service account.

- Name: HydroForecast
- ID: `hydroforecast`
- Description: Google Earth Engine access for HydroForecast Streamlit application
- Email: `hydroforecast@hydroforecast-517806.iam.gserviceaccount.com`
- Status: Enabled (confirmed)

Select Earth Engine Resource Viewer (`roles/earthengine.viewer`) and Service Usage Consumer (`roles/serviceusage.serviceUsageConsumer`). Leave IAM conditions and optional principals fields empty unless required. Click Continue and Done. Role selection was observed; runtime access remains untested.

## 4. Generate credentials
Open the service account, select Keys, then Add key > Create new key > JSON > Create. The initial JSON file was generated. Because it was uploaded to a chat, revoke that key and generate a replacement before deployment. Keep the replacement private.

## 5. Configure Streamlit Secrets
Verify the Earth Engine API is enabled at https://console.cloud.google.com/apis/library/earthengine.googleapis.com?project=hydroforecast-517806.

On macOS, replace the example filename with the actual replacement JSON filename and run in Terminal:

```bash
python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); print("[earth_engine]"); print("\n".join(k+" = "+json.dumps(v) for k,v in d.items()))' ~/Downloads/hydroforecast-NEW-KEY.json | pbcopy
```

This copies TOML-formatted credentials to the clipboard. Open https://share.streamlit.io/, locate HydroForecast, select Settings > Secrets, paste the credentials (preserving any unrelated existing secrets), save and reboot. Clear the clipboard afterward with `pbcopy < /dev/null`.

The expected structure is:

```toml
[earth_engine]
type = "service_account"
project_id = "hydroforecast-517806"
private_key_id = "PLACEHOLDER"
private_key = "PLACEHOLDER"
client_email = "hydroforecast@hydroforecast-517806.iam.gserviceaccount.com"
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

Never commit credentials to GitHub or Zenodo. Exclude local secrets and service account JSON files from Git. Monitor quotas and renew eligibility before June 15, 2028.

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
