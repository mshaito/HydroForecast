# READER GUIDE: Comments explain the scientific purpose and the Python workflow.
# Lines beginning with # are explanatory notes and are not executed.
# This module is part of HydroForecast; see README.md for setup and module relationships.

"""Retrieve daily hydrological data and aggregate it into monthly observations."""
# Work with dated observations and tables.
import pandas as pd
# Retrieve information from remote web services.
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


def retry_get(url, **kwargs):
    """Retry transient failures for read-only HTTP requests, not invalid input."""
    policy = Retry(total=2, connect=2, read=2, status=2, backoff_factor=1,
                   status_forcelist=(429, 500, 502, 503, 504),
                   allowed_methods=frozenset({'GET'}), respect_retry_after_header=True)
    with requests.Session() as session:
        session.mount('https://', HTTPAdapter(max_retries=policy))
        return session.get(url, **kwargs)


def monthly(daily):
    # Missing months remain missing rather than silently becoming zero.
    # Make an independent copy so cleaning does not alter the caller's data.
    daily = daily.copy()
    # Convert timestamps to a common UTC time basis, then remove timezone metadata.
    daily.index = pd.to_datetime(daily.index, utc=True).tz_convert(None)
    # Group daily records by calendar month and compute their mean, not their total.
    return daily.sort_index().resample('MS').mean().rename('observed')


def usgs(site, start, end):
    """Daily mean discharge (parameter 00060), in cubic feet per second."""
    # USGS daily-values endpoint; the station identifier determines the river gauge.
    url = 'https://waterservices.usgs.gov/nwis/dv/'
    # Request daily mean discharge (00060 = discharge, 00003 = mean). Timeout is in seconds.
    response = retry_get(url, params=dict(format='json', sites=site,
        startDT=str(start), endDT=str(end), parameterCd='00060', statCd='00003'), timeout=90)
    # Stop if the remote server reports an HTTP error.
    response.raise_for_status()
    # Navigate the returned JSON structure to find the measurement series.
    series = response.json()['value']['timeSeries']
    # Require exactly one series to avoid accidentally combining gauges or variables.
    if len(series) != 1:
        raise ValueError('Expected one daily discharge series. Check the station and dates.')
    # Flatten the groups of daily measurements into one list.
    rows = [v for group in series[0]['values'] for v in group['value']]
    # Stop rather than attempting to forecast an empty dataset.
    if not rows:
        raise ValueError('No observations returned.')
    # Convert text measurements to numbers; unparseable entries become missing values.
    values = pd.to_numeric(pd.Series([v['value'] for v in rows]), errors='coerce')
    # Treat negative discharge values as missing rather than physical observations.
    values = values.mask(values < 0)
    # Pair each measurement with its date and aggregate to monthly means.
    return monthly(pd.Series(values.to_numpy(), index=[v['dateTime'] for v in rows]))


def gldas(lat, lon, start, end, credentials, project, original=False):
    """Read GLDAS daily runoff flux at a point using Earth Engine.

    Qs_tavg is a flux in kg/m²/s. Multiplication by 86400 converts
    it to daily water-equivalent depth in mm/day. Original mode retains
    the raw flux used by the notebook, with its correct physical label.
    """
    # Load the Earth Engine client only when NASA data are requested.
    import ee
    # JSON converts the credential dictionary to the format accepted by Earth Engine.
    import json
    # Authenticate using the private service account supplied by the application; never publish its
    # key.
    creds = ee.ServiceAccountCredentials(credentials['client_email'], key_data=json.dumps(dict(credentials)))
    # Connect to Earth Engine using the registered Cloud project.
    ee.Initialize(creds, project=project)
    # Earth Engine expects longitude first, then latitude, unlike many map widgets.
    point = ee.Geometry.Point([lon, lat])
    # Select daily GLDAS runoff images and the Qs_tavg band; the end date is exclusive, so add one
    # day.
    collection = ee.ImageCollection('NASA/GLDAS/V022/CLSM/G025/DA1D').filterDate(str(start), str(pd.Timestamp(end).date()+pd.Timedelta(days=1))).select('Qs_tavg')
    # Define a server-side operation that extracts one daily runoff value at the selected point.
    def extract(image):
        # Sample the runoff band at approximately 27.83 km scale, consistent with the coarse GLDAS grid.
        value = image.reduceRegion(ee.Reducer.mean(), point, 27830).get('Qs_tavg')
        # Attach the date and extracted value as properties for later retrieval.
        return image.set('day', image.date().format('YYYY-MM-dd')).set('runoff', value)
    # Retrieve one year at a time to keep server responses manageable.
    # Prepare an empty list to collect the annual batches of daily observations.
    rows = []
    # Process one calendar year per request to limit response size.
    for year in range(start.year, end.year+1):
        # Restrict the image collection to the current year and apply the extraction to each image.
        subset = collection.filterDate(f'{year}-01-01', f'{year+1}-01-01').map(extract)
        # Transfer the date/value pairs from Earth Engine to Python and append them to the list.
        rows.extend(subset.reduceColumns(ee.Reducer.toList(2), ['day','runoff']).get('list').getInfo())
    # Stop rather than attempting to forecast an empty dataset.
    if not rows:
        raise ValueError('No GLDAS land runoff data are available for this location and period. Select a valid land location or another historical period.')
    # Build a two-column table from the downloaded records.
    frame = pd.DataFrame(rows, columns=['date','value'])
    # Convert flux to mm/day by multiplying by 86400 seconds/day unless original mode is selected;
    # then average by month.
    return monthly(pd.Series(pd.to_numeric(frame.value, errors='coerce').to_numpy()*(1 if original else 86400), index=frame.date))


def _site_rows(**params):
    """Read USGS tab-separated station metadata, preserving leading zeros."""
    import io
    response = retry_get('https://waterservices.usgs.gov/nwis/site/', params={'format':'rdb', **params}, timeout=40)
    response.raise_for_status()
    # The RDB response includes a format-description row, which is removed.
    frame = pd.read_csv(io.StringIO(response.text), sep='\t', comment='#', dtype=str).iloc[1:]
    # Keep optional metadata as text; missing fields must not be interpreted as zero.
    rows = []
    for r in frame.to_dict('records'):
        if pd.isna(r.get('dec_lat_va')) or pd.isna(r.get('dec_long_va')):
            continue
        item = {'id': r['site_no'], 'name': r['station_nm'],
                'lat': float(r['dec_lat_va']), 'lon': float(r['dec_long_va'])}
        for key in ('drain_area_va', 'alt_va', 'alt_datum_cd', 'huc_cd', 'site_tp_cd'):
            value = r.get(key)
            item[key] = str(value) if pd.notna(value) and str(value).strip() else None
        rows.append(item)
    return rows


def station_metadata(site):
    """Verify a station identifier and return its official name and coordinates."""
    if not site.isdigit() or not 8 <= len(site) <= 15:
        raise ValueError('Enter a valid numeric USGS station ID, preserving leading zeros.')
    rows = _site_rows(sites=site, siteOutput="expanded")
    if not rows: raise ValueError('USGS station not found.')
    result = rows[0]
    # The series catalog describes the record dates, not continuous data coverage.
    try:
        import io
        response = retry_get('https://waterservices.usgs.gov/nwis/site/',
            params={'format': 'rdb', 'sites': site, 'seriesCatalogOutput': 'true',
                    'parameterCd': '00060'}, timeout=20)
        response.raise_for_status()
        catalog = pd.read_csv(io.StringIO(response.text), sep='\t', comment='#', dtype=str).iloc[1:]
        daily = catalog[(catalog['data_type_cd'] == 'dv') & (catalog['parm_cd'] == '00060') & (catalog['stat_cd'] == '00003')]
        if not daily.empty:
            result['record_start'] = daily['begin_date'].dropna().min()
            result['record_end'] = daily['end_date'].dropna().max()
    except (requests.RequestException, ValueError, KeyError):
        # Optional catalog failure must not prevent use of a verified station.
        pass
    return result


def nearby_stations(lat, lon):
    """Find stream gauges with discharge records in a bounded search area."""
    # Search a bounded geographic box; this is not a watershed boundary.
    box = ','.join(f'{v:.5f}' for v in [max(-180,lon-.5),max(-90,lat-.5),min(180,lon+.5),min(90,lat+.5)])
    rows = _site_rows(bBox=box, parameterCd='00060', siteType='ST', hasDataTypeCd='dv')
    # Rank by squared coordinate distance, not river-network or geodesic distance.
    return sorted(rows,key=lambda r:(r['lat']-lat)**2+(r['lon']-lon)**2)[:50]
