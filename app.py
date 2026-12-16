# READER GUIDE: Comments explain the scientific purpose and the Python workflow.
# Lines beginning with # are explanatory notes and are not executed.
# This module is part of HydroForecast; see README.md for setup and module relationships.

"""HydroForecast: user interface and coordination of the analysis modules."""
# Build the web interface and manage browser-session state.
import streamlit as st
# Work with dated observations and tables.
import pandas as pd
# Work with calendar dates.
from datetime import date
# Create in-memory files for downloads.
import io, zipfile
from time import perf_counter
from html import escape
# Retrieve information from remote web services.
import requests
# Build interactive geographic maps.
import folium
# Connect Folium maps to Streamlit and receive user interactions.
from streamlit_folium import st_folium
# Import data retrieval functions from the neighboring hydrology.py module.
from hydrology import usgs, gldas, station_metadata, nearby_stations, retry_get
# Import model fitting and prediction from forecasting.py.
from forecasting import fit_model, predict
# Import accuracy calculations from evaluation.py.
from evaluation import metrics, compare_models, rolling_validation
# Import chart-building functions from visualization.py.
from visualization import chart, historical_chart, rolling_metric_chart, rolling_prediction_chart, residual_chart, metric_table, testing_period
from ast import literal_eval

# Configure the browser title, icon and wide page layout before rendering widgets.
st.set_page_config(page_title='HydroForecast', page_icon='💧', layout='wide')
# Display the application name.
st.title('HydroForecast')
st.caption('Hydrological time-series analysis and forecasting | v1.4.7')
# Match the ClimateWise header and preserve original notebook attribution.
# Credit the Streamlit developer and link to the developer website.
st.markdown("Developed by **[Mohammad Shaito, PhD](https://sites.google.com/view/mohammad-shaito/)**")
# Introduce the scientific purpose of the application.
st.write("Explore historical river discharge at United States Geological Survey (USGS) monitoring stations and modeled surface runoff at land locations worldwide, forecast future monthly hydrological conditions, and evaluate prediction accuracy using seasonal autoregressive integrated moving average (SARIMA) models.")
# Preserve attribution to the original notebook developers.
st.caption("Original notebook by Qianjin Zheng and Adnan Rajib, Hydrology and Hydroinformatics Innovation (H2I) Lab, University of Texas at Arlington.")
# Show sidebar guidance on narrow screens only (phones and small tablets).
# Render the following multiline content as formatted interface text or HTML.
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
icon in the upper-left corner to open the Hydrological analysis settings menu.
</div>
""", unsafe_allow_html=True)

# Provide concise engineering context without hiding the analysis controls.
with st.expander('About HydroForecast', expanded=False):
    st.markdown("""**Purpose and audience.** A research and teaching tool for civil engineers, hydrologists and students investigating seasonal water availability and historical hydrological variability.

**Method.** Seasonal autoregressive integrated moving average (SARIMA) models use past observations to estimate future monthly values. Recent historical months are withheld to evaluate forecast accuracy.

**Hydrological data sources.** USGS provides measured river discharge; The National Aeronautics and Space Administration (NASA) Global Land Data Assimilation System (GLDAS) provides modeled land-surface runoff. These are different physical quantities. Comma-separated values (CSV) input supports other monthly records.

**Limitations.** This is not an operational flood warning system. Statistical forecasts do not explicitly represent future weather or physical watershed processes.

**References:** [USGS](https://waterdata.usgs.gov/) · [NASA GLDAS](https://ldas.gsfc.nasa.gov/gldas) · [SARIMA methodology](https://doi.org/10.18637/jss.v027.i03) · [Forecast accuracy](https://otexts.com/fpp3/accuracy.html). Cite HydroForecast v1.4.7 and acknowledge the original H2I Lab notebook.""")
# Keep the three steps short so the location controls remain near the top.
st.markdown('### Analysis workflow')
steps = st.columns(3)
steps[0].markdown('**1. Select data**\n\nChoose a source in the sidebar and a location or CSV file.')
steps[1].markdown('**2. Configure**\n\nSet historical dates, seasonal cycle and testing period.')
steps[2].markdown('**3. Analyze**\n\nRun the analysis below and inspect the results.')
with st.expander('Choose the appropriate data source', expanded=False):
    st.markdown("""| Source | Engineering quantity | Coverage |
|---|---|---|
| USGS streamflow | Measured river discharge (ft³/s) | US and supported territories |
| NASA GLDAS-2 runoff | Modeled surface runoff (mm/day in Fast/Advanced; kg/m²/s in Original notebook) | Near-global land, 0.25° grid |
| Upload monthly CSV | User-defined monthly quantity and unit | Any location with suitable data |
""")

# Store the confirmed location independently of widget reruns.
# Initialize the default location only once per browser session, not on every interaction.
if 'runoff_location' not in st.session_state:
    # Store Dallas as latitude, longitude and human-readable label.
    st.session_state.runoff_location = (32.78, -96.80, 'Dallas, Texas, USA (default)')

def map_pin(color):
    """Draw a self-contained map pin without external icon images or fonts."""
    return folium.DivIcon(icon_size=(22, 30), icon_anchor=(11, 29),
        class_name='hydro-map-pin', html=f'<svg xmlns="http://www.w3.org/2000/svg" width="22" height="30" viewBox="0 0 22 30"><path d="M11 29 C8 23 1 16 1 11 A10 10 0 0 1 21 11 C21 16 14 23 11 29Z" fill="{color}" stroke="white" stroke-width="1.5"/><circle cx="11" cy="11" r="3.5" fill="white"/></svg>')

@st.cache_data(ttl=3600, show_spinner=False)
# Translate a place name into geographic coordinates using Open-Meteo geocoding.
def search_places(query):
    """Search only when requested; no autocomplete requests to the provider."""
    # Send a city search request; limit results to ten and wait at most 15 seconds.
    response = retry_get('https://geocoding-api.open-meteo.com/v1/search',
                            params={'name': query, 'count': 10, 'language': 'en', 'format': 'json'}, timeout=15)
    # Report unsuccessful HTTP requests as exceptions.
    response.raise_for_status()
    # Extract the matching places, or return an empty list if none exist.
    return response.json().get('results', [])

# Centralize location changes so coordinates, map and analysis refer to the same point.
def choose_location(lat, lon, label, preserve_view=False):
    """Update the single source of truth for the map and analysis."""
    # Reject coordinates outside geographic bounds; this does not guarantee a land cell.
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError('Coordinates are outside valid geographic ranges.')
    # Save numeric coordinates and a display label for subsequent analysis.
    st.session_state.runoff_location = (float(lat), float(lon), label)
    # Recenter the map for city or manual selection, but preserve the view for map clicks.
    if not preserve_view:
        # Store the map's visible center independently of the chosen point.
        st.session_state.runoff_map_center = (float(lat), float(lon))
        # Store the map zoom level for the next render.
        st.session_state.runoff_map_zoom = 10
    # Remove obsolete state so old results or confirmations are not reused.
    # Remove obsolete state so old results or confirmations are not reused.
    st.session_state.pop('confirmed_location', None)
    # Remove obsolete state so old results or confirmations are not reused.
    st.session_state.pop('runoff_confirmed', None)
    # Synchronize the latitude widget with the chosen point.
    st.session_state['coordinate_lat'] = float(lat)
    # Synchronize the longitude widget with the chosen point.
    st.session_state['coordinate_lon'] = float(lon)

# Build the controls in the collapsible analysis settings panel.
with st.sidebar:
    st.header('Hydrological analysis settings')
    # Choose measured USGS discharge, modeled NASA runoff or user-provided monthly data.
    st.caption('USGS = United States Geological Survey; NASA GLDAS = National Aeronautics and Space Administration Global Land Data Assimilation System; CSV = comma-separated values.')
    source = st.radio('Hydrological data source', ['USGS streamflow','NASA GLDAS-2 runoff','Upload monthly CSV'], help='USGS: measured river discharge in the United States. GLDAS: modeled land-surface runoff worldwide where data are available. CSV: your own monthly observations.')
    # Explain geographic coverage directly below the selected data source.
    if source == 'USGS streamflow':
        st.caption('United States and supported territories: measured river discharge at available USGS monitoring stations.')
    elif source == 'NASA GLDAS-2 runoff':
        st.caption('Near-global land coverage: modeled surface runoff. No monitoring station is required.')
    else:
        st.caption('Any geographic location: upload your own monthly hydrological data.')
    # Choose the size of the candidate SARIMA search; larger searches require more computation.
    mode = st.selectbox('Forecasting model selection', ['Fast','Advanced','Original notebook'], help='Fast tests 16 candidate models; Advanced tests 81; Original notebook tests 256 and uses the original fixed seasonal specification. Larger searches require more CPU time.')
    # Set the repeating seasonal cycle in months; original notebook mode fixes it at four.
    season = 4 if mode=='Original notebook' else st.selectbox('Seasonal cycle (months)', [12,4,6], help='Number of months in a repeating cycle: 12 for annual, 6 for semiannual, 4 for a four-month cycle. Original notebook mode fixes this at 4.')
    # Choose how many future monthly values to predict.
    horizon = st.slider('Months to forecast',1,12,6, help='Number of future monthly values to predict after the last available complete month.')
    # Reserve recent months for an independent chronological validation.
    holdout = st.slider('Historical months reserved for testing',3,24,12, help='Number of most recent months withheld from training to evaluate predictions against known observations.')
    # Only online datasets need a user-selected date range.
    if source != 'Upload monthly CSV':
        # Set the first requested historical date.
        start = st.date_input('Historical record start date',date(2003,1,1), help='First requested historical date. Prefer the first day of a month.')
        # Set the last requested historical date, with a source-specific default.
        end = st.date_input('Historical record end date',date(2024,10,31) if source.startswith('NASA') else date.today(), help='Last requested historical date. Partial boundary months are excluded; data availability depends on the source.')
    # Show or process settings for measured river discharge.
    if source.startswith('USGS'):
        # Keep the gauge identifier as text to preserve leading zeros.
        st.caption('Choose a monitoring station in the main panel.')
        st.markdown('[Find a USGS monitoring station](https://waterdata.usgs.gov/)')
    # Show or process settings for modeled surface runoff.
    elif source.startswith('NASA'):
        st.caption('Choose and confirm the runoff location in the main panel.')
    else:
        # Accept a CSV file containing dates and numeric observations.
        upload = st.file_uploader('CSV with date and observed columns',type='csv', help='Provide date and observed columns, one nonnegative numeric observation per consecutive month.')
        # Let the researcher specify the physical unit of their uploaded values.
        unit_csv = st.text_input('Measurement unit','User-defined units', help='Enter the physical measurement unit used in your CSV, for example m³/s.')
    # A button click triggers the retrieval, validation and forecasting workflow.
    sidebar_run = st.button('Run hydrological analysis', key='sidebar_run', type='primary', help='Retrieve data, select a model, evaluate withheld months and generate future forecasts.')

# Explain the fixed four-month seasonal period used by this mode.
if mode=='Original notebook':
    st.sidebar.caption('Original seasonal period: 4 months.')
# Station selection uses real gauge identifiers, not arbitrary map coordinates.
if source.startswith('USGS'):
    st.subheader('Select a USGS monitoring station')
    method = st.radio('Station selection method', ['Enter station ID', 'Search by city', 'Select station on map'], horizontal=True)
    # Invalidate station searches whenever the selection method changes.
    def clear_station_search():
        for key in ('gauges', 'usgs_search_center', 'selected_site', 'checked_station', 'last_gauge_click', 'usgs_station_notice', 'usgs_station_view'):
            st.session_state.pop(key, None)
        st.session_state.usgs_search_revision = st.session_state.get('usgs_search_revision', 0) + 1
    if st.session_state.get('usgs_method') != method:
        clear_station_search()
        st.session_state.pop('usgs_places', None)
        st.session_state.usgs_method = method
    site = st.session_state.get('selected_site', '08062500' if method == 'Enter station ID' else '')
    if method == 'Enter station ID':
        site = st.text_input('USGS station ID', site).strip()
    else:
        # Search around a city or a user-selected map center; limit the geographic query.
        unsupported_country = False
        if method == 'Search by city':
            city = st.text_input('City or place', 'Dallas')
            # Never retain stations or city matches from a different query.
            if st.session_state.get('usgs_city_query') != city.strip():
                clear_station_search()
                st.session_state.usgs_places = []
                st.session_state.usgs_city_query = city.strip()
                st.session_state.usgs_city_searched = False
            if st.button('Find matching cities'):
                clear_station_search()
                st.session_state.usgs_places = []
                st.session_state.usgs_city_searched = True
                try:
                    with st.spinner('Searching for city...', show_time=True):
                        st.session_state.usgs_places = search_places(city.strip()) if len(city.strip()) >= 2 else []
                except Exception as exc: st.error(str(exc))
            if st.session_state.get('usgs_city_searched') and not st.session_state.get('usgs_places'):
                st.warning('No matching city found. Please enter a valid city or place name, or try again.')
            places = st.session_state.get('usgs_places', [])
            if places:
                place = st.selectbox('Matching city', places, format_func=lambda x: ', '.join(str(x.get(k,'')) for k in ['name','admin1','country']))
                center = (place['latitude'], place['longitude'])
                # Do not query the USGS network for cities outside its usual coverage.
                country_code = str(place.get('country_code', '')).upper()
                unsupported_country = bool(country_code and country_code not in {'US','PR','VI','GU','AS','MP','UM'})
            else: center = None
        else:
            # Click the overview map to define a search area, then retrieve real gauges.
            center = st.session_state.get('usgs_center', (32.78,-96.80))
            st.caption('Click an area on this map to set the search center. Nearby monitoring stations will appear on the station map below.')
            overview = folium.Map(location=center, zoom_start=7, tiles='OpenStreetMap')
            folium.Marker(center, icon=map_pin('#666666'), tooltip='Search center (not a monitoring station)').add_to(overview)
            event = st_folium(overview, key='usgs_area_' + str(center), height=300, returned_objects=['last_clicked'])
            click = event.get('last_clicked')
            if click:
                new_center = (click['lat'], click['lng'])
                if new_center != center:
                    st.session_state.usgs_center = new_center
                    st.rerun()
            st.caption(f'Search center: {center[0]:.4f}, {center[1]:.4f}')
        if st.session_state.get('usgs_search_center') != center:
            clear_station_search()
            st.session_state.usgs_search_center = center
        alternative = 'Select NASA GLDAS-2 runoff for modeled land runoff, or upload a monthly CSV of local streamflow observations.'
        if unsupported_country:
            st.warning('USGS streamflow station search is not supported for this country. ' + alternative)
        search_requested = st.button('Find nearby streamflow stations', disabled=center is None or unsupported_country)
        # Automatically discover stations on first opening map mode and after changing its search center.
        auto_search = method == 'Select station on map' and 'gauges' not in st.session_state
        if search_requested or auto_search:
            clear_station_search()
            st.session_state.usgs_search_center = center
            try:
                with st.spinner('Finding nearby monitoring stations...', show_time=True):
                    st.session_state.gauges = nearby_stations(*center)
                if not st.session_state.gauges:
                    st.session_state.usgs_station_notice = 'No USGS streamflow stations found in this search area. Try another location. ' + alternative
            except requests.exceptions.HTTPError as exc:
                st.session_state.gauges = []
                if exc.response is not None and exc.response.status_code == 404:
                    st.session_state.usgs_station_notice = 'No USGS streamflow stations were returned for this area. ' + alternative
                else:
                    st.session_state.usgs_station_notice = 'USGS station search is temporarily unavailable. Please try again later.'
            except Exception:
                st.session_state.gauges = []
                st.session_state.usgs_station_notice = 'Unable to retrieve USGS stations. Please try again later.'
        if st.session_state.get('usgs_station_notice') and not unsupported_country:
            st.warning(st.session_state.usgs_station_notice)
        gauges = st.session_state.get('gauges', []) if center is not None and not unsupported_country else []
        site = st.session_state.get('selected_site', '')
        if site not in [g['id'] for g in gauges]:
            site = ''
        if gauges:
            # Match marker clicks by coordinates or the complete station tooltip.
            ids = [g['id'] for g in gauges]
            lookup = {g['id']: g for g in gauges}
            labels = {g['id']: escape(str(g['name'])) + ' (' + g['id'] + ')' for g in gauges}
            base_key = 'usgs_gauges_' + str(st.session_state.get('usgs_search_revision', 0))
            choice_key = 'gauge_choice_' + base_key
            # Rebuild the map when selection changes so the red icon is actually rendered.
            map_key = base_key + '_' + (site or 'none')
            view = st.session_state.get('usgs_station_view', {})
            gm = folium.Map(location=view.get('center', center), zoom_start=view.get('zoom', 9), tiles='OpenStreetMap')
            for g in gauges:
                color = '#d62728' if g['id'] == site else '#1769aa'
                folium.Marker([g['lat'], g['lon']], icon=map_pin(color),
                              tooltip=labels[g['id']], popup=folium.Popup(labels[g['id']]),
                              z_index_offset=1000 if g['id'] == site else 0).add_to(gm)
            st.caption('Blue pins: available stations. Red pin: selected station. Click a pin or choose a station from the list below.')
            event = st_folium(gm, key=map_key, height=420, use_container_width=True,
                              returned_objects=['last_object_clicked_tooltip', 'last_object_clicked', 'center', 'zoom']) or {}
            clicked_label = event.get('last_object_clicked_tooltip')
            clicked = next((i for i in ids if labels[i] == clicked_label or i == clicked_label), None)
            point = event.get('last_object_clicked')
            if clicked is None and point:
                nearest = min(gauges, key=lambda g: (g['lat']-point['lat'])**2 + (g['lon']-point['lng'])**2)
                if abs(nearest['lat']-point['lat']) < 0.00001 and abs(nearest['lon']-point['lng']) < 0.00001:
                    clicked = nearest['id']
            if clicked in ids and clicked != site:
                # Preserve the current map view and synchronize the list before rerendering.
                c = event.get('center')
                if isinstance(c, dict) and 'lat' in c and 'lng' in c:
                    st.session_state.usgs_station_view = {'center': [c['lat'], c['lng']], 'zoom': event.get('zoom') or 9}
                st.session_state[choice_key] = clicked
                st.session_state.selected_site = clicked
                st.session_state.checked_station = lookup[clicked]
                st.rerun()
            selected = st.selectbox('Available stations', ids, index=ids.index(site) if site in ids else None,
                                    placeholder='Choose a monitoring station', key=choice_key,
                                    format_func=lambda x: lookup[x]['name'] + ' (' + x + ')')
            if st.button('Use selected station', disabled=selected is None):
                st.session_state.selected_site = selected
                st.session_state.checked_station = lookup[selected]
                st.rerun()
        else: st.caption('No station pins to display. Choose another search area or retry the station search.')
    st.session_state.selected_site = site
    # Retrieve full station metadata automatically, once per selected station per session.
    if not site:
        st.caption('No station selected. Choose a valid station before running analysis.')
    else:
        @st.cache_data(ttl=3600, show_spinner=False)
        def cached_station_details(station_id):
            return station_metadata(station_id)

        checked = st.session_state.get('checked_station', {})
        try:
            with st.spinner('Retrieving USGS station details...', show_time=True):
                checked = cached_station_details(site)
            st.session_state.checked_station = checked
        except Exception:
            st.warning('Full station details could not be retrieved. Check the station ID or try again later.')
        if checked.get('id') == site:
            st.write(f"**Selected station:** {checked['name']} ({site})")
            st.write(f"Latitude: {checked['lat']:.5f}° | Longitude: {checked['lon']:.5f}°")
            # Show optional fields without inventing values or implying continuous records.
            with st.expander('Station details', expanded=False):
                def available(key, unit=''):
                    value = checked.get(key)
                    return f'{value}{unit}' if pd.notna(value) and str(value).strip() else 'Not available'
                st.write('**Data provider:** USGS')
                st.write('**Variable requested:** Daily mean river discharge (00060), aggregated monthly')
                st.write('**Measurement unit:** ft³/s')
                st.write('**Drainage area:** ' + available('drain_area_va', ' mi²'))
                st.write('**Station elevation:** ' + available('alt_va', ' ft'))
                st.write('**Elevation datum:** ' + available('alt_datum_cd'))
                st.write('**Hydrologic unit code:** ' + available('huc_cd'))
                st.write('**First cataloged daily mean discharge date:** ' + available('record_start'))
                st.write('**Last cataloged daily mean discharge date:** ' + available('record_end'))
                st.caption('Catalog dates do not guarantee continuous observations or current monitoring status.')
        st.markdown(f'[Official USGS station information](https://waterdata.usgs.gov/monitoring-location/{site}/)' if site.isdigit() else 'Enter a numeric USGS station ID.')

# Show the geographic selection panel only for NASA runoff.
if source.startswith('NASA'):
    # Apply a queued map selection before constructing the coordinate widgets.
    if 'pending_map_location' in st.session_state:
        # Unpack the saved location into the shared location-update function.
        choose_location(*st.session_state.pop('pending_map_location'))
    st.subheader('Select a location')
    # Explain the international coverage and limitations before location selection.
    st.info('NASA GLDAS-2 provides modeled surface runoff across near-global land areas. Select a location in any country within the dataset coverage. No monitoring station is required. Oceans and masked or unavailable grid cells cannot be analyzed.')
    st.markdown('[NASA GLDAS-2.2 dataset information](https://developers.google.com/earth-engine/datasets/catalog/NASA_GLDAS_V022_CLSM_G025_DA1D)')
    st.write('Search for a city, click the map, or enter coordinates. The red marker identifies the selected GLDAS grid-cell location, not a flood or monitoring station.')
    # Offer city search, map selection or manual coordinates.
    method = st.radio('Location selection method', ['Search by city','Select on map','Enter coordinates manually'], horizontal=True, help='Search by city name and choose the matching country/region, click a point on the map, or enter decimal degrees.')
    # Display the city-search controls only in city mode.
    if method == 'Search by city':
        # Group the query and submit button so typing does not trigger network requests.
        with st.form('place_search'):
            # Collect a city or place name from the user.
            query = st.text_input('City or place name', placeholder='Dallas', help='Enter a city name, then select the matching region and country from the results.')
            # Submit the city search explicitly.
            search = st.form_submit_button('Search')
        # Perform the network request only after the Search button is pressed.
        if search:
            # Handle errors from this operation without crashing the interface.
            try:
                # Save matching locations; ignore queries shorter than two characters.
                with st.spinner('Searching for city...', show_time=True):
                    st.session_state.place_results = search_places(query.strip()) if len(query.strip()) >= 2 else []
                if not st.session_state.place_results: st.warning('No matches. Try another city name or use the map.')
            except requests.RequestException:
                st.session_state.place_results = []
                st.error('Location search unavailable. Use the map or manual coordinates.')
        # Retrieve saved search results across page reruns.
        places = st.session_state.get('place_results', [])
        # Only display the selection list when matches exist.
        if places:
            # Build a readable label with city, region, country and coordinates.
            def place_label(i):
                # Retrieve the selected result from the list by its index.
                p = places[i]
                # Combine available administrative names and rounded coordinates.
                return ', '.join(str(p[k]) for k in ('name','admin1','country') if p.get(k)) + f" ({p['latitude']:.4f}, {p['longitude']:.4f})"
            # Let the user disambiguate cities with the same name.
            selected = st.selectbox('Matching locations', range(len(places)), format_func=place_label, help='Check the region and country before selecting.')
            # Apply the chosen city only after explicit confirmation of the search result.
            if st.button('Use selected location'):
                # Read the chosen city's coordinates and update shared location state.
                p = places[selected]; choose_location(p['latitude'], p['longitude'], place_label(selected))
    # Keep coordinates visible for every selection method. Search and map
    # selections synchronize these widgets before they are rendered.
    # Initialize the coordinate widgets from the current selected location.
    if 'coordinate_lat' not in st.session_state:
        st.session_state.coordinate_lat = st.session_state.runoff_location[0]
        st.session_state.coordinate_lon = st.session_state.runoff_location[1]

    # Run this callback when a manual coordinate field changes.
    def coordinates_changed():
        """Apply a valid manual edit before the next page render."""
        # Use both current widget values to update the selected point.
        choose_location(st.session_state.coordinate_lat,
                        st.session_state.coordinate_lon,
                        'Manually selected location')

    st.markdown('**Geographic coordinates**')
    # Place latitude and longitude side by side.
    left, right = st.columns(2)
    # Accept latitude between -90 and 90; editing is enabled only in manual mode.
    left.number_input('Latitude (°)', min_value=-90.0, max_value=90.0,
                      step=0.00001, format='%.5f', key='coordinate_lat',
                      on_change=coordinates_changed, disabled=method != 'Enter coordinates manually',
                      help='Position north or south of the equator. Negative means south.')
    # Accept longitude between -180 and 180; editing is enabled only in manual mode.
    right.number_input('Longitude (°)', min_value=-180.0, max_value=180.0,
                       step=0.00001, format='%.5f', key='coordinate_lon',
                       on_change=coordinates_changed, disabled=method != 'Enter coordinates manually',
                       help='Position east or west of the prime meridian. Negative means west.')
    st.caption('Enter latitude from −90 to 90 and longitude from −180 to 180. Use negative values for south and west.')
    # Read the current authoritative location for map display and data retrieval.
    lat, lon, label = st.session_state.runoff_location
    # Keep the viewport independent of the selected point.
    # Restore the visible map center, defaulting to the selected location.
    view_center = st.session_state.get('runoff_map_center', (lat, lon))
    # Restore the current zoom level or use the default.
    view_zoom = st.session_state.get('runoff_map_zoom', 10)
    # Create an OpenStreetMap basemap without the previous CARTO tile dependency.
    m = folium.Map(location=[lat, lon], zoom_start=10, tiles='OpenStreetMap')
    # Keep the selected pin in a separate map layer for dynamic updates.
    marker_layer = folium.FeatureGroup(name='Selected location')
    # Draw a red pin and show its coordinates on hover.
    folium.Marker([lat, lon], icon=map_pin('#d62728'), tooltip=f'Selected location: {lat:.5f}, {lon:.5f}').add_to(marker_layer)
    # Enable click events only in interactive map-selection mode.
    if method == 'Select on map':
        st.info('Click or tap anywhere on the map to select a location. The red pin and coordinates update automatically while the map keeps its current view.')
        # Handle the map component's event before the next Streamlit render.
        def map_clicked():
            # Read the map component's saved event data.
            event = st.session_state.get('runoff_interactive_map', {}) or {}
            # Retrieve the current visible map center, if supplied.
            center = event.get('center')
            # Check that the event includes both coordinates before saving the viewport.
            if isinstance(center, dict) and 'lat' in center and 'lng' in center:
                # Store the map's visible center independently of the chosen point.
                st.session_state.runoff_map_center = (float(center['lat']), float(center['lng']))
            # Save zoom only when the component supplies a value.
            if event.get('zoom') is not None:
                # Store the map zoom level for the next render.
                st.session_state.runoff_map_zoom = int(event['zoom'])
            # Retrieve the most recent point clicked on the map.
            clicked = event.get('last_clicked')
            # Ignore events that contain no clicked point.
            if clicked:
                # Convert the clicked coordinates to numeric latitude and longitude.
                point = (float(clicked['lat']), float(clicked['lng']))
                # Avoid reprocessing an identical stored click event.
                if point != st.session_state.get('last_map_click'):
                    # Remember the click so later reruns do not repeat it.
                    st.session_state.last_map_click = point
                    # Update the selected point without deliberately recentering the viewport.
                    choose_location(*point, 'Map-selected location', preserve_view=True)
        # Render the interactive map and request click, center and zoom events.
        st_folium(m, key='runoff_interactive_map', use_container_width=True,
                  height=420, returned_objects=['last_clicked', 'center', 'zoom'],
                  feature_group_to_add=marker_layer, center=view_center, zoom=view_zoom,
                  on_change=map_clicked)
    else:
        # Attach the pin to the preview map when click selection is disabled.
        marker_layer.add_to(m)
        # Render a preview map without returning click events to Python.
        st_folium(m, key=f'preview_{lat}_{lon}', use_container_width=True, height=420, returned_objects=[])
    st.markdown(f'**Selected location:** {label}')
    st.write(f'Latitude: {lat:.5f}° | Longitude: {lon:.5f}°')
    st.caption('GLDAS represents modeled runoff on a 0.25-degree grid. Check the marker carefully; ocean or unavailable cells cannot be analyzed.')
    # Require the user to verify the chosen NASA location before retrieving data.
    confirmed = st.checkbox('I confirm this is the intended analysis location', key='runoff_confirmed', help='Verify the map and coordinates before running analysis.')
# Both buttons feed the same analysis block; no duplicate model execution.
if source == 'Upload monthly CSV':
    st.subheader('Monthly data input')
    st.caption('Upload a CSV in the sidebar with date and observed columns, then specify its measurement unit.')
    if upload is not None:
        st.write(f'Selected file: {upload.name}')
if source != 'Upload monthly CSV' and (end.day != pd.Timestamp(end).days_in_month or end >= date.today()):
    st.caption('The requested end date includes a partial or unfinished month; the final month is excluded by the existing analysis workflow.')
st.caption('Review the sidebar settings and selected input before running. Fast mode is recommended for an initial analysis.')
main_run = st.button('Run hydrological analysis', key='main_run', type='primary')
run = sidebar_run or main_run
# Execute the scientific workflow only when either analysis button is pressed.
if run:
    started = perf_counter()
    status = st.status('Hydrological analysis in progress', expanded=True)
    bar = status.progress(0.0, text='Preparing observations')
    def stage(fraction, message):
        bar.progress(fraction, text=f'{message} | Elapsed: {perf_counter()-started:.1f} s')
    # Remove obsolete state so old results or confirmations are not reused.
    # Handle errors from this operation without crashing the interface.
    try:
        # Display a busy indicator while retrieving and checking observations.
        with st.spinner('Retrieving and checking observations...', show_time=True):
            # Only online datasets need a user-selected date range.
            if source != 'Upload monthly CSV' and start>=end: raise ValueError('Historical record end date must follow start date.')
            # Show or process settings for measured river discharge.
            if source.startswith('USGS'):
                # Call hydrology.py to retrieve monthly discharge and record its unit and station.
                if not site: raise ValueError('Select a valid USGS station before running analysis.')
                meta=cached_station_details(site); y=usgs(site,start,end); unit='ft³/s'; location=f"{meta['name']} ({site})"
            # Show or process settings for modeled surface runoff.
            elif source.startswith('NASA'):
                # Stop before NASA retrieval if the selected location has not been confirmed.
                if not confirmed: raise ValueError('Confirm the selected location in the main panel, then click Run hydrological analysis again.')
                # Read private Earth Engine credentials from Streamlit secrets and identify the Cloud project.
                credentials=dict(st.secrets['earth_engine']); project=credentials.pop('ee_project',credentials.get('project_id'))
                # Call hydrology.py for the selected grid location; record the correct runoff unit for the mode.
                y=gldas(lat,lon,start,end,credentials,project,mode=='Original notebook'); unit='kg/m²/s' if mode=='Original notebook' else 'mm/day'; location=f'{label} ({lat:.5f}, {lon:.5f})'; meta={'lat':lat,'lon':lon,'grid':'0.25 degree'}
            else:
                # Require an uploaded file before attempting to read it.
                if upload is None: raise ValueError('Upload a CSV first.')
                # Read the CSV and normalize each date to the first day of its calendar month.
                frame=pd.read_csv(upload)
                missing={'date','observed'}-set(frame.columns)
                if missing:
                    raise ValueError('CSV is missing required column(s): '+', '.join(sorted(missing))+'. Use date and observed as column headers.')
                idx=pd.to_datetime(frame['date'],errors='raise').dt.to_period('M').dt.to_timestamp()
                if idx.isna().any() or idx.duplicated().any():
                    raise ValueError('CSV must contain one valid date per calendar month, with no duplicate months.')
                # Convert observations to numeric values, sort by date and establish a monthly frequency.
                y=pd.Series(pd.to_numeric(frame['observed'],errors='raise').to_numpy(),index=idx).sort_index().asfreq('MS'); unit=unit_csv; location=upload.name; meta={}
            # Only online datasets need a user-selected date range.
            if source != 'Upload monthly CSV':
                # Exclude boundary months when the requested date range is partial.
                # Discard the first month when the requested start date is not its first day.
                if start.day != 1: y=y.iloc[1:]
                # Discard the last month when incomplete or not yet finished.
                if end.day != pd.Timestamp(end).days_in_month or end>=date.today(): y=y.iloc[:-1]
            # Reject missing monthly values and negative observations before fitting.
            if y.isna().any() or (y<0).any(): raise ValueError('Missing or negative monthly observations detected. Choose a continuous valid period.')
            # Require at least 36 training months or three seasonal cycles, whichever is larger.
            if len(y)-holdout < max(36,3*season): raise ValueError('Choose a longer history or shorter validation period.')
        # Select models using training data only, then evaluate unseen months.
        # Split the series chronologically: earlier months train the model, recent months test it.
        train=y.iloc[:-holdout]; test=y.iloc[-holdout:]
        # Show the progress of the candidate model search.
        stage(0.2, 'Selecting model on training data')
        # Call forecasting.py using only the training data and update the progress bar.
        with st.spinner('Selecting SARIMA model...', show_time=True):
            model,scores=fit_model(train,season,mode,lambda x:stage(0.2+0.5*x, f'Model candidates attempted: {x:.0%}'))
        # Predict withheld months and call evaluation.py to compare them with observations.
        with st.spinner('Evaluating withheld observations...', show_time=True):
            stage(0.75, 'Evaluating withheld observations'); validation=predict(model,holdout); results=metrics(test,validation.forecast)
        # Refit the selected specification on all available observations.
        # Import the statistical model class for the final full-history refit.
        from statsmodels.tsa.statespace.sarimax import SARIMAX
        # Refit the chosen model orders on all available observations after validation.
        stage(0.85, 'Refitting selected model on full history')
        with st.spinner('Refitting selected model...', show_time=True):
            full=SARIMAX(y,order=model.model.order,seasonal_order=model.model.seasonal_order).fit(disp=False)
        # Generate future predictions and remove the progress indicator.
        with st.spinner('Preparing forecast results...', show_time=True):
            future=predict(full,horizon); stage(0.95, 'Preparing results')
        # Store results and metadata so switching tabs does not require a new model fit.
        st.session_state.result=dict(y=y,train=train,test=test,validation=validation,future=future,results=results,scores=scores,unit=unit,location=location,source=source,mode=mode,order=str(full.model.order),seasonal=str(full.model.seasonal_order),metadata=meta, season=season, comparison=compare_models(train,test,validation), residuals=model.resid.iloc[max(season+1,model.loglikelihood_burn):], converged=bool(full.mle_retvals.get('converged',False)))
        st.session_state.result['requested_start'] = str(start) if source != 'Upload monthly CSV' else None
        st.session_state.result['requested_end'] = str(end) if source != 'Upload monthly CSV' else None
        st.session_state.result['analysis_seconds'] = perf_counter()-started
        stage(1.0, 'Analysis completed')
        status.update(label='Hydrological analysis completed', state='complete', expanded=False)
    except Exception as exc:
        status.update(label='Hydrological analysis failed', state='error')
        if isinstance(exc, requests.RequestException):
            st.error('Data service connection failed after retrying eligible requests. Please try again. Previous successful results are retained.')
        else:
            st.error(f'Analysis failed: {exc}')

# Show the completed analysis before the tabs, independently of pending settings.
if 'result' in st.session_state:
    r = st.session_state.result
    with st.container(border=True):
        st.subheader('Last successful analysis')
        st.write(f"**{r['source']} | {r['location']}**")
        if 'lat' in r['metadata']:
            st.write(f"Latitude: {r['metadata']['lat']} | Longitude: {r['metadata']['lon']}")
        if 'id' in r['metadata']:
            st.markdown(f"[USGS station {r['metadata']['id']}](https://waterdata.usgs.gov/monitoring-location/{r['metadata']['id']}/)")
        st.write(f"Historical period: {r['y'].index[0]:%b %Y} to {r['y'].index[-1]:%b %Y} | {len(r['y'])} months | {r['unit']}")
        st.write(f"Forecast: {r['future'].index[0]:%b %Y} to {r['future'].index[-1]:%b %Y} | Validation: {len(r['test'])} months | SARIMA {r['order']} × {r['seasonal']}")
        with st.expander('Understand the selected SARIMA model', expanded=False):
            st.write('Seasonal autoregressive integrated moving average (SARIMA) uses past values, differences and past prediction errors.')
            # Show the actual fitted orders, not a hard-coded example.
            st.table(pd.DataFrame({'Parameter': ['p','d','q','P','D','Q','s'], 'Value': list(literal_eval(r['order'])) + list(literal_eval(r['seasonal'])), 'Meaning': ['Nonseasonal autoregressive order','Nonseasonal differencing order','Nonseasonal moving average order','Seasonal autoregressive order','Seasonal differencing order','Seasonal moving average order','Seasonal cycle in months']}))
        st.caption('These results belong to the last successful run, not necessarily the settings currently selected. A failed or pending run does not replace them.')
        if 'analysis_seconds' in r: st.caption(f"Analysis processing time: {r['analysis_seconds']:.1f} seconds")

# Restore the original horizontal tab navigation from v1.4.4.
if 'result' in st.session_state:
    home, history, forecast, evaluation, download, about = st.tabs(['Overview','Historical analysis','Monthly forecast','Model evaluation','Data & downloads','Methodology & help'])
else:
    home, about = st.tabs(['Overview','Methodology & help'])
# Populate the introductory tab.
with home:
    st.markdown('Explore monthly river discharge or surface runoff and forecast future values using seasonal ARIMA. Select a dataset and settings in the sidebar, then run the analysis. This educational tool is not an operational flood warning system.')
    st.info('USGS measures river discharge; GLDAS estimates land-surface runoff. These are different physical quantities.')
    # Summarize the geographic scope of all three supported sources.
    st.markdown('''### Geographic coverage
- **USGS streamflow:** United States and supported territories, at available monitoring stations.
- **NASA GLDAS-2 runoff:** near-global land coverage at 0.25-degree resolution, subject to valid grid-cell and temporal data availability. No monitoring station is required.
- **Upload monthly CSV:** any location for which the user has suitable monthly data.
''')
# Display analysis outputs only after a successful run.
if 'result' in st.session_state:
    # Use a short name for the stored result dictionary.
    r=st.session_state.result
    st.caption(f"Displayed analysis: {r['source']} | {r['location']} | {r['mode']}")
    # Populate the historical data tab with a chart and descriptive statistics.
    with history:
        st.markdown('Explore monthly observations and their descriptive statistics. The horizontal axis is calendar time; the vertical axis is the monthly mean of the selected variable.')
        # Call visualization.py to draw the monthly historical observations.
        st.plotly_chart(historical_chart(r['y'],r['unit'],r['source'],r['location']),use_container_width=True)
        # Display count, mean, standard deviation, quartiles and extremes.
        st.dataframe(r['y'].describe().rename('Observed values'))
        st.caption('Count = number of months; mean = average; std = standard deviation; 25%, 50%, 75% = quartiles; min/max = smallest/largest values.')
    # Populate the future forecast tab.
    with forecast:
        st.markdown('Predict future monthly values using the selected seasonal time-series model.')
        st.write(f"SARIMA {r['order']} × {r['seasonal']}")
        # Warn the researcher if the final numerical fit did not converge.
        if not r['converged']: st.warning('Final model did not converge; interpret results cautiously.')
        # Show the full historical series alongside the forecast and uncertainty band.
        st.plotly_chart(chart(r['y'],r['future'],r['unit'],'Future forecast' + ' | ' + r['location'],r['source']),use_container_width=True)
        # Show a closer view using the last 24 observed months.
        st.plotly_chart(chart(r['y'].tail(24),r['future'],r['unit'],'Detailed forecast (last 24 observed months)' + ' | ' + r['location'],r['source']),use_container_width=True)
        # Display the numeric predictions and interval bounds.
        table=r['future'].rename(columns={'forecast':'Predicted monthly value','lower_95':'Lower 95% model limit','upper_95':'Upper 95% model limit'}).copy(); table.index=table.index.strftime('%B %Y'); st.dataframe(table)
        st.caption('Nominal 95% model-based intervals and predictions are clipped at zero; coverage is not guaranteed.')
    # Populate the held-out validation tab.
    with evaluation:
        st.markdown('Assess forecast accuracy on historical months excluded from model training.')
        st.caption(f"Testing period: {r['test'].index[0]:%b %Y} to {r['test'].index[-1]:%b %Y} | {len(r['test'])} months")
        # Preserve internal metric keys and exported files; use descriptive labels in the interface.
        cols=st.columns(3)
        for col,key,label,explanation in zip(cols, ['MAE','RMSE','NSE'], ['Mean absolute error (MAE)','Root mean squared error (RMSE)','Nash-Sutcliffe efficiency (NSE)'], ['Average absolute prediction error. Lower is better.','Prediction error with greater weight on large errors. Lower is better.','Dimensionless efficiency relative to the observed validation mean. Higher is better.']):
            value=r['results'][key]
            display='Undefined' if pd.isna(value) else (f'{value:,.3f}' if key=='NSE' else f'{value:,.2f}')
            col.metric(label,display,help=explanation)
            col.caption((f"Unit: {r['unit']}. " if key != 'NSE' else 'Dimensionless. ') + explanation)
        nse=r['results']['NSE']
        if pd.isna(nse):
            st.info('NSE is undefined when the observed testing values have no variation.')
        elif nse < 0:
            st.warning('NSE is negative: squared prediction error exceeds the observed-mean reference. Interpret forecasts cautiously.')
        elif nse == 0:
            st.info('NSE is zero: squared prediction error equals the observed-mean reference.')
        else:
            st.info(f'NSE = {nse:.3f}: squared prediction error is {100*nse:.1f}% lower than the observed-mean reference. A value of 1 indicates perfect agreement. This reference uses the testing-period mean, not an operational forecast. Compare the practical benchmarks below before drawing conclusions.')
        with st.expander('How to interpret forecasting metrics', expanded=False):
            st.markdown('MAE and RMSE retain the observation unit; NSE has no unit. There is no universal acceptable NSE threshold. Compare models on identical testing dates and consider engineering requirements. NSE is not squared correlation. Downloads use the NSE label.')
            st.markdown('[Forecast accuracy measures](https://otexts.com/fpp3/accuracy.html) | [Hydrological efficiency interpretation](https://doi.org/10.5194/hess-23-4323-2019)')
        # Plot predictions for withheld months alongside actual observations and recent history.
        st.plotly_chart(chart(r['y'].tail(len(r['test'])+12),r['validation'],r['unit'],'Held-out validation' + ' | ' + r['location'],r['source']),use_container_width=True)
        st.caption('Model selection excludes validation months. NSE uses the held-out observed mean as reference.')
        st.caption('AIC (Akaike information criterion): lower values indicate a better fit-complexity tradeoff on the same training data. p/q are nonseasonal autoregressive/moving average orders; P/Q are seasonal autoregressive/moving average orders. Converged indicates successful numerical optimization.')
        # Display the candidate model table for scientific inspection.
        st.dataframe(r['scores'])
        st.subheader('Comparison with simple forecasting baselines')
        st.dataframe(metric_table(r['comparison'],r['unit']))
        st.markdown('**Persistence:** repeats the last training observation. **Annual seasonal naïve:** repeats the corresponding month of the previous year. **SARIMA:** estimates future values using historical temporal and seasonal relationships.')
        st.caption(f"MAE and RMSE units: {r['unit']}. NSE is dimensionless.")
        st.caption('Baselines use training observations only. Seasonal naïve repeats the last 12 months. Coverage is empirical on the holdout only.')
        # Residuals describe training fit, not independent forecast skill.
        st.subheader('Training residuals')
        st.plotly_chart(residual_chart(r['residuals'],r['unit'],r['source']),use_container_width=True,key='training_residuals')
        st.caption('Residual = observed minus model-estimated value. Positive values indicate underestimation; negative values indicate overestimation. The dashed line marks zero error.')
        st.caption('Residuals are in-sample errors, excluding initial model burn-in; they are not independent validation errors.')
        # Explain the optional experiment before asking the researcher to run it.
        st.subheader('Advanced model validation (optional)')
        st.markdown('Evaluate how consistently the forecasting model performs across different historical periods using the data already loaded. No additional hydrological data download is required.')
        st.markdown('**What you will receive:** charts and a table of forecasting errors, efficiency and available prediction interval coverage for each historical test period, comparing SARIMA with persistence and annual seasonal naïve forecasts. Results are included in the downloadable analysis ZIP.')
        st.caption('Recommended for research and publication. Repeated model fitting may take several minutes, depending on the model search settings and record length. Your existing future forecast remains unchanged.')
        with st.expander('How does rolling validation work?', expanded=False):
            st.markdown('The application repeats model selection and fitting at up to three historical starting points, using only earlier observations at each point. Each test predicts the next six months and compares predictions with actual observations, persistence and annual seasonal naïve forecasts. Short records may support fewer tests. Lower MAE and RMSE and higher NSE indicate better performance on the same test period. These tests assess historical forecast skill, not guaranteed future accuracy.')
            st.markdown('[Scientific reference: time-series cross-validation](https://otexts.com/fpp3/tscv.html)')
        if st.button('Run advanced validation', help='Reuse loaded data; no new download.', type='primary', disabled='rolling' in r):
            rolling_started = perf_counter()
            progress=st.progress(0.0,text='Preparing historical experiments')
            try:
                with st.spinner('Running advanced historical validation...', show_time=True):
                    scores, detail = rolling_validation(r['y'],r['season'],r['mode'],lambda fraction,message: progress.progress(fraction,text=f'{message} | Overall progress: {fraction:.0%} | Elapsed: {perf_counter()-rolling_started:.1f} s'),return_predictions=True)
                r['rolling'],r['rolling_predictions']=scores,detail
                r['rolling_seconds']=perf_counter()-rolling_started
            except Exception as exc:
                st.error(f'Advanced validation failed: {exc}. Any previous successful results remain unchanged.')
            finally:
                progress.empty()
        if 'rolling' in r:
            st.success(f"Advanced validation results saved for this analysis. Processing time: {r.get('rolling_seconds',0):.1f} seconds.")
            if r['rolling'].empty:
                st.warning('The historical record is too short for rolling validation.')
            else:
                scores=r['rolling']
                st.subheader('Advanced validation results')
                st.success('Advanced validation completed. New charts and results are displayed below.')
                detail=r.get('rolling_predictions',pd.DataFrame())
                c1,c2,c3=st.columns(3)
                c1.metric('Historical experiments',scores['Training ends'].nunique())
                c2.metric('Forecasting methods',scores.Model.nunique())
                c3.metric('Testing months',len(detail) if not detail.empty else 6*scores['Training ends'].nunique())
                for metric in ['NSE','MAE','RMSE']:
                    st.plotly_chart(rolling_metric_chart(scores,metric,r['unit']),use_container_width=True,key='rolling_'+metric)
                    if metric == 'NSE' and st.checkbox('Show detailed NSE view (−1 to 1)', key='nse_detail'):
                        fig=rolling_metric_chart(scores,metric,r['unit'])
                        fig.update_yaxes(range=[-1,1])
                        st.plotly_chart(fig,use_container_width=True,key='rolling_nse_detail')
                        st.caption('Zoomed view: values below −1 extend beyond the visible axis. The full chart and exported scores retain all values.')
                    st.caption({'NSE':'Nash-Sutcliffe efficiency is dimensionless: 1 is perfect, 0 matches the observed testing mean reference, and negative values are worse than that reference.', 'MAE':f"Mean absolute error measures average absolute prediction error in {r['unit']}. Lower is better.", 'RMSE':f"Root mean squared error gives greater weight to large errors, in {r['unit']}. Lower is better."}[metric])
                wins=0
                for _, group in scores.groupby('Training ends'):
                    sarima=group.loc[group.Model=='SARIMA','MAE'].iloc[0]
                    wins+=int(sarima < group.loc[group.Model!='SARIMA','MAE'].min())
                st.info(f'SARIMA had strictly lower MAE than both benchmarks in {wins} of {scores["Training ends"].nunique()} historical experiments. Historical skill does not guarantee future accuracy.')
                if not detail.empty:
                    origin=st.selectbox('Historical testing period',detail['Training ends'].unique(),format_func=testing_period,key='rolling_origin')
                    selected=detail[detail['Training ends']==origin]
                    st.caption(f"Testing dates: {selected.Month.min():%b %Y} to {selected.Month.max():%b %Y}")
                    st.plotly_chart(rolling_prediction_chart(selected,r['unit'],r['source']),use_container_width=True,key='rolling_predictions_chart')
                    st.download_button('Download historical predictions (CSV)',detail.to_csv(index=False),'rolling_predictions.csv','text/csv')
                st.dataframe(metric_table(scores,r['unit']),hide_index=True)
                st.caption('Prediction interval coverage is the percentage of observations within the nominal 95% SARIMA interval. Even 100% coverage may reflect very wide intervals; it does not establish accurate point forecasts or reliable calibration. Each six-month test has limited resolution. Benchmarks do not provide intervals.')
                st.download_button('Download advanced validation scores (CSV)',scores.to_csv(index=False),'rolling_validation_scores.csv','text/csv')
    # Prepare reproducible exports of the completed analysis.
    with download:
        st.markdown('Download historical observations, forecasts, validation results, candidate models, accuracy metrics, metadata and an interactive HTML chart.')
        # Create an in-memory file so the server need not write a temporary archive to disk.
        buffer=io.BytesIO()
        # Build a compressed ZIP archive in memory.
        with zipfile.ZipFile(buffer,'w',zipfile.ZIP_DEFLATED) as z:
            # Export historical data, forecasts, validation pairs, candidate models and metrics as CSV
            # files.
            z.writestr('historical.csv',r['y'].rename('observed').to_csv(index_label='date'))
            z.writestr('forecast.csv',r['future'].to_csv(index_label='date'))
            z.writestr('validation.csv',r['validation'].join(r['test'].rename('observed')).to_csv(index_label='date'))
            z.writestr('candidate_models.csv',r['scores'].to_csv(index=False))
            z.writestr('metrics.csv',pd.Series(r['results'],name='value').to_csv(index_label='metric'))
            # Export a standalone interactive chart in HTML format.
            z.writestr('forecast.html',chart(r['y'],r['future'],r['unit'],'Future forecast' + ' | ' + r['location'],r['source']).to_html())
            # Record the source, location, unit, model orders and convergence status.
            # Export benchmark scores and residuals alongside the primary forecasts.
            z.writestr('baseline_comparison.csv',r['comparison'].to_csv(index_label='Model'))
            z.writestr('training_residuals.csv',r['residuals'].rename('residual').to_csv(index_label='date'))
            if 'rolling' in r: z.writestr('rolling_validation.csv',r['rolling'].to_csv(index=False))
            if 'rolling_predictions' in r: z.writestr('rolling_predictions.csv',r['rolling_predictions'].to_csv(index=False))
            metadata={k:r[k] for k in ['source','location','unit','mode','order','seasonal','converged','metadata','season','requested_start','requested_end','analysis_seconds','rolling_seconds'] if k in r}
            metadata.update(software_version='1.4.7', historical_start=str(r['y'].index[0].date()), historical_end=str(r['y'].index[-1].date()), training_start=str(r['train'].index[0].date()), training_end=str(r['train'].index[-1].date()), testing_start=str(r['test'].index[0].date()), testing_end=str(r['test'].index[-1].date()), holdout_months=len(r['test']), forecast_months=len(r['future']), forecast_start=str(r['future'].index[0].date()), forecast_end=str(r['future'].index[-1].date()), rolling_completed='rolling' in r, rolling_horizon_months=6, rolling_max_origins=3, interval_nominal_level=0.95, interval_clipping='zero lower bound')
            if 'rolling' in r and not r['rolling'].empty:
                metadata['rolling_training_end_months']=list(r['rolling']['Training ends'].unique())
            z.writestr('metadata.txt','\n'.join(f'{k}: {v}' for k,v in metadata.items()))
        # Offer the completed ZIP file to the user.
        st.download_button('Download analysis ZIP',buffer.getvalue(),'HydroForecast_results.zip','application/zip')
# Render the built-in user manual, scientific definitions, limitations and credits.
with about:
    # Render the following multiline content as formatted interface text or HTML.
    st.markdown("""### About HydroForecast
HydroForecast explores historical monthly hydrological observations and uses Seasonal Autoregressive Integrated Moving Average (SARIMA) models to forecast future values. It is an educational and research tool, not a flood warning system.

### Geographic coverage
USGS streamflow is station-based and primarily covers the United States and supported territories. NASA GLDAS-2.2 provides near-global modeled land-surface runoff at 0.25-degree resolution, subject to data availability. Ocean and masked grid cells cannot be analyzed. Uploaded CSV data can represent any geographic location. Modeled runoff is not measured river discharge.

### How to run the application
1. Open **Hydrological analysis settings** in the sidebar. On a phone or narrow screen, use the top-left sidebar control.
2. Choose **USGS streamflow**, **NASA GLDAS-2 runoff**, or **Upload monthly CSV**.
3. For USGS, enter a station ID (for example `08062500`). For NASA, search by city, click the map, or edit the side-by-side coordinate fields. Verify the red marker and confirm the location before running. NASA requires server-side Earth Engine credentials. For CSV, upload consecutive monthly records with `date` and `observed` columns and specify the unit.
4. Choose historical start and end dates for USGS or NASA. The notebook's GLDAS example range is January 2003 through October 2024; actual availability depends on the dataset.
5. Choose **Fast** model search for initial runs, a seasonal period of 12 months for annual seasonality, a forecast horizon (e.g., 6 months), and a validation period (e.g., 12 months). At least 36 training months are required, or three seasonal cycles if longer.
6. Click **Run hydrological analysis** once and wait for completion. Advanced searches may be slow. If Streamlit reports CPU throttling, wait for the stated expiry and avoid repeated runs.
7. Review the historical analysis, forecast and model evaluation tabs. Download results for further analysis.

### What each tab does
| Tab | Purpose |
|---|---|
| Overview | Introduces the application and data sources. |
| Historical analysis | Displays monthly observations and descriptive statistics. |
| Monthly forecast | Displays future predictions, uncertainty intervals and a detailed recent-period chart. |
| Model evaluation | Compares predictions with withheld observations and lists candidate models. |
| Data & downloads | Exports data, metrics, model settings and an interactive chart. |
| Methodology & help | Provides instructions, definitions, credits and references. |

### Variables and chart axes
| Term | Definition |
|---|---|
| Calendar month (X-axis) | Time of the observation or prediction, shown by month and year. |
| River discharge (Y-axis, USGS) | Volume of water passing a river cross-section per second; monthly mean daily discharge in cubic feet per second (ft³/s). |
| Surface runoff (Y-axis, GLDAS) | Modeled water leaving the land surface; monthly mean daily runoff in mm/day, not monthly total. Original notebook mode retains raw flux in kg/m²/s. |
| Uploaded observations (Y-axis) | Monthly values in the unit supplied by the user. |
| Observed | Historical measured or modeled source values. |
| Monthly forecast | Model-predicted monthly values. |
| 95% model interval | Nominal model-based prediction interval; actual coverage is not guaranteed, particularly after clipping at zero. |

### Model settings and evaluation
SARIMA is a statistical time-series forecasting model. Its notation is (p,d,q) × (P,D,Q,s). Lowercase terms describe nonseasonal behavior; uppercase terms describe seasonal behavior. p/P are autoregressive orders (past values), d/D are differencing orders (changes used to reduce trends), q/Q are moving-average orders (past prediction errors), and s is the seasonal cycle length in months. This application fixes d and D at 1.

- **MAE (Mean Absolute Error):** average absolute difference between observed and predicted values, in the original measurement unit.
- **RMSE (Root Mean Squared Error):** square root of mean squared errors, in the original unit; penalizes large errors more strongly.
- **NSE (Nash–Sutcliffe Efficiency):** equivalent here to the residual-based R² score. A value of 1 is perfect, 0 matches the observed validation mean reference, and negative values are worse than that reference.
- **AIC (Akaike Information Criterion):** compares model fit and complexity on the same training data; lower is preferred.
- **Historical months reserved for testing:** recent observations withheld from training to test forecasting accuracy. The selected specification is then refitted using all observations for future prediction.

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

### Limitations
USGS discharge and GLDAS runoff are different physical quantities. SARIMA may miss abrupt floods, droughts or changing hydrological conditions. Wide intervals indicate substantial model uncertainty. Original notebook mode is a methodological comparison, not a verified exact numerical reproduction.

### Credits
Original notebook: Qianjin Zheng and Adnan Rajib, H2I Lab, University of Texas at Arlington. Streamlit adaptation: [Mohammad Shaito](https://sites.google.com/view/mohammad-shaito/).

### Sources
[H2I Lab](https://www.adnanrajib.com/) · [USGS](https://waterdata.usgs.gov/) · [GLDAS catalog](https://developers.google.com/earth-engine/datasets/catalog/NASA_GLDAS_V022_CLSM_G025_DA1D) · [SARIMAX](https://www.statsmodels.org/stable/generated/statsmodels.tsa.statespace.sarimax.SARIMAX.html)
""")

# Identify the release in the interface for reproducible reporting.
st.caption('HydroForecast v1.4.7 | Research and educational software')
