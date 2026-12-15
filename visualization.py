"""Charts with physical variable names, units and readable forecast intervals."""
import plotly.graph_objects as go

def axis_label(unit, source):
    """Identify the physical quantity, not just its unit."""
    variable = 'Monthly mean river discharge' if source.startswith('USGS') else 'Monthly mean surface runoff' if source.startswith('NASA') else 'Monthly observed value'
    return f'{variable} ({unit})'

def layout(fig, unit, source, title):
    fig.update_layout(title=title, yaxis_title=axis_label(unit,source), xaxis_title='Calendar month (year and month)', template='plotly_white', hovermode='x unified')
    fig.update_xaxes(tickformat='%b %Y', hoverformat='%B %Y')
    return fig

def historical_chart(observed, unit, source):
    fig=go.Figure(go.Scatter(x=observed.index,y=observed, name='Observed',mode='lines',line=dict(color='#1769aa')))
    return layout(fig,unit,source,'Historical monthly observations')

def chart(observed, forecast, unit, title, source=''):
    fig=go.Figure()
    fig.add_scatter(x=observed.index,y=observed,name='Observed',mode='lines',line=dict(color='#1769aa'))
    fig.add_scatter(x=forecast.index,y=forecast.lower_95,mode='lines',line=dict(width=0),showlegend=False,hoverinfo='skip')
    fig.add_scatter(x=forecast.index,y=forecast.upper_95,mode='lines',fill='tonexty',fillcolor='rgba(230,120,35,0.20)',line=dict(width=0),name='95% model interval',hoverinfo='skip')
    fig.add_scatter(x=forecast.index,y=forecast.forecast,name='Forecast',mode='lines+markers',line=dict(color='#c65c13',dash='dash'),customdata=forecast[['lower_95','upper_95']].to_numpy(),hovertemplate='Forecast: %{y:,.2f}<br>Lower: %{customdata[0]:,.2f}<br>Upper: %{customdata[1]:,.2f}<extra></extra>')
    return layout(fig,unit,source,title)
