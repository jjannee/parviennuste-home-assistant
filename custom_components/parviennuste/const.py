"""Vakiot."""

from __future__ import annotations

from datetime import timedelta
from typing import Final

DOMAIN: Final = "parviennuste"
MANUFACTURER: Final = "Open-Meteo"
ATTRIBUTION: Final = "Lähde: ECMWF (CC BY 4.0), Open-Meteo.com"

API_URL: Final = "https://ensemble-api.open-meteo.com/v1/ensemble"
MODEL: Final = "ecmwf_ifs025"
MODEL_NAME: Final = "ECMWF IFS 0.25° Ensemble"

# ECMWF:n parvi ulottuu 360 h malliajon alusta. Open-Meteo leikkaa datan
# kokonaisiin UTC-vuorokausiin, joten 15 päivää katkaisisi ennusteen
# edellisen vuorokauden loppuun. 16 päivää hakee koko ajon; sen jälkeiset
# tunnit ovat tyhjiä ja jäävät pois. Lisäksi yksi edellinen päivä, jotta
# ensimmäisen jakson sademäärä voidaan laskea.
FORECAST_DAYS: Final = 16
PAST_DAYS: Final = 1

UPDATE_INTERVAL: Final = timedelta(minutes=60)
REQUEST_TIMEOUT: Final = 60

# Attribuuttien aika-askel (tuntia). Askeleet osuvat UTC-tunneille
# 0, 6, 12 ja 18, jotka ovat mallin omia laskenta-aikoja.
STEP_HOURS: Final = 6

PERCENTILES: Final = (10, 25, 50, 75, 90)

# Sateen todennäköisyyden kynnykset (mm / 6 h)
RAIN_THRESHOLDS: Final = {"prob_01": 0.1, "prob_1": 1.0}

# Jäseniä on oltava vähintään näin monta, jotta persentiilit lasketaan
MIN_MEMBERS: Final = 10

VARIABLES: Final = ("temperature_2m", "precipitation")
