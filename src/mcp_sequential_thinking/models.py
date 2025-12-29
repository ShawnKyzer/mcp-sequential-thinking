"""Domain models for the Sequential Thinking MCP server.

This module defines the core data structures using Pydantic models,
following the Single Responsibility Principle (SRP) - each model
represents a single concept in the domain.
"""

from datetime import UTC, datetime
from enum import Enum
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, field_validator


class HypothesisStatus(str, Enum):
    """Status of a hypothesis in a thought chain."""

    PENDING = "pending"
    VERIFIED = "verified"
    REJECTED = "rejected"


class ThoughtRevision(BaseModel):
    """Represents a historical revision of a thought.

    Preserves the original content when a thought is revised,
    enabling tracking of how reasoning evolved.
    """

    content: str = Field(..., description="The original thought content before revision")
    revised_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        description="Timestamp when this revision was created",
    )


class Thought(BaseModel):
    """Represents a single thought in a reasoning chain.

    A thought is an atomic unit of reasoning with content,
    step number, and optional revision history.
    """

    id: UUID = Field(default_factory=uuid4, description="Unique identifier for the thought")
    step_number: int = Field(..., ge=1, description="Position in the thought chain (1-indexed)")
    content: str = Field(..., min_length=1, description="The thought content")
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        description="Timestamp when the thought was created",
    )
    revision_count: int = Field(
        default=0, ge=0, description="Number of times this thought was revised"
    )
    revision_history: list[ThoughtRevision] = Field(
        default_factory=list,
        description="History of previous versions of this thought",
    )

    @field_validator("content")
    @classmethod
    def content_not_empty(cls, v: str) -> str:
        """Validate that content is not empty or whitespace only."""
        if not v.strip():
            raise ValueError("Thought content cannot be empty or whitespace only")
        return v

    def revise(self, new_content: str) -> "Thought":
        """Create a revised version of this thought, preserving history.

        Args:
            new_content: The new content for the thought.

        Returns:
            A new Thought instance with updated content and revision history.
        """
        revision = ThoughtRevision(content=self.content)
        return self.model_copy(
            update={
                "content": new_content,
                "revision_count": self.revision_count + 1,
                "revision_history": [*self.revision_history, revision],
            }
        )


class Hypothesis(BaseModel):
    """Represents a hypothesis derived from thoughts in a chain.

    Hypotheses are proposed solutions or conclusions that can be
    verified or rejected with evidence.
    """

    id: UUID = Field(default_factory=uuid4, description="Unique identifier for the hypothesis")
    content: str = Field(..., min_length=1, description="The hypothesis statement")
    based_on_steps: list[int] = Field(
        default_factory=list,
        description="Step numbers this hypothesis is based on",
    )
    status: HypothesisStatus = Field(
        default=HypothesisStatus.PENDING,
        description="Current verification status",
    )
    evidence: str | None = Field(
        default=None,
        description="Evidence supporting verification or rejection",
    )
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        description="Timestamp when the hypothesis was created",
    )
    verified_at: datetime | None = Field(
        default=None,
        description="Timestamp when the hypothesis was verified or rejected",
    )

    @field_validator("content")
    @classmethod
    def content_not_empty(cls, v: str) -> str:
        """Validate that content is not empty or whitespace only."""
        if not v.strip():
            raise ValueError("Hypothesis content cannot be empty or whitespace only")
        return v

    def verify(self, evidence: str | None = None) -> "Hypothesis":
        """Mark this hypothesis as verified.

        Args:
            evidence: Optional evidence supporting verification.

        Returns:
            A new Hypothesis instance with verified status.
        """
        return self.model_copy(
            update={
                "status": HypothesisStatus.VERIFIED,
                "evidence": evidence,
                "verified_at": datetime.now(UTC),
            }
        )

    def reject(self, evidence: str | None = None) -> "Hypothesis":
        """Mark this hypothesis as rejected.

        Args:
            evidence: Optional evidence supporting rejection.

        Returns:
            A new Hypothesis instance with rejected status.
        """
        return self.model_copy(
            update={
                "status": HypothesisStatus.REJECTED,
                "evidence": evidence,
                "verified_at": datetime.now(UTC),
            }
        )


class ThoughtChainMetadata(BaseModel):
    """Metadata for a thought chain.

    Separating metadata from the chain itself follows SRP
    and allows for flexible metadata extension.
    """

    topic: str = Field(..., min_length=1, description="The main topic or problem being analyzed")
    context: str | None = Field(
        default=None,
        description="Additional context for the reasoning process",
    )
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        description="Timestamp when the chain was created",
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        description="Timestamp when the chain was last modified",
    )
    branches: list[UUID] = Field(
        default_factory=list,
        description="IDs of chains branched from this one",
    )
    parent_chain_id: UUID | None = Field(
        default=None,
        description="ID of the parent chain if this is a branch",
    )
    branched_from_step: int | None = Field(
        default=None,
        description="Step number from which this chain was branched",
    )


class ThoughtChain(BaseModel):
    """Represents a complete chain of sequential thoughts.

    A thought chain is the primary aggregate in the domain,
    containing thoughts, hypotheses, and metadata.
    """

    id: UUID = Field(default_factory=uuid4, description="Unique identifier for the chain")
    metadata: ThoughtChainMetadata = Field(..., description="Chain metadata")
    thoughts: list[Thought] = Field(default_factory=list, description="Ordered list of thoughts")
    hypotheses: list[Hypothesis] = Field(
        default_factory=list,
        description="Hypotheses derived from this chain",
    )

    @property
    def topic(self) -> str:
        """Get the chain topic."""
        return self.metadata.topic

    @property
    def total_steps(self) -> int:
        """Get the total number of thoughts in the chain."""
        return len(self.thoughts)

    def get_thought_by_step(self, step_number: int) -> Thought | None:
        """Get a thought by its step number.

        Args:
            step_number: The step number to look up.

        Returns:
            The thought at that step, or None if not found.
        """
        return next(
            (thought for thought in self.thoughts if thought.step_number == step_number),
            None,
        )

    def get_hypothesis_by_id(self, hypothesis_id: UUID) -> Hypothesis | None:
        """Get a hypothesis by its ID.

        Args:
            hypothesis_id: The hypothesis ID to look up.

        Returns:
            The hypothesis, or None if not found.
        """
        return next(
            (hypothesis for hypothesis in self.hypotheses if hypothesis.id == hypothesis_id),
            None,
        )


class ChainSummary(BaseModel):
    """Summary of a thought chain for quick overview.

    Provides a condensed view of a chain's key points
    and conclusions without full thought details.
    """

    chain_id: UUID = Field(..., description="ID of the summarized chain")
    topic: str = Field(..., description="The chain topic")
    step_count: int = Field(..., ge=0, description="Total number of thoughts")
    key_points: list[str] = Field(
        default_factory=list, description="Key points extracted from thoughts"
    )
    conclusion: str | None = Field(default=None, description="Final conclusion if available")
    hypothesis_count: int = Field(default=0, ge=0, description="Number of hypotheses")
    verified_hypotheses: int = Field(default=0, ge=0, description="Number of verified hypotheses")


class ChainListItem(BaseModel):
    """Lightweight representation of a chain for listing.

    Used when listing multiple chains without full details.
    """

    chain_id: UUID = Field(..., description="Chain identifier")
    topic: str = Field(..., description="Chain topic")
    step_count: int = Field(..., ge=0, description="Number of thoughts")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")
