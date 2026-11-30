# kraken-sample-python

Exemple de job **python** pour Kraken : le même job que `kraken-bootstrap` (stations de vélos → taux de remplissage → Parquet). Type détecté : `python` (`requirements.txt` et `app/main.py` à la racine).

## Lancer en local

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/pytest -q
.venv/bin/ruff check .
.venv/bin/python -m app.main
```

Attendu : `Écrit : output/stations.parquet`.

## Fichiers

- `kraken.yml` : manifeste valide (`schedule`, `retries`, `retry_delay_minutes`, `timeout_minutes`).
- `requirements-dev.txt` : dépendances de test et de lint.

## Limites

Ce dépôt n'a pas de `Dockerfile` : il ne passe pas tel quel le workflow du Lab 3b. Il sert à la détection des types, aux tests du projet et à la soutenance.
