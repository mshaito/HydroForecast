# READER GUIDE: Comments explain the scientific purpose and the Python workflow.
# Lines beginning with # are explanatory notes and are not executed.
# This module is part of HydroForecast; see README.md for setup and module relationships.

"""Charts with physical variable names, units and readable forecast intervals."""
# Create interactive scientific charts.
import plotly.graph_objects as go
import pandas as pd

METRIC_NAMES = {"NSE": "Nash-Sutcliffe efficiency (NSE)", "MAE": "Mean absolute error (MAE)", "RMSE": "Root mean squared error (RMSE)"}
COLORS = {"SARIMA": "#c65c13", "Persistence": "#777777", "Seasonal naïve": "#008577", "Observed": "#1769aa"}

def model_color(name):
    return COLORS.get(name.split(" (12 months)")[0], "#777777")

def testing_period(origin):
    # Monthly timestamps represent the last training month, not a daily cutoff.
    start = pd.Timestamp(origin) + pd.offsets.MonthBegin(1)
    end = start + pd.DateOffset(months=5)
    return f"{start:%b %Y} to {end:%b %Y}"

def residual_chart(residuals, unit, source):
    fig = go.Figure(go.Scatter(x=residuals.index, y=residuals, mode="lines", name="Training residual", line=dict(color=COLORS["Observed"])))
    layout(fig, unit, source, "SARIMA training residuals")
    quantity = "discharge" if source.startswith("USGS") else "surface runoff" if source.startswith("NASA") else "observed value"
    fig.update_yaxes(title=f"Residual {quantity} ({unit})")
    fig.add_hline(y=0, line_dash="dash", line_color="#777777")
    return fig

def metric_table(frame, unit):
    # Presentation only: keep raw export column names and precision intact.
    names = {"R² / NSE": METRIC_NAMES["NSE"], "NSE": METRIC_NAMES["NSE"], "MAE": f"{METRIC_NAMES['MAE']} ({unit})", "RMSE": f"{METRIC_NAMES['RMSE']} ({unit})", "Interval coverage (%)": "95% prediction interval coverage (%)"}
    result = frame.round({k: v for k,v in {"MAE":2,"RMSE":2,"NSE":3,"R² / NSE":3,"Interval coverage (%)":1}.items() if k in frame.columns}).rename(columns=names)
    if "Training ends" in result:
        result.insert(1, "Historical testing period", result["Training ends"].map(testing_period))
    return result

def axis_label(unit, source):
    """Identify the physical quantity, not just its unit."""
    # Choose the physical variable label according to the source; runoff is not river discharge.
    variable = 'Monthly mean river discharge' if source.startswith('USGS') else 'Monthly mean surface runoff' if source.startswith('NASA') else 'Monthly observed value'
    # Include the measurement unit in the axis label.
    return f'{variable} ({unit})'

def layout(fig, unit, source, title):
    # Set the chart title, axes, white theme and shared hover display.
    fig.update_layout(title=title, yaxis_title=axis_label(unit,source), xaxis_title='Calendar month (year and month)', template='plotly_white', hovermode='x unified')
    # Display abbreviated month/year ticks and full month names when hovering.
    fig.update_xaxes(tickformat='%b %Y', hoverformat='%B %Y')
    # Send the configured chart back to the caller.
    return fig

# The historical chart uses the same physical axis conventions as forecast charts.
def historical_chart(observed, unit, source, location=''):
    # Draw historical values as a blue line against their calendar dates.
    fig=go.Figure(go.Scatter(x=observed.index,y=observed, name='Observed',mode='lines',line=dict(color='#1769aa')))
    # Apply common formatting before returning the chart.
    return layout(fig,unit,source,'Historical monthly observations | '+location)

def chart(observed, forecast, unit, title, source=''):
    # Create an empty interactive Plotly chart.
    fig=go.Figure()
    # Draw the historical observations as a blue line.
    fig.add_scatter(x=observed.index,y=observed,name='Observed',mode='lines',line=dict(color='#1769aa'))
    # Add the invisible lower boundary of the uncertainty band.
    fig.add_scatter(x=forecast.index,y=forecast.lower_95,mode='lines',line=dict(width=0),showlegend=False,hoverinfo='skip')
    # Fill the area between the lower and upper boundaries to show nominal uncertainty.
    fig.add_scatter(x=forecast.index,y=forecast.upper_95,mode='lines',fill='tonexty',fillcolor='rgba(230,120,35,0.20)',line=dict(width=0),name='95% model interval',hoverinfo='skip')
    # Draw orange dashed predictions with markers and show forecast and bounds in hover text.
    fig.add_scatter(x=forecast.index,y=forecast.forecast,name='SARIMA forecast',mode='lines+markers',line=dict(color='#c65c13',dash='dash'),customdata=forecast[['lower_95','upper_95']].to_numpy(),hovertemplate='Forecast: %{y:,.2f}<br>Lower: %{customdata[0]:,.2f}<br>Upper: %{customdata[1]:,.2f}<extra></extra>')
    # Apply common formatting before returning the chart.
    return layout(fig,unit,source,title)


def rolling_metric_chart(scores, metric, unit):
    """Compare methods on identical historical forecast origins."""
    fig=go.Figure()
    for name, group in scores.groupby('Model',sort=False):
        fig.add_bar(x=group['Training ends'].map(testing_period),y=group[metric],name=name,marker_color=model_color(name),hovertemplate='%{x}<br>%{y:,.3f}<extra>%{fullData.name}</extra>' if metric=='NSE' else '%{x}<br>%{y:,.2f}<extra>%{fullData.name}</extra>')
    fig.update_layout(template='plotly_white',barmode='group',title=METRIC_NAMES[metric]+' across historical validation periods',xaxis_title='Historical testing period',yaxis_title=METRIC_NAMES[metric]+' (dimensionless)' if metric=='NSE' else f'{METRIC_NAMES[metric]} ({unit})')
    fig.update_xaxes(type='category', categoryorder='array', categoryarray=[testing_period(x) for x in sorted(scores['Training ends'].unique())])
    fig.update_layout(legend=dict(orientation='h',y=-0.28),margin=dict(b=150))
    if metric=='NSE': fig.add_hline(y=0,line_dash='dash',line_color='#777777')
    return fig


def rolling_prediction_chart(detail, unit, source):
    """Show actual observations and each historical forecast without refitting."""
    fig=go.Figure()
    fig.add_scatter(x=detail.Month,y=detail.lower_95,line=dict(width=0),showlegend=False)
    fig.add_scatter(x=detail.Month,y=detail.upper_95,line=dict(width=0),fill='tonexty',fillcolor='rgba(198,92,19,0.20)',name='Nominal 95% SARIMA interval')
    for key,name in [('Observed','Observed'),('forecast','SARIMA'),('Persistence','Persistence'),('Seasonal naïve','Seasonal naïve')]:
        fig.add_scatter(x=detail.Month,y=detail[key],name=name,mode='lines+markers',line=dict(color=model_color(name)))
    return layout(fig,unit,source,'Historical predictions versus observations')
