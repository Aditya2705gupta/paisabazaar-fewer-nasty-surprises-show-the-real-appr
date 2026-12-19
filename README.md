# Fewer nasty surprises: show the real approval odds and the score cost before anyone applies

An independent project on **Paisabazaar**, built with public information by Aditya Gupta, B.Tech, NSUT.
It is not affiliated with or endorsed by Paisabazaar.

**Live prototype:** https://paisabazaar-fewer-nasty-surprises-s.vercel.app  ·  **Report:** [report/report.pdf](report/report.pdf)

> Synthetic data, generated to match public facts. Findings are illustrative, not the company's real numbers.

## Problem

Paisabazaar ranks loan and card offers with its Chance of Approval model, which grades each offer Excellent,
Good, Fair or Poor ([Business Standard](https://www.business-standard.com/article/news-ani/paisabazaar-com-launches-india-s-first-chance-of-approval-feature-for-lending-products-118120400342_1.html)),
and markets offers as "pre-approved". Reviewers say those offers often get rejected, and every application
leaves a hard enquiry on their credit report ([Google Play](https://play.google.com/store/apps/details?id=com.paisabazaar&hl=en-IN)).
The app shows the grade word, but before the Apply tap it does not say what the grade means in real outcomes
or that a rejected application still costs a hard enquiry.

## The customer

A mass-market borrower who checks their free credit score, sees a "pre-approved" offer and trusts it.

1. Checks their credit score in the app.
2. Sees offers ranked by Chance of Approval, tagged "pre-approved".
3. Opens an offer and taps Apply. A hard enquiry is placed. **It hurts here:** the odds and the cost were never shown.
4. The lender rejects. The enquiry stays on the report, visible to the next lender.

> "His pre-approved credit card mostly gets rejected from banks and increases the number of hard queries on
> credit beuro" ([Google Play review, Apr 2026](https://play.google.com/store/apps/details?id=com.paisabazaar&hl=en-IN))

Another reviewer reported a hard enquiry and a 9-point CIBIL drop after only viewing an offer's details (Google
Play, Mar 2026, as summarised in the research). Muse's review analysis ranks "pre-approved offers rejected, hard
enquiries hurting the score" second of five complaint themes.

## Product thinking

- **Why this first:** trust is the weakest point in reviews, and approval ratio is a metric Paisabazaar's
  leaders cite publicly. Honesty at the Apply tap serves both: fewer wasted enquiries for the borrower, cleaner
  applications for the lender.
- **Success metric:** approval rate of submitted applications.
- **Guardrail:** total applications, including those redirected to better-fit offers, must not fall more than 5%.
  Applications feed commission revenue.
- **Smallest version worth shipping:** the sheet on personal-loan offers from three partners only.
- **Trade-off:** some low-fit borrowers will not apply. That costs volume now in exchange for fewer complaints
  and better-quality applications for partners. The replay shows the trade-off is real (volume −6.8% at my
  assumptions), so the "See offers that fit better" route is what makes it work.
- **Next to test:** whether the better-fit list converts at the 64% needed to hold the guardrail; then credit cards.

## Business questions

- How often is each Chance of Approval grade actually approved, and what plain wording is honest for it?
- How many "pre-approved" applications end in a rejection and a wasted hard enquiry?
- Where do the rejected enquiries concentrate?
- If borrowers see the odds and the cost first, what happens to approval rate and to application volume?
- How big an A/B test does it take to see the change?

## Findings

1. **42.8% of applications tagged "pre-approved" were rejected** (10,245 of 23,946). Each one placed a hard
   enquiry for nothing.
2. **Grade words overstate the odds.** Excellent was approved 70.6% of the time, Good 52.1%, Fair 37.5%, Poor
   20.0%. "Good" means about a coin flip, so the honest wording is "about 5 in 10 similar applicants were approved".
3. **Fair and Poor offers carry 69.2% of rejected enquiries**, while being 53.4% of applications.
4. **Replay of the month with the sheet:** approval rate of submitted applications 43.8% → 46.4%, and about
   1.3 lakh fewer rejected hard enquiries a month at 21 lakh enquiries. But volume falls 6.8%, past the 5%
   guardrail.
5. **Break-even:** volume stays inside the guardrail if at least 64% of those who step back apply to a better-fit
   offer. Then volume is −4.9% and approval rate 46.3%.
6. **Test size:** 6,190 applicants per arm detect the 2.6-point lift on Partners A–C (baseline 44.7%), under a
   week of their estimated traffic.

## Recommendations

1. **Add the disclosure sheet at the Apply tap** for personal-loan offers from three partners. Owner:
   marketplace product manager for the apply flow. Expected impact: about +2.6 points approval rate (replay).
   Test: 50/50 A/B for 4 weeks; ship if approval rate rises significantly and volume stays within −5%.
2. **Word each grade from its real approval rate, not the grade name alone** ("about 4 in 10 similar applicants
   were approved"), recomputed monthly. Owner: the Chance of Approval data science team. Test: shadow mode first,
   checking each band's wording against the next month's outcomes.
3. **Make "See offers that fit better" a ranked list of lenders with better odds for the same profile.** Owner:
   marketplace product with partnerships. It is the lever that holds volume: the guardrail needs 64% of
   step-backs to take it. Test: track `see_better` → application in the same A/B.

## SQL queries

| Query | Purpose | Rows |
|---|---|---|
| `approval_by_grade` | Approval rate and share of applications per grade | 4 |
| `preapproved_label_vs_outcome` | Rejection rate with and without the "pre-approved" tag | 2 |
| `approval_by_partner_grade` | Approval rate per partner and grade, ranked within partner | 32 |
| `rejected_enquiries_by_grade` | Rejected hard enquiries per grade with running share | 4 |
| `profile_cells` | Approval rate per partner, score band and existing cards: the sheet's lookup | 136 |
| `first_release_traffic` | Applications and approval rate on Partners A–C, for test sizing | 3 |

`analysis.py` reads these from Neon, calibrates the wording, picks the top reason, runs the replay and the test
sizing, and writes `app/calibration.json` for the prototype.

## Walkthrough

The page opens in the customer view, with a Today / Fix flowchart on top. **Guide me** in the header walks
through every step below; the "How to try it" box and a pulsing button always show the next tap.

1. The phone shows a "pre-approved" offer from Partner C for a borrower with a 650–699 score and no existing
   cards: grade Poor.
2. Tap **Apply now**. The sheet shows "Poor: about 3 in 10 similar applicants were approved by this lender", the
   hard-enquiry line and the top reason (the score band).
3. Tap **See offers that fit better**: Partner A (Fair, about 5 in 10) is listed first. Tap it, then **Apply
   now** and **Apply anyway**.
4. Switch to **Today's app**, tap **Apply now** and then **Check status**: the application went straight to
   the lender, was not approved, and the hard enquiry stays.
5. Flip the switch to the **Paisabazaar team view**. Move the step-back sliders or pick a better-fit share
   (None, 50%, 64% break-even, All): the approval rate, the volume badge (within or past the 5% guardrail) and
   the rejected enquiries avoided recompute. At 64% the badge turns green.
6. **Check the numbers** links each figure to its SQL query lines and to `data/applications.csv`.

## Tested with

The three scenarios from PLAN.md, in `tests/test_analysis.py` (all pass):

| Scenario | Expected | Result |
|---|---|---|
| Everyone is Excellent | Nobody steps back: approval rate and volume unchanged | Pass: volume change 0, rate unchanged |
| Everyone is Poor | Volume falls past 5%, guardrail fails; those who still apply do better | Pass: guardrail fails, rate rises |
| A partner and profile seen only 12 times | Wording falls back to the grade's overall rate | Pass: uses the Good rate (0.52), source "grade" |

Also tested: the wording never shows a percentage, the top reason names the weaker factor, and test size grows
as the lift shrinks. `tests/test_project.py` checks the data reproduces and every query returns rows on Neon.

## How I used AI

Claude (an AI assistant) wrote the data generator, the SQL, `analysis.py`, the tests, the prototype and the
deck from my plan. I checked the grade approval rates from SQL against a direct pandas count of the CSV (same
numbers), read every top-reason line for one partner to make sure it named the right factor, and checked that
the prototype's month panel shows the same 43.8% → 46.4% as `replay()`. One correction: the first test-sizing
assumed the three first-release partners get 3/8 of all enquiries (the 8 partners in the sample), which made
the test look like it needed hours. With 70+ real partners I changed it to 3/70.

## Decisions

- **Synthetic data.** Applicant-level outcomes are private, so 40,000 applications are generated with a fixed
  seed and shaped to public facts: ~21 lakh monthly enquiries and four Chance of Approval grades.
- **Lenders are placeholders** (Partner A–H): no real bank names or branding.
- **Who gets the "pre-approved" tag:** every Excellent and Good offer and 60% of Fair offers. No public source
  says how the tag is assigned; this is my assumption.
- **The model's grade is a noisy read of the true chance** (noise sd 0.8 on the log-odds), so grades rank
  correctly on average but overlap, as any real model would.
- **Wording in tenths** ("about 3 in 10") instead of a percentage, as the idea asked: honest without false
  precision. Cells seen fewer than 30 times fall back to the grade's overall rate.
- **Step-back assumptions:** 5% of Good, 15% of Fair, 30% of Poor; half of those take an offer one grade better.
  There is no public data on this; the prototype's sliders show how the result moves, and the A/B test
  measures it.
- **Every enquiry is treated as an application with a hard enquiry** when scaling to 21 lakh a month. That
  overstates the monthly counts; the rates are unaffected.
- **First-release traffic:** 3 of 70+ partners get 3/70 of monthly enquiries.
- **No phone walk-through** was available, so the journey is drawn as a diagram from RESEARCH.md, and the deck
  shows the sheet as an HTML mock instead of screenshots.

## Limitations

- Synthetic data: real numbers will differ, including the grade approval rates the wording is built on.
- The step-back and better-offer rates are assumptions; the replay's headline depends on them.
- No phone walk-through: the journey and friction points come from app-store reviews and the app listing.
- The replay assumes those who step back are like those who stay within a grade. In practice the weakest
  profiles likely step back first, so the real lift could be larger.
- Reviews were read in small numbers (about 10 directly, plus third-party theme counts), so how common the
  complaint is remains uncertain.

## Reproduce

Needs a Postgres connection string in `.env` as `DATABASE_URL` (a free Neon database works).

```bash
pip install -r requirements.txt
python generate_dataset.py      # writes data/*.csv (fixed seed)
python helpers.py               # loads the CSVs into Postgres and runs every query in sql/queries.sql
python analysis.py              # band wording, replay, test sizing; writes app/calibration.json
python -m pytest -q
```
