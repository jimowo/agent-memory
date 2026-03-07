"""Memory data models."""

from enum import Enum
from datetime import datetime
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from uuid import uuid4


class MemoryType(Enum):
    """Memory type enumeration following cognitive science taxonomy.

    References:
        - Sensory Memory: Brief storage of sensory information (2-5 seconds)
        - Working Memory: Active manipulation of information (capacity limited)
        - Episodic Memory: Personal experiences and events
        - Semantic Memory: General knowledge and facts
        - Procedural Memory: Skills and how-to knowledge
    """

    SENSORY = "sensory"
    WORKING = "working"
    EPISODIC = "episodic"
    SEMANTIC = "semantic"
    PROCEDURAL = "procedural"


class Importance(Enum):
    """Memory importance level for retention decisions.

    Higher importance memories are retained longer and prioritized in retrieval.
    """

    CRITICAL = 5
    HIGH = 4
    MEDIUM = 3
    LOW = 2
    TRIVIAL = 1


@dataclass
class Memory:
    """Core memory data structure.

    Attributes:
        id: Unique identifier for the memory
        type: Type of memory (episodic, semantic, etc.)
        content: The actual memory content/text
        embedding: Vector embedding for similarity search
        created_at: When the memory was created
        updated_at: When the memory was last updated
        last_accessed: When the memory was last accessed
        access_count: Number of times the memory has been accessed
        importance: Importance level for retention decisions
        decay_rate: Rate at which memory importance decays (0-1)
        associated_memories: IDs of related memories
        source: Origin of the memory (user input, tool output, etc.)
        tags: User-defined tags for organization
        metadata: Additional flexible metadata
    """

    # Core identity
    id: str
    type: MemoryType
    content: str

    # Vector embedding
    embedding: Optional[List[float]] = None

    # Timestamps
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: Optional[datetime] = None
    last_accessed: Optional[datetime] = None

    # Access statistics
    access_count: int = 0

    # Memory properties
    importance: Importance = Importance.MEDIUM
    decay_rate: float = 0.1

    # Relationships
    associated_memories: List[str] = field(default_factory=list)

    # Metadata
    source: Optional[str] = None
    tags: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        """Validate memory data after initialization."""
        if not self.content:
            raise ValueError("Memory content cannot be empty")
        if not self.id:
            self.id = str(uuid4())
        if self.decay_rate < 0 or self.decay_rate > 1:
            raise ValueError("Decay rate must be between 0 and 1")

    def touch(self) -> None:
        """Update access timestamp and increment access count."""
        self.last_accessed = datetime.now()
        self.access_count += 1

    def update_content(self, new_content: str, update_timestamp: bool = True) -> None:
        """Update memory content.

        Args:
            new_content: New content for the memory
            update_timestamp: Whether to update the updated_at timestamp
        """
        if not new_content:
            raise ValueError("Memory content cannot be empty")
        self.content = new_content
        if update_timestamp:
            self.updated_at = datetime.now()

    def add_association(self, memory_id: str) -> None:
        """Add an associated memory ID.

        Args:
            memory_id: ID of the memory to associate with
        """
        if memory_id not in self.associated_memories:
            self.associated_memories.append(memory_id)

    def remove_association(self, memory_id: str) -> None:
        """Remove an associated memory ID.

        Args:
            memory_id: ID of the memory to disassociate from
        """
        if memory_id in self.associated_memories:
            self.associated_memories.remove(memory_id)

    def add_tag(self, tag: str) -> None:
        """Add a tag to the memory.

        Args:
            tag: Tag to add
        """
        if tag not in self.tags:
            self.tags.append(tag)

    def remove_tag(self, tag: str) -> None:
        """Remove a tag from the memory.

        Args:
            tag: Tag to remove
        """
        if tag in self.tags:
            self.tags.remove(tag)

    def calculate_decay_score(self, current_time: Optional[datetime] = None) -> float:
        """Calculate decayed importance score based on time and access patterns.

        Args:
            current_time: Current time for decay calculation (defaults to now)

        Returns:
            Decay score between 0 and 1, where 1 is fully important
            and 0 is fully decayed
        """
        if current_time is None:
            current_time = datetime.now()

        # Base importance
        base_score = self.importance.value / 5.0

        # Time decay
        time_since_creation = (current_time - self.created_at).total_seconds()
        time_decay = 1.0 / (1.0 + self.decay_rate * time_since_creation / 86400)  # Days

        # Access boost
        access_boost = min(1.0, self.access_count * 0.1)

        # Recent access boost
        if self.last_accessed:
            time_since_access = (current_time - self.last_accessed).total_seconds()
            recency_boost = 1.0 / (1.0 + time_since_access / 86400)  # Days
        else:
            recency_boost = 0.5

        # Combine factors
        decay_score = base_score * time_decay * 0.5 + access_boost * 0.2 + recency_boost * 0.3

        return min(1.0, max(0.0, decay_score))

    def to_dict(self) -> Dict[str, Any]:
        """Convert memory to dictionary representation.

        Returns:
            Dictionary representation of the memory
        """
        return {
            "id": self.id,
            "type": self.type.value,
            "content": self.content,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "last_accessed": self.last_accessed.isoformat() if self.last_accessed else None,
            "access_count": self.access_count,
            "importance": self.importance.value,
            "decay_rate": self.decay_rate,
            "associated_memories": self.associated_memories,
            "source": self.source,
            "tags": self.tags,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Memory":
        """Create memory from dictionary representation.

        Args:
            data: Dictionary representation of the memory

        Returns:
            Memory instance
        """
        # Handle datetime parsing
        data["created_at"] = datetime.fromisoformat(data["created_at"])
        if data.get("updated_at"):
            data["updated_at"] = datetime.fromisoformat(data["updated_at"])
        if data.get("last_accessed"):
            data["last_accessed"] = datetime.fromisoformat(data["last_accessed"])

        # Handle enums
        data["type"] = MemoryType(data["type"])
        if isinstance(data.get("importance"), int):
            data["importance"] = Importance(data["importance"])

        return cls(**data)

    def __repr__(self) -> str:
        """String representation of memory."""
        return f"Memory(id={self.id[:8]}..., type={self.type.value}, importance={self.importance.name})"


@dataclass
class SearchResult:
    """Result from a memory search operation.

    Attributes:
        memory: The retrieved memory
        score: Similarity or relevance score
        metadata: Additional search metadata
    """

    memory: Memory
    score: float
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __repr__(self) -> str:
        """String representation of search result."""
        return f"SearchResult(score={self.score:.3f}, memory={self.memory})"
