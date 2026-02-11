# Data Sources — French Legislative Elections RD Project

## Election Results (First Round, Constituency Level)

All election results are published by the **Ministry of the Interior** on data.gouv.fr.

### 2024 — Législatives des 30 juin et 7 juillet 2024

- **Dataset page:** https://www.data.gouv.fr/datasets/elections-legislatives-des-30-juin-et-7-juillet-2024-resultats-definitifs-du-1er-tour
- **Community dataset (long format, 1 row per candidate):** https://www.data.gouv.fr/datasets/resultats-du-1er-tour-des-elections-legislatives-2024-par-circonscription/
- Navigate to the dataset page and download the file labeled **"circonscriptions législatives"** (CSV or XLSX format)
- 7 files available: France entière, régions, départements, **circonscriptions législatives**, cantons, communes, bureaux de vote

### 2022 — Législatives des 12 et 19 juin 2022

- **Dataset page:** https://www.data.gouv.fr/en/datasets/elections-legislatives-des-12-et-19-juin-2022-resultats-definitifs-du-premier-tour/
- **Direct download (constituency-level, semicolon-delimited .txt):**
  ```
  https://static.data.gouv.fr/resources/elections-legislatives-des-12-et-19-juin-2022-resultats-definitifs-du-premier-tour/20220614-192511/resultats-par-niveau-cirlg-t1-france-entiere.txt
  ```
- Format: semicolon-delimited, Latin-1 encoding
- Columns: Code du département, Libellé du département, Code de la circonscription, Inscrits, Votants, Blancs, Nuls, Exprimés, then per-candidate: N°Panneau, Sexe, Nom, Prénom, Nuance, Voix, % Voix/Ins, % Voix/Exp

### 2017 — Législatives des 11 et 18 juin 2017

- **Dataset page:** https://www.data.gouv.fr/datasets/elections-legislatives-des-11-et-18-juin-2017-resultats-du-1er-tour
- **Bureau de vote level (needs aggregation to constituency):**
  ```
  https://www.data.gouv.fr/s/resources/elections-legislatives-des-11-et-18-juin-2017-resultats-par-bureaux-de-vote-du-1er-tour/20170613-100441/Leg_2017_Resultats_BVT_T1_c.txt
  ```
- Navigate to the dataset page for the constituency-level file (cirlg)
- Format: semicolon-delimited .txt, Latin-1 encoding

### 2012 — Législatives des 10 et 17 juin 2012

- **Dataset page:** https://www.data.gouv.fr/datasets/elections-legislatives-2012-resultats-572077/
- **Direct download via data.gouv.fr resource ID:**
  ```
  https://www.data.gouv.fr/fr/datasets/r/32981cf5-2560-48c7-a355-1acdf33bd504
  ```
- **Ministry archives:** https://www.archives-resultats-elections.interieur.gouv.fr/resultats/LG2012/index.php
- Format: .txt, Latin-1 encoding

### Aggregated Dataset (All Elections)

- **Dataset page:** https://www.data.gouv.fr/datasets/donnees-des-elections-agregees
- Contains `general-results.csv` (turnout) and `candidats-results.csv` (candidate results) at bureau de vote level
- Needs aggregation to constituency level
- The `id_election` column encodes election type and round (e.g., `2022_leg_t1`)

---

## Campaign Finance Data (CNCCFP)

Published by the **Commission Nationale des Comptes de Campagne et des Financements Politiques (CNCCFP)**.

### 2024

- **Dataset page:** https://www.data.gouv.fr/datasets/elections-legislatives-generales-des-30-juin-et-7-juillet-2024
- Format: XLSX (~538 KB)
- Published in Journal officiel on July 22, 2025
- 4,010 candidates

### 2022

- **Dataset page:** https://www.data.gouv.fr/datasets/comptes-de-campagne-elections-legislatives-generales-des-12-et-19-juin-2022/
- Format: CSV
- Published in Journal officiel on September 5, 2023
- 6,290 candidates

### 2017

- **Dataset page:** https://www.data.gouv.fr/datasets/comptes-de-campagne-elections-legislatives-des-11-et-18-juin-2017/
- **Direct download (XLSX):**
  ```
  https://static.data.gouv.fr/resources/comptes-de-campagne-elections-legislatives-des-11-et-18-juin-2017/20180803-154518/publication_LG_2017_201806251622.xlsx
  ```
- Published in Journal officiel on August 1, 2018
- 7,877 candidates

### 2012

- **Dataset page:** Browse CNCCFP organization page (page 2):
  https://www.data.gouv.fr/fr/organizations/commission-nationale-des-comptes-de-campagne-et-des-financements-politiques-cnccfp/?datasets_page=2
- Published in Journal officiel on July 12, 2013
- Format: CSV (~71 KB)

### CNCCFP Organization Page (All Datasets)

- https://www.data.gouv.fr/organizations/commission-nationale-des-comptes-de-campagne-et-des-financements-politiques-cnccfp
- **Full resource catalog CSV:** https://www.data.gouv.fr/fr/organizations/commission-nationale-des-comptes-de-campagne-et-des-financements-politiques-cnccfp/datasets-resources.csv

---

## Notes

- **File format:** Most files are semicolon-delimited `.txt` with Latin-1 (ISO-8859-1) encoding, NOT UTF-8
- **Decimal separator:** Some files use comma (`,`) as decimal separator
- **Wide format:** Official constituency-level files use wide format (candidates as numbered columns). The community 2024 dataset is already in long format (1 row per candidate)
- **Constituency identifier:** `Code département` + `Code circonscription` — stable across 2012–2024 (same boundaries since 2010 redistricting)
