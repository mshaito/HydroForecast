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
    return {'MAE':float(abs(error).mean()), 'RMSE':float(np.sqrt((error**2).mean())), 'NSE':float(1-(error**2).sum()/denominator) if denominator>0 else float('nan')}


def compare_models(train, test, validation):
    """Compare fixed-origin predictions on exactly the same withheld months."""
    # Persistence repeats the last training value at every forecast horizon.
    naive = pd.Series(train.iloc[-1],index=test.index)
    # Repeat the last twelve training months, even when SARIMA uses another period.
    seasonal = pd.Series(np.resize(train.iloc[-12:].to_numpy(),len(test)),index=test.index)
    # Score all three methods against the identical withheld observations.
    rows = {name:metrics(test,pred) for name,pred in [('SARIMA',validation.forecast),('Persistence',naive),('Seasonal naïve (12 months)',seasonal)]}
    # Coverage is the percentage of withheld values inside the clipped interval.
    rows['SARIMA']['Interval coverage (%)'] = float(100*((test>=validation.lower_95)&(test<=validation.upper_95)).mean())
    return pd.DataFrame.from_dict(rows,orient='index')


def rolling_validation(y, season, mode, progress=None, return_predictions=False):
    """Three historical origins, six-month forecasts; reselect using past data only."""
    from forecasting import fit_model, predict
    rows=[]
    predictions=[]
    origins=[n for n in (18,12,6) if len(y)-n>=max(36,3*season)]
    # Origins leave 18, 12 or 6 months at the end; each predicts the next six.
    for i, remaining in enumerate(origins):
        # Use only observations available at this historical origin.
        train=y.iloc[:-remaining]; test=y.iloc[len(train):len(train)+6]
        # Skip origins without the minimum training history.
        if len(train)<max(36,3*season): continue
        # Repeat model selection independently to avoid future-data leakage.
        if progress: progress(i/len(origins), f"Experiment {i+1} of {len(origins)}: fitting models")
        model,_=fit_model(train,season,mode, lambda f: progress((i+f*0.9)/len(origins), f"Experiment {i+1} of {len(origins)}: candidate search progress {f:.0%}") if progress else None)
        forecast=predict(model,len(test))
        scores=compare_models(train,test,forecast)
        detail=forecast.copy()
        detail["Observed"]=test
        detail["Persistence"]=train.iloc[-1]
        detail["Seasonal naïve"]=np.resize(train.iloc[-12:].to_numpy(),len(test))
        detail["Training ends"]=str(train.index[-1].date())
        detail["Month"]=detail.index
        predictions.append(detail.reset_index(drop=True))
        if progress: progress((i+1)/len(origins), f"Completed experiment {i+1} of {len(origins)}")
        for name,row in scores.iterrows():
            rows.append({'Training ends':str(train.index[-1].date()),'Model':name,**row.to_dict()})
    scores=pd.DataFrame(rows)
    return (scores,pd.concat(predictions,ignore_index=True) if predictions else pd.DataFrame()) if return_predictions else scores
