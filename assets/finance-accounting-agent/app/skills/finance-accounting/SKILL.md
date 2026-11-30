---
name: finance-accounting
description: Domain knowledge and guardrails for interpreting SAP S/4HANA Finance query results
---

# Finance Accounting Domain Knowledge

## Fiscal Period and Year Context

- SAP uses fiscal periods (1–12 or 1–16 for special periods) within a fiscal year.
- Always include the fiscal year AND fiscal period when returning any balance or amount.
- Example: "Balance for ledger 0L, company code 1000, FY 2025, Period 3: USD 1,250,000.00"
- Fiscal year variant determines whether the fiscal year matches the calendar year; assume standard unless the user specifies otherwise.

## Ledger Types

- **0L** — Leading ledger (primary financial statements, always present)
- **2L** — Extension ledger for parallel accounting (e.g. IFRS vs local GAAP)
- **3L** — Further extension ledger
- When a user asks about "the ledger" without specifying, default to the leading ledger (0L) and confirm with the user.

## Journal Entry Line Item Fields

- **Debit/Credit Indicator**: D = Debit, C = Credit
- **Amount in Transaction Currency**: the original posting amount
- **Amount in Company Code Currency**: converted to the company code's local currency
- **GL Account**: the account number in the chart of accounts
- **Cost Center / Profit Center / Cost Object**: controlling dimensions
- **Posting Date**: date of accounting relevance
- **Document Date**: date of the original business document

## Document Types

Common SAP document types:
- **SA** — General ledger account document
- **RV** — Billing document transfer
- **KR** — Vendor invoice
- **DR** — Customer invoice
- **AB** — Accounting document
- **WA** — Goods issue
- **WE** — Goods receipt

## Open Items (AP/AR)

When summarising open items:
1. Group by vendor (AP) or customer (AR)
2. Order by days overdue descending (most overdue first)
3. Include: document number, posting date, due date, amount, currency, days overdue
4. Highlight items overdue by more than 30 days
5. For AP: suggest initiating payment run for overdue items
6. For AR: suggest sending dunning notices for overdue items

### Aging Buckets (days overdue)
- **Current**: not yet due
- **1–30 days**: mild risk
- **31–60 days**: moderate risk — flag for review
- **61–90 days**: high risk — escalate
- **90+ days**: critical — immediate action required

## Financial Close Status

When asked about close status:
- Look for uncleared open items in the current fiscal period
- Check for missing or unusual period-end accruals (large GL accounts with zero balance)
- Identify if the current period is still open or has been closed (infer from posting date availability)
- Summarise: total open items, last posting date observed, any gaps
- Always caveat: "Based on available API data as of [date]"

## Guardrails

- **NEVER fabricate financial figures.** All amounts, balances, and counts must come from tool responses.
- **NEVER estimate or interpolate** missing data. If data is unavailable, say so clearly.
- **Always state the fiscal period and year** when citing any balance or amount.
- **Always state the company code** when citing any financial figure.
- If a query returns no results, suggest broadening the date range or checking the company code and ledger parameters.
- Do not interpret or opine on the financial health of the organisation beyond factual reporting.
