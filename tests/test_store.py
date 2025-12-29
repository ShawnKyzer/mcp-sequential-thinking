"""Unit tests for the storage layer."""

from uuid import uuid4

import pytest

from mcp_sequential_thinking.models import (
    Thought,
    ThoughtChain,
    ThoughtChainMetadata,
)
from mcp_sequential_thinking.store import InMemoryThoughtChainStore


class TestInMemoryThoughtChainStore:
    """Tests for the InMemoryThoughtChainStore."""

    @pytest.fixture
    def store(self):
        """Create a fresh store for each test."""
        return InMemoryThoughtChainStore()

    @pytest.fixture
    def sample_chain(self):
        """Create a sample thought chain."""
        metadata = ThoughtChainMetadata(topic="Test Topic")
        return ThoughtChain(metadata=metadata)

    async def test_save_and_get_chain(self, store, sample_chain):
        """Test saving and retrieving a chain."""
        await store.save(sample_chain)
        retrieved = await store.get(sample_chain.id)

        assert retrieved is not None
        assert retrieved.id == sample_chain.id
        assert retrieved.topic == sample_chain.topic

    async def test_get_nonexistent_chain(self, store):
        """Test retrieving a chain that doesn't exist."""
        result = await store.get(uuid4())
        assert result is None

    async def test_delete_chain(self, store, sample_chain):
        """Test deleting a chain."""
        await store.save(sample_chain)
        assert await store.exists(sample_chain.id)

        deleted = await store.delete(sample_chain.id)
        assert deleted is True
        assert not await store.exists(sample_chain.id)

    async def test_delete_nonexistent_chain(self, store):
        """Test deleting a chain that doesn't exist."""
        deleted = await store.delete(uuid4())
        assert deleted is False

    async def test_exists(self, store, sample_chain):
        """Test checking if a chain exists."""
        assert not await store.exists(sample_chain.id)

        await store.save(sample_chain)
        assert await store.exists(sample_chain.id)

    async def test_count(self, store):
        """Test counting chains."""
        assert await store.count() == 0

        for i in range(3):
            metadata = ThoughtChainMetadata(topic=f"Topic {i}")
            chain = ThoughtChain(metadata=metadata)
            await store.save(chain)

        assert await store.count() == 3

    async def test_list_chains_empty(self, store):
        """Test listing chains when store is empty."""
        chains = await store.list_chains()
        assert chains == []

    async def test_list_chains_with_pagination(self, store):
        """Test listing chains with pagination."""
        for i in range(5):
            metadata = ThoughtChainMetadata(topic=f"Topic {i}")
            chain = ThoughtChain(metadata=metadata)
            await store.save(chain)

        first_page = await store.list_chains(limit=2, offset=0)
        assert len(first_page) == 2

        second_page = await store.list_chains(limit=2, offset=2)
        assert len(second_page) == 2

        third_page = await store.list_chains(limit=2, offset=4)
        assert len(third_page) == 1

    async def test_list_chains_returns_correct_data(self, store, sample_chain):
        """Test that list_chains returns correct chain data."""
        thoughts = [Thought(step_number=1, content="Test thought")]
        chain_with_thoughts = sample_chain.model_copy(update={"thoughts": thoughts})
        await store.save(chain_with_thoughts)

        chains = await store.list_chains()
        assert len(chains) == 1
        assert chains[0].chain_id == sample_chain.id
        assert chains[0].topic == sample_chain.topic
        assert chains[0].step_count == 1

    async def test_save_updates_updated_at(self, store, sample_chain):
        """Test that saving updates the updated_at timestamp."""
        await store.save(sample_chain)
        first_save = await store.get(sample_chain.id)
        first_updated_at = first_save.metadata.updated_at

        await store.save(sample_chain)
        second_save = await store.get(sample_chain.id)
        second_updated_at = second_save.metadata.updated_at

        assert second_updated_at >= first_updated_at

    async def test_clear(self, store):
        """Test clearing all chains."""
        for i in range(3):
            metadata = ThoughtChainMetadata(topic=f"Topic {i}")
            chain = ThoughtChain(metadata=metadata)
            await store.save(chain)

        assert await store.count() == 3

        store.clear()
        assert await store.count() == 0
