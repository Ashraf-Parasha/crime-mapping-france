# Mapping Crime in France

**Which characteristics of a municipality go together with recorded crime, offence type by offence type?**
Data science · descriptive statistics · partial correlations · seasonality · web mapping · Python, pandas, Leaflet

[![Preview of the interactive map](docs/map_preview.png)](https://ashraf-parasha.github.io/crime-mapping-france/crime_map.html)

🗺️ [Open the interactive map](https://ashraf-parasha.github.io/crime-mapping-france/crime_map.html) · 📄 [PDF report (7 pages)](crime_mapping_report.pdf) · 🇫🇷 [French version of this project](https://github.com/Ashraf-Parasha/crimes-delits)

## Research question

"Crime" is often discussed as a single block. **Are burglaries, violence, thefts and fraud concentrated in the
same municipalities, and which social characteristics do they go together with? At what time of year are they
recorded?**

## One-line answer

There is no single block: at equal density, **violence** goes clearly together with poverty (correlation +0.73,
rate ×3 between the least poor and the poorest quarter of municipalities), whereas **burglaries and fraud**
follow income instead (+0.29 and +0.31). Burglaries peak in December, violence in June.

## Data and sources

2,146 municipalities of metropolitan France with 5,000 inhabitants or more, 2023-2025 average. Each official file
was taken from a public mirror that republishes it.

- **Recorded crime by municipality, 2016-2025**: SSMSI municipal database (French Ministry of the Interior,
  open licence), via [uolaV/delinquance-france](https://github.com/uolaV/delinquance-france).
- **Monthly series by department, 1996 - August 2022**: SSMSI "état 4001" table (official name), via
  [MyMsprEPSI/presidential-prediction](https://github.com/MyMsprEPSI/presidential-prediction).
- **INSEE 2022 census** (age, housing): public cache of the
  [hexagonal](https://github.com/lafranceinsoumise/hexagonal) project, md5 hashes checked.
- **INSEE "comparateur de territoires", 2025 edition** (area, unemployment, median income, poverty):
  via [IanChel/MSPR-elections](https://github.com/IanChel/MSPR-elections).
- **Outlines**: [gregoiredavid/france-geojson](https://github.com/gregoiredavid/france-geojson);
  Leaflet 1.9.4 (BSD-2), basemap © Esri, © OpenStreetMap, Inter font (SIL OFL 1.1).

## Method

1. **Table of municipalities**: rate per 1,000 inhabitants for each offence type, joined to the INSEE indicators.
2. **Raw correlations, then at equal density** (partial correlations), since urban density explains a large
   part of raw rates; multiple regression to separate poverty from income.
3. **Seasonality**: mean monthly index over 2012-2019 from the department series.
4. **Self-contained interactive map**: eight offence types, raw rate or gap to what density would predict,
   department layer, ranking of cities, municipality card on click.

## Results

| Offence type | Correlation with poverty, at equal density | Median rate, least poor → poorest quarter (‰) |
|---|---|---|
| Non-domestic violence | **+0.73** | 1.5 → 4.6 (×3) |
| Domestic violence | +0.69 | 2.6 → 5.0 |
| Criminal damage | +0.67 | 5.7 → 11.0 |
| Drug use | +0.53 | 1.3 → 5.7 |
| Non-violent thefts | +0.36 (+0.45 with second homes) | 4.2 → 7.9 |
| Burglaries | −0.21 (+0.29 with income) | 3.3 → 2.7 |
| Fraud | −0.19 (+0.31 with income) | 6.2 → 5.8 |

Seasonality (2012-2019): burglaries highest in December (index 128, against 88 in May), violence in June (109),
pickpocketing in July (112), drug use lowest in August (88).

![Rates by department](figures/departements_map.png)

## Limitations

- These are **correlations, not causes**, between municipalities and not between individuals.
- **Recorded** offences, not actual crime: they depend on complaints and on police activity (drug use counts
  people arrested).
- Rates per resident population: tourist municipalities and central cities are overstated.
- INSEE indicators are strongly correlated with one another (poverty and unemployment: 0.90).
- Small counts are hidden by statistical confidentiality; municipalities under 5,000 inhabitants and overseas
  territories are excluded.

## Reproduce

```bash
pip install -r requirements.txt
python download.py      # raw data -> data/ (about 300 MB, not versioned)
python crimes.py        # municipalities, correlations, seasonality -> results.json, tables/, figures/, report/data/
python build_map.py     # map -> crime_map.html
cd report && pdflatex report.tex && pdflatex report.tex
```

The map also works locally: download `crime_map.html` and open it in a browser.

## Repository structure

| File | Role |
|---|---|
| `download.py` | Download of the official files from their mirrors |
| `crimes.py` | Table of municipalities, raw and partial correlations, regression, seasonality |
| `build_map.py`, `map_template.html` | Generation of the interactive map |
| `crime_map.html` | The map, self-contained (a single file) |
| `tables/` | Results: municipalities, correlations, regression, departments |
| `style/`, `vendor/` | Shared web style and Leaflet |
| `report/` | LaTeX source of the report and the data of its figures |
| `crime_mapping_report.pdf` | 7-page report |

---

Bilal Ashraf · Master's Degree in Mathematical Engineering, Université Côte d'Azur
