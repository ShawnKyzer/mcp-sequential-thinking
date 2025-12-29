"""Unit tests for the ThoughtManager."""

from uuid import uuid4

import pytest

from mcp_sequential_thinking.models import HypothesisStatus
from mcp_sequential_thinking.store import InMemoryThoughtChainStore
from mcp_sequential_thinking.thought_manager import (
    ChainNotFoundError,
    HypothesisNotFoundError,
    ThoughtManager,
    ThoughtNotFoundError,
)


class TestThoughtManager:
    """Tests for the ThoughtManager class."""

    @pytest.fixture
    def store(self):
        """Create a fresh store for each test."""
        return InMemoryThoughtChainStore()

    @pytest.fixture
    def manager(self, store):
        """Create a ThoughtManager with a fresh store."""
        return ThoughtManager(store)

    async def test_create_chain(self, manager):
        """Test creating a new thought chain."""
        chain = await manager.create_chain(
            topic="Test Topic",
            context="Test Context",
        )

        assert chain.topic == "Test Topic"
        assert chain.metadata.context == "Test Context"
        assert chain.total_steps == 0

    async def test_get_chain(self, manager):
        """Test retrieving a chain."""
        created = await manager.create_chain(topic="Test")
        retrieved = await manager.get_chain(created.id)

        assert retrieved.id == created.id
        assert retrieved.topic == created.topic

    async def test_get_chain_not_found(self, manager):
        """Test that getting a nonexistent chain raises an error."""
        with pytest.raises(ChainNotFoundError):
            await manager.get_chain(uuid4())

    async def test_add_thought(self, manager):
        """Test adding a thought to a chain."""
        chain = await manager.create_chain(topic="Test")
        updated = await manager.add_thought(
            chain_id=chain.id,
            thought_content="First thought",
        )

        assert updated.total_steps == 1
        assert updated.thoughts[0].content == "First thought"
        assert updated.thoughts[0].step_number == 1

    async def test_add_thought_auto_step_number(self, manager):
        """Test that step numbers are auto-assigned."""
        chain = await manager.create_chain(topic="Test")

        await manager.add_thought(chain.id, "First")
        await manager.add_thought(chain.id, "Second")
        updated = await manager.add_thought(chain.id, "Third")

        assert updated.total_steps == 3
        assert updated.thoughts[0].step_number == 1
        assert updated.thoughts[1].step_number == 2
        assert updated.thoughts[2].step_number == 3

    async def test_add_thought_with_explicit_step_number(self, manager):
        """Test adding a thought with an explicit step number."""
        chain = await manager.create_chain(topic="Test")
        updated = await manager.add_thought(
            chain_id=chain.id,
            thought_content="Step 5",
            step_number=5,
        )

        assert updated.thoughts[0].step_number == 5

    async def test_add_thought_chain_not_found(self, manager):
        """Test adding a thought to a nonexistent chain."""
        with pytest.raises(ChainNotFoundError):
            await manager.add_thought(uuid4(), "Thought")

    async def test_revise_thought(self, manager):
        """Test revising a thought."""
        chain = await manager.create_chain(topic="Test")
        await manager.add_thought(chain.id, "Original")

        updated = await manager.revise_thought(
            chain_id=chain.id,
            step_number=1,
            revised_content="Revised",
        )

        thought = updated.get_thought_by_step(1)
        assert thought.content == "Revised"
        assert thought.revision_count == 1
        assert thought.revision_history[0].content == "Original"

    async def test_revise_thought_not_found(self, manager):
        """Test revising a nonexistent thought."""
        chain = await manager.create_chain(topic="Test")

        with pytest.raises(ThoughtNotFoundError):
            await manager.revise_thought(chain.id, 1, "Revised")

    async def test_delete_thought(self, manager):
        """Test deleting a thought."""
        chain = await manager.create_chain(topic="Test")
        await manager.add_thought(chain.id, "First")
        await manager.add_thought(chain.id, "Second")
        await manager.add_thought(chain.id, "Third")

        updated = await manager.delete_thought(chain.id, 2)

        assert updated.total_steps == 2
        assert updated.thoughts[0].content == "First"
        assert updated.thoughts[1].content == "Third"

    async def test_delete_thought_with_renumber(self, manager):
        """Test that deleting renumbers subsequent thoughts."""
        chain = await manager.create_chain(topic="Test")
        await manager.add_thought(chain.id, "First")
        await manager.add_thought(chain.id, "Second")
        await manager.add_thought(chain.id, "Third")

        updated = await manager.delete_thought(chain.id, 1, renumber=True)

        assert updated.thoughts[0].step_number == 1
        assert updated.thoughts[0].content == "Second"
        assert updated.thoughts[1].step_number == 2
        assert updated.thoughts[1].content == "Third"

    async def test_delete_thought_without_renumber(self, manager):
        """Test deleting without renumbering."""
        chain = await manager.create_chain(topic="Test")
        await manager.add_thought(chain.id, "First")
        await manager.add_thought(chain.id, "Second")

        updated = await manager.delete_thought(chain.id, 1, renumber=False)

        assert updated.thoughts[0].step_number == 2

    async def test_delete_thought_not_found(self, manager):
        """Test deleting a nonexistent thought."""
        chain = await manager.create_chain(topic="Test")

        with pytest.raises(ThoughtNotFoundError):
            await manager.delete_thought(chain.id, 1)

    async def test_branch_chain(self, manager):
        """Test branching a chain."""
        chain = await manager.create_chain(topic="Original")
        await manager.add_thought(chain.id, "Step 1")
        await manager.add_thought(chain.id, "Step 2")
        await manager.add_thought(chain.id, "Step 3")

        branch = await manager.branch_chain(
            chain_id=chain.id,
            branch_from_step=2,
            branch_name="Alternative Path",
        )

        assert branch.topic == "Alternative Path"
        assert branch.total_steps == 2
        assert branch.metadata.parent_chain_id == chain.id
        assert branch.metadata.branched_from_step == 2

        original = await manager.get_chain(chain.id)
        assert branch.id in original.metadata.branches

    async def test_branch_chain_default_name(self, manager):
        """Test branching with default name."""
        chain = await manager.create_chain(topic="Original")
        await manager.add_thought(chain.id, "Step 1")

        branch = await manager.branch_chain(chain.id, 1)

        assert "Branch from step 1" in branch.topic

    async def test_branch_chain_invalid_step(self, manager):
        """Test branching from an invalid step."""
        chain = await manager.create_chain(topic="Test")
        await manager.add_thought(chain.id, "Step 1")

        with pytest.raises(ThoughtNotFoundError):
            await manager.branch_chain(chain.id, 5)

    async def test_add_hypothesis(self, manager):
        """Test adding a hypothesis."""
        chain = await manager.create_chain(topic="Test")
        await manager.add_thought(chain.id, "Step 1")

        hypothesis = await manager.add_hypothesis(
            chain_id=chain.id,
            hypothesis_content="Test hypothesis",
            based_on_steps=[1],
        )

        assert hypothesis.content == "Test hypothesis"
        assert hypothesis.status == HypothesisStatus.PENDING
        assert hypothesis.based_on_steps == [1]

    async def test_verify_hypothesis(self, manager):
        """Test verifying a hypothesis."""
        chain = await manager.create_chain(topic="Test")
        hypothesis = await manager.add_hypothesis(chain.id, "Test hypothesis")

        verified = await manager.verify_hypothesis(
            chain_id=chain.id,
            hypothesis_id=hypothesis.id,
            verified=True,
            evidence="Supporting evidence",
        )

        assert verified.status == HypothesisStatus.VERIFIED
        assert verified.evidence == "Supporting evidence"

    async def test_reject_hypothesis(self, manager):
        """Test rejecting a hypothesis."""
        chain = await manager.create_chain(topic="Test")
        hypothesis = await manager.add_hypothesis(chain.id, "Test hypothesis")

        rejected = await manager.verify_hypothesis(
            chain_id=chain.id,
            hypothesis_id=hypothesis.id,
            verified=False,
            evidence="Contradicting evidence",
        )

        assert rejected.status == HypothesisStatus.REJECTED
        assert rejected.evidence == "Contradicting evidence"

    async def test_verify_hypothesis_not_found(self, manager):
        """Test verifying a nonexistent hypothesis."""
        chain = await manager.create_chain(topic="Test")

        with pytest.raises(HypothesisNotFoundError):
            await manager.verify_hypothesis(chain.id, uuid4(), True)

    async def test_summarize_chain(self, manager):
        """Test summarizing a chain."""
        chain = await manager.create_chain(topic="Test Topic")
        await manager.add_thought(chain.id, "First thought")
        await manager.add_thought(chain.id, "Second thought")
        await manager.add_thought(chain.id, "Conclusion")

        hypothesis = await manager.add_hypothesis(chain.id, "Hypothesis 1")
        await manager.verify_hypothesis(chain.id, hypothesis.id, True)
        await manager.add_hypothesis(chain.id, "Hypothesis 2")

        summary = await manager.summarize_chain(chain.id)

        assert summary.topic == "Test Topic"
        assert summary.step_count == 3
        assert len(summary.key_points) == 3
        assert summary.conclusion == "Conclusion"
        assert summary.hypothesis_count == 2
        assert summary.verified_hypotheses == 1

    async def test_list_chains(self, manager):
        """Test listing chains."""
        await manager.create_chain(topic="Chain 1")
        await manager.create_chain(topic="Chain 2")
        await manager.create_chain(topic="Chain 3")

        chains = await manager.list_chains()

        assert len(chains) == 3

    async def test_list_chains_with_pagination(self, manager):
        """Test listing chains with pagination."""
        for i in range(5):
            await manager.create_chain(topic=f"Chain {i}")

        first_page = await manager.list_chains(limit=2, offset=0)
        second_page = await manager.list_chains(limit=2, offset=2)

        assert len(first_page) == 2
        assert len(second_page) == 2

    async def test_delete_chain(self, manager, store):
        """Test deleting a chain."""
        chain = await manager.create_chain(topic="Test")
        assert await store.exists(chain.id)

        deleted = await manager.delete_chain(chain.id)

        assert deleted is True
        assert not await store.exists(chain.id)

    async def test_delete_chain_not_found(self, manager):
        """Test deleting a nonexistent chain."""
        deleted = await manager.delete_chain(uuid4())
        assert deleted is False
