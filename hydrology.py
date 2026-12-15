"""Retrieve daily hydrological data and aggregate it into monthly observations."""
import pandas as pd
import requests


def monthly(daily):
    # Missing months remain missing rather than silently becoming zero.
    daily = daily.copy()
    daily.index = pd.to_datetime(daily.index, utc=True).tz_convert(None)
    return daily.sort_index().resample('MS').mean().rename('observed')


def usgs(site, start, end):
    """Daily mean discharge (parameter 00060), in cubic feet per second."""
    url = 'https://waterservices.usgs.gov/nwis/dv/'
    response = requests.get(url, params=dict(format='json', sites=site,
        startDT=str(start), endDT=str(end), parameterCd='00060', statCd='00003'), timeout=90)
    response.raise_for_status()
    series = response.json()['value']['timeSeries']
    if len(series) != 1:
        raise ValueError('Expected one daily discharge series. Check the station and dates.')
    rows = [v for group in series[0]['values'] for v in group['value']]
    if not rows:
        raise ValueError('No observations returned.')
    values = pd.to_numeric(pd.Series([v['value'] for v in rows]), errors='coerce')
    values = values.mask(values < 0)
    return monthly(pd.Series(values.to_numpy(), index=[v['dateTime'] for v in rows]))


def gldas(lat, lon, start, end, credentials, project, original=False):
    """Read GLDAS daily runoff flux at a point using Earth Engine.

    Qs_tavg is a flux in kg/m²/s. Multiplication by 86400 converts
    it to daily water-equivalent depth in mm/day. Original mode retains
    the raw flux used by the notebook, with its correct physical label.
    """
    import ee
    import json
    creds = ee.ServiceAccountCredentials(credentials['client_email'], key_data=json.dumps(dict(credentials)))
    ee.Initialize(creds, project=project)
    point = ee.Geometry.Point([lon, lat])
    collection = ee.ImageCollection('NASA/GLDAS/V022/CLSM/G025/DA1D').filterDate(str(start), str(pd.Timestamp(end).date()+pd.Timedelta(days=1))).select('Qs_tavg')
    def extract(image):
        value = image.reduceRegion(ee.Reducer.mean(), point, 27830).get('Qs_tavg')
        return image.set('day', image.date().format('YYYY-MM-dd')).set('runoff', value)
    # Retrieve one year at a time to keep server responses manageable.
    rows = []
    for year in range(start.year, end.year+1):
        subset = collection.filterDate(f'{year}-01-01', f'{year+1}-01-01').map(extract)
        rows.extend(subset.reduceColumns(ee.Reducer.toList(2), ['day','runoff']).get('list').getInfo())
    if not rows:
        raise ValueError('No GLDAS data returned for this location and period.')
    frame = pd.DataFrame(rows, columns=['date','value'])
    return monthly(pd.Series(pd.to_numeric(frame.value, errors='coerce').to_numpy()*(1 if original else 86400), index=frame.date))
