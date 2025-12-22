"""In-memory implementation of thought chain storage.

This module provides a simple in-memory store for development
and testing purposes. It implements the ThoughtChainStore interface.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from mcp_sequential_thinking.models import ThoughtChain, ChainListItem
from mcp_sequential_thinking.store.base import ThoughtChainStore


class InMemoryThoughtChainStore(ThoughtChainStore):
    """In-memory implementation of ThoughtChainStore.

    Stores thought chains in a dictionary. Suitable for development,
    testing, and single-session use cases. Data is lost when the
    process terminates.
    """

    def __init__(self) -> None:
        """Initialize an empty in-memory store."""
        self._chains: dict[UUID, ThoughtChain] = {}

    async def save(self, chain: ThoughtChain) -> None:
        """Save or update a thought chain.

        Args:
            chain: The thought chain to save.
        """
        updated_chain = chain.model_copy(
            update={
                "metadata": chain.metadata.model_copy(
                    update={"updated_at": datetime.utcnow()}
                )
            }
        )
        self._chains[chain.id] = updated_chain

    async def get(self, chain_id: UUID) -> Optional[ThoughtChain]:
        """Retrieve a thought chain by ID.

        Args:
            chain_id: The unique identifier of the chain.

        Returns:
            The thought chain if found, None otherwise.
        """
        return self._chains.get(chain_id)

    async def delete(self, chain_id: UUID) -> bool:
        """Delete a thought chain.

        Args:
            chain_id: The unique identifier of the chain to delete.

        Returns:
            True if the chain was deleted, False if not found.
        """
        if chain_id in self._chains:
            del self._chains[chain_id]
            return True
        return False

    async def list_chains(
        self,
        limit: int = 10,
        offset: int = 0,
    ) -> list[ChainListItem]:
        """List thought chains with pagination.

        Chains are returned in reverse chronological order (newest first).

        Args:
            limit: Maximum number of chains to return.
            offset: Number of chains to skip.

        Returns:
            List of chain summary items.
        """
        sorted_chains = sorted(
            self._chains.values(),
            key=lambda c: c.metadata.created_at,
            reverse=True,
        )

        paginated = sorted_chains[offset : offset + limit]

        return [
            ChainListItem(
                chain_id=chain.id,
                topic=chain.metadata.topic,
                step_count=len(chain.thoughts),
                created_at=chain.metadata.created_at,
                updated_at=chain.metadata.updated_at,
            )
            for chain in paginated
        ]

    async def exists(self, chain_id: UUID) -> bool:
        """Check if a thought chain exists.

        Args:
            chain_id: The unique identifier of the chain.

        Returns:
            True if the chain exists, False otherwise.
        """
        return chain_id in self._chains

    async def count(self) -> int:
        """Get the total number of stored chains.

        Returns:
            The count of stored chains.
        """
        return len(self._chains)

    def clear(self) -> None:
        """Clear all stored chains.

        Useful for testing purposes.
        """
        self._chains.clear()
