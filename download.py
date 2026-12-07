"""Step 1: download the raw data (once).

The official sites (data.gouv.fr, insee.fr) cannot be reached from the computing environment;
each official file is therefore taken from a public mirror that republishes it unchanged, and
its md5 hash is checked when the mirror publishes one.
  - Recorded crime by municipality, 2016-2025 (SSMSI, French Ministry of the Interior,
    municipal database on data.gouv.fr, 2025 geography): GitHub mirror uolaV/delinquance-france.
  - Monthly series by département, 2000 - August 2022 (état 4001, tableaux-4001-ts.xlsx,
    SSMSI on data.gouv.fr): GitHub mirror MyMsprEPSI/presidential-prediction.
  - INSEE 2022 census (population by age, housing): public cache of the open-source project
    hexagonal (S3 storage), md5 hash checked.
  - Population, area, 2022 unemployment, 2021 median income and poverty rate (INSEE
    "comparateur de territoires" database, 2025 edition): GitHub mirror IanChel/MSPR-elections.
  - Outlines of municipalities and départements: gregoiredavid/france-geojson.
"""
import hashlib
import os
import urllib.request

RAW = "https://raw.githubusercontent.com"
S3 = "https://hexagonal-106475418133-eu-west-3-an.s3.eu-west-3.amazonaws.com/cache/files/md5/"
FILES = {  # local name: (address, expected md5 or None)
    "delinquance_communes.csv.gz": (RAW + "/uolaV/delinquance-france/f8ed7b79a57888beb79a3b9524e3284124c8fea8/data/raw/ssmsi_all.csv.gz", None),
    "etat4001_mensuel.xlsx": (RAW + "/MyMsprEPSI/presidential-prediction/HEAD/data/origine/securite/tableaux-4001-ts.xlsx", None),
    "rp2022_population.csv": (S3 + "c7/b10049f9b99ae7f8e4da2896bc0cba", "c7b10049f9b99ae7f8e4da2896bc0cba"),
    "rp2022_logement.csv": (S3 + "f0/280edfdd5ea0e676bbe4202ca53c98", "f0280edfdd5ea0e676bbe4202ca53c98"),
    "insee_comparateur.csv": (RAW + "/IanChel/MSPR-elections/HEAD/Dataset%202016/base_cc_comparateur.csv", None),
    "communes.geojson": (RAW + "/gregoiredavid/france-geojson/master/communes-version-simplifiee.geojson", None),
    "departements.geojson": (RAW + "/gregoiredavid/france-geojson/master/departements-version-simplifiee.geojson", None),
}

os.makedirs("data", exist_ok=True)
for name, (url, md5) in FILES.items():
    path = os.path.join("data", name)
    if not os.path.exists(path):
        print("downloading", name)
        urllib.request.urlretrieve(url, path)
    if md5:
        assert hashlib.md5(open(path, "rb").read()).hexdigest() == md5, f"wrong hash: {name}"
    print(f"{name:32s} {os.path.getsize(path) / 1e6:7.1f} MB")
