"""
Unit and integration tests for the Finance Accounting Agent.
Tests cover the agent's tool wiring, milestone instrumentation, and end-to-end flow.
All external systems (AI Core / LLM, MCP servers) are mocked.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.tools import StructuredTool

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

ASSET_ROOT = Path(__file__).parent.parent
MCP_MOCK_PATH = ASSET_ROOT / "mcp-mock.json"


def _make_tool(name: str, description: str = "mock tool") -> StructuredTool:
    """Create a minimal StructuredTool for testing."""
    return StructuredTool.from_function(
        func=lambda **kwargs: {"result": f"mock result for {name}"},
        coroutine=AsyncMock(return_value={"result": f"mock result for {name}"}),
        name=name,
        description=description,
    )


def _load_mock_tools_from_file() -> list[StructuredTool]:
    """Load mock tools from mcp-mock.json to simulate IBD_TESTING mode."""
    assert MCP_MOCK_PATH.exists(), f"mcp-mock.json not found at {MCP_MOCK_PATH}"
    data = json.loads(MCP_MOCK_PATH.read_text())
    tools = []
    for server_data in data["servers"].values():
        for tool_name in server_data["tools"]:
            tools.append(_make_tool(tool_name))
    return tools


# ---------------------------------------------------------------------------
# Tool: get_ledger_balance (Ledger API)
# ---------------------------------------------------------------------------

class TestGetLedgerBalance:
    """Tests that the agent can handle ledger balance queries via MCP tools."""

    def test_ledger_tools_present_in_mock(self):
        """Verify ledger tools exist in mcp-mock.json."""
        data = json.loads(MCP_MOCK_PATH.read_text())
        ledger_server = data["servers"].get("sap-s4-ledger-srv")
        assert ledger_server is not None, "Ledger MCP server not found in mcp-mock.json"
        assert "list_a_ledger_for_api_ledger_srv" in ledger_server["tools"]
        assert "get_a_ledger_for_api_ledger_srv" in ledger_server["tools"]

    def test_ledger_mock_response_structure(self):
        """Verify ledger mock response has expected fields."""
        data = json.loads(MCP_MOCK_PATH.read_text())
        tool = data["servers"]["sap-s4-ledger-srv"]["tools"]["list_a_ledger_for_api_ledger_srv"]
        results = tool["mock_response"]["results"]
        assert len(results) >= 1
        first = results[0]
        assert "Ledger" in first
        assert "LedgerName" in first
        assert "IsLeadingLedger" in first

    def test_ledger_tool_input_schema(self):
        """Verify ledger list tool has correct input schema."""
        data = json.loads(MCP_MOCK_PATH.read_text())
        tool = data["servers"]["sap-s4-ledger-srv"]["tools"]["list_a_ledger_for_api_ledger_srv"]
        schema = tool["input_schema"]
        assert schema["type"] == "object"
        assert "$top" in schema["properties"]
        assert "$filter" in schema["properties"]

    def test_get_ledger_single_entity(self):
        """Verify single ledger retrieval tool returns correct structure."""
        data = json.loads(MCP_MOCK_PATH.read_text())
        tool = data["servers"]["sap-s4-ledger-srv"]["tools"]["get_a_ledger_for_api_ledger_srv"]
        resp = tool["mock_response"]
        assert resp["Ledger"] == "0L"
        assert resp["IsLeadingLedger"] is True


# ---------------------------------------------------------------------------
# Tool: get_journal_entry_items (Journal Entry API)
# ---------------------------------------------------------------------------

class TestGetJournalEntryItems:
    """Tests that the agent can handle journal entry queries."""

    def test_journal_entry_tools_present(self):
        """Verify journal entry tools exist in mcp-mock.json."""
        data = json.loads(MCP_MOCK_PATH.read_text())
        je_server = data["servers"].get("sap-s4-journalentryitembasic-srv")
        assert je_server is not None
        assert "list_a_journalentryitembasic_for_api_journalentryitembasic_srv" in je_server["tools"]
        assert "get_a_journalentryitembasic_for_api_journalentryitembasic_srv" in je_server["tools"]

    def test_journal_entry_mock_response_has_financial_fields(self):
        """Verify journal entry mock response contains required financial fields."""
        data = json.loads(MCP_MOCK_PATH.read_text())
        tool = data["servers"]["sap-s4-journalentryitembasic-srv"]["tools"][
            "list_a_journalentryitembasic_for_api_journalentryitembasic_srv"
        ]
        results = tool["mock_response"]["results"]
        assert len(results) >= 2
        item = results[0]
        required_fields = [
            "CompanyCode", "FiscalYear", "AccountingDocument",
            "GLAccount", "DebitCreditCode", "AmountInTransactionCurrency",
            "TransactionCurrency", "PostingDate"
        ]
        for field in required_fields:
            assert field in item, f"Missing field: {field}"

    def test_journal_entry_debit_credit_codes(self):
        """Verify mock data contains both debit (S) and credit (H) entries."""
        data = json.loads(MCP_MOCK_PATH.read_text())
        results = data["servers"]["sap-s4-journalentryitembasic-srv"]["tools"][
            "list_a_journalentryitembasic_for_api_journalentryitembasic_srv"
        ]["mock_response"]["results"]
        codes = {r["DebitCreditCode"] for r in results}
        assert "S" in codes and "H" in codes, "Expected both debit (S) and credit (H) entries"

    def test_aggregate_tool_present(self):
        """Verify aggregate tool exists for GL analysis."""
        data = json.loads(MCP_MOCK_PATH.read_text())
        assert "aggregate_a_journalentryitembasic" in data["servers"]["sap-s4-journalentryitembasic-srv"]["tools"]


# ---------------------------------------------------------------------------
# Tool: get_accounting_documents (Accounting Document API)
# ---------------------------------------------------------------------------

class TestGetAccountingDocuments:
    """Tests that the agent can search accounting documents."""

    def test_accounting_doc_tools_present(self):
        """Verify accounting document tools exist in mcp-mock.json."""
        data = json.loads(MCP_MOCK_PATH.read_text())
        doc_server = data["servers"].get("sap-s4-oplacctgdocitemcube-srv")
        assert doc_server is not None
        assert "lis" in doc_server["tools"]
        assert "ge" in doc_server["tools"]
        assert "coun" in doc_server["tools"]

    def test_accounting_doc_mock_response_structure(self):
        """Verify accounting document mock response has key fields."""
        data = json.loads(MCP_MOCK_PATH.read_text())
        tool = data["servers"]["sap-s4-oplacctgdocitemcube-srv"]["tools"]["lis"]
        results = tool["mock_response"]["results"]
        assert len(results) >= 1
        doc = results[0]
        assert "AccountingDocument" in doc
        assert "CompanyCode" in doc
        assert "AmountInTransactionCurrency" in doc


# ---------------------------------------------------------------------------
# Tool: get_open_items (AP/AR monitoring)
# ---------------------------------------------------------------------------

class TestGetOpenItems:
    """Tests for open item monitoring functionality."""

    def test_open_items_in_mock_data(self):
        """Verify mock data contains open item indicators."""
        data = json.loads(MCP_MOCK_PATH.read_text())
        results = data["servers"]["sap-s4-oplacctgdocitemcube-srv"]["tools"]["lis"]["mock_response"]["results"]
        open_items = [r for r in results if r.get("IsOpenItem")]
        assert len(open_items) >= 1, "Expected at least one open item in mock data"

    def test_open_items_have_due_date(self):
        """Verify open items have payment due date."""
        data = json.loads(MCP_MOCK_PATH.read_text())
        results = data["servers"]["sap-s4-oplacctgdocitemcube-srv"]["tools"]["lis"]["mock_response"]["results"]
        for item in results:
            if item.get("IsOpenItem"):
                assert "NetPaymentDueDate" in item, "Open items must have a due date"

    def test_ap_and_ar_items_present(self):
        """Verify mock data contains both AP (KR) and AR (DR) document types."""
        data = json.loads(MCP_MOCK_PATH.read_text())
        results = data["servers"]["sap-s4-oplacctgdocitemcube-srv"]["tools"]["lis"]["mock_response"]["results"]
        doc_types = {r["AccountingDocumentType"] for r in results}
        assert "KR" in doc_types, "Expected AP (KR) document type in mock data"
        assert "DR" in doc_types, "Expected AR (DR) document type in mock data"


# ---------------------------------------------------------------------------
# Tool: get_close_status (Financial Close)
# ---------------------------------------------------------------------------

class TestGetCloseStatus:
    """Tests for financial close status capability."""

    def test_metadata_tools_present_for_close_analysis(self):
        """Verify metadata tools are available (needed for close status analysis)."""
        data = json.loads(MCP_MOCK_PATH.read_text())
        assert "get_metadata_api_ledger_srv" in data["servers"]["sap-s4-ledger-srv"]["tools"]
        assert "get_metadata_api_journalentryitembasic_srv" in data["servers"]["sap-s4-journalentryitembasic-srv"]["tools"]
        assert "get_metadata_api_oplacctgdocitemcube_srv" in data["servers"]["sap-s4-oplacctgdocitemcube-srv"]["tools"]

    def test_count_tools_available_for_period_analysis(self):
        """Verify count tools exist for period-end open item analysis."""
        data = json.loads(MCP_MOCK_PATH.read_text())
        assert "count_a_journalentryitembasic_for_api_journalentryitembasic_srv" in data["servers"]["sap-s4-journalentryitembasic-srv"]["tools"]
        assert "coun" in data["servers"]["sap-s4-oplacctgdocitemcube-srv"]["tools"]


# ---------------------------------------------------------------------------
# Business Instrumentation Tests
# ---------------------------------------------------------------------------

class TestBusinessInstrumentation:
    """Tests for milestone logging and OpenTelemetry instrumentation."""

    def test_milestone_logging_functions_exist(self, add_agent_to_path):
        """Verify milestone helper functions are defined in agent.py."""
        import agent as agent_module
        assert hasattr(agent_module, "_log_milestone_achieved")
        assert hasattr(agent_module, "_log_milestone_missed")

    def test_milestone_achieved_logs_info(self, add_agent_to_path, caplog):
        """Verify _log_milestone_achieved emits INFO level log."""
        import logging
        import agent as agent_module
        with caplog.at_level(logging.INFO, logger="agent"):
            agent_module._log_milestone_achieved("M1", "test milestone achieved")
        assert any("M1" in r.message and "achieved" in r.message for r in caplog.records)

    def test_milestone_missed_logs_warning(self, add_agent_to_path, caplog):
        """Verify _log_milestone_missed emits WARNING level log."""
        import logging
        import agent as agent_module
        with caplog.at_level(logging.WARNING, logger="agent"):
            agent_module._log_milestone_missed("M2", "test milestone missed")
        assert any("M2" in r.message and "missed" in r.message for r in caplog.records)

    def test_tracer_defined(self, add_agent_to_path):
        """Verify OpenTelemetry tracer is created in agent module."""
        import agent as agent_module
        assert hasattr(agent_module, "tracer")

    def test_run_agent_method_exists(self, add_agent_to_path):
        """Verify instrumented _run_agent method exists on SampleAgent."""
        from agent import SampleAgent
        assert hasattr(SampleAgent, "_run_agent")


# ---------------------------------------------------------------------------
# Integration Test — End-to-End Agent Flow
# ---------------------------------------------------------------------------

class TestAgentIntegration:
    """Integration test: full agent invocation with mocked LLM and MCP tools."""

    @pytest.mark.asyncio
    async def test_agent_invoke_with_mocked_tools_and_llm(self, add_agent_to_path):
        """Test complete agent flow: query → LLM response → milestone logging."""
        from agent import SampleAgent

        mock_tools = _load_mock_tools_from_file()
        assert len(mock_tools) > 0, "No tools loaded from mcp-mock.json"

        # Mock the LLM to return a finance answer
        mock_ai_message = AIMessage(
            content="The balance for ledger 0L, company code 1000, FY 2025, Period 3 is USD 1,250,000.00."
        )
        mock_result = {"messages": [mock_ai_message]}

        agent = SampleAgent()

        with patch.object(agent, "_invoke", new=AsyncMock(return_value=mock_result)):
            response = await agent.invoke(
                query="What is the balance of ledger 0L for company code 1000 in period 3 2025?",
                context_id="test-context-001",
                tools=mock_tools,
            )

        assert response.status == "completed"
        assert "1,250,000" in response.message or "balance" in response.message.lower()

    @pytest.mark.asyncio
    async def test_agent_handles_open_items_query(self, add_agent_to_path):
        """Test agent milestone M3 fires on open item query."""
        import logging
        from agent import SampleAgent

        mock_tools = _load_mock_tools_from_file()
        mock_result = {
            "messages": [
                AIMessage(content="You have 2 open AP items totalling USD 33,500.00. VENDOR-1001 is overdue by 14 days.")
            ]
        }

        agent = SampleAgent()

        with patch.object(agent, "_invoke", new=AsyncMock(return_value=mock_result)):
            with patch("agent._log_milestone_achieved") as mock_m3:
                response = await agent.invoke(
                    query="Show me all open AP items",
                    context_id="test-context-002",
                    tools=mock_tools,
                )

        assert response.status == "completed"
        # M3 should have been called for open items query
        milestone_calls = [str(call) for call in mock_m3.call_args_list]
        assert any("M3" in c for c in milestone_calls), "M3 milestone should fire for open item query"

    @pytest.mark.asyncio
    async def test_agent_handles_close_status_query(self, add_agent_to_path):
        """Test agent milestone M4 fires on financial close query."""
        from agent import SampleAgent

        mock_tools = _load_mock_tools_from_file()
        mock_result = {
            "messages": [
                AIMessage(content="Financial close status for period 3 2025: 42 open items remaining. Last posting: 2025-03-28.")
            ]
        }

        agent = SampleAgent()

        with patch.object(agent, "_invoke", new=AsyncMock(return_value=mock_result)):
            with patch("agent._log_milestone_achieved") as mock_m4:
                response = await agent.invoke(
                    query="What is the financial close status for period 3?",
                    context_id="test-context-003",
                    tools=mock_tools,
                )

        assert response.status == "completed"
        milestone_calls = [str(call) for call in mock_m4.call_args_list]
        assert any("M4" in c for c in milestone_calls), "M4 milestone should fire for close status query"

    @pytest.mark.asyncio
    async def test_agent_returns_error_gracefully_when_invocation_fails(self, add_agent_to_path):
        """Test agent handles exceptions gracefully without raising."""
        from agent import SampleAgent

        mock_tools = _load_mock_tools_from_file()

        agent = SampleAgent()

        with patch.object(agent, "_invoke", new=AsyncMock(side_effect=RuntimeError("LLM timeout"))):
            response = await agent.invoke(
                query="Show me journal entries for document 5100000001",
                context_id="test-context-004",
                tools=mock_tools,
            )

        assert response.status in ("error", "completed")

    @pytest.mark.asyncio
    async def test_agent_invokes_with_no_tools_gracefully(self, add_agent_to_path):
        """Test agent handles case where no MCP tools are available."""
        from agent import SampleAgent

        mock_result = {
            "messages": [
                AIMessage(content="Tools are temporarily unavailable.")
            ]
        }

        agent = SampleAgent()

        with patch.object(agent, "_invoke", new=AsyncMock(return_value=mock_result)):
            response = await agent.invoke(
                query="Show me ledger balances",
                context_id="test-context-005",
                tools=[],
            )

        assert response.status == "completed"

    def test_mcp_mock_json_is_valid(self):
        """Verify mcp-mock.json is valid JSON and has expected structure."""
        assert MCP_MOCK_PATH.exists(), "mcp-mock.json must exist"
        data = json.loads(MCP_MOCK_PATH.read_text())
        assert "servers" in data
        assert "metadata" in data
        assert data["metadata"]["total_servers"] == 3
        assert len(data["servers"]) == 3

    def test_agent_system_prompt_contains_fiscal_context_instruction(self, add_agent_to_path):
        """Verify system prompt instructs agent to include fiscal context."""
        from agent import get_system_prompt
        prompt = get_system_prompt()
        assert "fiscal" in prompt.lower() or "period" in prompt.lower()

    def test_agent_system_prompt_contains_no_fabrication_instruction(self, add_agent_to_path):
        """Verify system prompt instructs agent not to fabricate data."""
        from agent import get_system_prompt
        prompt = get_system_prompt()
        assert "fabricate" in prompt.lower() or "invent" in prompt.lower() or "never" in prompt.lower()
