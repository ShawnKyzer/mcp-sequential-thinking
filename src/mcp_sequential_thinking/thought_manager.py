"""Thought Manager - Core business logic for sequential thinking.

This module implements the ThoughtManager class which orchestrates
all operations on thought chains. It follows the Single Responsibility
Principle by focusing solely on thought chain management logic.
"""

import logging
from uuid import UUID

from mcp_sequential_thinking.models import (
    ChainListItem,
    ChainSummary,
    Hypothesis,
    HypothesisStatus,
    Thought,
    ThoughtChain,
    ThoughtChainMetadata,
)
from mcp_sequential_thinking.store.base import ThoughtChainStore

logger = logging.getLogger(__name__)


class ChainNotFoundError(Exception):
    """Raised when a thought chain is not found."""

    def __init__(self, chain_id: UUID) -> None:
        self.chain_id = chain_id
        super().__init__(f"Thought chain not found: {chain_id}")


class ThoughtNotFoundError(Exception):
    """Raised when a thought is not found in a chain."""

    def __init__(self, chain_id: UUID, step_number: int) -> None:
        self.chain_id = chain_id
        self.step_number = step_number
        super().__init__(f"Thought not found: step {step_number} in chain {chain_id}")


class HypothesisNotFoundError(Exception):
    """Raised when a hypothesis is not found in a chain."""

    def __init__(self, chain_id: UUID, hypothesis_id: UUID) -> None:
        self.chain_id = chain_id
        self.hypothesis_id = hypothesis_id
        super().__init__(f"Hypothesis not found: {hypothesis_id} in chain {chain_id}")


class ThoughtManager:
    """Manages thought chains and their operations.

    This class follows the Open/Closed Principle (OCP) - it's open for
    extension through the store interface but closed for modification.
    The store can be swapped without changing this class.
    """

    def __init__(self, store: ThoughtChainStore) -> None:
        """Initialize the ThoughtManager with a storage backend.

        Args:
            store: The storage backend for persisting thought chains.
        """
        self._store = store

    async def create_chain(
        self,
        topic: str,
        context: str | None = None,
    ) -> ThoughtChain:
        """Create a new thought chain.

        Args:
            topic: The main topic or problem to analyze.
            context: Optional additional context.

        Returns:
            The newly created thought chain.
        """
        logger.info("Creating new thought chain", extra={"topic": topic})
        metadata = ThoughtChainMetadata(topic=topic, context=context)
        chain = ThoughtChain(metadata=metadata)
        await self._store.save(chain)
        logger.debug("Created thought chain", extra={"chain_id": str(chain.id)})
        return chain

    async def get_chain(self, chain_id: UUID) -> ThoughtChain:
        """Retrieve a thought chain by ID.

        Args:
            chain_id: The chain identifier.

        Returns:
            The thought chain.

        Raises:
            ChainNotFoundError: If the chain doesn't exist.
        """
        chain = await self._store.get(chain_id)
        if chain is None:
            logger.warning("Chain not found", extra={"chain_id": str(chain_id)})
            raise ChainNotFoundError(chain_id)
        return chain

    async def add_thought(
        self,
        chain_id: UUID,
        thought_content: str,
        step_number: int | None = None,
    ) -> ThoughtChain:
        """Add a thought to an existing chain.

        Args:
            chain_id: The chain to add the thought to.
            thought_content: The content of the thought.
            step_number: Optional step number. If not provided,
                        appends to the end of the chain.

        Returns:
            The updated thought chain.

        Raises:
            ChainNotFoundError: If the chain doesn't exist.
        """
        chain = await self.get_chain(chain_id)

        if step_number is None:
            step_number = chain.total_steps + 1

        logger.debug(
            "Adding thought to chain",
            extra={
                "chain_id": str(chain_id),
                "step_number": step_number,
            },
        )

        thought = Thought(step_number=step_number, content=thought_content)

        updated_thoughts = [*chain.thoughts, thought]
        updated_thoughts.sort(key=lambda t: t.step_number)

        updated_chain = chain.model_copy(update={"thoughts": updated_thoughts})
        await self._store.save(updated_chain)
        return updated_chain

    async def revise_thought(
        self,
        chain_id: UUID,
        step_number: int,
        revised_content: str,
    ) -> ThoughtChain:
        """Revise an existing thought in a chain.

        Args:
            chain_id: The chain containing the thought.
            step_number: The step number of the thought to revise.
            revised_content: The new content for the thought.

        Returns:
            The updated thought chain.

        Raises:
            ChainNotFoundError: If the chain doesn't exist.
            ThoughtNotFoundError: If the thought doesn't exist.
        """
        chain = await self.get_chain(chain_id)
        thought = chain.get_thought_by_step(step_number)

        if thought is None:
            raise ThoughtNotFoundError(chain_id, step_number)

        revised_thought = thought.revise(revised_content)

        updated_thoughts = [
            revised_thought if t.step_number == step_number else t for t in chain.thoughts
        ]

        updated_chain = chain.model_copy(update={"thoughts": updated_thoughts})
        await self._store.save(updated_chain)
        return updated_chain

    async def delete_thought(
        self,
        chain_id: UUID,
        step_number: int,
        renumber: bool = True,
    ) -> ThoughtChain:
        """Delete a thought from a chain.

        Args:
            chain_id: The chain containing the thought.
            step_number: The step number of the thought to delete.
            renumber: Whether to renumber subsequent thoughts.

        Returns:
            The updated thought chain.

        Raises:
            ChainNotFoundError: If the chain doesn't exist.
            ThoughtNotFoundError: If the thought doesn't exist.
        """
        chain = await self.get_chain(chain_id)
        thought = chain.get_thought_by_step(step_number)

        if thought is None:
            raise ThoughtNotFoundError(chain_id, step_number)

        remaining_thoughts = [t for t in chain.thoughts if t.step_number != step_number]

        if renumber:
            renumbered_thoughts = []
            for i, t in enumerate(remaining_thoughts, start=1):
                if t.step_number != i:
                    renumbered_thoughts.append(t.model_copy(update={"step_number": i}))
                else:
                    renumbered_thoughts.append(t)
            remaining_thoughts = renumbered_thoughts

        updated_chain = chain.model_copy(update={"thoughts": remaining_thoughts})
        await self._store.save(updated_chain)
        return updated_chain

    async def branch_chain(
        self,
        chain_id: UUID,
        branch_from_step: int,
        branch_name: str | None = None,
    ) -> ThoughtChain:
        """Create a branch from an existing chain.

        Args:
            chain_id: The chain to branch from.
            branch_from_step: The step number to branch from.
            branch_name: Optional name for the branch topic.

        Returns:
            The new branched chain.

        Raises:
            ChainNotFoundError: If the chain doesn't exist.
            ThoughtNotFoundError: If the branch step doesn't exist.
        """
        parent_chain = await self.get_chain(chain_id)

        if branch_from_step > 0:
            thought = parent_chain.get_thought_by_step(branch_from_step)
            if thought is None:
                raise ThoughtNotFoundError(chain_id, branch_from_step)

        copied_thoughts = [
            t.model_copy() for t in parent_chain.thoughts if t.step_number <= branch_from_step
        ]

        topic = branch_name or f"{parent_chain.topic} (Branch from step {branch_from_step})"
        metadata = ThoughtChainMetadata(
            topic=topic,
            context=parent_chain.metadata.context,
            parent_chain_id=parent_chain.id,
            branched_from_step=branch_from_step,
        )

        branch_chain = ThoughtChain(
            metadata=metadata,
            thoughts=copied_thoughts,
        )

        updated_parent_metadata = parent_chain.metadata.model_copy(
            update={"branches": [*parent_chain.metadata.branches, branch_chain.id]}
        )
        updated_parent = parent_chain.model_copy(update={"metadata": updated_parent_metadata})

        await self._store.save(updated_parent)
        await self._store.save(branch_chain)

        return branch_chain

    async def add_hypothesis(
        self,
        chain_id: UUID,
        hypothesis_content: str,
        based_on_steps: list[int] | None = None,
    ) -> Hypothesis:
        """Add a hypothesis to a chain.

        Args:
            chain_id: The chain to add the hypothesis to.
            hypothesis_content: The hypothesis statement.
            based_on_steps: Optional list of step numbers this is based on.

        Returns:
            The created hypothesis.

        Raises:
            ChainNotFoundError: If the chain doesn't exist.
        """
        chain = await self.get_chain(chain_id)

        hypothesis = Hypothesis(
            content=hypothesis_content,
            based_on_steps=based_on_steps or [],
        )

        updated_chain = chain.model_copy(update={"hypotheses": [*chain.hypotheses, hypothesis]})
        await self._store.save(updated_chain)

        return hypothesis

    async def verify_hypothesis(
        self,
        chain_id: UUID,
        hypothesis_id: UUID,
        verified: bool,
        evidence: str | None = None,
    ) -> Hypothesis:
        """Verify or reject a hypothesis.

        Args:
            chain_id: The chain containing the hypothesis.
            hypothesis_id: The hypothesis to verify.
            verified: True to verify, False to reject.
            evidence: Optional evidence for the decision.

        Returns:
            The updated hypothesis.

        Raises:
            ChainNotFoundError: If the chain doesn't exist.
            HypothesisNotFoundError: If the hypothesis doesn't exist.
        """
        chain = await self.get_chain(chain_id)
        hypothesis = chain.get_hypothesis_by_id(hypothesis_id)

        if hypothesis is None:
            raise HypothesisNotFoundError(chain_id, hypothesis_id)

        if verified:
            updated_hypothesis = hypothesis.verify(evidence)
        else:
            updated_hypothesis = hypothesis.reject(evidence)

        updated_hypotheses = [
            updated_hypothesis if h.id == hypothesis_id else h for h in chain.hypotheses
        ]

        updated_chain = chain.model_copy(update={"hypotheses": updated_hypotheses})
        await self._store.save(updated_chain)

        return updated_hypothesis

    async def summarize_chain(self, chain_id: UUID) -> ChainSummary:
        """Generate a summary of a thought chain.

        Args:
            chain_id: The chain to summarize.

        Returns:
            A summary of the chain.

        Raises:
            ChainNotFoundError: If the chain doesn't exist.
        """
        chain = await self.get_chain(chain_id)

        key_points = [t.content for t in chain.thoughts]

        conclusion = None
        if chain.thoughts:
            conclusion = chain.thoughts[-1].content

        verified_count = sum(1 for h in chain.hypotheses if h.status == HypothesisStatus.VERIFIED)

        return ChainSummary(
            chain_id=chain.id,
            topic=chain.topic,
            step_count=chain.total_steps,
            key_points=key_points,
            conclusion=conclusion,
            hypothesis_count=len(chain.hypotheses),
            verified_hypotheses=verified_count,
        )

    async def list_chains(
        self,
        limit: int = 10,
        offset: int = 0,
    ) -> list[ChainListItem]:
        """List all thought chains.

        Args:
            limit: Maximum number of chains to return.
            offset: Number of chains to skip.

        Returns:
            List of chain summary items.
        """
        return await self._store.list_chains(limit=limit, offset=offset)

    async def delete_chain(self, chain_id: UUID) -> bool:
        """Delete a thought chain.

        Args:
            chain_id: The chain to delete.

        Returns:
            True if deleted, False if not found.
        """
        return await self._store.delete(chain_id)
