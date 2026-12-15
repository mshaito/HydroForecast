"""Evaluate predictions against observations not used for model selection."""
import numpy as np
import pandas as pd

def metrics(actual, predicted):
    pair = pd.concat([actual.rename('actual'), predicted.rename('predicted')], axis=1).dropna()
    if pair.empty: raise ValueError('No matching validation observations.')
    error = pair.actual-pair.predicted
    denominator = ((pair.actual-pair.actual.mean())**2).sum()
    return {'MAE':float(abs(error).mean()), 'RMSE':float(np.sqrt((error**2).mean())), 'R² / NSE':float(1-(error**2).sum()/denominator) if denominator>0 else float('nan')}
