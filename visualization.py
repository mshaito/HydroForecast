# READER GUIDE: Comments explain the scientific purpose and the Python workflow.
# Lines beginning with # are explanatory notes and are not executed.
# This module is part of HydroForecast; see README.md for setup and module relationships.

"""Charts with physical variable names, units and readable forecast intervals."""
# Create interactive scientific charts.
import plotly.graph_objects as go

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
    fig.add_scatter(x=forecast.index,y=forecast.forecast,name='Forecast',mode='lines+markers',line=dict(color='#c65c13',dash='dash'),customdata=forecast[['lower_95','upper_95']].to_numpy(),hovertemplate='Forecast: %{y:,.2f}<br>Lower: %{customdata[0]:,.2f}<br>Upper: %{customdata[1]:,.2f}<extra></extra>')
    # Apply common formatting before returning the chart.
    return layout(fig,unit,source,title)


def rolling_metric_chart(scores, metric, unit):
    """Compare methods on identical historical forecast origins."""
    fig=go.Figure()
    for name, group in scores.groupby('Model',sort=False):
        fig.add_bar(x=group['Training ends'],y=group[metric],name=name)
    fig.update_layout(template='plotly_white',barmode='group',title=metric+' across historical tests',xaxis_title='Training ends',yaxis_title=metric if metric=='NSE' else f'{metric} ({unit})')
    fig.update_xaxes(type='category')
    return fig


def rolling_prediction_chart(detail, unit, source):
    """Show actual observations and each historical forecast without refitting."""
    fig=go.Figure()
    fig.add_scatter(x=detail.Month,y=detail.lower_95,line=dict(width=0),showlegend=False)
    fig.add_scatter(x=detail.Month,y=detail.upper_95,line=dict(width=0),fill='tonexty',name='Nominal 95% SARIMA interval')
    for key,name in [('Observed','Observed'),('forecast','SARIMA'),('Persistence','Persistence'),('Seasonal naïve','Seasonal naïve')]:
        fig.add_scatter(x=detail.Month,y=detail[key],name=name,mode='lines+markers')
    return layout(fig,unit,source,'Historical predictions versus observations')
