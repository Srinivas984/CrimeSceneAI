def test_reconstruction_enables_filtered_geometric_patch_match(tmp_path, monkeypatch):
    from backend.reconstruction import reconstructor

    case_directory = tmp_path / "case"
    case_directory.mkdir()
    public_directory = tmp_path / "public"
    commands = []

    monkeypatch.setattr(reconstructor, "POINT_CLOUD_DIRECTORY", public_directory)
    monkeypatch.setattr(reconstructor, "get_colmap_executable", lambda: "colmap")

    def fake_run(command, **_kwargs):
        commands.append(command)
        if command[1] == "mapper":
            (case_directory / "sparse" / "0").mkdir(parents=True)
        if command[1] == "stereo_fusion":
            (case_directory / "dense" / "fused.ply").write_bytes(b"ply")

    monkeypatch.setattr(reconstructor.subprocess, "run", fake_run)

    reconstructor.reconstruct(str(case_directory), "case-123")

    patch_match_command = next(command for command in commands if command[1] == "patch_match_stereo")
    assert "--PatchMatchStereo.geom_consistency=1" in patch_match_command
    assert "--PatchMatchStereo.filter=1" in patch_match_command
