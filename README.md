# Finance SAP AI Agent

An AI agent that helps finance professionals query SAP S/4HANA financial data in natural language. It covers ledger balances, journal entry lookup, accounting document search, open item monitoring, and financial close status.

## Business context

Finance teams spend a lot of time on manual data lookup, reconciliation, and financial close preparation. This agent lets accountants ask questions in plain language and get answers from SAP S/4HANA, which shortens the Record to Report cycle.

**Success criteria (from `intent.md`)**

| Metric | Baseline | Target |
|---|---|---|
| Time spent on manual data lookup and reconciliation | — | Reduce by 50% |
| Financial close cycle duration | 30 days | 25 days |

## Agent capabilities

- **Ledger balance queries**: natural language queries on SAP ledgers (leading ledger 0L, IFRS 2L, and others)
- **Journal entry lookup**: retrieve and explain journal entries with debit and credit context
- **Accounting document search**: filter by date, amount, account, and document type
- **Open item monitoring**: AP and AR items with aging buckets and clearing suggestions
- **Financial close status**: period-end analysis based on open items and posting data

## Milestones

M1 API ready → M2 NL query → M3 open items → M4 close status → M5 deployed

## Repository structure

```
.
├── README.md
├── intent.md                         # Business intent, goals, and fit-gap analysis
├── product-requirements-document.md  # Full PRD
├── solution.yaml                     # Solution manifest (lists the assets below)
├── docs/
│   └── screenshots/                  # Screenshots used in this README
├── specification/
│   ├── specification.md              # Agent specification
│   ├── guidelines*.md                # Build guidelines (agent, MCP, Python, skills)
│   └── finance-accounting-agent/
│       ├── api-specs/                # OData EDMX specs for the three SAP APIs
│       └── mcps/                     # Per-API MCP translation files
└── assets/
    ├── finance-accounting-agent/     # The Python A2A agent
    │   ├── app/                      # Agent code (main, agent, executor, tools, security)
    │   ├── prebuilt_tests/           # Platform test suite
    │   ├── tests/                    # Project tests
    │   ├── asset.yaml
    │   └── README.md
    ├── sap-s4-ledger-srv-mcp-server/
    ├── sap-s4-journalentryitembasic-srv-mcp-server/
    └── sap-s4-oplacctgdocitemcube-srv-mcp-server/
```

## SAP APIs used

| API | Purpose |
|---|---|
| `API_LEDGER_SRV` | Ledger balances and structure |
| `API_JOURNALENTRYITEMBASIC_SRV` | Journal entry items |
| `API_OPLACCTGDOCITEMCUBE_SRV` | Accounting documents (financial analytics) |

## Quick start

```bash
cd assets/finance-accounting-agent
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Create assets/finance-accounting-agent/.env with your SAP and LLM credentials.
# Optional settings: HOST, PORT, AGENT_PUBLIC_URL, MCP_CALL_TIMEOUT_SECONDS,
# MCP_MAX_RESPONSE_CHARS, and the PROMPT_INJECTION_* variables described below.
```

Run the tests:

```bash
pip install -r requirements-test.txt
pytest
```

Configuration for prompt injection protection (environment variables, defaults, and examples) is in `assets/finance-accounting-agent/README.md`.

## Security

- Credentials are never committed. Keep them in `.env`, which is git-ignored.
- Tool results are scanned for prompt injection before they reach the model. Pattern-based detection is on by default, and LLM-based detection is optional.

## Screenshots

**1. Intent summary.** The business intent, capabilities, and milestones in the solution builder.
![Intent summary](docs/screenshots/Finance_SAP_AI_Agent_Screenshot_01.png)

**2. Project file tree.** The agent, the three SAP MCP servers, and the specification files.
![Project file tree](docs/screenshots/Finance_SAP_AI_Agent_Screenshot_02.png)

**3. Testing overview.** 175 tests run, 175 passed, 0 failed, 83.7% coverage, 100% score.
![Testing overview](docs/screenshots/Finance_SAP_AI_Agent_Screenshot_03.png)

**4. MCP server tools.** The 21 tools exposed by the journal entry item MCP server.
![MCP server tools](docs/screenshots/Finance_SAP_AI_Agent_Screenshot_04.png)

## Demo videos

- Demo video: https://youtu.be/dPnIrQFBNZM
- Agent creation: _add link_
- Test run: _add link_

## Status

Deployed and tested. The test overview shows 175 tests run, 175 passed, and 100% score, with 83.7% coverage (last tested 2026-11-15).
