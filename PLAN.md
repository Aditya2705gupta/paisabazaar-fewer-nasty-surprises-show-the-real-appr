# Plan

## Who uses it
- **Customer:** a mass-market borrower who taps Apply on a "pre-approved" offer and only learns later that the
  bank said no and a hard enquiry now sits on their bureau report (Google Play reviews in RESEARCH.md).
- **Inside the company:** the marketplace product manager who owns the offer-detail → apply step, and the
  partnerships team that reports approval ratio to lending partners.

## The one question
If the borrower sees their real approval band and the hard-enquiry cost before applying, how much does the
approval rate of submitted applications rise, and does application volume stay within the 5% guardrail?

## Data model (synthetic, fixed seed, labelled synthetic)
`data/applications.csv`, one row per Apply tap in one month (a 40,000-row sample of the ~21 lakh monthly
enquiries reported for Q2 FY26):

| column | meaning |
|---|---|
| app_id | row id |
| product | personal_loan or credit_card |
| partner | Partner A–H (synthetic lenders; A–C are the personal-loan partners in the first release) |
| score_band | New to credit, Below 650, 650–699, 700–749, 750+ |
| income_band | Below 25k, 25–50k, 50k–1L, Above 1L (monthly) |
| existing_cards | 0, 1, 2, 3+ |
| coa_grade | Excellent / Good / Fair / Poor, from a noisy model of the true approval chance |
| labelled_preapproved | 1 if the offer carried a "pre-approved" tag |
| approved | 1 if the lender approved |

Every row is a submitted application, so every row placed one hard enquiry.

## Analysis
- **SQL (`sql/queries.sql`):** approval rate by grade; by partner and grade; by score band and existing cards
  (the "top reason" lookup); "pre-approved" label vs outcome; rejected hard enquiries by grade.
- **Python (`analysis.py`):**
  1. Band calibration: actual approval rate per grade → plain wording, rounded to "about N in 10".
  2. Top reason: for a profile and partner, whichever of score band or existing cards has the lowest approval
     rate for that partner.
  3. A/B simulation: replay the month with the disclosure sheet. Stated assumptions for how many users step
     back per grade, and how many of those take "See offers that fit better". Output: approval rate of
     submitted applications (control vs variant), volume change, rejected hard enquiries avoided.
  4. A/B sizing: users per arm for the observed lift (two-proportion test, alpha 0.05, power 0.8) and the
     weeks needed on Partners A–C traffic.
- Writes `app/calibration.json` for the prototype.

## Prototype screen
One screen. Left: a phone-sized mock of offer detail → tap Apply → disclosure bottom sheet ("Apply anyway" /
"See offers that fit better") → application started, with a Today / With disclosure toggle for before vs
after. Right: profile inputs (score band, existing cards) and offer picker that recompute the band, wording and
top reason from `calibration.json`.

## Test scenarios (differ from the main data)
1. **Everyone is Excellent:** nobody steps back, so approval rate and volume do not change.
2. **Everyone is Poor:** volume falls far past 5%, so the guardrail check fails.
3. **A thin cell (fewer than 30 applicants for a partner and profile):** wording falls back to the grade-level
   rate instead of trusting the tiny cell.

## Headline number
Approval rate of submitted applications, today vs with the disclosure (from `analysis.py`).
