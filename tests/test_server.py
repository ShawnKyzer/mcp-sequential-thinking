"""Unit tests for the FastMCP server."""

from uuid import uuid4

import pytest

from mcp_sequential_thinking.server import create_server
from mcp_sequential_thinking.store import InMemoryThoughtChainStore


class TestServerTools:
    """Tests for the MCP server tools."""

    @pytest.fixture
    def store(self):
        """Create a fresh store for each test."""
        return InMemoryThoughtChainStore()

    @pytest.fixture
    def server(self, store):
        """Create a server with a fresh store."""
        return create_server(store=store)

    async def test_create_thought_chain(self, server):
        """Test the create_thought_chain tool."""
        tools = server._tool_manager._tools
        create_tool = tools["create_thought_chain"]

        result = await create_tool.fn(
            topic="Test Topic",
            context="Test Context",
        )

        assert "chain_id" in result
        assert result["topic"] == "Test Topic"
        assert "created_at" in result

    async def test_add_thought(self, server):
        """Test the add_thought tool."""
        tools = server._tool_manager._tools

        chain_result = await tools["create_thought_chain"].fn(topic="Test")
        chain_id = chain_result["chain_id"]

        result = await tools["add_thought"].fn(
            chain_id=chain_id,
            thought="First thought",
        )

        assert result["success"] is True
        assert result["total_steps"] == 1
        assert result["last_thought"]["content"] == "First thought"

    async def test_add_thought_invalid_chain(self, server):
        """Test add_thought with invalid chain ID."""
        tools = server._tool_manager._tools

        with pytest.raises(Exception) as exc_info:
            await tools["add_thought"].fn(
                chain_id=str(uuid4()),
                thought="Test",
            )

        assert "not found" in str(exc_info.value).lower()

    async def test_revise_thought(self, server):
        """Test the revise_thought tool."""
        tools = server._tool_manager._tools

        chain_result = await tools["create_thought_chain"].fn(topic="Test")
        chain_id = chain_result["chain_id"]
        await tools["add_thought"].fn(chain_id=chain_id, thought="Original")

        result = await tools["revise_thought"].fn(
            chain_id=chain_id,
            step_number=1,
            revised_thought="Revised",
        )

        assert result["success"] is True
        assert result["revision_count"] == 1

    async def test_delete_thought(self, server):
        """Test the delete_thought tool."""
        tools = server._tool_manager._tools

        chain_result = await tools["create_thought_chain"].fn(topic="Test")
        chain_id = chain_result["chain_id"]
        await tools["add_thought"].fn(chain_id=chain_id, thought="First")
        await tools["add_thought"].fn(chain_id=chain_id, thought="Second")

        result = await tools["delete_thought"].fn(
            chain_id=chain_id,
            step_number=1,
        )

        assert result["success"] is True
        assert result["new_total_steps"] == 1

    async def test_get_chain(self, server):
        """Test the get_chain tool."""
        tools = server._tool_manager._tools

        chain_result = await tools["create_thought_chain"].fn(
            topic="Test Topic",
            context="Test Context",
        )
        chain_id = chain_result["chain_id"]
        await tools["add_thought"].fn(chain_id=chain_id, thought="Test thought")

        result = await tools["get_chain"].fn(chain_id=chain_id)

        assert result["chain_id"] == chain_id
        assert len(result["thoughts"]) == 1
        assert result["metadata"]["topic"] == "Test Topic"
        assert result["metadata"]["context"] == "Test Context"

    async def test_get_chain_without_metadata(self, server):
        """Test get_chain without metadata."""
        tools = server._tool_manager._tools

        chain_result = await tools["create_thought_chain"].fn(topic="Test")
        chain_id = chain_result["chain_id"]

        result = await tools["get_chain"].fn(
            chain_id=chain_id,
            include_metadata=False,
        )

        assert "metadata" not in result
        assert "thoughts" in result

    async def test_summarize_chain(self, server):
        """Test the summarize_chain tool."""
        tools = server._tool_manager._tools

        chain_result = await tools["create_thought_chain"].fn(topic="Test Topic")
        chain_id = chain_result["chain_id"]
        await tools["add_thought"].fn(chain_id=chain_id, thought="First")
        await tools["add_thought"].fn(chain_id=chain_id, thought="Second")
        await tools["add_thought"].fn(chain_id=chain_id, thought="Conclusion")

        result = await tools["summarize_chain"].fn(chain_id=chain_id)

        assert result["topic"] == "Test Topic"
        assert result["step_count"] == 3
        assert len(result["key_points"]) == 3
        assert result["conclusion"] == "Conclusion"

    async def test_branch_chain(self, server):
        """Test the branch_chain tool."""
        tools = server._tool_manager._tools

        chain_result = await tools["create_thought_chain"].fn(topic="Original")
        chain_id = chain_result["chain_id"]
        await tools["add_thought"].fn(chain_id=chain_id, thought="Step 1")
        await tools["add_thought"].fn(chain_id=chain_id, thought="Step 2")

        result = await tools["branch_chain"].fn(
            chain_id=chain_id,
            branch_from_step=1,
            branch_name="Alternative",
        )

        assert "branch_chain_id" in result
        assert result["parent_chain_id"] == chain_id
        assert result["branched_from_step"] == 1
        assert result["topic"] == "Alternative"

    async def test_add_hypothesis(self, server):
        """Test the add_hypothesis tool."""
        tools = server._tool_manager._tools

        chain_result = await tools["create_thought_chain"].fn(topic="Test")
        chain_id = chain_result["chain_id"]
        await tools["add_thought"].fn(chain_id=chain_id, thought="Step 1")

        result = await tools["add_hypothesis"].fn(
            chain_id=chain_id,
            hypothesis="Test hypothesis",
            based_on_steps=[1],
        )

        assert "hypothesis_id" in result
        assert result["status"] == "pending"
        assert result["based_on_steps"] == [1]

    async def test_verify_hypothesis(self, server):
        """Test the verify_hypothesis tool."""
        tools = server._tool_manager._tools

        chain_result = await tools["create_thought_chain"].fn(topic="Test")
        chain_id = chain_result["chain_id"]
        hyp_result = await tools["add_hypothesis"].fn(
            chain_id=chain_id,
            hypothesis="Test hypothesis",
        )
        hypothesis_id = hyp_result["hypothesis_id"]

        result = await tools["verify_hypothesis"].fn(
            chain_id=chain_id,
            hypothesis_id=hypothesis_id,
            verified=True,
            evidence="Supporting evidence",
        )

        assert result["status"] == "verified"
        assert result["evidence"] == "Supporting evidence"

    async def test_reject_hypothesis(self, server):
        """Test rejecting a hypothesis."""
        tools = server._tool_manager._tools

        chain_result = await tools["create_thought_chain"].fn(topic="Test")
        chain_id = chain_result["chain_id"]
        hyp_result = await tools["add_hypothesis"].fn(
            chain_id=chain_id,
            hypothesis="Test hypothesis",
        )
        hypothesis_id = hyp_result["hypothesis_id"]

        result = await tools["verify_hypothesis"].fn(
            chain_id=chain_id,
            hypothesis_id=hypothesis_id,
            verified=False,
            evidence="Contradicting evidence",
        )

        assert result["status"] == "rejected"
        assert result["evidence"] == "Contradicting evidence"

    async def test_list_chains(self, server):
        """Test the list_chains tool."""
        tools = server._tool_manager._tools

        await tools["create_thought_chain"].fn(topic="Chain 1")
        await tools["create_thought_chain"].fn(topic="Chain 2")

        result = await tools["list_chains"].fn()

        assert len(result["chains"]) == 2
        assert result["limit"] == 10
        assert result["offset"] == 0

    async def test_list_chains_with_pagination(self, server):
        """Test list_chains with pagination."""
        tools = server._tool_manager._tools

        for i in range(5):
            await tools["create_thought_chain"].fn(topic=f"Chain {i}")

        result = await tools["list_chains"].fn(limit=2, offset=2)

        assert len(result["chains"]) == 2
        assert result["limit"] == 2
        assert result["offset"] == 2


class TestServerConfiguration:
    """Tests for server configuration."""

    def test_create_server_with_defaults(self):
        """Test creating a server with default configuration."""
        server = create_server()

        assert server.name == "Sequential Thinking Server"
        assert server._tool_manager is not None

    def test_create_server_with_custom_name(self):
        """Test creating a server with a custom name."""
        server = create_server(name="Custom Server")

        assert server.name == "Custom Server"

    def test_create_server_with_custom_store(self):
        """Test creating a server with a custom store."""
        store = InMemoryThoughtChainStore()
        server = create_server(store=store)

        assert server is not None

    def test_server_has_all_tools(self):
        """Test that the server has all expected tools."""
        server = create_server()
        tools = server._tool_manager._tools

        expected_tools = [
            "create_thought_chain",
            "add_thought",
            "revise_thought",
            "delete_thought",
            "get_chain",
            "summarize_chain",
            "branch_chain",
            "add_hypothesis",
            "verify_hypothesis",
            "list_chains",
        ]

        for tool_name in expected_tools:
            assert tool_name in tools, f"Missing tool: {tool_name}"
