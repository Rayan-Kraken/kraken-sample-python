"""Porte qualité des données du job : contrôle la SORTIE du job, pas seulement le code.

Lancée par Kraken dans une étape dédiée (scripts/quality_gate.sh), rapport junit-quality.xml.
- Contrôles `unit` : sur un DataFrame en mémoire.
- Contrôles `integration` : sur la sortie Parquet produite par le job à partir de SOURCE_URL.
Une donnée fausse (doublon, valeur manquante, taux hors bornes…) fait échouer la porte et bloque le merge.
"""

import os
from pathlib import Path

import pandas as pd
import pytest

from app.main import REQUIRED_COLUMNS, run, transform

pytestmark = pytest.mark.quality

ROOT = Path(__file__).resolve().parents[1]
# Même variable que le job : SOURCE_URL=<fichier cassé> doit faire échouer la porte.
SOURCE = os.environ.get("SOURCE_URL", str(ROOT / "data" / "stations.csv"))
EXPECTED_STATUS = {"ok", "empty", "full"}
KEY_COLUMNS = ["station_id", "name", "fill_rate", "status"]


def small_frame() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "station_id": [1, 2, 3],
            "name": ["Victoire", "Quinconces", "Gare"],
            "bikes_available": [5, 0, 10],
            "docks_available": [5, 10, 0],
            "lat": [44.83, 44.84, 44.82],
            "lon": [-0.57, -0.57, -0.55],
            "updated_at": ["2026-11-09T08:00:00"] * 3,
        }
    )


@pytest.fixture(scope="module")
def job_output(tmp_path_factory) -> pd.DataFrame:
    out_dir = tmp_path_factory.mktemp("out")
    return pd.read_parquet(run(SOURCE, str(out_dir)))


# --- unit -----------------------------------------------------------------


@pytest.mark.unit
def test_unit_status_is_a_known_value():
    assert set(transform(small_frame())["status"]) <= EXPECTED_STATUS


# --- integration ----------------------------------------------------------


@pytest.mark.integration
def test_integration_row_count_is_plausible(job_output):
    # Sur une table vide, les autres contrôles passeraient quand même.
    assert len(job_output) >= 5


@pytest.mark.integration
def test_integration_fill_rate_is_between_0_and_1(job_output):
    assert job_output["fill_rate"].between(0, 1).all()


@pytest.mark.integration
def test_integration_key_columns_have_no_nulls(job_output):
    missing = {c: int(job_output[c].isna().sum()) for c in KEY_COLUMNS if job_output[c].isna().any()}
    assert not missing, f"valeurs manquantes : {missing}"


@pytest.mark.integration
def test_integration_station_id_is_unique(job_output):
    duplicated = job_output.loc[job_output["station_id"].duplicated(), "station_id"].tolist()
    assert job_output["station_id"].is_unique, f"station_id en double : {duplicated}"


@pytest.mark.integration
def test_integration_columns_and_types(job_output):
    assert list(job_output.columns) == [*REQUIRED_COLUMNS, "fill_rate", "status"]
    assert pd.api.types.is_integer_dtype(job_output["station_id"])
    assert pd.api.types.is_float_dtype(job_output["fill_rate"])
    assert set(job_output["status"]) <= EXPECTED_STATUS
