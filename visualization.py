"""Interactive Plotly charts for observed and predicted monthly values."""
import plotly.graph_objects as go

def chart(observed, forecast, unit, title):
    fig = go.Figure()
    fig.add_scatter(x=observed.index,y=observed, name='Observed', mode='lines')
    fig.add_scatter(x=forecast.index,y=forecast.lower_95, line=dict(width=0), showlegend=False)
    fig.add_scatter(x=forecast.index,y=forecast.upper_95, fill='tonexty', line=dict(width=0), name='95% model interval')
    fig.add_scatter(x=forecast.index,y=forecast.forecast, name='Forecast', line=dict(dash='dash'))
    fig.update_layout(title=title, yaxis_title=unit, xaxis_title='Month', template='plotly_white', hovermode='x unified')
    return fig
