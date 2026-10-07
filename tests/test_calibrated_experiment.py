from demo.run_calibrated_reconstruction import commands


def test_calibration_experiment_does_not_supply_poses(tmp_path):
    steps, dense = commands('colmap', tmp_path/'photos', tmp_path/'new', [640,640,480,360])
    extractor = steps[0]
    assert extractor[extractor.index('--ImageReader.single_camera')+1] == '1'
    assert extractor[extractor.index('--ImageReader.camera_params')+1] == '640,640,480,360'
    mapper = steps[2]
    assert mapper[mapper.index('--Mapper.ba_refine_focal_length')+1] == '0'
    assert '--input_path' not in mapper
    assert dense == tmp_path/'new'/'dense'
