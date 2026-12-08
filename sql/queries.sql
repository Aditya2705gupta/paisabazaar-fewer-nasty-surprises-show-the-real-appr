-- Every query starts with "-- name: <query_name>". helpers.py runs them by name.
-- Postgres (Neon). helpers.py sets the search_path to this project's schema, so use bare table names.
-- Table: applications (synthetic, one row per submitted application = one hard enquiry).

-- name: approval_by_grade
-- How often each Chance of Approval grade is actually approved: the basis for honest band wording.
SELECT coa_grade,
       COUNT(*) AS applications,
       ROUND(AVG(approved)::numeric, 3) AS approval_rate,
       ROUND(COUNT(*)::numeric / SUM(COUNT(*)) OVER (), 3) AS share_of_applications
FROM applications
GROUP BY coa_grade
ORDER BY approval_rate DESC;

-- name: preapproved_label_vs_outcome
-- What the "pre-approved" tag promises vs what lenders decide.
SELECT CASE WHEN labelled_preapproved = 1 THEN 'Tagged pre-approved' ELSE 'Not tagged' END AS label,
       COUNT(*) AS applications,
       SUM(1 - approved) AS rejected,
       ROUND(AVG(1 - approved)::numeric, 3) AS rejection_rate
FROM applications
GROUP BY label
ORDER BY label DESC;

-- name: approval_by_partner_grade
-- Approval rate per partner and grade, ranked within each partner: a grade must mean the same thing at every lender.
SELECT partner, product, coa_grade,
       COUNT(*) AS applications,
       ROUND(AVG(approved)::numeric, 3) AS approval_rate,
       RANK() OVER (PARTITION BY partner ORDER BY AVG(approved) DESC) AS rank_in_partner
FROM applications
GROUP BY partner, product, coa_grade
ORDER BY partner, rank_in_partner;

-- name: rejected_enquiries_by_grade
-- Hard enquiries that ended in a rejection, by grade, with the running share: where the wasted enquiries sit.
WITH g AS (
  SELECT coa_grade, SUM(1 - approved) AS rejected_enquiries
  FROM applications
  GROUP BY coa_grade
)
SELECT coa_grade, rejected_enquiries,
       ROUND(SUM(rejected_enquiries) OVER (ORDER BY rejected_enquiries DESC)::numeric
             / SUM(rejected_enquiries) OVER (), 3) AS running_share
FROM g
ORDER BY rejected_enquiries DESC;

-- name: profile_cells
-- Approval rate per partner, score band and existing cards: the lookup behind the disclosure sheet.
SELECT partner, product, score_band, existing_cards,
       COUNT(*) AS applications,
       ROUND(AVG(approved)::numeric, 3) AS approval_rate,
       MODE() WITHIN GROUP (ORDER BY coa_grade) AS usual_grade
FROM applications
GROUP BY partner, product, score_band, existing_cards
ORDER BY partner, score_band, existing_cards;

-- name: first_release_traffic
-- Applications on the three personal-loan partners in the first release: sizes the A/B test.
SELECT partner, COUNT(*) AS applications, ROUND(AVG(approved)::numeric, 3) AS approval_rate
FROM applications
WHERE partner IN ('Partner A', 'Partner B', 'Partner C')
GROUP BY partner
ORDER BY partner;
