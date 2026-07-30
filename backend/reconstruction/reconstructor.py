import subprocess
from pathlib import Path


COLMAP = r"C:\COLMAP.bat"


def reconstruct(case_folder: str):
    case_path = Path(case_folder)

    database = case_path / "database.db"
    sparse = case_path / "sparse"

    sparse.mkdir(exist_ok=True)

    commands = [
        [
            COLMAP,
            "feature_extractor",
            "--database_path",
            str(database),
            "--image_path",
            str(case_path),
        ],
        [
            COLMAP,
            "exhaustive_matcher",
            "--database_path",
            str(database),
        ],
        [
            COLMAP,
            "mapper",
            "--database_path",
            str(database),
            "--image_path",
            str(case_path),
            "--output_path",
            str(sparse),
        ],
    ]

    for command in commands:
        subprocess.run(command, check=True)

    return {
        "status": "completed",
        "output": str(sparse)
    }