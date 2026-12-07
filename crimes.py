"""Step 2: build the table of municipalities and measure the correlations.

One row per municipality of metropolitan France with at least 5,000 inhabitants: rate of each
type of offence (2023-2025 average, per 1,000 inhabitants) and seven INSEE indicators.
Outputs: results.json, tables/, report/data/.
"""
import json
import os

import numpy as np
import pandas as pd

# Offence types kept (published for more than 84% of municipalities with 5,000+ inhabitants)
TYPES = {  # label in the ministry file: English name
    "Cambriolages de logement": "Burglaries",
    "Vols sans violence contre des personnes": "Non-violent thefts",
    "Vols dans les véhicules": "Thefts from vehicles",
    "Destructions et dégradations volontaires": "Criminal damage",
    "Violences physiques hors cadre familial": "Non-domestic violence",
    "Violences physiques intrafamiliales": "Domestic violence",
    "Usage de stupéfiants": "Drug use",
    "Escroqueries et fraudes aux moyens de paiement": "Fraud",
}
VARIABLES = {  # column: label
    "log_density": "Density (log)",
    "income": "Median income",
    "poverty": "Poverty rate",
    "unemployment": "Unemployment rate",
    "youth": "Share aged 15-29",
    "social_housing": "Share of social housing",
    "second_homes": "Share of second homes",
}
YEARS = [2023, 2024, 2025]
THRESHOLD = 5000
CITY_DISTRICTS = r"^(751\d\d|6938\d|132\d\d)$"   # Paris, Lyon, Marseille counted as whole cities


def read(name, columns):
    t = pd.read_csv("data/" + name, sep=";", usecols=["CODGEO"] + columns, dtype=str)
    for col in columns:  # "s" = statistical confidentiality; some values use a decimal comma
        t[col] = pd.to_numeric(t[col].str.replace(",", "."), errors="coerce")
    return t


def load():
    """Table of municipalities: rate per offence type + INSEE indicators."""
    d = pd.read_csv("data/delinquance_communes.csv.gz", sep=";", decimal=",",
                    dtype={"CODGEO_2025": str}).rename(columns={"CODGEO_2025": "code"})
    d = d[d.annee.isin(YEARS) & d.indicateur.isin(TYPES)]
    # Unpublished cells (statistical confidentiality, small counts): we use the replacement value
    # published by the ministry (mean of the unpublished municipalities of the département).
    d["offences"] = d.nombre.fillna(d.complement_info_nombre)
    d["published"] = d.est_diffuse == "diff"
    g = d.groupby(["code", "indicateur"]).agg(offences=("offences", "sum"), pop=("insee_pop", "sum"),
                                               published=("published", "mean")).reset_index()
    g["rate"] = 1000 * g.offences / g["pop"]          # per 1,000 inhabitants per year
    rates = g.pivot(index="code", columns="indicateur", values="rate").rename(columns=TYPES)
    published = g.pivot(index="code", columns="indicateur", values="published").rename(columns=TYPES)

    c = read("insee_comparateur.csv", ["P22_POP", "SUPERF", "MED21", "TP6021", "P22_CHOM1564",
                                       "P22_ACT1564", "P22_LOG", "P22_RSECOCC"])
    p = read("rp2022_population.csv", ["P22_POP1529"])
    h = read("rp2022_logement.csv", ["P22_RP", "P22_RP_LOCHLMV"])
    x = c.merge(p, on="CODGEO").merge(h, on="CODGEO").set_index("CODGEO")
    insee = pd.DataFrame({
        "population": x.P22_POP,
        "density": x.P22_POP / x.SUPERF,
        "income": x.MED21,
        "poverty": x.TP6021,
        "unemployment": 100 * x.P22_CHOM1564 / x.P22_ACT1564,
        "youth": 100 * x.P22_POP1529 / x.P22_POP,
        "social_housing": 100 * x.P22_RP_LOCHLMV / x.P22_RP,
        "second_homes": 100 * x.P22_RSECOCC / x.P22_LOG,
    })
    insee["log_density"] = np.log10(insee.density.where(insee.density > 0))
    df = rates.join(insee, how="inner")
    districts = df.index.str.match(CITY_DISTRICTS)
    df = df[(df.population >= THRESHOLD) & ~df.index.str.startswith("97") & ~districts]
    return df, published.loc[df.index]


def residuals(y, x):
    """Residuals of the linear regression of y on x (what x does not explain)."""
    slope, intercept = np.polyfit(x, y, 1)
    return y - (slope * x + intercept)


def correlations(df):
    """Raw Spearman correlation, then partial correlation at equal density, for each type × variable."""
    raw, partial = {}, {}
    rank = df[list(TYPES.values()) + list(VARIABLES)].rank()
    for t in TYPES.values():
        raw[t], partial[t] = {}, {}
        for v in VARIABLES:
            ok = df[[t, v, "log_density"]].notna().all(axis=1)
            raw[t][v] = df.loc[ok, [t, v]].corr("spearman").iloc[0, 1]
            if v != "log_density":  # partial Spearman correlation: the part due to density is removed from the ranks
                r = rank.loc[ok]
                partial[t][v] = np.corrcoef(residuals(r[t], r.log_density), residuals(r[v], r.log_density))[0, 1]
    return pd.DataFrame(raw).T, pd.DataFrame(partial).T


def r2(y, X):
    """Share of the variance of y explained by a linear regression on the columns of X."""
    A = np.column_stack([np.ones(len(X)), X])
    coef, *_ = np.linalg.lstsq(A, y, rcond=None)
    return 1 - ((y - A @ coef) ** 2).sum() / ((y - y.mean()) ** 2).sum()


def regression(df):
    """R² of the log rate: density alone, then all seven variables together."""
    out = {}
    for t in TYPES.values():
        data = pd.concat([np.log(df[t].clip(lower=0.05)), df[list(VARIABLES)]], axis=1).dropna()
        y = data[t].to_numpy()
        out[t] = {"r2_density": r2(y, data[["log_density"]]), "r2_all": r2(y, data[list(VARIABLES)])}
    return pd.DataFrame(out).T


def seasonality():
    """Monthly seasonal index (metropolitan France, 2012-2019, état 4001)."""
    m = pd.read_excel("data/etat4001_mensuel.xlsx", sheet_name="France_Métro").set_index("Index")
    m = m.drop(columns="libellé index")
    m.columns = pd.to_datetime(m.columns.str.strip("_"), format="%Y_%m")
    m = m.loc[:, (m.columns.year >= 2012) & (m.columns.year <= 2019)].sort_index(axis=1)
    groups = {  # index numbers of état 4001
        "Residential burglaries": [27, 28],
        "Pickpocketing": [32],
        "Non-acquisitive physical violence": [7],
        "Sexual violence": [46, 47, 48, 49, 50],
        "Destruction and damage": [62, 63, 66, 67, 68],
        "Drug use": [57],
        "Vehicle-related thefts": [35, 36, 37, 38],
    }
    days = m.columns.days_in_month
    res = {}
    for name, idx in groups.items():
        s = m.loc[idx].sum() / days                           # offences per day
        trend = s.rolling(12, center=True).mean()             # one-year moving average
        ratio = (s / trend).dropna()
        index = ratio.groupby(ratio.index.month).mean()
        res[name] = (100 * index / index.mean()).round(1).tolist()  # base 100 = average month
    return res


def departements():
    """Mean département rates 2023-2025, all municipalities (unpublished ones included)."""
    d = pd.read_csv("data/delinquance_communes.csv.gz", sep=";", decimal=",",
                    dtype={"CODGEO_2025": str})
    d = d[d.annee.isin(YEARS) & d.indicateur.isin(TYPES) & ~d.CODGEO_2025.str.startswith("97")]
    d["offences"] = d.nombre.fillna(d.complement_info_nombre)
    d["dep"] = d.CODGEO_2025.str[:2]
    d = d[~d.CODGEO_2025.str.match(CITY_DISTRICTS)]
    offences = d.groupby(["dep", "indicateur"]).offences.sum().unstack().rename(columns=TYPES)
    pop = d.drop_duplicates(["CODGEO_2025", "annee"]).groupby("dep").insee_pop.sum()
    return (1000 * offences.div(pop, axis=0)).round(2)


def figures(df, partial, raw, season, dep):
    """Data of the report charts (pgfplots) and static map of the départements."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import PolyCollection
    R = "report/data/"
    short = dict(zip(season, ["burglaries", "pickpocketing", "violence", "sexual", "damage", "drugs", "vehicles"]))
    pd.DataFrame(season, index=pd.Index(range(1, 13), name="month")).rename(columns=short).to_csv(R + "season.dat", sep="\t")
    scatter = df[["poverty", "Non-domestic violence", "income", "Burglaries", "log_density"]].dropna()
    scatter.columns = ["poverty", "violence", "income", "burglaries", "logdensity"]
    scatter.round(3).to_csv(R + "scatter.dat", sep="\t", index=False)
    for name, tab in [("partial", partial), ("raw", raw.drop(columns="log_density"))]:
        rows = [(j, i, round(tab.iloc[i, j], 2)) for i in range(len(tab)) for j in range(tab.shape[1])]
        pd.DataFrame(rows, columns=["x", "y", "r"]).to_csv(R + f"corr_{name}.dat", sep="\t", index=False)

    geo = json.load(open("data/departements.geojson"))
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.4))
    for ax, t in zip(axes, ["Non-domestic violence", "Burglaries"]):
        polys, values = [], []
        for f in geo["features"]:
            g = f["geometry"]
            parts = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
            for p in parts:
                polys.append(np.array(p[0]))
                values.append(dep[t].get(f["properties"]["code"], np.nan))
        pc = PolyCollection(polys, array=np.array(values), cmap="YlOrRd", edgecolor="white", linewidth=0.3)
        ax.add_collection(pc)
        ax.autoscale_view(); ax.set_aspect(1.45); ax.axis("off")
        ax.set_title(f"{t}\n(offences per 1,000 inhabitants per year)", fontsize=13)
        fig.colorbar(pc, ax=ax, shrink=0.75).ax.tick_params(labelsize=11)
    fig.tight_layout()
    os.makedirs("figures", exist_ok=True)
    fig.savefig("figures/departements_map.pdf", bbox_inches="tight"); fig.savefig("figures/departements_map.png", dpi=150, bbox_inches="tight")


def main():
    os.makedirs("tables", exist_ok=True)
    os.makedirs("report/data", exist_ok=True)
    df, published = load()
    raw, partial = correlations(df)
    beta = regression(df)
    season = seasonality()
    dep = departements()
    figures(df, partial, raw, season, dep)
    df.to_csv("tables/municipalities.csv", float_format="%.3f")
    raw.round(3).to_csv("tables/raw_correlations.csv")
    partial.round(3).to_csv("tables/correlations_equal_density.csv")
    beta.round(3).to_csv("tables/regression.csv")
    dep.to_csv("tables/departements.csv")

    res = dict(
        municipalities=len(df), population=int(df.population.sum()), years=YEARS, threshold=THRESHOLD,
        published_share={t: round(float(published[t].mean()), 3) for t in TYPES.values()},
        median_rate={t: round(float(df[t].median()), 2) for t in TYPES.values()},
        raw_correlation=raw.round(3).to_dict(), partial_correlation=partial.round(3).to_dict(),
        regression=beta.round(3).to_dict(), seasonality=season,
        extreme_departements={t: {"min": [dep[t].idxmin(), float(dep[t].min())], "max": [dep[t].idxmax(), float(dep[t].max())],
                                  "median": float(dep[t].median())} for t in TYPES.values()},
        quartiles={v: {t: df.groupby(pd.qcut(df[v], 4, labels=False))[t].median().round(2).tolist()
                       for t in TYPES.values()} for v in ["poverty", "income", "log_density", "second_homes"]},
        correlations_between_variables=df[list(VARIABLES)].corr("spearman").round(2).to_dict(),
    )
    json.dump(res, open("results.json", "w"), ensure_ascii=False, indent=1)
    print(f"{len(df)} municipalities with {THRESHOLD:,} inhabitants or more")
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 20)
    print("Raw Spearman\n", raw.round(2))
    print("Spearman at equal density\n", partial.round(2))
    print("R²\n", beta.round(2))
    print("Seasonality\n", pd.DataFrame(season, index=range(1, 13)).T)
    print(df[list(VARIABLES)].corr("spearman").round(2))


if __name__ == "__main__":
    main()
