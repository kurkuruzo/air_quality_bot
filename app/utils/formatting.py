import logging
from typing import Dict, Any, Tuple, Optional, Union, cast

from app.services.air_quality import AirQualityData
from app.services.aqicn_air_quality import AqicnAirQualityData

def format_air_quality_message(data: AirQualityData) -> str:
    """
    Format air quality data into a readable message
    
    Args:
        data: Air quality data dictionary
        
    Returns:
        Formatted message string with HTML formatting
    """
    try:
        city = data.get("city", "Unknown")
        state = data.get("state", "Unknown")
        country = data.get("country", "Unknown")
        
        current = data.get("current", {})
        pollution = current.get("pollution", {})
        weather = current.get("weather", {})
        
        aqi = pollution.get("aqius", "N/A")
        main_pollutant = pollution.get("mainus", "N/A")
        
        temp = weather.get("tp", "N/A")
        humidity = weather.get("hu", "N/A")
        wind_speed = weather.get("ws", "N/A")
        
        # Determine AQI category and emoji
        aqi_category, emoji = get_aqi_category(aqi)
        
        message = (
            f"{emoji} <b>Air Quality Report</b> {emoji}\n\n"
            f"📍 <b>Location:</b> {city}, {state}, {country}\n\n"
            f"🔍 <b>Air Quality Index (US):</b> {aqi} - {aqi_category}\n"
            f"🦠 <b>Main Pollutant:</b> {get_pollutant_name(main_pollutant)}\n\n"
            f"🌡️ <b>Temperature:</b> {temp}°C\n"
            f"💧 <b>Humidity:</b> {humidity}%\n"
            f"💨 <b>Wind Speed:</b> {wind_speed} m/s\n\n"
            f"<i>Data provided by IQAir</i>"
        )
        
        return message
    except Exception as e:
        logging.error(f"Error formatting message: {e}")
        return "Sorry, there was an error formatting the air quality data."

def format_aqicn_air_quality_message(data: AqicnAirQualityData) -> str:
    """
    Format aqicn.org air quality data into a readable message
    
    Args:
        data: AQICN air quality data dictionary
        
    Returns:
        Formatted message string with HTML formatting
    """
    try:
        city = data.get("city", "Unknown")
        country = data.get("country", "Unknown")
        aqi = data.get("aqi", 0)
        dominant_pollutant = data.get("dominant_pollutant", "unknown")
        measurements = data.get("measurements", {})
        last_updated = data.get("last_updated", "")
        
        # Determine AQI category and emoji
        aqi_category, emoji = get_aqi_category(aqi)
        
        # Format location (without state since aqicn doesn't provide it consistently)
        location_str = f"{city}, {country}" if country != "Unknown" else city
        
        # Build the main message
        message = (
            f"{emoji} <b>Air Quality Report</b> {emoji}\n\n"
            f"📍 <b>Location:</b> {location_str}\n\n"
            f"🔍 <b>Air Quality Index:</b> {aqi} - {aqi_category}\n"
            f"🦠 <b>Dominant Pollutant:</b> {get_aqicn_pollutant_name(dominant_pollutant)}\n\n"
        )
        
        # Add detailed measurements if available
        if measurements:
            message += "<b>💨 Pollutant Levels:</b>\n"
            
            # Prioritize main pollutants
            priority_pollutants = ["pm25", "pm10", "o3", "no2", "so2", "co"]
            
            for pollutant in priority_pollutants:
                if pollutant in measurements:
                    measurement = measurements[pollutant]
                    value = measurement.get("value", "N/A")
                    unit = measurement.get("unit", "")
                    pollutant_name = get_aqicn_pollutant_name(pollutant)
                    message += f"  • {pollutant_name}: {value} {unit}\n"
            
            # Add other measurements
            for pollutant, measurement in measurements.items():
                if pollutant not in priority_pollutants and pollutant not in ["t", "p", "h", "w", "wg"]:
                    value = measurement.get("value", "N/A")
                    unit = measurement.get("unit", "")
                    pollutant_name = get_aqicn_pollutant_name(pollutant)
                    message += f"  • {pollutant_name}: {value} {unit}\n"
            
            message += "\n"
            
            # Add weather data if available
            weather_data = []
            if "t" in measurements:
                temp = measurements["t"]["value"]
                weather_data.append(f"🌡️ <b>Temperature:</b> {temp}°C")
            if "h" in measurements:
                humidity = measurements["h"]["value"]
                weather_data.append(f"💧 <b>Humidity:</b> {humidity}%")
            if "w" in measurements:
                wind = measurements["w"]["value"]
                weather_data.append(f"💨 <b>Wind Speed:</b> {wind} m/s")
            if "p" in measurements:
                pressure = measurements["p"]["value"]
                weather_data.append(f"🌀 <b>Pressure:</b> {pressure} hPa")
            
            if weather_data:
                message += "\n".join(weather_data) + "\n\n"
        
        # Add timestamp if available
        if last_updated:
            message += f"🕐 <b>Last Updated:</b> {last_updated}\n\n"
        
        message += "<i>Data provided by aqicn.org</i>"
        
        return message
    except Exception as e:
        logging.error(f"Error formatting aqicn message: {e}")
        return "Sorry, there was an error formatting the air quality data."

def get_aqi_category(aqi: Union[int, str]) -> Tuple[str, str]:
    """
    Get AQI category and emoji based on AQI value
    
    Args:
        aqi: Air Quality Index value
        
    Returns:
        Tuple of (category_name, emoji)
    """
    try:
        aqi_value = int(aqi)
        
        if aqi_value <= 50:
            return "Good", "✅"
        elif aqi_value <= 100:
            return "Moderate", "✳️"
        elif aqi_value <= 150:
            return "Unhealthy for Sensitive Groups", "⚠️"
        elif aqi_value <= 200:
            return "Unhealthy", "❗"
        elif aqi_value <= 300:
            return "Very Unhealthy", "❌"
        else:
            return "Hazardous", "☣️"
    except:
        return "Unknown", "❓"

def get_pollutant_name(pollutant_code: str) -> str:
    """
    Convert pollutant code to full name
    
    Args:
        pollutant_code: Short code for the pollutant
        
    Returns:
        Full name of the pollutant
    """
    pollutants: Dict[str, str] = {
        "p1": "PM10",
        "p2": "PM2.5",
        "o3": "Ozone (O₃)",
        "n2": "Nitrogen Dioxide (NO₂)",
        "s2": "Sulfur Dioxide (SO₂)",
        "co": "Carbon Monoxide (CO)"
    }
    
    return pollutants.get(pollutant_code, pollutant_code)

def get_aqicn_pollutant_name(pollutant_code: str) -> str:
    """
    Convert aqicn pollutant code to full name
    
    Args:
        pollutant_code: Short code for the pollutant from aqicn
        
    Returns:
        Full name of the pollutant
    """
    pollutants: Dict[str, str] = {
        "pm25": "PM2.5",
        "pm10": "PM10", 
        "o3": "Ozone (O₃)",
        "no2": "Nitrogen Dioxide (NO₂)",
        "so2": "Sulfur Dioxide (SO₂)",
        "co": "Carbon Monoxide (CO)",
        "t": "Temperature",
        "p": "Pressure",
        "h": "Humidity",
        "w": "Wind",
        "wg": "Wind Gust"
    }
    
    return pollutants.get(pollutant_code.lower(), pollutant_code.upper()) 