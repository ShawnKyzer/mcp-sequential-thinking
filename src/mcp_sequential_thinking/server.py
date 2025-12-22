"""FastMCP Server for Sequential Thinking.

This module implements the MCP server that exposes sequential thinking
tools to AI clients. It uses FastMCP for the server framework and
follows the Dependency Injection pattern for flexibility.
"""

from typing import Optional
from uuid import UUID

from fastmcp import FastMCP
from fastmcp.exceptions import ToolError

from mcp_sequential_thinking.models import (
    ChainListItem,
    ChainSummary,
    Hypothesis,
    ThoughtChain,
)
from mcp_sequential_thinking.store import InMemoryThoughtChainStore, ThoughtChainStore
from mcp_sequential_thinking.thought_manager import (
    ChainNotFoundError,
    HypothesisNotFoundError,
    ThoughtManager,
    ThoughtNotFoundError,
)


def create_server(
    name: str = "Sequential Thinking Server",
    store: Optional[ThoughtChainStore] = None,
) -> FastMCP:
    """Create and configure the FastMCP server.

    This factory function follows the Dependency Injection pattern,
    allowing different storage backends to be provided.

    Args:
        name: The server name.
        store: Optional storage backend. Defaults to in-memory store.

    Returns:
        Configured FastMCP server instance.
    """
    if store is None:
        store = InMemoryThoughtChainStore()

    manager = ThoughtManager(store)

    mcp = FastMCP(
        name=name,
        instructions="""
        This server provides structured sequential thinking capabilities.
        
        Use these tools to:
        - Break down complex problems into manageable steps
        - Build chains of reasoning with create_thought_chain and add_thought
        - Revise thoughts as understanding deepens with revise_thought
        - Explore alternative reasoning paths with branch_chain
        - Generate and verify hypotheses with add_hypothesis and verify_hypothesis
        - Get summaries of reasoning chains with summarize_chain
        
        Start by creating a thought chain with a topic, then add thoughts sequentially.
        """,
    )

    @mcp.tool(
        description="Create a new thought chain for sequential reasoning on a topic",
        annotations={"readOnlyHint": False},
    )
    async def create_thought_chain(
        topic: str,
        context: Optional[str] = None,
    ) -> dict:
        """Create a new thought chain.

        Args:
            topic: The main topic or problem to analyze.
            context: Optional additional context for the reasoning process.

        Returns:
            Dictionary with chain_id, topic, and created_at.
        """
        chain = await manager.create_chain(topic=topic, context=context)
        return {
            "chain_id": str(chain.id),
            "topic": chain.topic,
            "created_at": chain.metadata.created_at.isoformat(),
        }

    @mcp.tool(
        description="Add a thought to an existing thought chain",
        annotations={"readOnlyHint": False},
    )
    async def add_thought(
        chain_id: str,
        thought: str,
        step_number: Optional[int] = None,
    ) -> dict:
        """Add a thought to an existing chain.

        Args:
            chain_id: The ID of the chain to add the thought to.
            thought: The content of the thought.
            step_number: Optional step number. Auto-assigned if not provided.

        Returns:
            Dictionary with success status, total_steps, and last_thought.
        """
        try:
            chain_uuid = UUID(chain_id)
            updated_chain = await manager.add_thought(
                chain_id=chain_uuid,
                thought_content=thought,
                step_number=step_number,
            )
            last_thought = updated_chain.thoughts[-1] if updated_chain.thoughts else None
            return {
                "success": True,
                "total_steps": updated_chain.total_steps,
                "last_thought": {
                    "step_number": last_thought.step_number,
                    "content": last_thought.content,
                } if last_thought else None,
            }
        except ChainNotFoundError as e:
            raise ToolError(str(e))
        except ValueError:
            raise ToolError(f"Invalid chain_id format: {chain_id}")

    @mcp.tool(
        description="Revise an existing thought in a chain, preserving revision history",
        annotations={"readOnlyHint": False},
    )
    async def revise_thought(
        chain_id: str,
        step_number: int,
        revised_thought: str,
    ) -> dict:
        """Revise an existing thought.

        Args:
            chain_id: The ID of the chain containing the thought.
            step_number: The step number of the thought to revise.
            revised_thought: The new content for the thought.

        Returns:
            Dictionary with success status, step_number, and revision_count.
        """
        try:
            chain_uuid = UUID(chain_id)
            updated_chain = await manager.revise_thought(
                chain_id=chain_uuid,
                step_number=step_number,
                revised_content=revised_thought,
            )
            thought = updated_chain.get_thought_by_step(step_number)
            return {
                "success": True,
                "step_number": step_number,
                "revision_count": thought.revision_count if thought else 0,
            }
        except ChainNotFoundError as e:
            raise ToolError(str(e))
        except ThoughtNotFoundError as e:
            raise ToolError(str(e))
        except ValueError:
            raise ToolError(f"Invalid chain_id format: {chain_id}")

    @mcp.tool(
        description="Delete a thought from a chain, optionally renumbering subsequent thoughts",
        annotations={"readOnlyHint": False, "destructiveHint": True},
    )
    async def delete_thought(
        chain_id: str,
        step_number: int,
        renumber: bool = True,
    ) -> dict:
        """Delete a thought from a chain.

        Args:
            chain_id: The ID of the chain containing the thought.
            step_number: The step number of the thought to delete.
            renumber: Whether to renumber subsequent thoughts (default: True).

        Returns:
            Dictionary with success status and new_total_steps.
        """
        try:
            chain_uuid = UUID(chain_id)
            updated_chain = await manager.delete_thought(
                chain_id=chain_uuid,
                step_number=step_number,
                renumber=renumber,
            )
            return {
                "success": True,
                "new_total_steps": updated_chain.total_steps,
            }
        except ChainNotFoundError as e:
            raise ToolError(str(e))
        except ThoughtNotFoundError as e:
            raise ToolError(str(e))
        except ValueError:
            raise ToolError(f"Invalid chain_id format: {chain_id}")

    @mcp.tool(
        description="Retrieve a thought chain with all its thoughts and metadata",
        annotations={"readOnlyHint": True},
    )
    async def get_chain(
        chain_id: str,
        include_metadata: bool = True,
    ) -> dict:
        """Retrieve a thought chain.

        Args:
            chain_id: The ID of the chain to retrieve.
            include_metadata: Whether to include full metadata (default: True).

        Returns:
            Dictionary with chain data.
        """
        try:
            chain_uuid = UUID(chain_id)
            chain = await manager.get_chain(chain_uuid)

            thoughts = [
                {
                    "step_number": t.step_number,
                    "content": t.content,
                    "revision_count": t.revision_count,
                }
                for t in chain.thoughts
            ]

            result: dict = {
                "chain_id": str(chain.id),
                "thoughts": thoughts,
            }

            if include_metadata:
                result["metadata"] = {
                    "topic": chain.metadata.topic,
                    "context": chain.metadata.context,
                    "created_at": chain.metadata.created_at.isoformat(),
                    "updated_at": chain.metadata.updated_at.isoformat(),
                    "branches": [str(b) for b in chain.metadata.branches],
                    "parent_chain_id": str(chain.metadata.parent_chain_id) if chain.metadata.parent_chain_id else None,
                }

            return result
        except ChainNotFoundError as e:
            raise ToolError(str(e))
        except ValueError:
            raise ToolError(f"Invalid chain_id format: {chain_id}")

    @mcp.tool(
        description="Get a summary of a thought chain with key points and conclusion",
        annotations={"readOnlyHint": True},
    )
    async def summarize_chain(chain_id: str) -> dict:
        """Get a summary of a thought chain.

        Args:
            chain_id: The ID of the chain to summarize.

        Returns:
            Dictionary with topic, step_count, key_points, and conclusion.
        """
        try:
            chain_uuid = UUID(chain_id)
            summary = await manager.summarize_chain(chain_uuid)
            return {
                "topic": summary.topic,
                "step_count": summary.step_count,
                "key_points": summary.key_points,
                "conclusion": summary.conclusion,
                "hypothesis_count": summary.hypothesis_count,
                "verified_hypotheses": summary.verified_hypotheses,
            }
        except ChainNotFoundError as e:
            raise ToolError(str(e))
        except ValueError:
            raise ToolError(f"Invalid chain_id format: {chain_id}")

    @mcp.tool(
        description="Create a branch from an existing chain to explore alternative reasoning paths",
        annotations={"readOnlyHint": False},
    )
    async def branch_chain(
        chain_id: str,
        branch_from_step: int,
        branch_name: Optional[str] = None,
    ) -> dict:
        """Create a branch from an existing chain.

        Args:
            chain_id: The ID of the chain to branch from.
            branch_from_step: The step number to branch from.
            branch_name: Optional name for the branch.

        Returns:
            Dictionary with branch_chain_id, parent_chain_id, and branched_from_step.
        """
        try:
            chain_uuid = UUID(chain_id)
            branch = await manager.branch_chain(
                chain_id=chain_uuid,
                branch_from_step=branch_from_step,
                branch_name=branch_name,
            )
            return {
                "branch_chain_id": str(branch.id),
                "parent_chain_id": chain_id,
                "branched_from_step": branch_from_step,
                "topic": branch.topic,
            }
        except ChainNotFoundError as e:
            raise ToolError(str(e))
        except ThoughtNotFoundError as e:
            raise ToolError(str(e))
        except ValueError:
            raise ToolError(f"Invalid chain_id format: {chain_id}")

    @mcp.tool(
        description="Add a hypothesis to a chain based on the reasoning so far",
        annotations={"readOnlyHint": False},
    )
    async def add_hypothesis(
        chain_id: str,
        hypothesis: str,
        based_on_steps: Optional[list[int]] = None,
    ) -> dict:
        """Add a hypothesis to a chain.

        Args:
            chain_id: The ID of the chain to add the hypothesis to.
            hypothesis: The hypothesis statement.
            based_on_steps: Optional list of step numbers this hypothesis is based on.

        Returns:
            Dictionary with hypothesis_id and status.
        """
        try:
            chain_uuid = UUID(chain_id)
            hyp = await manager.add_hypothesis(
                chain_id=chain_uuid,
                hypothesis_content=hypothesis,
                based_on_steps=based_on_steps,
            )
            return {
                "hypothesis_id": str(hyp.id),
                "status": hyp.status.value,
                "based_on_steps": hyp.based_on_steps,
            }
        except ChainNotFoundError as e:
            raise ToolError(str(e))
        except ValueError:
            raise ToolError(f"Invalid chain_id format: {chain_id}")

    @mcp.tool(
        description="Verify or reject a hypothesis with optional evidence",
        annotations={"readOnlyHint": False},
    )
    async def verify_hypothesis(
        chain_id: str,
        hypothesis_id: str,
        verified: bool,
        evidence: Optional[str] = None,
    ) -> dict:
        """Verify or reject a hypothesis.

        Args:
            chain_id: The ID of the chain containing the hypothesis.
            hypothesis_id: The ID of the hypothesis to verify.
            verified: True to verify, False to reject.
            evidence: Optional evidence for the decision.

        Returns:
            Dictionary with hypothesis_id, status, and evidence.
        """
        try:
            chain_uuid = UUID(chain_id)
            hyp_uuid = UUID(hypothesis_id)
            hyp = await manager.verify_hypothesis(
                chain_id=chain_uuid,
                hypothesis_id=hyp_uuid,
                verified=verified,
                evidence=evidence,
            )
            return {
                "hypothesis_id": str(hyp.id),
                "status": hyp.status.value,
                "evidence": hyp.evidence,
            }
        except ChainNotFoundError as e:
            raise ToolError(str(e))
        except HypothesisNotFoundError as e:
            raise ToolError(str(e))
        except ValueError as e:
            raise ToolError(f"Invalid ID format: {e}")

    @mcp.tool(
        description="List all active thought chains with pagination",
        annotations={"readOnlyHint": True},
    )
    async def list_chains(
        limit: int = 10,
        offset: int = 0,
    ) -> dict:
        """List all thought chains.

        Args:
            limit: Maximum number of chains to return (default: 10).
            offset: Number of chains to skip (default: 0).

        Returns:
            Dictionary with chains list and total count.
        """
        chains = await manager.list_chains(limit=limit, offset=offset)
        return {
            "chains": [
                {
                    "chain_id": str(c.chain_id),
                    "topic": c.topic,
                    "step_count": c.step_count,
                    "created_at": c.created_at.isoformat(),
                    "updated_at": c.updated_at.isoformat(),
                }
                for c in chains
            ],
            "limit": limit,
            "offset": offset,
        }

    return mcp


mcp = create_server()


def main() -> None:
    """Entry point for running the server."""
    mcp.run()


if __name__ == "__main__":
    main()
