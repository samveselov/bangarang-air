# bangarang-air

Air quality in Yerevan in two small files: the last reading, collected about every six hours, and the history by day since February 2019.

This is the data of an optional add-on for the currency converter [bangarang exchange](https://github.com/samveselov/bangarang-exchange). To see the air in the app, tap the gear, then Add-ons, and turn on "Air in Yerevan". You need version 2.9 or newer. The converter works without it.

The data come from the open data of [AirQuality.am](https://airquality.am/en/open-data), which brings together the readings of stations across the city.

## Files

The files are in the [`data`](https://github.com/samveselov/bangarang-air/tree/data) branch.

| File | What is inside |
|---|---|
| [`air-yerevan.json`](https://github.com/samveselov/bangarang-air/blob/data/air-yerevan.json) | the last reading |
| [`air-yerevan-days.json`](https://github.com/samveselov/bangarang-air/blob/data/air-yerevan-days.json) | every day since February 2019 |
| [`addons.json`](https://github.com/samveselov/bangarang-air/blob/data/addons.json) | the add-on as the app shows it: its names in four languages and the names of the two files |

**`air-yerevan.json`.** `time` is when the air was measured, in UTC. `aqi` is the air quality index: the higher it is, the more harmful the air. PM2.5 and PM10 are in µg/m³, the temperature is in °C, the humidity in percent, and `stations` is how many stations the reading is based on:

```json
{
 "time": "2026-12-27T14:12:00+00:00",
 "aqi": 251, "pm25": 175.5, "pm10": 238,
 "temperature": 2, "humidity": 70, "stations": 162,
 "source": {"name": "AirQuality.am", "url": "…", "license": {"name": "ODbL 1.0", "url": "…"}}
}
```

**`air-yerevan-days.json`.** `first` is the first day. `aqi` and `pm25` have one number for each day in a row, starting from it: the average PM2.5 of the day and the index for that average. `null` means "no data that day". A day is added when it is over.

## Good to know

- The collection is planned for 7:23, 13:23, 19:23 and 1:23 Yerevan time, but GitHub may start it late or skip one. Always look at the time in the file.
- If AirQuality.am does not answer, the previous reading stays, with its own time.
- To spare the source, the schedule reads the last reading every six hours, and the big file with all days usually once a day, when a new day is ready.
- The index for past days is counted from PM2.5 on the US EPA scale of 2024.
- The data are for information only and are not medical advice.
- This project is not connected with AirQuality.am. If you represent it and something here is wrong, please [open an issue](https://github.com/samveselov/bangarang-air/issues).

## Run it yourself

Python 3, nothing to install. The files appear in the folder `data`:

```
mkdir data
python3 air.py --data data
```

## Licenses

- **Code:** [MIT License](LICENSE).
- **Data:** [Open Database License (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/1-0/), its contents under the [Database Contents License (DbCL) 1.0](https://opendatacommons.org/licenses/dbcl/1-0/). Contains information from [AirQuality.am](https://airquality.am/en/open-data). What to write if you use the files is in [LICENSE-DATA.md](LICENSE-DATA.md).
