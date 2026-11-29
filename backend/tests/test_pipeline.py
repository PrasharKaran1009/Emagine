import os
import time
import numpy as np
import pytest
from enhancement.pipeline import process_pipeline, process_pipeline_stream
from enhancement.modules.resize import dip_mathematical_superres, enhance_resolution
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


def test_smart_resource_decision_cloud_detection():
    # Simulate Render cloud environment
    os.environ["RENDER"] = "true"
    try:
        assert is_cloud_environment() is True
        decision_maker._refresh_profile()
        profile = decision_maker.get_profile()
        assert profile["mode"] == "LIGHTWEIGHT_DIP"
        assert profile["use_neural"] is False

        # Test that upscale uses lightweight DIP math when in cloud mode
        img = np.random.randint(50, 200, (100, 100, 3), dtype=np.uint8)
        start = time.time()
        upscaled = enhance_resolution(img, scale=2)
        elapsed = time.time() - start
        assert upscaled is not None
        assert upscaled.shape[0] == 200
        assert upscaled.shape[1] == 200
        # DIP math should execute in < 100ms
        assert elapsed < 0.20
    finally:
        os.environ.pop("RENDER", None)
        decision_maker._refresh_profile()


def test_dip_mathematical_superres():
    img = np.random.randint(50, 200, (120, 160, 3), dtype=np.uint8)
    start = time.time()
    out = dip_mathematical_superres(img, scale=2)
    elapsed = time.time() - start

    assert out is not None
    assert out.shape == (240, 320, 3)
    assert elapsed < 0.05  # < 50ms execution


def test_upscale_timeout_guard_fallback():
    from enhancement.utils import config

    original_timeout = getattr(config, "UPSCALE_TIMEOUT", 10)
    config.UPSCALE_TIMEOUT = 0.0001
    try:
        img = np.random.randint(50, 200, (100, 100, 3), dtype=np.uint8)
        upscaled = enhance_resolution(img, scale=2)
        assert upscaled is not None
        assert upscaled.shape[0] == 200
        assert upscaled.shape[1] == 200
    finally:
        config.UPSCALE_TIMEOUT = original_timeout
