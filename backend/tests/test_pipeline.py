import os
import time
import numpy as np
import pytest
from enhancement.pipeline import process_pipeline, process_pipeline_stream
from enhancement.modules.resize import dip_mathematical_superres, enhance_resolution
from enhancement.utils import config
from enhancement.utils.resource_decision import decision_maker, is_cloud_environment


def test_enhancement_pipeline_execution():
    img = np.random.randint(50, 200, (200, 200, 3), dtype=np.uint8)
    final_img, steps = process_pipeline(img)

    assert final_img is not None
    assert final_img.shape[0] >= 200
    assert final_img.shape[1] >= 200
    assert "1_denoise" in steps
    assert "2_upscale" in steps
    assert "3_clahe" in steps
    assert "4_color" in steps
    assert "5_sharpen" in steps
    assert "6_final" in steps


def test_enhancement_pipeline_stream():
    img = np.random.randint(50, 200, (100, 100, 3), dtype=np.uint8)
    steps_emitted = []
    for step_name, step_image in process_pipeline_stream(img):
        steps_emitted.append(step_name)
        assert step_image is not None

    assert "1_denoise" in steps_emitted
    assert "2_upscale" in steps_emitted
    assert "3_clahe" in steps_emitted
    assert "4_color" in steps_emitted
    assert "5_sharpen" in steps_emitted
    assert "6_final" in steps_emitted


def test_super_light_mode_execution_speed():
    """Verify that super_light mode executes all 6 steps in < 150ms total."""
    config.ENGINE_MODE = "super_light"
    img = np.random.randint(50, 200, (200, 200, 3), dtype=np.uint8)
    start = time.time()
    final_img, steps = process_pipeline(img)
    total_time = time.time() - start

    assert final_img is not None
    assert len(steps) == 6
    assert total_time < 0.15  # < 150ms total execution


def test_better_alternative_mode_switch():
    """Verify that switching ENGINE_MODE to better_alternative works seamlessly."""
    original_mode = config.ENGINE_MODE
    try:
        config.ENGINE_MODE = "better_alternative"
        img = np.random.randint(50, 200, (100, 100, 3), dtype=np.uint8)
        upscaled = enhance_resolution(img, scale=2)
        assert upscaled is not None
        assert upscaled.shape[0] == 200
        assert upscaled.shape[1] == 200
    finally:
        config.ENGINE_MODE = original_mode


def test_dip_mathematical_superres():
    img = np.random.randint(50, 200, (120, 160, 3), dtype=np.uint8)
    start = time.time()
    out = dip_mathematical_superres(img, scale=2)
    elapsed = time.time() - start

    assert out is not None
    assert out.shape == (240, 320, 3)
    assert elapsed < 0.05  # < 50ms execution
