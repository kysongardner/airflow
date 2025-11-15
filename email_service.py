import sib_api_v3_sdk
from sib_api_v3_sdk.rest import ApiException
import os
import json
from datetime import datetime

def _write_email_log(entry: dict):
    """Append a JSON line entry to logs/email.log"""
    try:
        logs_dir = os.path.join(os.getcwd(), 'logs')
        os.makedirs(logs_dir, exist_ok=True)
        log_path = os.path.join(logs_dir, 'email.log')
        with open(log_path, 'a') as f:
            f.write(json.dumps(entry) + '\n')
    except Exception:
        pass  # If logging fails, there's not much we can do


def send_weather_notification(to_email, temperature, time, action, min_temp=None, max_temp=None, reason=""):
    """Send weather alert notification email via Brevo (Transactional Emails API).

    Returns True on success, False on failure.
    """

    api_key = os.getenv('BREVO_API_KEY')
    if not api_key or not api_key.strip():
        return False

    if not to_email or '@' not in to_email:
        return False

    try:
        # Configure API
        configuration = sib_api_v3_sdk.Configuration()
        configuration.api_key['api-key'] = api_key
        api_instance = sib_api_v3_sdk.TransactionalEmailsApi(sib_api_v3_sdk.ApiClient(configuration))

        subject = f"Weather Alert: Time to {action.title()} Your Windows"
        formatted_time = time.strftime('%I:%M %p') if hasattr(time, 'strftime') else str(time)
        formatted_temp = f"{temperature:.1f}°F"

        temp_section = ''
        if min_temp is not None and max_temp is not None:
            temp_section = (
                f"<p>Your temperature preferences:</p>"
                f"<ul>"
                f"<li>Minimum comfortable temperature: {min_temp:.1f}°F</li>"
                f"<li>Maximum comfortable temperature: {max_temp:.1f}°F</li>"
                f"</ul>"
                f"<p>When the temperature is between these values, we recommend opening your windows.</p>"
            )

        html_content = (
            f"<html><body style='font-family: Arial, sans-serif; line-height:1.6;'>"
            f"<h2>Weather Window Alert</h2>"
            f"<p>At <strong>{formatted_time}</strong>, the temperature will be <strong>{formatted_temp}</strong>.</p>"
            f"<p><strong>Recommendation: {action.title()} your windows</strong></p>"
            f"{f'<p>{reason}</p>' if reason else ''}"
            f"<hr>"
            f"{temp_section}"
            f"<p>You can adjust your preferences anytime in your profile.</p>"
            f"</body></html>"
        )

        sender_email = os.getenv('SENDER_EMAIL', 'noreply@weatherwindow.app')
        sender_name = os.getenv('SENDER_NAME', 'Weather Window App')
        sender = {"name": sender_name, "email": sender_email}
        to = [{"email": to_email}]

        send_smtp_email = sib_api_v3_sdk.SendSmtpEmail(
            to=to,
            html_content=html_content,
            sender=sender,
            subject=subject,
        )

        response = api_instance.send_transac_email(send_smtp_email)

        # Log response for later tracing (message id etc.)
        entry = {
            'timestamp': datetime.utcnow().isoformat(),
            'type': 'weather_notification',
            'to': to_email,
            'subject': subject,
            'response': str(response)
        }
        _write_email_log(entry)

        return True

    except ApiException as e:
        # try to capture body/status if available
        try:
            pass
        except Exception:
            pass
        entry = {
            'timestamp': datetime.utcnow().isoformat(),
            'type': 'weather_notification_error',
            'to': to_email,
            'subject': subject,
            'error': str(e),
        }
        _write_email_log(entry)
        return False

    except Exception as e:
        entry = {
            'timestamp': datetime.utcnow().isoformat(),
            'type': 'weather_notification_error',
            'to': to_email,
            'subject': subject,
            'error': str(e),
        }
        _write_email_log(entry)
        return False


def send_weather_notification_with_window(to_email, min_temp, max_temp, forecast, user_timezone=None):
    """
    Send a comprehensive weather alert notification email with detailed temperature analysis.
    Only sends if temperature will be within the comfort range in the next 24 hours.
    
    Args:
        to_email (str): Recipient email address
        min_temp (float): Minimum comfortable temperature
        max_temp (float): Maximum comfortable temperature
        forecast (list): Weather forecast data
        user_timezone (str): User's timezone (optional, for display purposes)
        
    Returns:
        bool: True if email sent successfully (or if no notification needed), False on error
    """
    from weather_service import analyze_temperature_windows

    # Analyze temperature data
    analysis = analyze_temperature_windows(forecast, min_temp, max_temp)
    
    # Don't send email if temperature won't be in comfortable range
    if not analysis['should_notify']:
        return True  # Return True because no error occurred, just no email needed
        
    current_temp = analysis['current_temp']
    current_time = analysis['current_time']
    schedule = analysis['schedule']
    comfortable_windows = analysis['comfortable_windows']

    api_key = os.getenv('BREVO_API_KEY')
    if not api_key or not api_key.strip():
        return False

    if not to_email or '@' not in to_email:
        return False

    try:
        # Configure API
        configuration = sib_api_v3_sdk.Configuration()
        configuration.api_key['api-key'] = api_key
        api_instance = sib_api_v3_sdk.TransactionalEmailsApi(sib_api_v3_sdk.ApiClient(configuration))

        # Determine current window status
        is_currently_comfortable = min_temp <= current_temp <= max_temp
        current_action = "open" if is_currently_comfortable else "closed"
        
        # Build email subject with open window times
        subject = "Open windows"
        if comfortable_windows:
            # Get the first window opening time for the subject
            first_open = None
            for entry in schedule:
                if entry['action'] == 'open':
                    first_open = entry['time'].strftime('%I:%M %p')
                    break
            if first_open:
                subject = f"Open windows between {first_open}"
                # Add end time if we have comfortable windows
                if len(comfortable_windows) > 0:
                    last_close = comfortable_windows[-1]['end'].strftime('%I:%M %p')
                    subject = f"Open windows between {first_open} - {last_close}"

        # Create schedule section (moved to top)
        schedule_section = ""
        if len(schedule) > 1:  # More than just current status
            schedule_section = (
                "<div style='margin-bottom: 20px;'>"
                "<table style='width: 100%; border-collapse: collapse;'>"
                "<tr style='background-color: #e8e8e8;'>"
                "<th style='padding: 10px; text-align: left; border: 1px solid #ddd;'>Time</th>"
                "<th style='padding: 10px; text-align: left; border: 1px solid #ddd;'>Action</th>"
                "<th style='padding: 10px; text-align: left; border: 1px solid #ddd;'>Temperature</th>"
                "</tr>"
            )
            for entry in schedule[1:]:  # Skip first entry (current status)
                time_str = entry['time'].strftime('%I:%M %p')
                action_color = "#28a745" if entry['action'] == 'open' else "#dc3545"
                schedule_section += (
                    f"<tr>"
                    f"<td style='padding: 10px; border: 1px solid #ddd;'>{time_str}</td>"
                    f"<td style='padding: 10px; border: 1px solid #ddd; color: {action_color}; font-weight: bold;'>"
                    f"{entry['action'].upper()} windows</td>"
                    f"<td style='padding: 10px; border: 1px solid #ddd;'>{entry['temperature']:.1f}°F</td>"
                    f"</tr>"
                )
            schedule_section += "</table></div>"

        # Current status section
        current_time_str = current_time.strftime('%I:%M %p') if current_time else "Now"
        if current_temp < min_temp:
            current_status = f"too cold ({current_temp:.1f}°F)"
        elif current_temp > max_temp:
            current_status = f"too warm ({current_temp:.1f}°F)"
        else:
            current_status = f"comfortable ({current_temp:.1f}°F)"
        
        current_section = (
            f"<div style='background-color: #f0f0f0; padding: 15px; border-radius: 5px; margin-bottom: 20px;'>"
            f"<h3 style='margin-top: 0;'>Current Status</h3>"
            f"<p><strong>Time:</strong> {current_time_str}</p>"
            f"<p><strong>Temperature:</strong> {current_status}</p>"
            f"<p><strong>Windows:</strong> Keep them <strong>{current_action}</strong></p>"
            f"</div>"
        )

        # Create weather details section (under the schedule table)
        from weather_service import calculate_average_conditions
        weather_details_section = ""
        if comfortable_windows and len(comfortable_windows) > 0:
            # Get conditions for the first comfortable window
            first_window = comfortable_windows[0]
            conditions = calculate_average_conditions(forecast, first_window['start'], first_window['end'])
            
            # Calculate high and low temps during window
            window_temps = [p.get('temperature') for p in forecast 
                           if first_window['start'] <= p['time'] <= first_window['end'] 
                           and p.get('temperature') is not None]
            high_temp = max(window_temps) if window_temps else None
            low_temp = min(window_temps) if window_temps else None
            
            # Format window time range
            start_time = first_window['start'].strftime('%I:%M %p')
            end_time = first_window['end'].strftime('%I:%M %p')
            duration = (first_window['end'] - first_window['start']).total_seconds() / 3600
            avg_temp = first_window['avg_temp']
            
            if conditions['avg_humidity'] is not None:
                weather_details_section = (
                    "<div style='background-color: #f9f9f9; padding: 15px; border-radius: 5px; margin-bottom: 20px;'>"
                    "<h3 style='margin-top: 0;'>Weather Conditions During Open Window</h3>"
                    f"<p style='margin-top: 0;'><strong>{start_time} - {end_time}</strong> ({duration:.1f} hours) - Average: {avg_temp:.1f}°F</p>"
                    "<table style='width: 100%; line-height: 1.8;'>"
                )
                
                if high_temp is not None and low_temp is not None:
                    weather_details_section += f"<tr><td><strong>High Temp:</strong></td><td>{high_temp:.1f}°F</td></tr>"
                    weather_details_section += f"<tr><td><strong>Low Temp:</strong></td><td>{low_temp:.1f}°F</td></tr>"
                
                if conditions['avg_humidity'] is not None:
                    weather_details_section += f"<tr><td><strong>Humidity:</strong></td><td>{conditions['avg_humidity']:.0f}%</td></tr>"
                
                if conditions['avg_wind'] is not None:
                    weather_details_section += f"<tr><td><strong>Wind Speed:</strong></td><td>{conditions['avg_wind']:.1f} mph</td></tr>"
                
                if conditions['max_precip'] is not None:
                    weather_details_section += f"<tr><td><strong>Rain Chance:</strong></td><td>{conditions['max_precip']:.0f}%</td></tr>"
                
                weather_details_section += "</table></div>"

        # Create comfortable windows section with hourly breakdown
        window_section = ""
        if comfortable_windows:
            window_section = (
                "<div style='margin-bottom: 20px;'>"
                "<h3>Comfortable Temperature Periods</h3>"
            )
            
            for i, window in enumerate(comfortable_windows):
                start = window['start'].strftime('%I:%M %p')
                end = window['end'].strftime('%I:%M %p')
                avg_temp = window['avg_temp']
                duration_hours = (window['end'] - window['start']).total_seconds() / 3600
                
                window_section += (
                    f"<table style='width: 100%; border-collapse: collapse; margin-bottom: 15px;'>"
                    f"<tr style='background-color: #e8e8e8;'>"
                    f"<th style='padding: 8px; text-align: left; border: 1px solid #ddd;'>Time</th>"
                    f"<th style='padding: 8px; text-align: left; border: 1px solid #ddd;'>Temperature</th>"
                    f"<th style='padding: 8px; text-align: left; border: 1px solid #ddd;'>Humidity</th>"
                    f"</tr>"
                )
                
                # Get hourly data for this window
                hourly_data = []
                for period in forecast:
                    if window['start'] <= period['time'] <= window['end']:
                        hourly_data.append(period)
                
                # Show data points (every ~1 hour intervals for readability)
                step = max(1, len(hourly_data) // int(duration_hours) if duration_hours > 0 else 1)
                for idx, period in enumerate(hourly_data[::step]):
                    time_str = period['time'].strftime('%I:%M %p')
                    temp = period.get('temperature', 0)
                    humidity = period.get('humidity')
                    humidity_str = f"{humidity:.0f}%" if humidity is not None else "N/A"
                    
                    window_section += (
                        f"<tr>"
                        f"<td style='padding: 8px; border: 1px solid #ddd;'>{time_str}</td>"
                        f"<td style='padding: 8px; border: 1px solid #ddd;'>{temp:.1f}°F</td>"
                        f"<td style='padding: 8px; border: 1px solid #ddd;'>{humidity_str}</td>"
                        f"</tr>"
                    )
                
                window_section += "</table>"
            
            window_section += "</div>"

        # Preferences section
        preferences_section = (
            f"<div style='margin-top: 20px; padding-top: 20px; border-top: 1px solid #ddd;'>"
            f"<p><strong>Your comfort range:</strong> {min_temp:.1f}°F - {max_temp:.1f}°F</p>"
            f"<p style='font-size: 12px; color: #666;'>You can adjust your preferences in your profile.</p>"
            f"</div>"
        )

        html_content = (
            f"<html><body style='font-family: Arial, sans-serif; line-height: 1.6; max-width: 600px; margin: 0 auto; padding: 20px;'>"
            f"<p>Temperature will be in your comfort range within the next 24 hours.</p>"
            f"{schedule_section}"
            f"{weather_details_section}"
            f"{current_section}"
            f"{window_section}"
            f"{preferences_section}"
            f"</body></html>"
        )

        sender_email = os.getenv('SENDER_EMAIL', 'noreply@weatherwindow.app')
        sender_name = os.getenv('SENDER_NAME', 'Weather Window App')
        sender = {"name": sender_name, "email": sender_email}
        to = [{"email": to_email}]

        send_smtp_email = sib_api_v3_sdk.SendSmtpEmail(
            to=to,
            html_content=html_content,
            sender=sender,
            subject=subject
        )

        response = api_instance.send_transac_email(send_smtp_email)

        # Log response
        entry = {
            'timestamp': datetime.utcnow().isoformat(),
            'type': 'weather_notification_with_window',
            'to': to_email,
            'subject': subject,
            'response': str(response)
        }
        _write_email_log(entry)

        return True

    except Exception as e:
        entry = {
            'timestamp': datetime.utcnow().isoformat(),
            'type': 'weather_notification_error',
            'to': to_email,
            'subject': subject if 'subject' in locals() else 'Unknown',
            'error': str(e)
        }
        _write_email_log(entry)
        return False