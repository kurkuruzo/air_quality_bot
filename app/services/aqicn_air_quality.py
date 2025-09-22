import logging
import aiohttp
from typing import Dict, Any, Optional, Union, TypedDict, cast, List

class AqicnLocation(TypedDict, total=False):
    """Type definition for location data from aqicn.org"""
    latitude: float
    longitude: float

class AqicnMeasurement(TypedDict, total=False):
    """Type definition for measurement data from aqicn.org"""
    parameter: str
    value: float
    unit: str
    lastUpdated: str

class AqicnStationData(TypedDict, total=False):
    """Type definition for station data from aqicn.org"""
    uid: int
    aqi: int
    time: Dict[str, str]
    tz: str
    city: Dict[str, str]
    dominentpol: str
    iaqi: Dict[str, Dict[str, float]]
    location: AqicnLocation
    measurements: List[AqicnMeasurement]

class AqicnAirQualityData(TypedDict, total=False):
    """Type definition for processed air quality data"""
    city: str
    country: str
    location: Dict[str, float]
    aqi: int
    dominant_pollutant: str
    measurements: Dict[str, Any]
    last_updated: str
    timezone: str

class AqicnAirQualityService:
    """Service class for interacting with aqicn.org API"""
    
    BASE_URL = "https://api.waqi.info"
    
    def __init__(self, api_token: str):
        """
        Initialize the service with API token
        
        Args:
            api_token: API token for aqicn.org
        """
        self.api_token = api_token
        self.logger = logging.getLogger(__name__)

    async def get_geolocalized_feed(self, lat: float, lon: float) -> Optional[AqicnAirQualityData]:
        """
        Get air quality data from geolocalized feed
        
        Args:
            lat: Latitude coordinate
            lon: Longitude coordinate
            
        Returns:
            Processed air quality data or None if not available
        """
        try:
            async with aiohttp.ClientSession() as session:
                url = f"{self.BASE_URL}/feed/geo:{lat};{lon}/"
                params = {"token": self.api_token}
                
                self.logger.info(f"Requesting air quality data for coordinates: {lat}, {lon}")
                
                async with session.get(url, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        if data.get("status") == "ok":
                            return self._process_station_data(data.get("data"))
                        else:
                            self.logger.error(f"API error: {data.get('data')}")
                    else:
                        self.logger.error(f"API request failed with status {response.status}")
                        
        except Exception as e:
            self.logger.error(f"Error getting geolocalized feed data: {e}")
            
        return None

    async def get_nearest_station(self, lat: float, lon: float) -> Optional[AqicnAirQualityData]:
        """
        Get air quality data from nearest station
        
        Args:
            lat: Latitude coordinate
            lon: Longitude coordinate
            
        Returns:
            Processed air quality data or None if not available
        """
        try:
            async with aiohttp.ClientSession() as session:
                url = f"{self.BASE_URL}/nearest"
                params = {
                    "lat": lat,
                    "lng": lon,
                    "token": self.api_token
                }
                
                self.logger.info(f"Requesting nearest station data for coordinates: {lat}, {lon}")
                
                async with session.get(url, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        if data.get("status") == "ok":
                            return self._process_station_data(data.get("data"))
                        else:
                            self.logger.error(f"API error: {data.get('data')}")
                    else:
                        self.logger.error(f"API request failed with status {response.status}")
                        
        except Exception as e:
            self.logger.error(f"Error getting nearest station data: {e}")
            
        return None

    def _process_station_data(self, raw_data: Dict[str, Any]) -> Optional[AqicnAirQualityData]:
        """
        Process raw station data from aqicn.org API into standardized format
        
        Args:
            raw_data: Raw data from aqicn.org API
            
        Returns:
            Processed air quality data
        """
        try:
            if not raw_data:
                return None
                
            # Extract city information
            city_info = raw_data.get("city", {})
            city_name = city_info.get("name", "Unknown")
            
            # Extract location
            location_data = raw_data.get("location", {})
            location = {
                "latitude": location_data.get("latitude", 0.0),
                "longitude": location_data.get("longitude", 0.0)
            }
            
            # Extract AQI and dominant pollutant
            aqi = raw_data.get("aqi", 0)
            dominant_pollutant = raw_data.get("dominentpol", "unknown")
            
            # Extract individual measurements
            iaqi = raw_data.get("iaqi", {})
            measurements = {}
            for pollutant, data in iaqi.items():
                if isinstance(data, dict) and "v" in data:
                    measurements[pollutant] = {
                        "value": data["v"],
                        "unit": self._get_pollutant_unit(pollutant)
                    }
            
            # Extract time information
            time_info = raw_data.get("time", {})
            last_updated = time_info.get("s", "")
            timezone = raw_data.get("tz", "")
            
            processed_data: AqicnAirQualityData = {
                "city": city_name,
                "country": self._extract_country(city_info),
                "location": location,
                "aqi": aqi,
                "dominant_pollutant": dominant_pollutant,
                "measurements": measurements,
                "last_updated": last_updated,
                "timezone": timezone
            }
            
            return processed_data
            
        except Exception as e:
            self.logger.error(f"Error processing station data: {e}")
            return None

    def _extract_country(self, city_info: Dict[str, Any]) -> str:
        """Extract country from city information"""
        geo = city_info.get("geo", [])
        if isinstance(geo, list) and len(geo) > 1:
            return geo[1]  # Second element is usually country
        return "Unknown"

    def _get_pollutant_unit(self, pollutant: str) -> str:
        """Get unit for specific pollutant"""
        units = {
            "pm25": "μg/m³",
            "pm10": "μg/m³", 
            "o3": "μg/m³",
            "no2": "μg/m³",
            "so2": "μg/m³",
            "co": "mg/m³",
            "t": "°C",
            "p": "hPa",
            "h": "%",
            "w": "m/s",
            "wg": "m/s"
        }
        return units.get(pollutant.lower(), "")

    def get_aqi_level(self, aqi: int) -> str:
        """
        Get AQI level description based on value
        
        Args:
            aqi: AQI value
            
        Returns:
            AQI level description
        """
        if aqi <= 50:
            return "Good"
        elif aqi <= 100:
            return "Moderate"
        elif aqi <= 150:
            return "Unhealthy for Sensitive Groups"
        elif aqi <= 200:
            return "Unhealthy"
        elif aqi <= 300:
            return "Very Unhealthy"
        else:
            return "Hazardous"

    def get_aqi_color(self, aqi: int) -> str:
        """
        Get color code for AQI level
        
        Args:
            aqi: AQI value
            
        Returns:
            Hex color code
        """
        if aqi <= 50:
            return "#00E400"  # Green
        elif aqi <= 100:
            return "#FFFF00"  # Yellow
        elif aqi <= 150:
            return "#FF7E00"  # Orange
        elif aqi <= 200:
            return "#FF0000"  # Red
        elif aqi <= 300:
            return "#8F3F97"  # Purple
        else:
            return "#7E0023"  # Maroon
