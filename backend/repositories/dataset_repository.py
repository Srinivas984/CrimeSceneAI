from sqlmodel import Session, select

from backend.models.dataset import Dataset


class DatasetRepository:
    @staticmethod
    def list_datasets(session: Session, page: int | None = None, page_size: int = 25, sort: str = "created_at", order: str = "desc") -> tuple[list[Dataset], int]:
        columns = {"created_at": Dataset.created_at, "updated_at": Dataset.updated_at, "name": Dataset.name, "format": Dataset.format}
        column = columns.get(sort, Dataset.created_at)
        statement = select(Dataset).order_by(column.asc() if order.lower() == "asc" else column.desc())
        total = len(session.exec(select(Dataset.id)).all())
        if page is not None:
            statement = statement.offset((page - 1) * page_size).limit(page_size)
        return list(session.exec(statement).all()), total

    @staticmethod
    def get_dataset(session: Session, dataset_id: str) -> Dataset | None:
        return session.get(Dataset, dataset_id)

    @staticmethod
    def add_dataset(session: Session, dataset: Dataset) -> None:
        session.add(dataset)

    @staticmethod
    def delete_dataset(session: Session, dataset: Dataset) -> None:
        session.delete(dataset)
