"""Persentiilien ja todennäköisyyksien laskenta parvesta."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime, timedelta

from .api import EnsembleData
from .const import MIN_MEMBERS, PERCENTILES, RAIN_THRESHOLDS, STEP_HOURS


def percentile(values: Sequence[float], p: float) -> float:
    """Persentiili lineaarisella interpoloinnilla (kuten numpy:n oletus)."""
    s = sorted(values)
    if not s:
        raise ValueError("Tyhjä lista")
    i = (len(s) - 1) * p / 100
    lo = int(i)
    hi = min(lo + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (i - lo)


def summarize(values: Sequence[float | None], decimals: int = 1) -> dict[str, float] | None:
    """Persentiilit p10…p90, tai None jos jäseniä on liian vähän."""
    v = [x for x in values if x is not None]
    if len(v) < MIN_MEMBERS:
        return None
    return {f"p{p}": round(percentile(v, p), decimals) for p in PERCENTILES}


def probabilities(values: Sequence[float | None]) -> dict[str, int] | None:
    """Osuus jäsenistä (%), joissa kynnys ylittyy."""
    v = [x for x in values if x is not None]
    if len(v) < MIN_MEMBERS:
        return None
    return {key: round(100 * sum(x >= limit for x in v) / len(v)) for key, limit in RAIN_THRESHOLDS.items()}


class Ensemble:
    """Parviennuste ja siitä johdetut aikasarjat."""

    def __init__(self, data: EnsembleData) -> None:
        """Alusta."""
        self.data = data
        self._index = {t: i for i, t in enumerate(data.times)}

    @property
    def members(self) -> int:
        """Jäsenten määrä."""
        return self.data.members

    def _hour(self, t: datetime) -> int | None:
        return self._index.get(t)

    def precipitation_sum(self, end: datetime, hours: int = STEP_HOURS) -> list[float | None] | None:
        """Kunkin jäsenen sademäärä aikavälillä (end - hours, end].

        Open-Meteon tunnin arvo on edeltävän tunnin kertymä, joten summataan
        tunnit end-hours+1 … end.
        """
        rows = []
        for k in range(hours - 1, -1, -1):
            i = self._hour(end - timedelta(hours=k))
            if i is None:
                return None
            rows.append(self.data.values["precipitation"][i])
        sums: list[float | None] = []
        for member in range(len(rows[0])):
            vals = [row[member] for row in rows]
            sums.append(None if any(v is None for v in vals) else sum(vals))
        return sums

    def steps(self, now: datetime) -> list[datetime]:
        """Askeleet (UTC 0/6/12/18) nykyisestä jaksosta ennusteen loppuun."""
        start = now.replace(minute=0, second=0, microsecond=0)
        start -= timedelta(hours=start.hour % STEP_HOURS)
        last = self.data.times[-1]
        out = []
        t = start
        while t <= last:
            out.append(t)
            t += timedelta(hours=STEP_HOURS)
        return out

    def temperature_now(self, now: datetime) -> dict[str, float] | None:
        """Lämpötilan persentiilit lähimmällä tunnilla."""
        t = (now + timedelta(minutes=30)).replace(minute=0, second=0, microsecond=0)
        i = self._hour(t)
        return None if i is None else summarize(self.data.values["temperature_2m"][i])

    def precipitation_next(self, now: datetime) -> tuple[dict[str, float], dict[str, int]] | None:
        """Seuraavan 6 tunnin sademäärä (persentiilit, todennäköisyydet)."""
        end = now.replace(minute=0, second=0, microsecond=0) + timedelta(hours=STEP_HOURS)
        sums = self.precipitation_sum(end)
        if sums is None:
            return None
        s, p = summarize(sums), probabilities(sums)
        return None if s is None or p is None else (s, p)

    def temperature_forecast(self, now: datetime) -> list[dict]:
        """Lämpötilan persentiilit 6 tunnin välein."""
        out = []
        for t in self.steps(now):
            i = self._hour(t)
            if i is None:
                continue
            s = summarize(self.data.values["temperature_2m"][i])
            if s is not None:
                out.append({"datetime": t.isoformat(), **s})
        return out

    def precipitation_forecast(self, now: datetime) -> list[dict]:
        """6 tunnin sademäärän persentiilit ja todennäköisyydet.

        Aikaleima on jakson loppu: arvo kertoo sademäärän sitä edeltäneiltä
        kuudelta tunnilta (kuten Ilmatieteen laitoksen 15 vrk graafissa).
        """
        out = []
        for t in self.steps(now):
            sums = self.precipitation_sum(t)
            if sums is None:
                continue
            s, p = summarize(sums), probabilities(sums)
            if s is not None and p is not None:
                out.append({"datetime": t.isoformat(), **s, **p})
        return out
