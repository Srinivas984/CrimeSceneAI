"""Explicit surface derivation from an existing fused cloud; never reruns SfM/MVS.

python -m backend.reconstruction.scene_geometry --case CASE_UUID
Poisson surfaces interpolate observations; they are not confirmed walls or object meshes.
"""
import argparse
import os
import subprocess

from backend.config.settings import RAW_DIRECTORY, get_colmap_executable
from backend.reconstruction.intelligence import _read_ply_vertex_count


def build_surface(case_id):
    root = RAW_DIRECTORY.resolve()
    directory = (root / case_id / "dense").resolve()
    if root not in directory.parents:
        raise ValueError("Invalid case path")
    source = directory / "fused.ply"
    if _read_ply_vertex_count(source) < 1000:
        raise ValueError("At least 1000 fused points are required; a surface would be unreliable here")
    destination = directory / "scene-mesh.ply"
    if destination.exists():
        return destination
    temporary = directory / "scene-mesh.pending.ply"
    command = [get_colmap_executable(), "poisson_mesher", "--input_path", str(source),
               "--output_path", str(temporary), "--PoissonMeshing.depth", "9",
               "--PoissonMeshing.trim", "10", "--PoissonMeshing.num_threads", "4"]
    try:
        subprocess.run(command, check=True, capture_output=True, text=True, timeout=600)
        if not temporary.is_file() or _read_ply_vertex_count(temporary) < 3:
            raise ValueError("Surface reconstruction produced no usable geometry")
        os.replace(temporary, destination)
    finally:
        temporary.unlink(missing_ok=True)
    return destination


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", required=True)
    print(build_surface(parser.parse_args().case))
