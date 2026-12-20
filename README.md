# Parviennuste

Home Assistant -integraatio, joka tuo **ECMWF:n 15 vuorokauden parviennusteen**
(IFS 0,25°, 51 jäsentä) [Open-Meteon](https://open-meteo.com/) Ensemble API:n kautta
ja laskee siitä persentiilit. Niistä voi piirtää esimerkiksi apexcharts-cardilla
samanlaisen todennäköisyysennusteen kuin Ilmatieteen laitoksen 15 vrk graafi.

Integraatio on epävirallinen, eikä se liity Open-Meteoon, ECMWF:ään tai
Ilmatieteen laitokseen.

## Sensorit

| Entiteetti | Tila | Attribuutit |
|---|---|---|
| `sensor.ens_temperature` | lämpötilan mediaani lähimmällä tunnilla (°C) | `p10`, `p25`, `p75`, `p90`, `members`, `forecast` |
| `sensor.ens_precipitation` | seuraavan 6 tunnin sademäärän mediaani (mm) | `p10`, `p25`, `p75`, `p90`, `prob_01`, `prob_1`, `members`, `forecast` |

`forecast` sisältää 6 tunnin välein (UTC 0, 6, 12 ja 18) koko ennusteen:

```json
{"datetime": "2026-01-11T12:00:00+00:00", "p10": -6.2, "p25": -5.1, "p50": -4.3, "p75": -3.6, "p90": -2.8}
```

- Lämpötila on hetkellinen arvo kyseisellä tunnilla.
- Sademäärä on **edeltävän kuuden tunnin** kertymä. Lisäksi `prob_01` ja `prob_1`
  kertovat, kuinka monessa prosentissa jäsenistä sataa vähintään 0,1 mm ja 1 mm.
- 80 %:n ennusteväli on `p10`–`p90` ja 50 %:n ennusteväli `p25`–`p75`.
- Persentiilit lasketaan raa'asta parvesta. Ilmatieteen laitos jälkikäsittelee
  parvea, joten sen ennustevälit ovat etenkin lähipäivinä leveämpiä.

`forecast`-attribuuttia ei tallenneta tietokantaan.

## Asennus

1. Lisää tämä repositorio Home Assistantin Marketplaceen (tai HACSiin) omana
   repositorionaan ja asenna **Parviennuste**.
2. Käynnistä Home Assistant uudelleen.
3. **Asetukset → Laitteet ja palvelut → Lisää integraatio → Parviennuste.**
   Sijainti on oletuksena kodin sijainti.

Data päivitetään tunnin välein. ECMWF laskee uuden parviennusteen neljä kertaa
vuorokaudessa.

## Lähde ja lisenssi

Data: ECMWF, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), välittäjänä
[Open-Meteo.com](https://open-meteo.com/). Open-Meteon ilmainen rajapinta on
tarkoitettu ei-kaupalliseen käyttöön.

Koodi: MIT.

## Ylläpito

- Testit, hassfest ja HACS-validointi ajetaan jokaisesta muutoksesta ja
  viikoittain uusinta Home Assistantia vastaan.
- `scripts/live_check.py` tarkistaa viikoittain oikean rajapinnan
  (Helsingin koordinaateilla).
- Dependabot päivittää GitHub Actionsit, ja uusi versio julkaistaan
  automaattisesti, kun `manifest.json`-tiedoston versio muuttuu.
