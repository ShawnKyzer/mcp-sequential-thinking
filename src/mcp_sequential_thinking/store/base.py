"""Abstract base class for thought chain storage.

This module defines the interface for thought chain persistence,
following the Dependency Inversion Principle (DIP) - high-level
modules depend on abstractions, not concrete implementations.
"""

from abc import ABC, abstractmethod
from typing import Optional
from uuid import UUID

from mcp_sequential_thinking.models import ThoughtChain, ChainListItem


class ThoughtChainStore(ABC):
    """Abstract interface for thought chain storage.

    This interface follows the Interface Segregation Principle (ISP)
    by providing focused methods for chain operations. Implementations
    can be in-memory, file-based, or database-backed.
    """

    @abstractmethod
    async def save(self, chain: ThoughtChain) -> None:
        """Save or update a thought chain.

        Args:
            chain: The thought chain to save.
        """
        pass

    @abstractmethod
    async def get(self, chain_id: UUID) -> Optional[ThoughtChain]:
        """Retrieve a thought chain by ID.

        Args:
            chain_id: The unique identifier of the chain.

        Returns:
            The thought chain if found, None otherwise.
        """
        pass

    @abstractmethod
    async def delete(self, chain_id: UUID) -> bool:
        """Delete a thought chain.

        Args:
            chain_id: The unique identifier of the chain to delete.

        Returns:
            True if the chain was deleted, False if not found.
        """
        pass

    @abstractmethod
    async def list_chains(
        self,
        limit: int = 10,
        offset: int = 0,
    ) -> list[ChainListItem]:
        """List thought chains with pagination.

        Args:
            limit: Maximum number of chains to return.
            offset: Number of chains to skip.

        Returns:
            List of chain summary items.
        """
        pass

    @abstractmethod
    async def exists(self, chain_id: UUID) -> bool:
        """Check if a thought chain exists.

        Args:
            chain_id: The unique identifier of the chain.

        Returns:
            True if the chain exists, False otherwise.
        """
        pass

    @abstractmethod
    async def count(self) -> int:
        """Get the total number of stored chains.

        Returns:
            The count of stored chains.
        """
        pass
