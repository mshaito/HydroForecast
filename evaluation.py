# READER GUIDE: Comments explain the scientific purpose and the Python workflow.
# Lines beginning with # are explanatory notes and are not executed.
# This module is part of HydroForecast; see README.md for setup and module relationships.

"""Evaluate predictions against observations not used for model selection."""
# Perform numerical calculations on arrays.
import numpy as np
# Work with dated observations and tables.
import pandas as pd

def metrics(actual, predicted):
    # Align observations and predictions by their date index and discard unmatched or missing pairs.
    pair = pd.concat([actual.rename('actual'), predicted.rename('predicted')], axis=1).dropna()
    # An accuracy score is not meaningful without matching dates.
    if pair.empty: raise ValueError('No matching validation observations.')
    # Compute observed minus predicted values for every matched month.
    error = pair.actual-pair.predicted
    # Calculate observed variability around the validation-period mean, the NSE reference.
    denominator = ((pair.actual-pair.actual.mean())**2).sum()
    # MAE averages absolute errors; RMSE takes the square root of mean squared errors; NSE is 1
    # minus squared error divided by observed variability. Constant observations give undefined NSE
    # (NaN).
    return {'MAE':float(abs(error).mean()), 'RMSE':float(np.sqrt((error**2).mean())), 'R² / NSE':float(1-(error**2).sum()/denominator) if denominator>0 else float('nan')}


def compare_models(train, test, validation):
    """Compare fixed-origin predictions on exactly the same withheld months."""
    # Persistence repeats the last training value at every forecast horizon.
    naive = pd.Series(train.iloc[-1],index=test.index)
    # Repeat the last twelve training months, even when SARIMA uses another period.
    seasonal = pd.Series(np.resize(train.iloc[-12:].to_numpy(),len(test)),index=test.index)
    # Score all three methods against the identical withheld observations.
    rows = {name:metrics(test,pred) for name,pred in [('SARIMA',validation.forecast),('Naïve',naive),('Seasonal naïve (12 months)',seasonal)]}
    # Coverage is the percentage of withheld values inside the clipped interval.
    rows['SARIMA']['Interval coverage (%)'] = float(100*((test>=validation.lower_95)&(test<=validation.upper_95)).mean())
    return pd.DataFrame.from_dict(rows,orient='index')


def rolling_validation(y, season, mode):
    """Three historical origins, six-month forecasts; reselect using past data only."""
    from forecasting import fit_model, predict
    rows=[]
    # Origins leave 18, 12 or 6 months at the end; each predicts the next six.
    for remaining in (18,12,6):
        # Use only observations available at this historical origin.
        train=y.iloc[:-remaining]; test=y.iloc[len(train):len(train)+6]
        # Skip origins without the minimum training history.
        if len(train)<max(36,3*season): continue
        # Repeat model selection independently to avoid future-data leakage.
        model,_=fit_model(train,season,mode)
        scores=compare_models(train,test,predict(model,len(test)))
        for name,row in scores.iterrows():
            rows.append({'Training ends':str(train.index[-1].date()),'Model':name,**row.to_dict()})
    return pd.DataFrame(rows)
