# Specification: finance-accounting-agent

> **Guidelines**: Read all applicable guidelines before executing ANY tasks below:
> - [guidelines.md](../guidelines.md) — Universal execution rules
> - [guidelines-agent.md](../guidelines-agent.md) — Universal agent patterns
> - [guidelines-agent-python.md](../guidelines-agent-python.md) — Python implementation details
> - [guidelines-agent-skills.md](../guidelines-agent-skills.md) — Runtime skills patterns
> - [guidelines-agent-mcp.md](../guidelines-agent-mcp.md) — MCP integration patterns

---

## Basic Setup

- [x] Read `product-requirements-document.md` and `intent.md` for full context
- [x] Bootstrap agent code in `assets/finance-accounting-agent/` using sap-agent-bootstrap instructions (invoke from inside `assets/finance-accounting-agent/`, use copy commands — do NOT create files manually)
- [x] Install dependencies, validate the agent starts and responds at `/.well-known/agent.json`

---

## Runtime Skills

- [x] Create a runtime skill `assets/finance-accounting-agent/app/skills/finance-accounting/SKILL.md` with:
  - Domain knowledge for interpreting SAP Finance query results (fiscal periods, ledger types, document categories)
  - Instructions for summarising open items (aging buckets, priority ordering)
  - Guardrail: agent must never fabricate financial figures — all values must come from tool responses
  - Guardrail: agent must state the fiscal period/year context with every balance or amount returned

---

## Project-Specific Tasks

### REQ-01: Natural Language Ledger Query

- [x] Implement tool `get_ledger_balance` wrapping the Ledger API (`sap.s4:apiResource:API_LEDGER_SRV:v1`) via MCP. The tool accepts parameters: ledger ID, company code, fiscal year, fiscal period.
- [x] Wire the tool into the agent so it can answer natural language questions about ledger balances (e.g. "What is the balance of ledger 0L for company code 1000 in period 3 2025?")
- [x] Add system prompt instruction: agent must always include fiscal year and period in its response when citing a balance.

### REQ-02: Journal Entry Lookup and Explanation

- [x] Implement tool `get_journal_entry_items` wrapping the Journal Entry Items API (`sap.s4:apiResource:API_JOURNALENTRYITEMBASIC_SRV:v1`) via MCP. The tool accepts: company code, fiscal year, document number (optional), date range (optional), GL account (optional).
- [x] Agent must return line items with: debit/credit indicator, amount, currency, GL account, cost object, posting date.
- [x] Agent must provide a plain-language summary of what the posting represents (e.g. "This is a payroll expense allocation from cost center 1000 to cost center 2000").

### REQ-03: Accounting Document Search

- [x] Implement tool `get_accounting_documents` wrapping the Accounting Document API (`sap.s4:apiResource:API_OPLACCTGDOCITEMCUBE_SRV:v1`) via MCP. The tool accepts: company code, fiscal year, date range, amount range, GL account, document type.
- [x] Agent must return a structured list of matching documents with key fields: document number, posting date, amount, currency, document type, reference.
- [x] Agent must handle "no results found" gracefully, suggesting alternative search parameters.

### REQ-04: Open Item Monitoring (AP/AR)

- [x] Extend `get_accounting_documents` tool (or add a dedicated `get_open_items` tool) to filter for open items in AP (vendor) and AR (customer) accounts.
- [x] Agent must return open items grouped by vendor or customer, with amount, due date, and days overdue.
- [x] Add system prompt instruction: when asked about open items, agent must highlight overdue items and suggest clearing action.

### REQ-05: Financial Close Status Overview

- [x] Implement a `get_close_status` capability: query accounting document API for the current period to identify posting gaps, missing entries, or unusual balances that indicate pending close tasks.
- [x] Agent must summarise: number of uncleared items, last posting date, and any periods not yet closed based on available data.
- [x] Agent must clearly communicate if close status cannot be fully determined from available API data.

---

## Data Dependencies

MCP API: sap.s4:apiResource:API_LEDGER_SRV:v1
MCP tool scope: read-only
Resources in scope: A_LedgerRepresentation, A_LedgerKeyDate

MCP API: sap.s4:apiResource:API_JOURNALENTRYITEMBASIC_SRV:v1
MCP tool scope: read-only
Resources in scope: A_JournalEntryItemBasic

MCP API: sap.s4:apiResource:API_OPLACCTGDOCITEMCUBE_SRV:v1
MCP tool scope: read-only
Resources in scope: A_OplAcctgDocItemCube

---

## Business Instrumentation

- [x] Implement structured logging and OpenTelemetry spans for all 5 milestones from the PRD:
  - **M1** — `M1.achieved: SAP S/4HANA Finance API connections validated — ledger, journal entry, and accounting document tools operational` / `M1.missed: One or more SAP S/4HANA Finance API connections failed — agent cannot proceed`
  - **M2** — `M2.achieved: Natural language finance query resolved successfully` / `M2.missed: Agent failed to resolve natural language query — no valid tool response returned`
  - **M3** — `M3.achieved: Open item summary returned successfully` / `M3.missed: Open item retrieval failed or returned no results`
  - **M4** — `M4.achieved: Financial close status summary delivered` / `M4.missed: Close status data unavailable or incomplete`
  - **M5** — `M5.achieved: Finance Accounting Agent deployment validated and accepted by finance team` / `M5.missed: Deployment validation failed — agent not yet accepted`
- [x] Verify `bootstrap(app)` is called after `app = server.build()` in `main.py`

---

## MCP Tool Integration

- [x] Invoke `mcp-translation-file` skill for each of the three API spec files:
  - `specification/finance-accounting-agent/api-specs/api-ledger-srv.edmx` → ORD ID `sap.s4:apiResource:API_LEDGER_SRV:v1`
  - `specification/finance-accounting-agent/api-specs/api-journalentryitembasic-srv.edmx` → ORD ID `sap.s4:apiResource:API_JOURNALENTRYITEMBASIC_SRV:v1`
  - `specification/finance-accounting-agent/api-specs/api-oplacctgdocitemcube-srv.edmx` → ORD ID `sap.s4:apiResource:API_OPLACCTGDOCITEMCUBE_SRV:v1`
- [x] Invoke `setup-solution` skill to register the generated MCP server assets in `solution.yaml`
- [x] Wire MCP tool loading in `agent.py` using `get_mcp_tools()` from the `mcp_tools` module — see `guidelines-agent-python.md` for canonical pattern. NEVER import directly from `sap_cloud_sdk.agentgateway`. NEVER create direct HTTP clients for SAP APIs.
- [x] Add MCP server dependencies to `asset.yaml` under `requires` — one entry per MCP server with exact ORD IDs
- [x] Generate `mcp-mock.json` using the `mcp-mock-config` skill (required before tests can run)

---

## Testing

- [x] `conftest.py` only sets `IBD_TESTING=true`
- [x] Write unit tests in `assets/finance-accounting-agent/tests/` — one test per tool: `get_ledger_balance`, `get_journal_entry_items`, `get_accounting_documents`, `get_open_items`, `get_close_status`
- [x] Write one integration test executing end-to-end agent flow with mocked LLM responses and mocked MCP tools (must run offline)
- [x] Run `pytest` from `assets/finance-accounting-agent/` (no args) — if coverage < 70%, add tests until threshold is met
- [x] Run `pytest` again to generate final `test_report.json`
- [x] Verify `test_report.json` exists in `assets/finance-accounting-agent/`
