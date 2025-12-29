"""Unit tests for domain models."""

from datetime import UTC, datetime, timezone
from uuid import UUID

import pytest

from mcp_sequential_thinking.models import (
    ChainListItem,
    ChainSummary,
    Hypothesis,
    HypothesisStatus,
    Thought,
    ThoughtChain,
    ThoughtChainMetadata,
    ThoughtRevision,
)


class TestThought:
    """Tests for the Thought model."""

    def test_create_thought_with_defaults(self):
        """Test creating a thought with minimal parameters."""
        thought = Thought(step_number=1, content="First thought")

        assert thought.step_number == 1
        assert thought.content == "First thought"
        assert thought.revision_count == 0
        assert thought.revision_history == []
        assert isinstance(thought.id, UUID)
        assert isinstance(thought.created_at, datetime)

    def test_revise_thought_preserves_history(self):
        """Test that revising a thought preserves the original content."""
        original = Thought(step_number=1, content="Original content")
        revised = original.revise("Revised content")

        assert revised.content == "Revised content"
        assert revised.revision_count == 1
        assert len(revised.revision_history) == 1
        assert revised.revision_history[0].content == "Original content"
        assert revised.id == original.id

    def test_multiple_revisions_build_history(self):
        """Test that multiple revisions accumulate in history."""
        thought = Thought(step_number=1, content="Version 1")
        thought = thought.revise("Version 2")
        thought = thought.revise("Version 3")

        assert thought.content == "Version 3"
        assert thought.revision_count == 2
        assert len(thought.revision_history) == 2
        assert thought.revision_history[0].content == "Version 1"
        assert thought.revision_history[1].content == "Version 2"

    def test_thought_step_number_validation(self):
        """Test that step_number must be >= 1."""
        with pytest.raises(ValueError):
            Thought(step_number=0, content="Invalid")

    def test_thought_content_not_empty(self):
        """Test that content cannot be empty."""
        with pytest.raises(ValueError):
            Thought(step_number=1, content="")


class TestHypothesis:
    """Tests for the Hypothesis model."""

    def test_create_hypothesis_with_defaults(self):
        """Test creating a hypothesis with minimal parameters."""
        hypothesis = Hypothesis(content="Test hypothesis")

        assert hypothesis.content == "Test hypothesis"
        assert hypothesis.status == HypothesisStatus.PENDING
        assert hypothesis.based_on_steps == []
        assert hypothesis.evidence is None
        assert hypothesis.verified_at is None

    def test_verify_hypothesis(self):
        """Test verifying a hypothesis."""
        hypothesis = Hypothesis(content="Test hypothesis")
        verified = hypothesis.verify(evidence="Supporting evidence")

        assert verified.status == HypothesisStatus.VERIFIED
        assert verified.evidence == "Supporting evidence"
        assert verified.verified_at is not None

    def test_reject_hypothesis(self):
        """Test rejecting a hypothesis."""
        hypothesis = Hypothesis(content="Test hypothesis")
        rejected = hypothesis.reject(evidence="Contradicting evidence")

        assert rejected.status == HypothesisStatus.REJECTED
        assert rejected.evidence == "Contradicting evidence"
        assert rejected.verified_at is not None

    def test_hypothesis_with_based_on_steps(self):
        """Test creating a hypothesis based on specific steps."""
        hypothesis = Hypothesis(
            content="Derived hypothesis",
            based_on_steps=[1, 2, 3],
        )

        assert hypothesis.based_on_steps == [1, 2, 3]


class TestThoughtChain:
    """Tests for the ThoughtChain model."""

    def test_create_empty_chain(self):
        """Test creating an empty thought chain."""
        metadata = ThoughtChainMetadata(topic="Test topic")
        chain = ThoughtChain(metadata=metadata)

        assert chain.topic == "Test topic"
        assert chain.total_steps == 0
        assert chain.thoughts == []
        assert chain.hypotheses == []

    def test_chain_with_context(self):
        """Test creating a chain with context."""
        metadata = ThoughtChainMetadata(
            topic="Test topic",
            context="Additional context",
        )
        chain = ThoughtChain(metadata=metadata)

        assert chain.metadata.context == "Additional context"

    def test_get_thought_by_step(self):
        """Test retrieving a thought by step number."""
        metadata = ThoughtChainMetadata(topic="Test")
        thoughts = [
            Thought(step_number=1, content="First"),
            Thought(step_number=2, content="Second"),
        ]
        chain = ThoughtChain(metadata=metadata, thoughts=thoughts)

        assert chain.get_thought_by_step(1).content == "First"
        assert chain.get_thought_by_step(2).content == "Second"
        assert chain.get_thought_by_step(3) is None

    def test_get_hypothesis_by_id(self):
        """Test retrieving a hypothesis by ID."""
        metadata = ThoughtChainMetadata(topic="Test")
        hypothesis = Hypothesis(content="Test hypothesis")
        chain = ThoughtChain(metadata=metadata, hypotheses=[hypothesis])

        found = chain.get_hypothesis_by_id(hypothesis.id)
        assert found is not None
        assert found.content == "Test hypothesis"

    def test_total_steps_property(self):
        """Test the total_steps property."""
        metadata = ThoughtChainMetadata(topic="Test")
        thoughts = [
            Thought(step_number=1, content="First"),
            Thought(step_number=2, content="Second"),
            Thought(step_number=3, content="Third"),
        ]
        chain = ThoughtChain(metadata=metadata, thoughts=thoughts)

        assert chain.total_steps == 3


class TestChainSummary:
    """Tests for the ChainSummary model."""

    def test_create_summary(self):
        """Test creating a chain summary."""
        from uuid import uuid4

        summary = ChainSummary(
            chain_id=uuid4(),
            topic="Test topic",
            step_count=5,
            key_points=["Point 1", "Point 2"],
            conclusion="Final conclusion",
            hypothesis_count=2,
            verified_hypotheses=1,
        )

        assert summary.topic == "Test topic"
        assert summary.step_count == 5
        assert len(summary.key_points) == 2
        assert summary.conclusion == "Final conclusion"
        assert summary.hypothesis_count == 2
        assert summary.verified_hypotheses == 1


class TestChainListItem:
    """Tests for the ChainListItem model."""

    def test_create_list_item(self):
        """Test creating a chain list item."""
        from uuid import uuid4

        now = datetime.now(UTC)
        item = ChainListItem(
            chain_id=uuid4(),
            topic="Test topic",
            step_count=3,
            created_at=now,
            updated_at=now,
        )

        assert item.topic == "Test topic"
        assert item.step_count == 3
