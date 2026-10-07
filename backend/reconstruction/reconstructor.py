import subprocess
import shutil
import struct
from pathlib import Path

from backend.config.settings import POINT_CLOUD_DIRECTORY, get_colmap_executable



def reconstruct(case_folder: str, case_id: str):
    case_path = Path(case_folder)
    colmap = get_colmap_executable()

    database = case_path / "database.db"
    sparse = case_path / "sparse"
    dense = case_path / "dense"

    sparse.mkdir(exist_ok=True)
    dense.mkdir(exist_ok=True)

    def run_command(command: list[str]):
        try:
            subprocess.run(command, check=True, capture_output=True, text=True)
        except subprocess.CalledProcessError as exc:
            raise RuntimeError(
                f"COLMAP command failed: {' '.join(command)}\n"
                f"stdout: {exc.stdout or ''}\n"
                f"stderr: {exc.stderr or ''}"
            ) from exc

    commands = [
        [
            colmap,
            "feature_extractor",
            "--database_path",
            str(database),
            "--image_path",
            str(case_path),
        ],
        [
            colmap,
            "exhaustive_matcher",
            "--database_path",
            str(database),
        ],
        [
            colmap,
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
        run_command(command)

    model_directories = sorted(path for path in sparse.iterdir() if path.is_dir())
    if not model_directories:
        raise RuntimeError("COLMAP mapper did not produce a sparse model")

    # Disconnected models are possible. Densify the best-supported component.
    def registered_count(path):
        try:
            with (path / "images.bin").open("rb") as stream:
                return struct.unpack("<Q", stream.read(8))[0]
        except (OSError, struct.error):
            return 0
    sparse_model = max(model_directories, key=registered_count)

    dense_commands = [
        [
            colmap,
            "image_undistorter",
            "--image_path",
            str(case_path),
            "--input_path",
            str(sparse_model),
            "--output_path",
            str(dense),
        ],
        [
            colmap,
            "patch_match_stereo",
            "--workspace_path",
            str(dense),
            "--PatchMatchStereo.geom_consistency=1",
            "--PatchMatchStereo.filter=1",
        ],
        [
            colmap,
            "stereo_fusion",
            "--workspace_path",
            str(dense),
            "--output_path",
            str(dense / "fused.ply"),
        ],
    ]

    for command in dense_commands:
        run_command(command)

    fused_point_cloud = dense / "fused.ply"
    if not fused_point_cloud.is_file():
        raise RuntimeError("COLMAP stereo fusion did not generate dense/fused.ply")

    public_case_directory = POINT_CLOUD_DIRECTORY / case_id
    public_case_directory.mkdir(parents=True, exist_ok=True)
    public_point_cloud = public_case_directory / "fused.ply"
    shutil.copy2(fused_point_cloud, public_point_cloud)

    return {
        "status": "completed",
        "sparse_path": str(sparse_model),
        "dense_path": str(dense),
        "point_cloud": f"/assets/point-clouds/{case_id}/fused.ply",
    }
