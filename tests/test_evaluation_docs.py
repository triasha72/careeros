import csv
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_candidate_ratings_match_seed_role_references():
    with (ROOT / "docs/evaluation-seed.csv").open(newline="", encoding="utf-8") as seed_file:
        seed_rows = list(csv.DictReader(seed_file))

    ratings_markdown = (ROOT / "docs/candidate-role-ratings.md").read_text(encoding="utf-8")
    ratings = {
        reference: float(score)
        for reference, score in re.findall(r"\| ([^|]+) \| [^|]+ \| ([0-3](?:\.\d+)?) \|", ratings_markdown)
    }
    expected = {
        "JR2030894": 2.0,
        "JR2012698": 1.5,
        "LangChain-Deployed-Engineer-Early-Career-SF": 2.0,
        "59461": 3.0,
        "1771089": 2.5,
        "Avathon-Associate-AI-Engineer-Physical-AI-2027": 2.7,
        "Sieve-Forward-Deployed-Engineer-Physical-AI": 2.5,
        "JR-2605627": 2.4,
        "Meta-Software-Engineer-Machine-Learning-Seattle": 2.5,
        "113797": 2.3,
        "Helsing-AI-Research-Engineer-GPU-Simulation": 2.7,
        "CollinearAI-MTS-AI-Physics-Simulations": 2.4,
        "OpenOrion-ML-Engineer-SF": 2.6,
        "FocusedEnergy-ML-Engineer-Darmstadt": 2.5,
        "Genentech-ML-Engineer-Agentic-Drug-Discovery": 2.4,
    }
    assert all(ratings.get(reference) == score for reference, score in expected.items())

    seed_rating = {
        row["posting_reference"]: float(row["relevance_0_to_3"])
        for row in seed_rows
        if row["relevance_0_to_3"]
    }
    assert seed_rating.get("JR2030918") == 3.0
