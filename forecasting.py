"""Seasonal ARIMA model selection and forecasting."""
from itertools import product
import warnings
import pandas as pd
from statsmodels.tsa.statespace.sarimax import SARIMAX


def fit_model(y, season=12, mode='Fast', progress=None):
    # AIC compares candidate models fitted to the same training observations.
    orders = list(product(range(4 if mode=='Original notebook' else 2 if mode=='Fast' else 3), repeat=4))
    best = None
    scores = []
    for i, (p,q,P,Q) in enumerate(orders):
        try:
            with warnings.catch_warnings():
                warnings.simplefilter('ignore')
                fit = SARIMAX(y, order=(p,1,q), seasonal_order=(P,1,Q,season)).fit(disp=False, maxiter=50)
            converged = bool(fit.mle_retvals.get('converged', False))
            if pd.notna(fit.aic) and (converged or mode=='Original notebook'):
                scores.append((fit.aic,p,q,P,Q,converged))
                if best is None or fit.aic < best.aic:
                    best = fit
        except (ValueError, ArithmeticError, RuntimeError):
            pass
        if progress: progress((i+1)/len(orders))
    if best is None: raise ValueError('No suitable model fitted. Try a longer historical period.')
    if mode=='Original notebook':
        # Reproduce the notebook's final fixed seasonal specification.
        best = SARIMAX(y, order=best.model.order, seasonal_order=(0,1,1,4)).fit(disp=False)
    return best, pd.DataFrame(scores, columns=['AIC','p','q','P','Q','converged']).sort_values('AIC')


def predict(model, months):
    result = model.get_forecast(steps=months)
    interval = result.conf_int(alpha=.05)
    # Hydrological quantities cannot be negative; disclose this truncation.
    return pd.DataFrame({'forecast':result.predicted_mean.clip(lower=0), 'lower_95':interval.iloc[:,0].clip(lower=0), 'upper_95':interval.iloc[:,1].clip(lower=0)})
