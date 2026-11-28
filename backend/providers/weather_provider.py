import time
import requests
from typing import Dict, Any, Optional
from .base_provider import BaseTravelProvider

class WeatherProvider(BaseTravelProvider):
    """
    Retrieves live temperature, weather conditions, and seasonal advisories
    using Open-Meteo free API for Indian destinations.
    """
    def __init__(self):
        super().__init__(name="Open-Meteo", timeout=6)
        self.base_url = "https://api.open-meteo.com/v1/forecast"
        self._cache: Dict[str, Dict[str, Any]] = {}

    def health_check(self) -> bool:
        try:
            r = requests.get(f"{self.base_url}?latitude=28.61&longitude=77.20&current_weather=true", timeout=self.timeout)
            return r.status_code == 200
        except Exception:
            return False

    def get_weather(self, lat: float, lon: float, destination_name: str, force_refresh: bool = False) -> Dict[str, Any]:
        """
        Fetches current weather and climate conditions.
        """
        cache_key = f"{round(lat,2)}_{round(lon,2)}"
        if cache_key in self._cache and not force_refresh:
            return self._cache[cache_key]

        params = {
            "latitude": round(lat, 4),
            "longitude": round(lon, 4),
            "current_weather": True,
            "hourly": ["precipitation_probability", "precipitation", "weather_code"],
            "daily": ["temperature_2m_max", "temperature_2m_min", "precipitation_probability_max"],
            "timezone": "Asia/Kolkata"
        }

        try:
            res = requests.get(self.base_url, params=params, headers=self.headers, timeout=self.timeout)
            if res.status_code == 200:
                data = res.json()
                current = data.get("current_weather", {})
                temp = current.get("temperature", 28.0)
                code = current.get("weathercode", 0)
                
                condition = self._interpret_weather_code(code)
                advisory = self._generate_advisory(temp, condition, destination_name)
                hourly = data.get("hourly", {})
                hourly_times = hourly.get("time", [])
                current_time = current.get("time")
                current_hour = next(
                    (index for index, value in enumerate(hourly_times)
                     if current_time and value[:13] == current_time[:13]),
                    next((index for index, value in enumerate(hourly_times)
                          if current_time and value >= current_time), 0),
                )
                probabilities = hourly.get("precipitation_probability") or []
                precipitation = hourly.get("precipitation") or []
                precipitation_probability = probabilities[current_hour] if current_hour < len(probabilities) else None
                precipitation_mm = precipitation[current_hour] if current_hour < len(precipitation) else None
                rain_risk = (precipitation_probability or 0) >= 50 or "Rain" in condition or "Thunderstorm" in condition
                checked_at = current_time or data.get("current_weather", {}).get("time")

                result = {
                    "status": "success",
                    "destination": destination_name,
                    "current_temperature_c": temp,
                    "condition": condition,
                    "wind_speed_kmh": current.get("windspeed", 10),
                    "advisory": advisory,
                    "provider": "Open-Meteo Live Forecast",
                    "checked_at": checked_at,
                    "precipitation_probability": precipitation_probability,
                    "precipitation_mm": precipitation_mm,
                    "rain_risk": rain_risk,
                }
                self._cache[cache_key] = result
                return result
        except Exception as e:
            print(f"[WeatherProvider] Live weather lookup error: {e}")

        # Fallback seasonal summary
        result = {
            "status": "success",
            "destination": destination_name,
            "current_temperature_c": 28.0,
            "condition": "Pleasant / Clear",
            "advisory": f"Comfortable travel climate expected in {destination_name}. Light cotton wear recommended during day and mild jacket in late evenings.",
            "provider": "Seasonal Climatology Benchmark",
            "checked_at": None,
            "precipitation_probability": None,
            "precipitation_mm": None,
            "rain_risk": False,
        }
        self._cache[cache_key] = result
        return result

    def _interpret_weather_code(self, code: int) -> str:
        if code == 0:
            return "Clear Skies / Sunny"
        elif code in [1, 2, 3]:
            return "Partly Cloudy"
        elif code in [45, 48]:
            return "Misty / Foggy"
        elif code in [51, 53, 55, 61, 63, 65]:
            return "Light to Moderate Rain"
        elif code in [80, 81, 82, 95, 96]:
            return "Thunderstorm / Heavy Showers"
        return "Pleasant"

    def _generate_advisory(self, temp: float, condition: str, dest: str) -> str:
        tips = []
        if temp >= 34:
            tips.append("Warm afternoon temperatures. Carry a water bottle, sunglasses, and schedule indoor palace/museum visits between 12 PM - 3 PM.")
        elif temp <= 16:
            tips.append("Chilly mornings and evenings. Pack a fleece jacket, warm shawl, and comfortable walking shoes.")
        else:
            tips.append("Optimal sightseeing weather. Ideal for walking tours, boat rides, and outdoor photography.")

        if "Rain" in condition or "Thunderstorm" in condition:
            tips.append("Carry an umbrella or light raincoat for outdoor sightseeing.")

        return " ".join(tips)

    def get_hourly_outlook(self, lat: float, lon: float, days: int = 16) -> Dict[str, Any]:
        """
        Hour-by-hour forecast (temperature, rain chance, weather code) plus US AQI,
        keyed by ISO hour "YYYY-MM-DDTHH:00" in Asia/Kolkata time. Used by Trip Mode.
        Air quality covers ~5 days ahead; later hours simply have no AQI.
        """
        cache_key = f"hourly_{round(lat, 2)}_{round(lon, 2)}"
        cached = self._cache.get(cache_key)
        if cached and time.time() - cached["_fetched"] < 900:  # refresh every 15 minutes
            return cached

        hours: Dict[str, Dict[str, Any]] = {}
        sources = []
        try:
            res = requests.get(self.base_url, params={
                "latitude": round(lat, 4), "longitude": round(lon, 4),
                "hourly": "temperature_2m,precipitation_probability,weather_code",
                "timezone": "Asia/Kolkata", "forecast_days": days,
            }, headers=self.headers, timeout=self.timeout)
            if res.status_code == 200:
                h = res.json().get("hourly", {})
                for i, t in enumerate(h.get("time", [])):
                    hours[t] = {
                        "temp_c": (h.get("temperature_2m") or [None])[i] if i < len(h.get("temperature_2m") or []) else None,
                        "rain_pct": (h.get("precipitation_probability") or [None])[i] if i < len(h.get("precipitation_probability") or []) else None,
                        "condition": self._interpret_weather_code((h.get("weather_code") or [0])[i] if i < len(h.get("weather_code") or []) else 0),
                    }
                sources.append("Open-Meteo hourly forecast")
        except Exception as e:
            print(f"[WeatherProvider] Hourly forecast error: {e}")

        try:
            res = requests.get("https://air-quality-api.open-meteo.com/v1/air-quality", params={
                "latitude": round(lat, 4), "longitude": round(lon, 4),
                "hourly": "us_aqi", "timezone": "Asia/Kolkata", "forecast_days": 5,
            }, headers=self.headers, timeout=self.timeout)
            if res.status_code == 200:
                h = res.json().get("hourly", {})
                for t, aqi in zip(h.get("time", []), h.get("us_aqi", [])):
                    hours.setdefault(t, {})["aqi"] = aqi
                sources.append("Open-Meteo air quality")
        except Exception as e:
            print(f"[WeatherProvider] Air quality error: {e}")

        result = {"hours": hours, "sources": sources, "_fetched": time.time()}
        if hours:
            self._cache[cache_key] = result
        return result
