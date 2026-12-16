# READER GUIDE: Comments explain the scientific purpose and the Python workflow.
# Lines beginning with # are explanatory notes and are not executed.
# This module is part of HydroForecast; see README.md for setup and module relationships.

"""Seasonal ARIMA model selection and forecasting."""
# Generate combinations of candidate model parameters.
from itertools import product
# Control temporary numerical warning messages.
import warnings
# Work with dated observations and tables.
import pandas as pd
# Fit statistical time-series models.
from statsmodels.tsa.statespace.sarimax import SARIMAX


def fit_model(y, season=12, mode='Fast', progress=None):
    # AIC compares candidate models fitted to the same training observations.
    # Generate every combination of four model orders: p, q, P and Q. Fast uses 2^4, Advanced 3^4,
    # Original 4^4.
    orders = list(product(range(4 if mode=='Original notebook' else 2 if mode=='Fast' else 3), repeat=4))
    # No candidate has been selected yet.
    best = None
    # Store the AIC and convergence status of eligible candidates for the evaluation table.
    scores = []
    # Try each combination of nonseasonal and seasonal autoregressive and moving-average orders.
    for i, (p,q,P,Q) in enumerate(orders):
        # A failed candidate should not stop the entire search.
        try:
            # Suppress numerical warnings during the candidate search; convergence is checked separately.
            with warnings.catch_warnings():
                # Hide warnings only inside this temporary warning context.
                warnings.simplefilter('ignore')
                # Fit SARIMA with ordinary and seasonal differencing both fixed at one; limit optimization to 50
                # iterations.
                fit = SARIMAX(y, order=(p,1,q), seasonal_order=(P,1,Q,season)).fit(disp=False, maxiter=50)
            # Check whether the numerical optimizer reported successful convergence.
            converged = bool(fit.mle_retvals.get('converged', False))
            # Keep candidates with a defined AIC and convergence, except Original mode also accepts
            # nonconverged fits.
            if pd.notna(fit.aic) and (converged or mode=='Original notebook'):
                # Record the model's score and orders for later inspection.
                scores.append((fit.aic,p,q,P,Q,converged))
                # Replace the current best candidate if this candidate has a lower AIC.
                if best is None or fit.aic < best.aic:
                    # Keep the fitted model object, not just its numerical score.
                    best = fit
        except (ValueError, ArithmeticError, RuntimeError):
            # Intentionally do nothing for a failed candidate.
            pass
        # Notify the interface of the fraction of candidates attempted.
        if progress: progress((i+1)/len(orders))
    # Stop if no usable model was found.
    if best is None: raise ValueError('No suitable model fitted. Try a longer historical period.')
    # Original mode overrides the seasonal orders after the candidate search.
    if mode=='Original notebook':
        # Reproduce the notebook's final fixed seasonal specification.
        # Refit with the selected ordinary orders and the notebook's fixed seasonal (0,1,1,4)
        # specification.
        best = SARIMAX(y, order=best.model.order, seasonal_order=(0,1,1,4)).fit(disp=False)
    # Return the fitted model and a table ranked by AIC; Original mode's final refit is not
    # necessarily the top table entry.
    return best, pd.DataFrame(scores, columns=['AIC','p','q','P','Q','converged']).sort_values('AIC')


def predict(model, months):
    # Ask the fitted model to predict the requested number of future monthly steps.
    # Forecast steps are months because the input uses a regular monthly index.
    result = model.get_forecast(steps=months)
    # Compute nominal 95% model-based prediction intervals (alpha = 0.05).
    interval = result.conf_int(alpha=.05)
    # Hydrological quantities cannot be negative; disclose this truncation.
    # Return predictions and interval bounds, clipping negative values to zero. Clipping changes the
    # interval properties.
    return pd.DataFrame({'forecast':result.predicted_mean.clip(lower=0), 'lower_95':interval.iloc[:,0].clip(lower=0), 'upper_95':interval.iloc[:,1].clip(lower=0)})
