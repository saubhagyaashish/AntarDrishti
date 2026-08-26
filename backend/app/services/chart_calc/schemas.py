from datetime import datetime

from pydantic import BaseModel

from app.services.chart_calc.dasha import Mahadasha


class PlanetPosition(BaseModel):
    body: str
    tropical_longitude: float
    sidereal_longitude: float
    sign: int
    house: int
    nakshatra: str
    nakshatra_pada: int


class AscendantInfo(BaseModel):
    tropical_longitude: float
    sidereal_longitude: float
    sign: int


class ChartResult(BaseModel):
    birth_datetime_utc: datetime
    latitude: float
    longitude: float
    ayanamsha_method: str
    house_system: str
    ayanamsha_value: float
    ascendant: AscendantInfo
    planets: list[PlanetPosition]
    dasha: list[Mahadasha]
    yogas: list[str]
