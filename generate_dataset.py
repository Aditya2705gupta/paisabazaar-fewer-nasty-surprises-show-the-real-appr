"""Synthetic applications for this project. Fixed seed, so it reproduces exactly. SYNTHETIC: not company data.

One row = one Apply tap that became a submitted application (so one hard enquiry), in one month.
Shaped to public facts (RESEARCH.md):
- ~21 lakh average monthly enquiries, credit offers from 70+ partners, Q2 FY26 (TradeBrains). This file is a
  40,000-row sample of one month; analysis.py scales results back up to 21 lakh.
- Offers are graded Excellent/Good/Fair/Poor by a Chance of Approval model from income, credit score and
  other profile data (Business Standard launch release). Here the model is a noisy read of the true chance.
- Offers are marketed as "pre-approved" (Google Play reviews). Here Excellent and Good always carry the tag
  and Fair carries it 60% of the time: an assumption, stated in README Decisions.
Partner names are placeholders (Partner A–H), not real lenders.
"""
import csv
import math
import random
from pathlib import Path

SEED = 42
DATA = Path(__file__).parent / "data"
ROWS = 40_000

# Partners A–E lend personal loans, F–H issue cards. Strictness shifts the approval logit.
PARTNERS = {"Partner A": ("personal_loan", 0.3), "Partner B": ("personal_loan", 0.0), "Partner C": ("personal_loan", -0.4),
            "Partner D": ("personal_loan", 0.2), "Partner E": ("personal_loan", -0.2),
            "Partner F": ("credit_card", 0.1), "Partner G": ("credit_card", -0.3), "Partner H": ("credit_card", -0.6)}
SCORE = {"New to credit": (0.12, -1.0), "Below 650": (0.18, -2.0), "650-699": (0.22, -0.8),
         "700-749": (0.25, 0.2), "750+": (0.23, 1.2)}  # (share of applicants, logit effect)
INCOME = {"Below 25k": (0.30, -0.6), "25-50k": (0.38, 0.0), "50k-1L": (0.22, 0.4), "Above 1L": (0.10, 0.7)}
CARDS = {"0": (0.30, 0.0), "1": (0.30, 0.1), "2": (0.22, -0.3), "3+": (0.18, -0.9)}
GRADES = [(0.65, "Excellent"), (0.45, "Good"), (0.25, "Fair"), (0.0, "Poor")]  # model's predicted chance → grade


def _pick(rng, table):
    return rng.choices(list(table), weights=[v[0] for v in table.values()])[0]


def generate(rows: int = ROWS) -> Path:
    rng = random.Random(SEED)
    DATA.mkdir(exist_ok=True)
    out = DATA / "applications.csv"
    sigmoid = lambda x: 1 / (1 + math.exp(-x))
    with out.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["app_id", "product", "partner", "score_band", "income_band", "existing_cards",
                    "coa_grade", "labelled_preapproved", "approved"])
        for i in range(1, rows + 1):
            partner = rng.choice(list(PARTNERS))
            product, strict = PARTNERS[partner]
            score, income = _pick(rng, SCORE), _pick(rng, INCOME)
            cards = "0" if score == "New to credit" else _pick(rng, CARDS)
            logit = 0.3 + strict + SCORE[score][1] + INCOME[income][1] + CARDS[cards][1]
            predicted = sigmoid(logit + rng.gauss(0, 0.8))  # the model sees the profile, with error
            grade = next(g for cut, g in GRADES if predicted >= cut)
            tagged = grade in ("Excellent", "Good") or (grade == "Fair" and rng.random() < 0.6)
            w.writerow([i, product, partner, score, income, cards, grade, int(tagged),
                        int(rng.random() < sigmoid(logit))])
    return out


if __name__ == "__main__":
    print(f"wrote {generate()}")
