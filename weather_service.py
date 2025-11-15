import requests
import os
from datetime import datetime, timedelta, timezone
import pytz

from opencage.geocoder import OpenCageGeocode

def get_geocoding(zipcode):
    api_key = os.getenv('OPENCAGE_API_KEY')
    geocoder = OpenCageGeocode(api_key)
    
    try:
        # Query specifically for US zipcode
        query = f"{zipcode}, United States"
        results = geocoder.geocode(query)
        
        if not results:
            return None
            
        result = results[0]
        
        # Extract the components we need
        location = result['geometry']
        timezone = result['annotations']['timezone']['name']
        
        # Verify this is a US result
        if result['components'].get('country_code', '').upper() != 'US':
            return None
            
        return {
            'lat': location['lat'],
            'lng': location['lng'],
            'timezone': timezone
        }
    except Exception as e:
        print(f"Error in geocoding: {str(e)}")
        return None

def get_weather_forecast(lat, lng):
    print(f"Attempting to get weather forecast for coordinates: {lat}, {lng}")
    
    api_key = os.getenv('TOMORROW_API_KEY')
    if not api_key:
        print("ERROR: TOMORROW_API_KEY not found in environment variables")
        return None
        
    url = 'https://api.tomorrow.io/v4/timelines'
    
    # Get weather for next 24 hours with more granular timesteps
    # Use timezone-aware UTC datetimes to match forecast timestamps (which are UTC)
    now = datetime.now(timezone.utc)
    end_time = now + timedelta(hours=24)
    print(f"Requesting forecast from {now.isoformat()} to {end_time.isoformat()}")
    
    # Tomorrow.io expects ISO strings ending with 'Z' for UTC
    params = {
        'location': f'{lat},{lng}',
        'fields': ['temperature', 'humidity', 'windSpeed', 'precipitationProbability', 'weatherCode'],
        'units': 'imperial',
        'timesteps': '30m',  # Get data every 30 minutes for more precision
        'startTime': now.isoformat().replace('+00:00', 'Z'),
        'endTime': end_time.isoformat().replace('+00:00', 'Z'),
        'apikey': api_key
    }
    
    try:
        response = requests.get(url, params=params)
        data = response.json()
        
        if response.status_code != 200:
            return None
            
        intervals = data['data']['timelines'][0]['intervals']
        forecast = []
        
        for interval in intervals:
            values = interval['values']
            # Parse ISO timestamps into timezone-aware datetimes
            forecast.append({
                'time': datetime.fromisoformat(interval['startTime'].replace('Z', '+00:00')),
                'temperature': values.get('temperature'),
                'humidity': values.get('humidity'),
                'windSpeed': values.get('windSpeed'),
                'precipitationProbability': values.get('precipitationProbability'),
                'weatherCode': values.get('weatherCode')
            })
            
        print(f"Successfully retrieved forecast with {len(forecast)} intervals")
        return forecast
    except Exception as e:
        print(f"Error in weather forecast: {str(e)}")
        print(f"Response status code: {getattr(response, 'status_code', 'N/A')}")
        print(f"Response content: {getattr(response, 'text', 'N/A')}")
        return None

def analyze_temperature_windows(forecast, min_temp, max_temp):
    """
    Analyze the forecast to determine when users should open and close their windows.
    Only notifies if temperature will be within the comfort range in the next 24 hours.
    
    Args:
        forecast (list): List of weather data with 'time' and 'temperature'.
        min_temp (float): Minimum comfortable temperature.
        max_temp (float): Maximum comfortable temperature.
        
    Returns:
        dict: Contains 'should_notify' (True if temp will be in range), schedule of actions,
              and comfortable_windows with timing details.
    """
    if not forecast:
        return {
            'should_notify': False,
            'schedule': [],
            'comfortable_windows': [],
            'current_temp': None,
            'current_time': None,
            'has_comfortable_period': False
        }
    
    schedule = []
    # Use timezone-aware UTC 'now' to compare against forecast times (which are aware)
    now = datetime.now(timezone.utc)
    
    # Filter forecast to only future times
    future_forecast = [p for p in forecast if p['time'] >= now]
    if not future_forecast:
        return {
            'should_notify': False,
            'schedule': [],
            'comfortable_windows': [],
            'current_temp': forecast[-1]['temperature'] if forecast else None,
            'current_time': forecast[-1]['time'] if forecast else None,
            'has_comfortable_period': False
        }
    
    # Check if ANY temperature in the next 24 hours is within the comfort range
    has_comfortable_period = any(min_temp <= p['temperature'] <= max_temp for p in future_forecast)
    
    # If no comfortable periods, don't send notification
    if not has_comfortable_period:
        return {
            'should_notify': False,
            'schedule': [],
            'comfortable_windows': [],
            'current_temp': future_forecast[0]['temperature'],
            'current_time': future_forecast[0]['time'],
            'has_comfortable_period': False
        }
    
    # Build the schedule of when to open/close windows
    last_temp = None
    last_time = None
    current_state = None  # Track if windows should be open or closed
    
    for i, period in enumerate(future_forecast):
        temp = period['temperature']
        time = period['time']
        
        # Determine the state at this temperature
        is_comfortable = min_temp <= temp <= max_temp
        
        if i == 0:
            # Initial state
            current_state = 'comfortable' if is_comfortable else 'uncomfortable'
            action = 'open' if is_comfortable else 'closed'
            reason = get_temperature_reason(temp, min_temp, max_temp)
            schedule.append({
                'time': time,
                'action': action,
                'temperature': temp,
                'reason': f"Now: {reason}"
            })
        elif last_temp is not None:
            # Check for threshold crossings
            crossed_into_comfort = False
            crossed_out_of_comfort = False
            
            # Check if temperature crossed into comfortable range
            if not (min_temp <= last_temp <= max_temp) and (min_temp <= temp <= max_temp):
                crossed_into_comfort = True
            # Check if temperature crossed out of comfortable range
            elif (min_temp <= last_temp <= max_temp) and not (min_temp <= temp <= max_temp):
                crossed_out_of_comfort = True
            
            # Add schedule entry for threshold crossing
            if crossed_into_comfort:
                # Interpolate crossing time
                if last_temp < min_temp:
                    threshold = min_temp
                    threshold_name = "minimum"
                else:
                    threshold = max_temp
                    threshold_name = "maximum"
                
                time_diff = (time - last_time).total_seconds()
                temp_diff = abs(temp - last_temp)
                if temp_diff > 0:
                    time_to_threshold = abs(threshold - last_temp) * (time_diff / temp_diff)
                    exact_time = last_time + timedelta(seconds=time_to_threshold)
                else:
                    exact_time = time
                
                schedule.append({
                    'time': exact_time,
                    'action': 'open',
                    'temperature': threshold,
                    'reason': f"Temperature reaches comfortable range ({threshold:.1f}°F) - open windows"
                })
                current_state = 'comfortable'
                
            elif crossed_out_of_comfort:
                # Interpolate crossing time
                if temp < min_temp:
                    threshold = min_temp
                    reason_text = f"Temperature drops below {threshold:.1f}°F - close windows"
                else:
                    threshold = max_temp
                    reason_text = f"Temperature rises above {threshold:.1f}°F - close windows"
                
                time_diff = (time - last_time).total_seconds()
                temp_diff = abs(temp - last_temp)
                if temp_diff > 0:
                    time_to_threshold = abs(threshold - last_temp) * (time_diff / temp_diff)
                    exact_time = last_time + timedelta(seconds=time_to_threshold)
                else:
                    exact_time = time
                
                schedule.append({
                    'time': exact_time,
                    'action': 'close',
                    'temperature': threshold,
                    'reason': reason_text
                })
                current_state = 'uncomfortable'
        
        last_temp = temp
        last_time = time
    
    # Find comfortable windows (periods when windows should be open)
    comfortable_windows = []
    window_start = None
    
    for entry in schedule:
        if entry['action'] == 'open' and window_start is None:
            window_start = entry['time']
        elif entry['action'] == 'close' and window_start is not None:
            comfortable_windows.append({
                'start': window_start,
                'end': entry['time'],
                'avg_temp': calculate_average_temp(future_forecast, window_start, entry['time'])
            })
            window_start = None
    
    # If the last window is still open at the end of the forecast
    if window_start is not None:
        comfortable_windows.append({
            'start': window_start,
            'end': future_forecast[-1]['time'],
            'avg_temp': calculate_average_temp(future_forecast, window_start, future_forecast[-1]['time'])
        })
    
    return {
        'should_notify': True,  # Only returns True if has_comfortable_period is True
        'schedule': schedule,
        'comfortable_windows': comfortable_windows,
        'current_temp': future_forecast[0]['temperature'],
        'current_time': future_forecast[0]['time'],
        'has_comfortable_period': True
    }

def get_temperature_reason(temp, min_temp, max_temp):
    """Generate a reason for the temperature state."""
    if temp < min_temp:
        return f"Temperature ({temp:.1f}°F) is below your minimum comfortable temperature ({min_temp:.1f}°F)"
    elif temp > max_temp:
        return f"Temperature ({temp:.1f}°F) is above your maximum comfortable temperature ({max_temp:.1f}°F)"
    else:
        return f"Temperature ({temp:.1f}°F) is within your comfortable range ({min_temp:.1f}°F - {max_temp:.1f}°F)"

def calculate_average_temp(forecast, start_time, end_time):
    """Calculate average temperature for a time window."""
    temps = []
    for hour in forecast:
        if start_time <= hour['time'] <= end_time:
            temps.append(hour['temperature'])
    return sum(temps) / len(temps) if temps else None

def calculate_average_conditions(forecast, start_time, end_time):
    """Calculate average weather conditions for a time window."""
    temps = []
    humidity = []
    wind = []
    precip = []
    
    for period in forecast:
        if start_time <= period['time'] <= end_time:
            if period.get('temperature') is not None:
                temps.append(period['temperature'])
            if period.get('humidity') is not None:
                humidity.append(period['humidity'])
            if period.get('windSpeed') is not None:
                wind.append(period['windSpeed'])
            if period.get('precipitationProbability') is not None:
                precip.append(period['precipitationProbability'])
    
    return {
        'avg_temp': sum(temps) / len(temps) if temps else None,
        'avg_humidity': sum(humidity) / len(humidity) if humidity else None,
        'avg_wind': sum(wind) / len(wind) if wind else None,
        'max_precip': max(precip) if precip else None
    }