from dataclasses import dataclass


class DatasetRegistry:
    """Reserved registry contract for future dataset-to-training selection."""


class ModelRegistry:
    """Reserved registry contract for future model versions."""

    def list_models(self) -> list[object]:
        return []


@dataclass(frozen=True)
class TrainingConfiguration:
    """Reserved training configuration; deliberately not connected to execution."""

    dataset_id: str | None = None
    model_id: str | None = None
