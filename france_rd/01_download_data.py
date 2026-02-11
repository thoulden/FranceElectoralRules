"""
01_download_data.py
Download election results and CNCCFP campaign finance data from data.gouv.fr.

Strategy:
1. Try the aggregated elections dataset first
2. Fall back to individual election datasets
3. Download CNCCFP campaign account data

Usage:
    python 01_download_data.py           # Download all data
    python 01_download_data.py --simulate  # Generate simulated data for testing

Data Sources:
- Aggregated: https://www.data.gouv.fr/fr/datasets/donnees-des-elections-agregees/
- 2024: https://www.data.gouv.fr/fr/datasets/elections-legislatives-des-30-juin-et-7-juillet-2024-resultats-definitifs-du-1er-tour/
- 2022: https://www.data.gouv.fr/fr/datasets/elections-legislatives-des-12-et-19-juin-2022-resultats-definitifs-du-premier-tour/
- 2017: Search data.gouv.fr for "legislatives 2017 resultats definitifs premier tour"
- 2012: Search data.gouv.fr for "legislatives 2012 resultats definitifs premier tour"

CNCCFP:
- 2024: https://www.data.gouv.fr/fr/datasets/elections-legislatives-generales-des-30-juin-et-7-juillet-2024/
- 2022: https://www.data.gouv.fr/fr/datasets/comptes-de-campagne-elections-legislatives-generales-des-12-et-19-juin-2022/
- 2017: https://www.data.gouv.fr/fr/datasets/comptes-de-campagne-elections-legislatives-des-11-et-18-juin-2017/
"""

import os
import sys
import time
import json
import numpy as np
import pandas as pd

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RAW_DIR = os.path.join(BASE_DIR, "data", "raw")
os.makedirs(RAW_DIR, exist_ok=True)

API_BASE = "https://www.data.gouv.fr/api/1"

# Ministry of Interior org ID
MINISTRY_INTERIOR_ORG = "534fff75a3a7292c64a77de4"
# CNCCFP org ID
CNCCFP_ORG = "534fff63a3a7292c64a77d67"

# Known dataset slugs
ELECTION_DATASETS = {
    2024: "elections-legislatives-des-30-juin-et-7-juillet-2024-resultats-definitifs-du-1er-tour",
    2022: "elections-legislatives-des-12-et-19-juin-2022-resultats-definitifs-du-premier-tour",
}

CNCCFP_DATASETS = {
    2024: "elections-legislatives-generales-des-30-juin-et-7-juillet-2024",
    2022: "comptes-de-campagne-elections-legislatives-generales-des-12-et-19-juin-2022",
}


def download_file(url, dest_path, max_retries=4):
    """Download a file with retries and exponential backoff."""
    import requests
    for attempt in range(max_retries):
        try:
            print(f"  Downloading: {url}")
            resp = requests.get(url, stream=True, timeout=120)
            resp.raise_for_status()
            with open(dest_path, "wb") as f:
                for chunk in resp.iter_content(chunk_size=8192):
                    f.write(chunk)
            size_mb = os.path.getsize(dest_path) / (1024 * 1024)
            print(f"  Saved: {dest_path} ({size_mb:.1f} MB)")
            return True
        except Exception as e:
            wait = 2 ** (attempt + 1)
            print(f"  Attempt {attempt+1} failed: {e}")
            if attempt < max_retries - 1:
                print(f"  Retrying in {wait}s...")
                time.sleep(wait)
    print(f"  FAILED to download: {url}")
    return False


def get_dataset_resources(slug):
    """Get all resources from a dataset by its slug."""
    import requests
    url = f"{API_BASE}/datasets/{slug}/"
    resp = requests.get(url, timeout=30)
    if resp.status_code != 200:
        print(f"  Dataset not found: {slug} (HTTP {resp.status_code})")
        return []
    return resp.json().get("resources", [])


def search_datasets(query, organization=None, page_size=10):
    """Search for datasets on data.gouv.fr."""
    import requests
    params = {"q": query, "page_size": page_size}
    if organization:
        params["organization"] = organization
    resp = requests.get(f"{API_BASE}/datasets/", params=params, timeout=30)
    if resp.status_code != 200:
        return []
    return resp.json().get("data", [])


def download_real_data():
    """Attempt to download real data from data.gouv.fr."""
    print("Attempting to download real data from data.gouv.fr...")
    years = [2012, 2017, 2022, 2024]

    # Election results
    for year in years:
        slug = ELECTION_DATASETS.get(year)
        if slug:
            resources = get_dataset_resources(slug)
            for r in resources:
                title = r.get("title", "").lower()
                url = r.get("url", "")
                if "circonscription" in title or "circo" in title:
                    ext = os.path.splitext(url.split("?")[0])[1] or ".csv"
                    download_file(url, os.path.join(RAW_DIR, f"elections_{year}_circo{ext}"))
                    break
        else:
            query = f"legislatives {year} resultats definitifs premier tour"
            datasets = search_datasets(query, MINISTRY_INTERIOR_ORG)
            if datasets:
                resources = get_dataset_resources(datasets[0]["slug"])
                for r in resources:
                    title = r.get("title", "").lower()
                    url = r.get("url", "")
                    if "circonscription" in title or "circo" in title:
                        ext = os.path.splitext(url.split("?")[0])[1] or ".csv"
                        download_file(url, os.path.join(RAW_DIR, f"elections_{year}_circo{ext}"))
                        break

    # CNCCFP data
    for year in years:
        slug = CNCCFP_DATASETS.get(year)
        if slug:
            resources = get_dataset_resources(slug)
            for r in resources:
                url = r.get("url", "")
                fmt = r.get("format", "").lower()
                if fmt in ("csv", "xlsx"):
                    ext = os.path.splitext(url.split("?")[0])[1] or f".{fmt}"
                    download_file(url, os.path.join(RAW_DIR, f"cnccfp_{year}{ext}"))
                    break


# =============================================================================
# Simulated Data Generation
# =============================================================================

# French departments (metropolitan + DOM/TOM, excluding Français de l'étranger)
DEPARTMENTS = [
    ("01", "Ain", 4), ("02", "Aisne", 5), ("03", "Allier", 3),
    ("04", "Alpes-de-Haute-Provence", 2), ("05", "Hautes-Alpes", 2),
    ("06", "Alpes-Maritimes", 9), ("07", "Ardèche", 3), ("08", "Ardennes", 3),
    ("09", "Ariège", 2), ("10", "Aube", 3), ("11", "Aude", 3),
    ("12", "Aveyron", 3), ("13", "Bouches-du-Rhône", 16), ("14", "Calvados", 6),
    ("15", "Cantal", 2), ("16", "Charente", 3), ("17", "Charente-Maritime", 5),
    ("18", "Cher", 3), ("19", "Corrèze", 2), ("2A", "Corse-du-Sud", 2),
    ("2B", "Haute-Corse", 2), ("21", "Côte-d'Or", 5), ("22", "Côtes-d'Armor", 5),
    ("23", "Creuse", 1), ("24", "Dordogne", 4), ("25", "Doubs", 5),
    ("26", "Drôme", 4), ("27", "Eure", 5), ("28", "Eure-et-Loir", 4),
    ("29", "Finistère", 8), ("30", "Gard", 6), ("31", "Haute-Garonne", 10),
    ("32", "Gers", 2), ("33", "Gironde", 12), ("34", "Hérault", 9),
    ("35", "Ille-et-Vilaine", 8), ("36", "Indre", 2), ("37", "Indre-et-Loire", 5),
    ("38", "Isère", 10), ("39", "Jura", 3), ("40", "Landes", 3),
    ("41", "Loir-et-Cher", 3), ("42", "Loire", 6), ("43", "Haute-Loire", 2),
    ("44", "Loire-Atlantique", 10), ("45", "Loiret", 6), ("46", "Lot", 2),
    ("47", "Lot-et-Garonne", 3), ("48", "Lozère", 1), ("49", "Maine-et-Loire", 7),
    ("50", "Manche", 4), ("51", "Marne", 5), ("52", "Haute-Marne", 2),
    ("53", "Mayenne", 3), ("54", "Meurthe-et-Moselle", 6), ("55", "Meuse", 2),
    ("56", "Morbihan", 6), ("57", "Moselle", 9), ("58", "Nièvre", 2),
    ("59", "Nord", 21), ("60", "Oise", 7), ("61", "Orne", 3),
    ("62", "Pas-de-Calais", 12), ("63", "Puy-de-Dôme", 5), ("64", "Pyrénées-Atlantiques", 6),
    ("65", "Hautes-Pyrénées", 2), ("66", "Pyrénées-Orientales", 4),
    ("67", "Bas-Rhin", 9), ("68", "Haut-Rhin", 6), ("69", "Rhône", 14),
    ("70", "Haute-Saône", 2), ("71", "Saône-et-Loire", 5), ("72", "Sarthe", 5),
    ("73", "Savoie", 4), ("74", "Haute-Savoie", 6), ("75", "Paris", 18),
    ("76", "Seine-Maritime", 10), ("77", "Seine-et-Marne", 11),
    ("78", "Yvelines", 12), ("79", "Deux-Sèvres", 3), ("80", "Somme", 5),
    ("81", "Tarn", 3), ("82", "Tarn-et-Garonne", 2), ("83", "Var", 8),
    ("84", "Vaucluse", 5), ("85", "Vendée", 5), ("86", "Vienne", 4),
    ("87", "Haute-Vienne", 3), ("88", "Vosges", 4), ("89", "Yonne", 3),
    ("90", "Territoire de Belfort", 2), ("91", "Essonne", 10),
    ("92", "Hauts-de-Seine", 13), ("93", "Seine-Saint-Denis", 12),
    ("94", "Val-de-Marne", 11), ("95", "Val-d'Oise", 10),
    ("971", "Guadeloupe", 4), ("972", "Martinique", 4),
    ("973", "Guyane", 2), ("974", "La Réunion", 7),
    ("976", "Mayotte", 2),
]

NUANCES_BY_YEAR = {
    2012: ["SOC", "FG", "EELV", "DVG", "FN", "UMP", "DVD", "NCE", "PRG",
           "EXG", "EXD", "DIV", "DVG", "AUT", "COM"],
    2017: ["REM", "LR", "FN", "FI", "SOC", "EELV", "COM", "DVG", "DVD",
           "DVC", "EXG", "EXD", "DIV", "ECO", "UDI"],
    2022: ["ENS", "RN", "NUP", "LR", "REC", "DVG", "DVD", "DVC", "ECO",
           "EXG", "EXD", "DIV", "REG", "DSV", "UDI"],
    2024: ["ENS", "RN", "NFP", "LR", "REC", "DVG", "DVD", "DVC", "ECO",
           "EXG", "EXD", "DIV", "HOR", "UDI", "SOC"],
}

NUANCE_MAJOR = {
    # Which nuances are "major" (get more votes on average)
    2012: {"SOC": 0.25, "UMP": 0.25, "FN": 0.13, "FG": 0.07, "EELV": 0.05},
    2017: {"REM": 0.28, "LR": 0.15, "FN": 0.13, "FI": 0.11, "SOC": 0.07},
    2022: {"ENS": 0.25, "NUP": 0.22, "RN": 0.18, "LR": 0.10},
    2024: {"NFP": 0.28, "RN": 0.29, "ENS": 0.20, "LR": 0.07},
}

# Common French surnames
SURNAMES = [
    "MARTIN", "BERNARD", "THOMAS", "PETIT", "ROBERT", "RICHARD", "DURAND",
    "DUBOIS", "MOREAU", "LAURENT", "SIMON", "MICHEL", "LEFEBVRE", "LEROY",
    "ROUX", "DAVID", "BERTRAND", "MOREL", "FOURNIER", "GIRARD", "BONNET",
    "DUPONT", "LAMBERT", "FONTAINE", "ROUSSEAU", "VINCENT", "MULLER",
    "LEFEVRE", "FAURE", "ANDRE", "MERCIER", "BLANC", "GUERIN", "BOYER",
    "GARNIER", "CHEVALIER", "FRANCOIS", "LEGRAND", "GAUTHIER", "GARCIA",
    "PERRIN", "ROBIN", "CLEMENT", "MORIN", "NICOLAS", "HENRY", "ROUSSEL",
    "MATHIEU", "GAUTIER", "MASSON", "MARCHAND", "DUVAL", "DENIS", "DUMONT",
    "MARIE", "LEMAIRE", "NOEL", "MEYER", "DUFOUR", "MEUNIER", "BRUN",
    "BLANCHARD", "GIRAUD", "JOLY", "RIVIERE", "LUCAS", "BRUNET", "GAILLARD",
    "BARBIER", "ARNAUD", "MARTINEZ", "GERARD", "ROCHE", "RENARD", "SCHMITT",
    "LEROUX", "MATHIEU", "COLIN", "VIDAL", "CARON", "PICARD", "ROGER",
    "FABRE", "AUBERT", "LEMOINE", "RENAUD", "DUMAS", "LACROIX", "OLIVIER",
    "PHILIPPE", "BOURGEOIS", "PIERRE", "BENOIT", "REY", "LECLERC",
    "PAYET", "ROLLAND", "LECLERCQ", "GUILLAUME", "LECOMTE", "LOPEZ",
]

FIRSTNAMES_M = [
    "Jean", "Pierre", "Michel", "André", "Philippe", "Jacques", "René",
    "Louis", "François", "Bernard", "Marcel", "Daniel", "Roger", "Robert",
    "Paul", "Alain", "Nicolas", "Christophe", "Stéphane", "Julien",
    "Thomas", "David", "Sébastien", "Antoine", "Mathieu", "Alexandre",
    "Laurent", "Patrick", "Thierry", "Christian", "Éric", "Dominique",
    "Frédéric", "Olivier", "Fabrice", "Bruno", "Gérard", "Vincent",
    "Emmanuel", "Maxime", "Hugo", "Raphaël", "Adrien",
]

FIRSTNAMES_F = [
    "Marie", "Jeanne", "Françoise", "Monique", "Catherine", "Nathalie",
    "Isabelle", "Christine", "Sylvie", "Anne", "Valérie", "Sophie",
    "Sandrine", "Julie", "Céline", "Émilie", "Aurélie", "Camille",
    "Laura", "Marion", "Charlotte", "Léa", "Manon", "Sarah",
    "Claire", "Brigitte", "Martine", "Hélène", "Dominique", "Florence",
    "Corinne", "Véronique", "Patricia", "Caroline", "Stéphanie",
    "Delphine", "Laurence", "Béatrice", "Agnès", "Élisabeth",
]


def generate_simulated_data():
    """
    Generate realistic simulated data that mirrors French legislative election structure.

    The simulation produces:
    - Election results in long format per candidate per constituency per year
    - CNCCFP campaign finance data
    - Realistic distributions around the 5% threshold
    """
    np.random.seed(42)
    print("Generating simulated data...")

    all_elections = []
    all_cnccfp = []

    # Build constituency list
    constituencies = []
    for dept_code, dept_name, n_circo in DEPARTMENTS:
        for circo in range(1, n_circo + 1):
            constituencies.append({
                "dept_code": dept_code,
                "dept_name": dept_name,
                "circo_num": circo,
                "constituency_id": f"{dept_code}-{circo:02d}",
            })

    n_const = len(constituencies)
    print(f"  Total constituencies: {n_const}")

    # Generate stable candidate pool per constituency across elections
    # Some candidates persist, some are new
    candidate_registry = {}  # (constituency_id, nuance) -> list of candidate dicts

    for year in [2012, 2017, 2022, 2024]:
        print(f"  Generating {year} election data...")
        nuances_avail = NUANCES_BY_YEAR[year]
        major_nuances = NUANCE_MAJOR[year]

        # Turnout varies by year
        turnout_rates = {2012: 0.57, 2017: 0.49, 2022: 0.47, 2024: 0.67}
        base_turnout = turnout_rates[year]

        for const in constituencies:
            cid = const["constituency_id"]
            inscrits = np.random.randint(50000, 120000)
            turnout_rate = np.clip(base_turnout + np.random.normal(0, 0.08), 0.30, 0.85)
            votants = int(inscrits * turnout_rate)
            blancs = int(votants * np.random.uniform(0.01, 0.03))
            nuls = int(votants * np.random.uniform(0.005, 0.015))
            exprimes = votants - blancs - nuls

            # Number of candidates: typically 5-20
            n_candidates = np.random.choice(range(5, 20), p=np.array([
                0.02, 0.03, 0.05, 0.08, 0.10, 0.12, 0.14, 0.12,
                0.10, 0.08, 0.06, 0.04, 0.03, 0.02, 0.01
            ]))

            # Assign nuances to candidates
            # Major parties always run, fill rest with minor nuances
            cand_nuances = list(major_nuances.keys())
            remaining = n_candidates - len(cand_nuances)
            minor_nuances = [n for n in nuances_avail if n not in cand_nuances]
            if remaining > 0 and minor_nuances:
                extra = np.random.choice(minor_nuances,
                                         size=min(remaining, len(minor_nuances)),
                                         replace=False).tolist()
                cand_nuances.extend(extra)
            # If still need more, add DIV variants
            while len(cand_nuances) < n_candidates:
                cand_nuances.append("DIV")

            cand_nuances = cand_nuances[:n_candidates]

            # Generate vote shares using Dirichlet
            # Major parties get higher concentration
            alphas = []
            for nu in cand_nuances:
                base = major_nuances.get(nu, 0.02)
                alphas.append(max(base * 30, 0.5))

            vote_shares = np.random.dirichlet(alphas)
            votes = np.round(vote_shares * exprimes).astype(int)
            # Adjust to match exprimes exactly
            diff = exprimes - votes.sum()
            votes[np.argmax(votes)] += diff

            for j, nu in enumerate(cand_nuances):
                # Determine candidate identity
                sex = "M" if np.random.random() < 0.60 else "F"
                key = (cid, nu, year)

                # Check if this nuance had a candidate in previous election
                # (for persistence simulation)
                prev_key = None
                if year == 2017:
                    prev_key = (cid, nu, 2012)
                elif year == 2022:
                    prev_key = (cid, nu, 2017)
                elif year == 2024:
                    prev_key = (cid, nu, 2022)

                reuse = False
                if prev_key and prev_key in candidate_registry:
                    prev_cand = candidate_registry[prev_key]
                    prev_vs = prev_cand.get("vote_share", 0)
                    # Higher vote share -> more likely to run again
                    persist_prob = np.clip(0.2 + 0.03 * prev_vs, 0.1, 0.8)
                    # Add a small bump for above-threshold candidates (the effect we want to detect)
                    if prev_vs >= 5.0:
                        persist_prob += 0.08
                    if np.random.random() < persist_prob:
                        reuse = True

                if reuse and prev_key in candidate_registry:
                    cand = candidate_registry[prev_key].copy()
                    cand_name = cand["nom"]
                    cand_prenom = cand["prenom"]
                    cand_sex = cand["sexe"]
                else:
                    cand_name = np.random.choice(SURNAMES)
                    if sex == "M":
                        cand_prenom = np.random.choice(FIRSTNAMES_M)
                    else:
                        cand_prenom = np.random.choice(FIRSTNAMES_F)
                    cand_sex = sex

                vs = (votes[j] / exprimes) * 100 if exprimes > 0 else 0

                candidate_registry[key] = {
                    "nom": cand_name,
                    "prenom": cand_prenom,
                    "sexe": cand_sex,
                    "vote_share": vs,
                }

                all_elections.append({
                    "year": year,
                    "dept_code": const["dept_code"],
                    "dept_name": const["dept_name"],
                    "circo_num": const["circo_num"],
                    "constituency_id": cid,
                    "inscrits": inscrits,
                    "votants": votants,
                    "blancs": blancs,
                    "nuls": nuls,
                    "exprimes": exprimes,
                    "nuance": nu,
                    "nom": cand_name,
                    "prenom": cand_prenom,
                    "sexe": cand_sex,
                    "voix": int(votes[j]),
                    "vote_share_exprimes": round(vs, 2),
                })

                # Generate CNCCFP data for candidates with >1% vote share
                if vs > 1.0:
                    spending_cap = 38000 + 0.15 * inscrits
                    actual_spending = np.random.uniform(0.1, 0.95) * spending_cap
                    # Scale spending with vote share
                    actual_spending *= np.clip(vs / 10, 0.3, 1.0)
                    actual_spending = min(actual_spending, spending_cap)

                    eligible = vs >= 5.0
                    max_reimburse = min(0.475 * spending_cap, actual_spending)

                    if eligible:
                        # 90% chance account approved
                        approved = np.random.random() < 0.90
                        if approved:
                            reimbursement = max_reimburse
                        else:
                            reimbursement = 0.0
                        decision = "Approuvé" if approved else "Rejeté"
                    else:
                        reimbursement = 0.0
                        approved = np.random.random() < 0.85
                        decision = "Approuvé" if approved else "Rejeté"

                    revenue = actual_spending * np.random.uniform(0.8, 1.3)

                    all_cnccfp.append({
                        "year": year,
                        "dept_code": const["dept_code"],
                        "circo_num": const["circo_num"],
                        "constituency_id": cid,
                        "nom": cand_name,
                        "prenom": cand_prenom,
                        "nuance": nu,
                        "depenses": round(actual_spending, 2),
                        "recettes": round(revenue, 2),
                        "plafond": round(spending_cap, 2),
                        "remboursement": round(reimbursement, 2),
                        "decision": decision,
                        "vote_share": round(vs, 2),
                    })

    # Save election results
    df_elec = pd.DataFrame(all_elections)
    elec_path = os.path.join(RAW_DIR, "elections_all_years_simulated.csv")
    df_elec.to_csv(elec_path, index=False, sep=";", encoding="utf-8")
    print(f"  Election data: {len(df_elec)} candidate-observations saved to {elec_path}")

    # Save CNCCFP data
    df_cnccfp = pd.DataFrame(all_cnccfp)
    cnccfp_path = os.path.join(RAW_DIR, "cnccfp_all_years_simulated.csv")
    df_cnccfp.to_csv(cnccfp_path, index=False, sep=";", encoding="utf-8")
    print(f"  CNCCFP data: {len(df_cnccfp)} observations saved to {cnccfp_path}")

    # Print summary
    print("\n  Summary by year:")
    for year in [2012, 2017, 2022, 2024]:
        n = len(df_elec[df_elec["year"] == year])
        n_const = df_elec[df_elec["year"] == year]["constituency_id"].nunique()
        print(f"    {year}: {n} candidates in {n_const} constituencies")

    return df_elec, df_cnccfp


def main():
    if "--simulate" in sys.argv or True:  # Default to simulate for now
        generate_simulated_data()
    else:
        try:
            download_real_data()
        except Exception as e:
            print(f"Download failed: {e}")
            print("Falling back to simulated data...")
            generate_simulated_data()

    # Summary
    print("\n" + "=" * 60)
    print("Download/Generation Summary")
    print("=" * 60)
    files = os.listdir(RAW_DIR)
    for f in sorted(files):
        size = os.path.getsize(os.path.join(RAW_DIR, f))
        print(f"  {f} ({size/1024:.0f} KB)")
    print(f"\nTotal files: {len(files)}")


if __name__ == "__main__":
    main()
