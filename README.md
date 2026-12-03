# Price forecasts for eggs, coffee and gas

Three containers: `frontend` (the Next.js app in `web/`), `backend` (the Python pipeline) and `db` (Postgres).

## Run it

```sh
docker compose up -d --build --wait
```

Open http://localhost:3000. Run the same command again after changing any code, including the models.

The backend reads and writes `data/`, which is not in git. On a new machine, copy that folder over first.

## Refresh the data

This downloads new prices and remakes the forecasts. **Re-run baseline** in the app does the same without downloading.

```sh
docker compose exec backend python pipeline.py --refresh
```

## Data sources

All of these are free and need no API key.

| Source | Dataset | Series ID | Used for |
|---|---|---|---|
| [FRED](https://fred.stlouisfed.org) | Retail egg price (BLS) | `APU0000708111` | Eggs |
| FRED | Wholesale egg price index (BLS) | `WPU017107` | Eggs |
| FRED | Global corn price (IMF) | `PMAIZMTUSDM` | Eggs |
| FRED | US diesel price (EIA) | `GASDESM` | Eggs |
| FRED | US regular gas pump price (EIA) | `GASREGW` | Gas |
| FRED | Wholesale gasoline, New York and Gulf Coast (EIA) | `DGASNYH`, `DGASUSGULF` | Gas |
| FRED | WTI crude oil (EIA) | `DCOILWTICO` | Gas |
| FRED | Coffee consumer price index (BLS) | `CUUR0000SEFP01` | Coffee |
| FRED | Retail ground coffee price (BLS) | `APU0000717311` | Coffee |
| FRED | Arabica and robusta bean prices (IMF) | `PCOFFOTMUSDM`, `PCOFFROBUSDM` | Coffee |
| FRED | Brazilian real to US dollar (Federal Reserve) | `DEXBZUS` | Coffee |
| [Open-Meteo](https://open-meteo.com) | Daily minimum temperature and rainfall in Sul de Minas, Brazil | | Coffee |
| [Wikimedia pageviews](https://wikimedia.org/api/rest_v1/) | Monthly views of the bird flu and H5N1 articles | | Eggs |
| [Google Trends](https://trends.google.com) | US search interest in "eggs" | | Eggs |

Google Trends is exported by hand to `data/raw/trends.csv`, so refreshing the data does not update it.

## Work on the frontend

With the containers running, this serves a live-reloading copy at http://localhost:3001:

```sh
cd web
npm install
cp .env.example .env
npm run dev
```

## API

`product` is `eggs`, `coffee` or `gas`.

- `GET /api/prices?product=eggs&from=2020-01-01`
- `GET /api/forecast?product=eggs`
- `GET /api/accuracy?product=eggs`
