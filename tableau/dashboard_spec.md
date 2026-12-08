# Tableau dashboard spec: the approval funnel behind the disclosure sheet

Aditya publishes this on Tableau Public from the extracts in `data/`. Synthetic data.

- **Data source:** `data/applications.csv` (one table, no joins). One row = one submitted application = one
  hard enquiry.
- **Calculated fields:** `Approval rate = AVG([approved])`; `Rejected enquiries = SUM(1 - [approved])`.

## Sheets
1. **Approval by grade:** bar. Rows `coa_grade` (sorted Excellent → Poor), columns `Approval rate`, label as %.
2. **Pre-approved tag vs outcome:** bar. Rows `labelled_preapproved` (alias 1 = Tagged, 0 = Not tagged),
   columns `1 - Approval rate`.
3. **Where rejected enquiries sit:** bar. Rows `coa_grade`, columns `Rejected enquiries`, colour `coa_grade`
   (grey except Fair and Poor in amber).
4. **Partner × grade:** highlight table. Rows `partner`, columns `coa_grade`, colour and label `Approval rate`.
5. **Profile lookup:** highlight table. Rows `score_band`, columns `existing_cards`, colour `Approval rate`,
   filter `partner`.

## Layout
- Top: one number, `Approval rate` of tagged applications, with the text "of 'pre-approved' applications
  were approved".
- Row 1: sheets 1 and 3 side by side. Row 2: sheet 4. Row 3: sheet 5 with its partner filter.
- Filters on the dashboard: `product`, `partner` (apply to all sheets).

## Click steps
1. Connect → Text file → `data/applications.csv`.
2. Create the two calculated fields above.
3. Build sheets 1–5 as listed; set `coa_grade` sort to manual: Excellent, Good, Fair, Poor.
4. New dashboard, 1200 × 900; drag a text box for the top number, then the sheets in the layout above.
5. Add `product` and `partner` filters, "Apply to worksheets → All using this data source".
6. Publish to Tableau Public.

**Published link:** add after publishing.
