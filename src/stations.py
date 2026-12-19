"""The four workstations share one contract. All limits are teaching examples."""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from random import Random


class Quality(str, Enum):
    PENDING = "Pending"
    ACCEPTED = "Accepted"
    REJECTED = "Rejected"


@dataclass
class Disc:
    serial: int
    values: list[float] = field(default_factory=list)
    reasons: list[str] = field(default_factory=list)
    quality: Quality = Quality.PENDING


@dataclass(frozen=True)
class Limit:
    station: str
    metric: str
    unit: str
    low: float
    high: float

    def inspect(self, value: float) -> str:
        if self.low <= value <= self.high:
            return ""
        return (f"{self.station} · {self.metric} {value:g} {self.unit} "
                f"outside {self.low:g}–{self.high:g} {self.unit}")


LIMITS = (
    Limit("Casting", "Blank mass", "kg", 6.8, 7.2),
    Limit("CNC turning", "Outer diameter", "mm", 299.8, 300.2),
    Limit("Face grinding", "Thickness", "mm", 24.9, 25.1),
    Limit("Final inspection", "Axial runout", "mm", 0.0, 0.08),
)


class Station(ABC):
    def __init__(self, number: int):
        self.number = number
        self.limit = LIMITS[number]
        self.processed = 0
        self.failures = 0

    @abstractmethod
    def process(self, disc: Disc, value: float) -> None:
        """Record one measurement on the same workpiece."""

    def sample(self, rng: Random, rate: float, force: bool) -> float:
        lo, hi = self.limit.low, self.limit.high
        if force or rng.random() < rate:
            return round(hi + (hi - lo) / 4, 3)
        return round(rng.uniform(lo, hi), 3)


class MeasuringStation(Station):
    def process(self, disc: Disc, value: float) -> None:
        if len(disc.values) != self.number:
            raise ValueError("A disc must visit each station once, in order.")
        self.processed += 1
        disc.values.append(value)
        problem = self.limit.inspect(value)
        if problem:
            self.failures += 1
            disc.reasons.append(problem)


class FinalInspection(MeasuringStation):
    def process(self, disc: Disc, value: float) -> None:
        super().process(disc, value)
        # Keep all failed checks, but make only one decision for this disc.
        disc.quality = Quality.REJECTED if disc.reasons else Quality.ACCEPTED
