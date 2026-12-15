"""HydroForecast: user interface and coordination of the analysis modules."""
import streamlit as st
import pandas as pd
from datetime import date
import io, zipfile
import requests
import folium
from streamlit_folium import st_folium
from hydrology import usgs, gldas
from forecasting import fit_model, predict
from evaluation import metrics
from visualization import chart, historical_chart

st.set_page_config(page_title='HydroForecast', page_icon='💧', layout='wide')
st.title('HydroForecast')
# Match the ClimateWise header and preserve original notebook attribution.
st.markdown("Developed by **[Mohammad Shaito, PhD](https://sites.google.com/view/mohammad-shaito/)**")
st.write("Explore historical river discharge and surface runoff, forecast future hydrological conditions, and evaluate prediction accuracy using SARIMA time-series models.")
st.caption("Original notebook by Qianjin Zheng and Adnan Rajib, Hydrology and Hydroinformatics Innovation (H2I) Lab, University of Texas at Arlington.")
# Show sidebar guidance on narrow screens only (phones and small tablets).
st.markdown("""
<style>
.hydro-mobile-note { display: none; }
@media (max-width: 768px) {
    .hydro-mobile-note {
        display: block;
        padding: 0.8rem 1rem;
        margin: 0.5rem 0 1rem;
        border: 1px solid #80a9d6;
        border-radius: 0.5rem;
    }
}
</style>
<div class="hydro-mobile-note" role="note">
<strong>Using a mobile device?</strong> Tap the &gt;&gt; (double-chevron)
icon in the upper-left corner to open the Analysis settings menu.
</div>
""", unsafe_allow_html=True)

# Store the confirmed location independently of widget reruns.
if 'runoff_location' not in st.session_state:
    st.session_state.runoff_location = (32.78, -96.80, 'Dallas, Texas, USA (default)')

@st.cache_data(ttl=3600, show_spinner=False)
def search_places(query):
    """Search only when requested; no autocomplete requests to the provider."""
    response = requests.get('https://geocoding-api.open-meteo.com/v1/search',
                            params={'name': query, 'count': 10, 'language': 'en', 'format': 'json'}, timeout=15)
    response.raise_for_status()
    return response.json().get('results', [])

def choose_location(lat, lon, label, preserve_view=False):
    """Update the single source of truth for the map and analysis."""
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError('Coordinates are outside valid geographic ranges.')
    st.session_state.runoff_location = (float(lat), float(lon), label)
    if not preserve_view:
        st.session_state.runoff_map_center = (float(lat), float(lon))
        st.session_state.runoff_map_zoom = 10
    st.session_state.pop('result', None)
    st.session_state.pop('confirmed_location', None)
    st.session_state.pop('runoff_confirmed', None)
    st.session_state['coordinate_lat'] = float(lat)
    st.session_state['coordinate_lon'] = float(lon)

with st.sidebar:
    st.header('Analysis settings')
    source = st.radio('Data source', ['USGS streamflow','NASA GLDAS-2 runoff','Upload monthly CSV'], help='USGS: measured river discharge in the United States. GLDAS: modeled land-surface runoff worldwide where data are available. CSV: your own monthly observations.')
    mode = st.selectbox('Model search', ['Fast','Advanced','Original notebook'], help='Fast tests 16 candidate models; Advanced tests 81; Original notebook tests 256 and uses the original fixed seasonal specification. Larger searches require more CPU time.')
    season = 4 if mode=='Original notebook' else st.selectbox('Seasonal period (months)', [12,4,6], help='Number of months in a repeating cycle: 12 for annual, 6 for semiannual, 4 for a four-month cycle. Original notebook mode fixes this at 4.')
    horizon = st.slider('Forecast horizon (months)',1,12,6, help='Number of future monthly values to predict after the last available complete month.')
    holdout = st.slider('Validation months',3,24,12, help='Number of most recent months withheld from training to evaluate predictions against known observations.')
    if source != 'Upload monthly CSV':
        start = st.date_input('Start date',date(2003,1,1), help='First requested historical date. Prefer the first day of a month.')
        end = st.date_input('End date',date(2024,10,31) if source.startswith('NASA') else date.today(), help='Last requested historical date. Partial boundary months are excluded; data availability depends on the source.')
    if source.startswith('USGS'):
        site = st.text_input('USGS station ID','08062500', help='Unique USGS monitoring-site identifier. Keep leading zeros. Use the station finder link below.')
        st.markdown('[Find a USGS monitoring station](https://waterdata.usgs.gov/)')
    elif source.startswith('NASA'):
        st.caption('Choose and confirm the runoff location in the main panel.')
    else:
        upload = st.file_uploader('CSV with date and observed columns',type='csv', help='Provide date and observed columns, one nonnegative numeric observation per consecutive month.')
        unit_csv = st.text_input('Measurement unit','User-defined units', help='Enter the physical measurement unit used in your CSV, for example m³/s.')
    run = st.button('Run analysis',type='primary', help='Retrieve data, select a model, evaluate withheld months and generate future forecasts.')

if mode=='Original notebook':
    st.sidebar.caption('Original seasonal period: 4 months.')
if source.startswith('NASA'):
    if 'pending_map_location' in st.session_state:
        choose_location(*st.session_state.pop('pending_map_location'))
    st.subheader('Select a location')
    st.write('Search for a city, click the map, or enter coordinates. The red marker identifies the selected GLDAS grid-cell location, not a flood or monitoring station.')
    method = st.radio('Location selection method', ['Search by city','Select on map','Enter coordinates manually'], horizontal=True, help='Search by city name and choose the matching country/region, click a point on the map, or enter decimal degrees.')
    if method == 'Search by city':
        with st.form('place_search'):
            query = st.text_input('City or place name', placeholder='Dallas', help='Enter a city name, then select the matching region and country from the results.')
            search = st.form_submit_button('Search')
        if search:
            try:
                st.session_state.place_results = search_places(query.strip()) if len(query.strip()) >= 2 else []
                if not st.session_state.place_results: st.warning('No matches. Try another city name or use the map.')
            except requests.RequestException:
                st.session_state.place_results = []
                st.error('Location search unavailable. Use the map or manual coordinates.')
        places = st.session_state.get('place_results', [])
        if places:
            def place_label(i):
                p = places[i]
                return ', '.join(str(p[k]) for k in ('name','admin1','country') if p.get(k)) + f" ({p['latitude']:.4f}, {p['longitude']:.4f})"
            selected = st.selectbox('Matching locations', range(len(places)), format_func=place_label, help='Check the region and country before selecting.')
            if st.button('Use selected location'):
                p = places[selected]; choose_location(p['latitude'], p['longitude'], place_label(selected))
    # Keep coordinates visible for every selection method. Search and map
    # selections synchronize these widgets before they are rendered.
    if 'coordinate_lat' not in st.session_state:
        st.session_state.coordinate_lat = st.session_state.runoff_location[0]
        st.session_state.coordinate_lon = st.session_state.runoff_location[1]

    def coordinates_changed():
        """Apply a valid manual edit before the next page render."""
        choose_location(st.session_state.coordinate_lat,
                        st.session_state.coordinate_lon,
                        'Manually selected location')

    st.markdown('**Geographic coordinates**')
    left, right = st.columns(2)
    left.number_input('Latitude (°)', min_value=-90.0, max_value=90.0,
                      step=0.00001, format='%.5f', key='coordinate_lat',
                      on_change=coordinates_changed, disabled=method != 'Enter coordinates manually',
                      help='Position north or south of the equator. Negative means south.')
    right.number_input('Longitude (°)', min_value=-180.0, max_value=180.0,
                       step=0.00001, format='%.5f', key='coordinate_lon',
                       on_change=coordinates_changed, disabled=method != 'Enter coordinates manually',
                       help='Position east or west of the prime meridian. Negative means west.')
    st.caption('Enter latitude from −90 to 90 and longitude from −180 to 180. Use negative values for south and west.')
    lat, lon, label = st.session_state.runoff_location
    # Keep the viewport independent of the selected point.
    view_center = st.session_state.get('runoff_map_center', (lat, lon))
    view_zoom = st.session_state.get('runoff_map_zoom', 10)
    m = folium.Map(location=[lat, lon], zoom_start=10, tiles='OpenStreetMap')
    marker_layer = folium.FeatureGroup(name='Selected location')
    folium.Marker([lat, lon], icon=folium.Icon(color='red', icon='map-marker', prefix='fa'), tooltip=f'Selected location: {lat:.5f}, {lon:.5f}').add_to(marker_layer)
    if method == 'Select on map':
        st.info('Click or tap anywhere on the map to select a location. The red pin and coordinates update automatically while the map keeps its current view.')
        def map_clicked():
            event = st.session_state.get('runoff_interactive_map', {}) or {}
            center = event.get('center')
            if isinstance(center, dict) and 'lat' in center and 'lng' in center:
                st.session_state.runoff_map_center = (float(center['lat']), float(center['lng']))
            if event.get('zoom') is not None:
                st.session_state.runoff_map_zoom = int(event['zoom'])
            clicked = event.get('last_clicked')
            if clicked:
                point = (float(clicked['lat']), float(clicked['lng']))
                if point != st.session_state.get('last_map_click'):
                    st.session_state.last_map_click = point
                    choose_location(*point, 'Map-selected location', preserve_view=True)
        st_folium(m, key='runoff_interactive_map', use_container_width=True,
                  height=420, returned_objects=['last_clicked', 'center', 'zoom'],
                  feature_group_to_add=marker_layer, center=view_center, zoom=view_zoom,
                  on_change=map_clicked)
    else:
        marker_layer.add_to(m)
        st_folium(m, key=f'preview_{lat}_{lon}', use_container_width=True, height=420, returned_objects=[])
    st.markdown(f'**Selected location:** {label}')
    st.write(f'Latitude: {lat:.5f}° | Longitude: {lon:.5f}°')
    st.caption('GLDAS represents modeled runoff on a 0.25-degree grid. Check the marker carefully; ocean or unavailable cells cannot be analyzed.')
    confirmed = st.checkbox('I confirm this is the intended analysis location', key='runoff_confirmed', help='Verify the map and coordinates before running analysis.')
if run:
    st.session_state.pop('result',None)
    try:
        with st.spinner('Retrieving and checking observations...'):
            if source != 'Upload monthly CSV' and start>=end: raise ValueError('End date must follow start date.')
            if source.startswith('USGS'):
                y=usgs(site,start,end); unit='ft³/s'; location=site
            elif source.startswith('NASA'):
                if not confirmed: raise ValueError('Confirm the selected location in the main panel, then click Run analysis again.')
                credentials=dict(st.secrets['earth_engine']); project=credentials.pop('ee_project',credentials.get('project_id'))
                y=gldas(lat,lon,start,end,credentials,project,mode=='Original notebook'); unit='kg/m²/s' if mode=='Original notebook' else 'mm/day'; location=f'{lat}, {lon}'
            else:
                if upload is None: raise ValueError('Upload a CSV first.')
                frame=pd.read_csv(upload); idx=pd.to_datetime(frame['date']).dt.to_period('M').dt.to_timestamp()
                y=pd.Series(pd.to_numeric(frame['observed'],errors='raise').to_numpy(),index=idx).sort_index().asfreq('MS'); unit=unit_csv; location=upload.name
            if source != 'Upload monthly CSV':
                # Exclude boundary months when the requested date range is partial.
                if start.day != 1: y=y.iloc[1:]
                if end.day != pd.Timestamp(end).days_in_month or end>=date.today(): y=y.iloc[:-1]
            if y.isna().any() or (y<0).any(): raise ValueError('Missing or negative monthly observations detected. Choose a continuous valid period.')
            if len(y)-holdout < max(36,3*season): raise ValueError('Choose a longer history or shorter validation period.')
        # Select models using training data only, then evaluate unseen months.
        train=y.iloc[:-holdout]; test=y.iloc[-holdout:]
        bar=st.progress(0.,text='Selecting model on training data')
        model,scores=fit_model(train,season,mode,lambda x:bar.progress(x,text='Selecting model on training data'))
        validation=predict(model,holdout); results=metrics(test,validation.forecast)
        # Refit the selected specification on all available observations.
        from statsmodels.tsa.statespace.sarimax import SARIMAX
        full=SARIMAX(y,order=model.model.order,seasonal_order=model.model.seasonal_order).fit(disp=False)
        future=predict(full,horizon); bar.empty()
        st.session_state.result=dict(y=y,train=train,test=test,validation=validation,future=future,results=results,scores=scores,unit=unit,location=location,source=source,mode=mode,order=str(full.model.order),seasonal=str(full.model.seasonal_order),converged=bool(full.mle_retvals.get('converged',False)))
    except Exception as exc:
        st.error(f'Analysis failed: {exc}')

home, history, forecast, evaluation, download, about = st.tabs(['Home','Historical analysis','Forecast','Model evaluation','Downloads','About & Help'])
with home:
    st.markdown('Explore monthly river discharge or surface runoff and forecast future values using seasonal ARIMA. Select a dataset and settings in the sidebar, then run the analysis. This educational tool is not an operational flood warning system.')
    st.info('USGS measures river discharge; GLDAS estimates land-surface runoff. These are different physical quantities.')
if 'result' in st.session_state:
    r=st.session_state.result
    st.caption(f"Displayed analysis: {r['source']} | {r['location']} | {r['mode']}")
    with history:
        st.markdown('Explore monthly observations and their descriptive statistics. The horizontal axis is calendar time; the vertical axis is the monthly mean of the selected variable.')
        st.plotly_chart(historical_chart(r['y'],r['unit'],r['source']),use_container_width=True)
        st.dataframe(r['y'].describe().rename('Observed values'))
        st.caption('Count = number of months; mean = average; std = standard deviation; 25%, 50%, 75% = quartiles; min/max = smallest/largest values.')
    with forecast:
        st.markdown('Predict future monthly values using the selected seasonal time-series model.')
        st.write(f"SARIMA {r['order']} × {r['seasonal']}")
        if not r['converged']: st.warning('Final model did not converge; interpret results cautiously.')
        st.plotly_chart(chart(r['y'],r['future'],r['unit'],'Future forecast',r['source']),use_container_width=True)
        st.plotly_chart(chart(r['y'].tail(24),r['future'],r['unit'],'Detailed forecast (last 24 observed months)',r['source']),use_container_width=True)
        st.dataframe(r['future'])
        st.caption('Nominal 95% model-based intervals and predictions are clipped at zero; coverage is not guaranteed.')
    with evaluation:
        st.markdown('Assess forecast accuracy on the most recent months excluded from model training. Lower MAE and RMSE are better; higher NSE is better.')
        cols=st.columns(3)
        for col,(name,value) in zip(cols,r['results'].items()): col.metric(name, f'{value:,.3f}' if name=='R² / NSE' else f'{value:,.2f}', help={'MAE':'Mean absolute error, in the observation unit.','RMSE':'Root mean squared error, in the observation unit; emphasizes large errors.','R² / NSE':'1 minus squared prediction error divided by observed variation around the validation mean. 1 is perfect; 0 equals the observed-mean reference; negative is worse.'}[name])
        st.plotly_chart(chart(r['y'].tail(len(r['test'])+12),r['validation'],r['unit'],'Held-out validation',r['source']),use_container_width=True)
        st.caption('Model selection excludes validation months. R² / NSE uses the held-out observed mean as reference.')
        st.caption('AIC (Akaike information criterion): lower values indicate a better fit-complexity tradeoff on the same training data. p/q are nonseasonal AR/MA orders; P/Q are seasonal AR/MA orders. Converged indicates successful numerical optimization.')
        st.dataframe(r['scores'])
    with download:
        st.markdown('Download historical observations, forecasts, validation results, candidate models, accuracy metrics, metadata and an interactive HTML chart.')
        buffer=io.BytesIO()
        with zipfile.ZipFile(buffer,'w',zipfile.ZIP_DEFLATED) as z:
            for name,data in [('historical',r['y']),('forecast',r['future']),('validation',r['validation'].join(r['test'].rename('observed'))),('candidate_models',r['scores']),('metrics',pd.Series(r['results']))]: z.writestr(name+'.csv',data.to_csv())
            z.writestr('forecast.html',chart(r['y'],r['future'],r['unit'],'Future forecast',r['source']).to_html())
            z.writestr('metadata.txt','\n'.join(f'{k}: {r[k]}' for k in ['source','location','unit','mode','order','seasonal','converged']))
        st.download_button('Download analysis ZIP',buffer.getvalue(),'HydroForecast_results.zip','application/zip')
else:
    for tab in [history,forecast,evaluation,download]:
        with tab: st.info('Run an analysis to view results.')
with about:
    st.markdown("""### About HydroForecast
HydroForecast explores historical monthly hydrological observations and uses Seasonal Autoregressive Integrated Moving Average (SARIMA) models to forecast future values. It is an educational and research tool, not a flood warning system.

### How to run the application
1. Open **Analysis settings** in the sidebar. On a phone or narrow screen, use the top-left sidebar control.
2. Choose **USGS streamflow**, **NASA GLDAS-2 runoff**, or **Upload monthly CSV**.
3. For USGS, enter a station ID (for example `08062500`). For NASA, search by city, click the map, or edit the side-by-side coordinate fields. Verify the red marker and confirm the location before running. NASA requires server-side Earth Engine credentials. For CSV, upload consecutive monthly records with `date` and `observed` columns and specify the unit.
4. Choose historical start and end dates for USGS or NASA. The notebook's GLDAS example range is January 2003 through October 2024; actual availability depends on the dataset.
5. Choose **Fast** model search for initial runs, a seasonal period of 12 months for annual seasonality, a forecast horizon (e.g., 6 months), and a validation period (e.g., 12 months). At least 36 training months are required, or three seasonal cycles if longer.
6. Click **Run analysis** once and wait for completion. Advanced searches may be slow. If Streamlit reports CPU throttling, wait for the stated expiry and avoid repeated runs.
7. Review the historical analysis, forecast and model evaluation tabs. Download results for further analysis.

### What each tab does
| Tab | Purpose |
|---|---|
| Home | Introduces the application and data sources. |
| Historical analysis | Displays monthly observations and descriptive statistics. |
| Forecast | Displays future predictions, uncertainty intervals and a detailed recent-period chart. |
| Model evaluation | Compares predictions with withheld observations and lists candidate models. |
| Downloads | Exports data, metrics, model settings and an interactive chart. |
| About & Help | Provides instructions, definitions, credits and references. |

### Variables and chart axes
| Term | Definition |
|---|---|
| Calendar month (X-axis) | Time of the observation or prediction, shown by month and year. |
| River discharge (Y-axis, USGS) | Volume of water passing a river cross-section per second; monthly mean daily discharge in cubic feet per second (ft³/s). |
| Surface runoff (Y-axis, GLDAS) | Modeled water leaving the land surface; monthly mean daily runoff in mm/day, not monthly total. Original notebook mode retains raw flux in kg/m²/s. |
| Uploaded observations (Y-axis) | Monthly values in the unit supplied by the user. |
| Observed | Historical measured or modeled source values. |
| Forecast | Model-predicted monthly values. |
| 95% model interval | Nominal model-based prediction interval; actual coverage is not guaranteed, particularly after clipping at zero. |

### Model settings and evaluation
SARIMA is a statistical time-series forecasting model. Its notation is (p,d,q) × (P,D,Q,s). Lowercase terms describe nonseasonal behavior; uppercase terms describe seasonal behavior. p/P are autoregressive orders (past values), d/D are differencing orders (changes used to reduce trends), q/Q are moving-average orders (past prediction errors), and s is the seasonal cycle length in months. This application fixes d and D at 1.

- **MAE (Mean Absolute Error):** average absolute difference between observed and predicted values, in the original measurement unit.
- **RMSE (Root Mean Squared Error):** square root of mean squared errors, in the original unit; penalizes large errors more strongly.
- **NSE (Nash–Sutcliffe Efficiency):** equivalent here to the residual-based R² score. A value of 1 is perfect, 0 matches the observed validation mean reference, and negative values are worse than that reference.
- **AIC (Akaike Information Criterion):** compares model fit and complexity on the same training data; lower is preferred.
- **Validation months:** recent observations withheld from training to test forecasting accuracy. The selected specification is then refitted using all observations for future prediction.

### Limitations
USGS discharge and GLDAS runoff are different physical quantities. SARIMA may miss abrupt floods, droughts or changing hydrological conditions. Wide intervals indicate substantial model uncertainty. Original notebook mode is a methodological comparison, not a verified exact numerical reproduction.

### Credits
Original notebook: Qianjin Zheng and Adnan Rajib, H2I Lab, University of Texas at Arlington. Streamlit adaptation: [Mohammad Shaito](https://sites.google.com/view/mohammad-shaito/).

### Sources
[H2I Lab](https://www.adnanrajib.com/) · [USGS](https://waterdata.usgs.gov/) · [GLDAS catalog](https://developers.google.com/earth-engine/datasets/catalog/NASA_GLDAS_V022_CLSM_G025_DA1D) · [SARIMAX](https://www.statsmodels.org/stable/generated/statsmodels.tsa.statespace.sarimax.SARIMAX.html)
""")
