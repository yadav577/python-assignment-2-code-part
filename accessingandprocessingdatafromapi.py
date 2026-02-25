import requests
import os
import time
import pandas as pd
from dotenv import load_dotenv

# 12. Securely manage API keys using environment variables
load_dotenv()
WEATHERAPI_KEY = os.getenv("WEATHERAPI_KEY")

def fetch_data_with_retry(url, headers=None, params=None, retries=3, backoff_factor=2):
    """13. Handle API rate limits and failed requests gracefully."""
    for attempt in range(retries):
        try:
            response = requests.get(url, headers=headers, params=params, timeout=10)
            
            # If successful, return the JSON data
            if response.status_code == 200:
                return response.json()
            
            # Handle rate limiting specifically
            elif response.status_code == 429:
                wait_time = backoff_factor ** attempt
                print(f"Rate limited! Retrying in {wait_time} seconds...")
                time.sleep(wait_time)
                
            # Handle other client/server errors
            else:
                print(f"API Error {response.status_code}: {response.text}")
                break 
                
        except requests.exceptions.RequestException as e:
            print(f"Network error on attempt {attempt + 1}: {e}")
            time.sleep(backoff_factor ** attempt)
            
    print(f"Failed to fetch data from {url} after {retries} attempts.")
    return None

def fetch_and_normalize_weather():
    """11 & 14. Fetch weather data from two APIs and normalize into a common format."""
    normalized_data = []
    
    # --- API 1: Open-Meteo (No key required) ---
    print("Fetching from Open-Meteo...")
    om_url = "https://api.open-meteo.com/v1/forecast"
    om_params = {"latitude": 51.5074, "longitude": -0.1278, "current_weather": "true"}
    om_raw = fetch_data_with_retry(om_url, params=om_params)
    
    if om_raw:
        normalized_data.append({
            "Source": "Open-Meteo",
            "Temperature_C": float(om_raw['current_weather']['temperature']),
            "WindSpeed_kmh": float(om_raw['current_weather']['windspeed']),
            "Status": "Success"
        })

    # --- API 2: WeatherAPI.com (Using .env key) ---
    print("\nFetching from WeatherAPI.com...")
    if not WEATHERAPI_KEY:
        print("Error: WEATHERAPI_KEY not found in .env file.")
        normalized_data.append({
            "Source": "WeatherAPI.com",
            "Temperature_C": None,
            "WindSpeed_kmh": None,
            "Status": "Failed (Missing API Key)"
        })
    else:
        wapi_url = "http://api.weatherapi.com/v1/current.json"
        wapi_params = {
            "key": WEATHERAPI_KEY,
            "q": "London",
            "aqi": "no"
        }
        wapi_raw = fetch_data_with_retry(wapi_url, params=wapi_params)
        
        if wapi_raw:
            normalized_data.append({
                "Source": "WeatherAPI.com",
                "Temperature_C": float(wapi_raw['current']['temp_c']),
                "WindSpeed_kmh": float(wapi_raw['current']['wind_kph']),
                "Status": "Success"
            })
        else:
            normalized_data.append({
                "Source": "WeatherAPI.com",
                "Temperature_C": None,
                "WindSpeed_kmh": None,
                "Status": "Failed"
            })

    return normalized_data

def compare_weather_data(normalized_data):
    """15. Compare daily weather reports from multiple sources."""
    print("\n--- Weather Data Comparison ---")
    df = pd.DataFrame(normalized_data)
    print(df.to_string(index=False))
    return df

def run_alert_system(df):
    """16. Implement a basic alert system based on weather conditions."""
    print("\n--- Weather Alerts ---")
    alerts_triggered = False
    
    for index, row in df.iterrows():
        if row['Status'] != 'Success':
            continue
            
        source = row['Source']
        temp = row['Temperature_C']
        wind = row['WindSpeed_kmh']
        
        # Define alert thresholds
        if temp > 35:
            print(f"🚨 EXTREME HEAT WARNING from {source}: {temp}°C")
            alerts_triggered = True
        elif temp < 0:
            print(f"❄️ FREEZE WARNING from {source}: {temp}°C")
            alerts_triggered = True
            
        if wind > 40:
            print(f"💨 HIGH WIND ADVISORY from {source}: {wind} km/h")
            alerts_triggered = True
            
    if not alerts_triggered:
        print("✅ All weather conditions are currently normal. No alerts.")

def main():
    # 1. Fetch and Normalize (Tasks 11 & 14)
    weather_data = fetch_and_normalize_weather()
    
    # 2. Compare Sources (Task 15)
    df = compare_weather_data(weather_data)
    
    # 3. Check Alerts (Task 16)
    run_alert_system(df)

if __name__ == "__main__":
    main()