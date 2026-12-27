"""Core data models for the NEXUS society."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Agent:
    id: int
    name: str
    occupation: str
    sociability: float
    ambition: float
    generosity: float
    energy: float = 100.0
    wealth: float = 20.0
    wellbeing: float = 60.0
    goal: str = "build_security"
    reputation: float = 0.0
    relationships: dict[int, float] = field(default_factory=dict)
    memories: list[str] = field(default_factory=list)

    def remember(self, note: str, limit: int = 12) -> None:
        """Keep a bounded, recent episodic memory for this citizen."""
        if limit <= 0:
            return
        self.memories.append(note)
        if len(self.memories) > limit:
            del self.memories[:-limit]


@dataclass(frozen=True)
class WorldEvent:
    tick: int
    kind: str
    actor_id: int | None
    target_id: int | None
    description: str
    value: float = 0.0
