"""HydroForecast: user interface and coordination of the analysis modules."""
import streamlit as st
import pandas as pd
from datetime import date
import io, zipfile
from hydrology import usgs, gldas
from forecasting import fit_model, predict
from evaluation import metrics
from visualization import chart

st.set_page_config(page_title='HydroForecast', page_icon='💧', layout='wide')
st.title('HydroForecast')
st.caption('Interactive streamflow and surface runoff forecasting | v1.0')
with st.sidebar:
    st.header('Analysis settings')
    source = st.radio('Data source', ['USGS streamflow','NASA GLDAS-2 runoff','Upload monthly CSV'])
    mode = st.selectbox('Model search', ['Fast','Advanced','Original notebook'])
    season = 4 if mode=='Original notebook' else st.selectbox('Seasonal period (months)', [12,4,6], help='12 represents annual seasonality in monthly data.')
    horizon = st.slider('Forecast horizon (months)',1,12,6)
    holdout = st.slider('Validation months',3,24,12)
    if source != 'Upload monthly CSV':
        start = st.date_input('Start date',date(2003,1,1))
        end = st.date_input('End date',date(2024,10,31) if source.startswith('NASA') else date.today())
    if source.startswith('USGS'):
        site = st.text_input('USGS station ID','08062500')
        st.markdown('[Find a USGS monitoring station](https://waterdata.usgs.gov/)')
    elif source.startswith('NASA'):
        lat = st.number_input('Latitude',-90.,90.,32.78,format='%.5f')
        lon = st.number_input('Longitude',-180.,180.,-96.80,format='%.5f')
    else:
        upload = st.file_uploader('CSV with date and observed columns',type='csv')
        unit_csv = st.text_input('Measurement unit','User-defined units')
    run = st.button('Run analysis',type='primary')

if source.startswith('NASA'):
    st.map(pd.DataFrame({'lat':[lat],'lon':[lon]}))
if run:
    st.session_state.pop('result',None)
    try:
        with st.spinner('Retrieving and checking observations...'):
            if source != 'Upload monthly CSV' and start>=end: raise ValueError('End date must follow start date.')
            if source.startswith('USGS'):
                y=usgs(site,start,end); unit='ft³/s'; location=site
            elif source.startswith('NASA'):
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
        st.line_chart(r['y']); st.dataframe(r['y'].describe())
    with forecast:
        st.write(f"SARIMA {r['order']} × {r['seasonal']}")
        if not r['converged']: st.warning('Final model did not converge; interpret results cautiously.')
        st.plotly_chart(chart(r['y'],r['future'],r['unit'],'Future forecast'),use_container_width=True)
        st.caption('Nominal 95% model-based intervals and predictions are clipped at zero; coverage is not guaranteed.')
    with evaluation:
        cols=st.columns(3)
        for col,(name,value) in zip(cols,r['results'].items()): col.metric(name,f'{value:.3g}')
        st.plotly_chart(chart(r['y'],r['validation'],r['unit'],'Held-out validation'),use_container_width=True)
        st.caption('Model selection excludes validation months. R² / NSE uses the held-out observed mean as reference.')
        st.dataframe(r['scores'])
    with download:
        buffer=io.BytesIO()
        with zipfile.ZipFile(buffer,'w',zipfile.ZIP_DEFLATED) as z:
            for name,data in [('historical',r['y']),('forecast',r['future']),('validation',r['validation'].join(r['test'].rename('observed'))),('candidate_models',r['scores']),('metrics',pd.Series(r['results']))]: z.writestr(name+'.csv',data.to_csv())
            z.writestr('forecast.html',chart(r['y'],r['future'],r['unit'],'Future forecast').to_html())
            z.writestr('metadata.txt','\n'.join(f'{k}: {r[k]}' for k in ['source','location','unit','mode','order','seasonal','converged']))
        st.download_button('Download analysis ZIP',buffer.getvalue(),'HydroForecast_results.zip','application/zip')
else:
    for tab in [history,forecast,evaluation,download]:
        with tab: st.info('Run an analysis to view results.')
with about:
    st.markdown('''### Credits
Original notebook: Qianjin Zheng and Adnan Rajib, H2I Lab, University of Texas at Arlington. Streamlit adaptation: Mohammad Shaito.

### Help
Open the sidebar using the top-left control on smaller screens. Choose a source, specify location and dates, select model settings and run. CSV uploads require `date` and `observed` columns with one row per month. Advanced and original searches can be slow.

### Sources
[H2I Lab](https://www.adnanrajib.com/) · [USGS](https://waterdata.usgs.gov/) · [GLDAS catalog](https://developers.google.com/earth-engine/datasets/catalog/NASA_GLDAS_V022_CLSM_G025_DA1D) · [SARIMAX](https://www.statsmodels.org/stable/generated/statsmodels.tsa.statespace.sarimax.SARIMAX.html)
''')
