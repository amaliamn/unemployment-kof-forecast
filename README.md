# Forecasting unemployment in Switzerland and its 26 cantons with the KOF Economic Barometer

Advanced Data Analytics, HEC Lausanne, Autumn 2026 · Amalia Naqib

This project tests whether the KOF Economic Barometer improves forecasts of registered unemployment in Switzerland and its 26 cantons one, three and six months ahead. The main models are a linear regression, a random forest and a long short-term memory (LSTM) network, each estimated with and without the Barometer, for Switzerland as a whole and for the 26 cantons. Their performance is compared with each other and with a random walk benchmark.

## Research question

Does the KOF Economic Barometer improve forecasts of the change in registered unemployment in Switzerland and its 26 cantons at one-month, three-month and six-month horizons, beyond what can be predicted from past unemployment? Does its predictive value vary across cantons, and how do non-linear models compare to a linear regression?

## Install

```bash
pip install -r requirements.txt
```

Tested with Python 3.12 on Nuvolos (CPU only).

## Run, in this order

1. `python code/01_get_data.py`: checks that the raw data files are present. Optional: add `--download` to fetch the KOF Barometer again.
2. `code/02_clean.ipynb`: builds the panels and canton characteristics in `data/clean/`.
3. `code/03_model.ipynb`: fits, tunes and evaluates all models, including the forecast tests, saves to `results/`.
4. `code/04_figures.ipynb`: makes every figure and table in the paper, saves to `figures/`.

**Running time:** about 25 minutes on Nuvolos, mostly in stage 3 (23 minutes in the final run): training the LSTMs for the cantons takes about 17 minutes, the random forest about 3, and Switzerland as a whole about 4. Stages 1, 2 and 4 take a few minutes together. No resources beyond the course's Nuvolos workspace are needed. The seed is fixed at 1234. TensorFlow prints a few start-up messages about oneDNN and CUDA, which are harmless.

## Project structure

```
unemployment-kof-forecast/
├── paper.pdf               # The paper
├── README.md
├── requirements.txt        # Packages, with versions
├── recording.mp4           # The recorded presentation (about 14 minutes)
├── code/
│   ├── 01_get_data.py      # Checks the raw data (or downloads the KOF Barometer again)
│   ├── 02_clean.ipynb      # Builds the cleaned data
│   ├── 03_model.ipynb      # Fits and evaluates the models, saves to results/
│   ├── 04_figures.ipynb    # Makes every figure and table in the paper, saves to figures/
│   └── helpers.py          # Paths, settings and functions shared by all stages
├── data/
│   ├── raw/                # The original data files (see Data below)
│   └── clean/              # The cleaned data, made by 02
├── results/                # Model results by horizon (h1/, h3/, h6/), Switzerland, settings and tests
└── figures/                # The paper's figures and tables, numbered as in the paper
    └── supporting/         # CSV tables behind numbers in the paper's text
```

The other numbers in the paper's text are printed in the notebooks' saved outputs, and the full results behind every table are the CSV files in `results/`.

## Data

All data are public and committed in `data/raw/`. The cleaning is described in the paper (Section 4) and in `code/02_clean.ipynb`.

| File | Source | Terms of use |
|---|---|---|
| `seco_unemployment_canton_monthly.xlsx`: unemployment rate by canton, monthly, to May 2026 | SECO, published by the FSO, table je-f-03.03.02.05 ([asset 36650446](https://statistik.admin.ch/fr/asset/36650446)) | OPEN-BY: open use, source must be cited |
| `kof_barometer_monthly.csv`: KOF Economic Barometer, monthly from 1991, vintage 6 November 2026 (date saved in `kof_barometer_download_date.txt`, since KOF revises the Barometer) | KOF Swiss Economic Institute, ETH Zurich, series `ch.kof.barometer` ([KOF Economic Barometer](https://kof.ethz.ch/en/forecasts-and-indicators/indicators/kof-economic-barometer.html)) | OPEN-BY: open use, source must be cited ([opendata.swiss](https://opendata.swiss/en/dataset/kof-konjunkturbarometer)) |
| `fso_cross_border_commuters_canton_quarterly.csv`: foreign cross-border commuters by canton of work | FSO, stats.swiss, dataset DF_GGS_5 ([Swiss Stats Explorer](https://stats.swiss/vis?lc=fr&df[ds]=disseminate&df[id]=DF_GGS_5&df[ag]=CH1.GGS&dq=_T._T.Q.._T&to[TIME_PERIOD]=false&pd=%2C)) | OPEN-BY-ASK: open use, source must be cited, commercial use needs permission |
| `fso_statent_jobs_canton_annual.px`: jobs by canton and economic activity | FSO, STATENT ([asset 36734272](https://statistik.admin.ch/fr/asset/36734272)) | OPEN-BY: open use, source must be cited |

The terms of use (OPEN-BY, OPEN-BY-ASK) are the Swiss open-data categories. All four sources allow use in this project, with the source cited.

## Main results

Outside the COVID months:
- Every model beats the random walk, by 5–50% in RMSE.
- The Barometer lowers the linear model's RMSE by 0.6%, 2.1% and 6.5% at one, three and six months (significant at all three, Clark–West test), and for Switzerland as a whole by 10.1% at six months.
- The random forest has the lowest RMSE of the three main models at every horizon. At one month the Barometer makes almost no difference to it, and at three and six months it is more accurate without the Barometer.

Over the whole test period, including COVID:
- The Barometer's contribution to the linear model is significant only at three months (p = 0.049), and at six months the linear model does not beat the random walk.
- The LSTM's more accurate version has the lowest RMSE of the three main models, but only because of the COVID months. Outside them it is the least accurate of the three at every horizon.

## AI use and course material

AI use and the course material used are declared in the paper's appendix and in the code.