"""
Test script for weather notification system.
Tests the refactored logic that only sends ONE email if temperature 
will be within the comfort range in the next 24 hours.
"""
import os
from dotenv import load_dotenv
from datetime import datetime, timedelta
from weather_service import analyze_temperature_windows

load_dotenv()

def test_analysis_logic():
    """Test the temperature analysis logic with sample data"""
    
    print("=" * 60)
    print("Testing Weather Analysis Logic")
    print("=" * 60)
    
    # Test Case 1: Temperature stays within range
    print("\n--- Test Case 1: Temperature within comfort range ---")
    min_temp, max_temp = 65.0, 75.0
    
    now = datetime.utcnow()
    forecast1 = [
        {'time': now + timedelta(hours=i), 'temperature': 70.0 + i * 0.5}
        for i in range(24)
    ]
    
    result1 = analyze_temperature_windows(forecast1, min_temp, max_temp)
    print(f"Should notify: {result1['should_notify']}")
    print(f"Has comfortable period: {result1['has_comfortable_period']}")
    print(f"Number of schedule entries: {len(result1['schedule'])}")
    print(f"Comfortable windows: {len(result1['comfortable_windows'])}")
    
    # Test Case 2: Temperature never in range (too cold)
    print("\n--- Test Case 2: Temperature too cold (no email) ---")
    forecast2 = [
        {'time': now + timedelta(hours=i), 'temperature': 50.0 + i * 0.2}
        for i in range(24)
    ]
    
    result2 = analyze_temperature_windows(forecast2, min_temp, max_temp)
    print(f"Should notify: {result2['should_notify']} (Expected: False)")
    print(f"Has comfortable period: {result2['has_comfortable_period']}")
    
    # Test Case 3: Temperature crosses into range and back out
    print("\n--- Test Case 3: Temperature crosses thresholds ---")
    forecast3 = [
        {'time': now + timedelta(minutes=30*i), 'temperature': temp}
        for i, temp in enumerate([60, 62, 64, 66, 68, 70, 72, 74, 76, 78, 76, 74, 72, 70, 68])
    ]
    
    result3 = analyze_temperature_windows(forecast3, min_temp, max_temp)
    print(f"Should notify: {result3['should_notify']}")
    print(f"Schedule entries: {len(result3['schedule'])}")
    for entry in result3['schedule']:
        print(f"  {entry['time'].strftime('%H:%M')} - {entry['action'].upper()} - {entry['temperature']:.1f}°F")
    print(f"Comfortable windows: {len(result3['comfortable_windows'])}")
    for window in result3['comfortable_windows']:
        duration = (window['end'] - window['start']).total_seconds() / 3600
        print(f"  {window['start'].strftime('%H:%M')} to {window['end'].strftime('%H:%M')} ({duration:.1f}h) - Avg: {window['avg_temp']:.1f}°F")
    
    # Test Case 4: Temperature never in range (too hot)
    print("\n--- Test Case 4: Temperature too hot (no email) ---")
    forecast4 = [
        {'time': now + timedelta(hours=i), 'temperature': 80.0 + i * 0.3}
        for i in range(24)
    ]
    
    result4 = analyze_temperature_windows(forecast4, min_temp, max_temp)
    print(f"Should notify: {result4['should_notify']} (Expected: False)")
    print(f"Has comfortable period: {result4['has_comfortable_period']}")
    
    print("\n" + "=" * 60)
    print("Summary:")
    print("=" * 60)
    print(f"Test 1 (Within range): {'PASS' if result1['should_notify'] else 'FAIL'}")
    print(f"Test 2 (Too cold): {'PASS' if not result2['should_notify'] else 'FAIL'}")
    print(f"Test 3 (Crosses range): {'PASS' if result3['should_notify'] else 'FAIL'}")
    print(f"Test 4 (Too hot): {'PASS' if not result4['should_notify'] else 'FAIL'}")
    print("=" * 60)

if __name__ == "__main__":
    test_analysis_logic()