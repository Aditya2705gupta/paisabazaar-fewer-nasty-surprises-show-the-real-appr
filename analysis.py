"""Band calibration, the disclosure sheet's wording and top reason, the A/B replay and test sizing.

Reads the named SQL queries from Neon (helpers.run), prints the numbers used in the README and deck, and writes
app/calibration.json for the prototype. Pure functions take DataFrames, so tests can feed small scenarios.
"""
import json
from pathlib import Path
from statistics import NormalDist

import pandas as pd

ROOT = Path(__file__).parent
GRADES = ["Excellent", "Good", "Fair", "Poor"]
MONTHLY_ENQUIRIES = 2_100_000  # ~21 lakh average monthly enquiries, Q2 FY26 (TradeBrains, RESEARCH.md)
MIN_CELL = 30                  # below this, a partner+profile cell is too thin to quote

# Assumptions for the replay (no public data on them; README Decisions explains each).
STEP_BACK = {"Excellent": 0.0, "Good": 0.05, "Fair": 0.15, "Poor": 0.30}  # share who stop at the sheet
REDIRECT = 0.5  # share of those who then apply to a better-fit offer (one grade higher)
GUARDRAIL = -0.05  # application volume may fall at most 5%


def wording(rate: float) -> str:
    """Banded, never a precise percentage: 'about 4 in 10 similar applicants were approved'."""
    n = round(rate * 10)
    if n < 1:
        return "fewer than 1 in 10 similar applicants were approved"
    if n >= 10:
        return "almost all similar applicants were approved"
    return f"about {n} in 10 similar applicants were approved"


def grade_rates(by_grade: pd.DataFrame) -> dict[str, float]:
    return {r.coa_grade: float(r.approval_rate) for r in by_grade.itertuples()}


def cell_rate(cells: pd.DataFrame, rates: dict, partner: str, score: str, cards: str) -> tuple[float, str, str]:
    """Approval rate for this partner and profile → (rate, grade, source). Thin cells fall back to the grade."""
    c = cells[(cells.partner == partner) & (cells.score_band == score) & (cells.existing_cards == cards)]
    if c.empty:
        return float("nan"), "", "none"
    grade = c.usual_grade.iloc[0]
    if int(c.applications.iloc[0]) < MIN_CELL:
        return rates[grade], grade, "grade"
    return float(c.approval_rate.iloc[0]), grade, "cell"


def top_reason(cells: pd.DataFrame, partner: str, score: str, cards: str) -> str:
    """Whichever of score band or existing cards this lender approves least often, if below its average."""
    p = cells[cells.partner == partner]
    weighted = lambda g: (g.approval_rate * g.applications).sum() / g.applications.sum()
    avg = weighted(p)
    by_score = weighted(p[p.score_band == score]) - avg
    by_cards = weighted(p[p.existing_cards == cards]) - avg
    if min(by_score, by_cards) >= 0:
        return "Nothing in your profile is below what this lender usually approves"
    if by_score <= by_cards:
        what = {"New to credit": "No credit history yet", "Below 650": "A credit score below 650"}.get(
            score, f"A credit score of {score.replace('-', '–')}")
        return f"{what}: this lender approves it less often than its average applicant"
    what = {"1": "1 existing card", "2": "2 existing cards", "3+": "3 or more existing cards"}.get(cards, f"{cards} cards")
    return f"{what}: this lender approves it less often than its average applicant"


def replay(by_grade: pd.DataFrame, step_back: dict = STEP_BACK, redirect: float = REDIRECT) -> dict:
    """Expected-value replay of one month with the disclosure sheet. by_grade: coa_grade, applications, approval_rate."""
    rates = grade_rates(by_grade)
    up = {g: rates[GRADES[max(GRADES.index(g) - 1, 0)]] for g in rates}  # a better-fit offer is one grade higher
    n0 = a0 = n1 = a1 = 0.0
    for r in by_grade.itertuples():
        n, rate, sb = float(r.applications), float(r.approval_rate), step_back[r.coa_grade]
        n0 += n
        a0 += n * rate
        n1 += n * (1 - sb) + n * sb * redirect
        a1 += n * (1 - sb) * rate + n * sb * redirect * up[r.coa_grade]
    volume = n1 / n0 - 1
    return {"rate_today": a0 / n0, "rate_with": a1 / n1, "volume_change": volume,
            "guardrail_ok": volume >= GUARDRAIL, "rejections_avoided_share": 1 - (n1 - a1) / (n0 - a0)}


def users_per_arm(p0: float, p1: float, alpha: float = 0.05, power: float = 0.8) -> int:
    """Two-sided two-proportion z-test sample size per arm."""
    z = NormalDist().inv_cdf
    za, zb = z(1 - alpha / 2), z(power)
    pbar = (p0 + p1) / 2
    n = (za * (2 * pbar * (1 - pbar)) ** 0.5 + zb * (p0 * (1 - p0) + p1 * (1 - p1)) ** 0.5) ** 2 / (p1 - p0) ** 2
    return int(n) + 1


def main() -> dict:
    from helpers import run
    by_grade = run("approval_by_grade")
    label = run("preapproved_label_vs_outcome")
    rejected = run("rejected_enquiries_by_grade")
    cells = run("profile_cells")
    first = run("first_release_traffic")
    rates = grade_rates(by_grade)

    sim = replay(by_grade)
    # Break-even: the smallest redirect share that keeps volume inside the guardrail.
    breakeven = next((r / 100 for r in range(101) if replay(by_grade, redirect=r / 100)["guardrail_ok"]), None)
    # First release: 3 personal-loan partners out of 70+, assumed to get 3/70 of monthly enquiries.
    weekly_first = MONTHLY_ENQUIRIES * 3 / 70 / (30 / 7)
    p0 = float((first.applications * first.approval_rate).sum() / first.applications.sum())
    n_arm = users_per_arm(p0, p0 + sim["rate_with"] - sim["rate_today"])
    tagged = label[label.label == "Tagged pre-approved"].iloc[0]
    poor_fair = rejected[rejected.coa_grade.isin(["Fair", "Poor"])].rejected_enquiries.sum()

    out = {
        "grades": [{"grade": r.coa_grade, "applications": int(r.applications), "approval_rate": float(r.approval_rate),
                    "share": float(r.share_of_applications), "wording": wording(r.approval_rate)} for r in by_grade.itertuples()],
        "preapproved_rejection_rate": float(tagged.rejection_rate),
        "fair_poor_share_of_rejections": float(poor_fair / rejected.rejected_enquiries.sum()),
        "monthly_rejected_enquiries": int(round((1 - sim["rate_today"]) * MONTHLY_ENQUIRIES, -3)),
        "monthly_rejections_avoided": int(round(sim["rejections_avoided_share"] * (1 - sim["rate_today"]) * MONTHLY_ENQUIRIES, -3)),
        "replay": sim, "step_back": STEP_BACK, "redirect": REDIRECT, "breakeven_redirect": breakeven,
        "ab": {"baseline": round(p0, 3), "users_per_arm": n_arm, "weekly_first_release": int(round(weekly_first, -2)),
               "weeks_needed": round(2 * n_arm / weekly_first, 2)},
        "partners": ["Partner A", "Partner B", "Partner C"],
        "cells": [{"partner": p, "score": s, "cards": c, "rate": rt, "grade": g, "source": src,
                   "reason": top_reason(cells, p, s, c)}
                  for p in ["Partner A", "Partner B", "Partner C"]
                  for s in ["New to credit", "Below 650", "650-699", "700-749", "750+"]
                  for c in (["0"] if s == "New to credit" else ["0", "1", "2", "3+"])
                  for rt, g, src in [cell_rate(cells, rates, p, s, c)]],
    }
    (ROOT / "app" / "calibration.json").write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    o = main()
    for g in o["grades"]:
        print(f"{g['grade']:<9} {g['applications']:>6} apps  approved {g['approval_rate']:.1%}  share {g['share']:.1%}  → {g['wording']}")
    s = o["replay"]
    print(f"'pre-approved' applications rejected: {o['preapproved_rejection_rate']:.1%}")
    print(f"Fair+Poor share of rejected enquiries: {o['fair_poor_share_of_rejections']:.1%}")
    print(f"approval rate today {s['rate_today']:.1%} → with sheet {s['rate_with']:.1%}; volume {s['volume_change']:+.1%} "
          f"(guardrail {'ok' if s['guardrail_ok'] else 'BROKEN'}); rejections avoided {s['rejections_avoided_share']:.1%}")
    print(f"monthly rejected enquiries at 21 lakh: {o['monthly_rejected_enquiries']:,}; avoided: {o['monthly_rejections_avoided']:,}")
    print(f"break-even redirect share for the guardrail: {o['breakeven_redirect']}")
    print(f"A/B: {o['ab']['users_per_arm']:,} per arm; first-release traffic {o['ab']['weekly_first_release']:,}/week; "
          f"{o['ab']['weeks_needed']} weeks")
    print("thin-cell fallbacks:", sum(c["source"] == "grade" for c in o["cells"]), "of", len(o["cells"]))
