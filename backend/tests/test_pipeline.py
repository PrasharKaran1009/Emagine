import numpy as np
import pytest
from enhancement.pipeline import process_pipeline, process_pipeline_stream


def test_enhancement_pipeline_execution():
    # 200x200 dummy RGB image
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
    assert "5_sharpen" in steps_emitted
    assert "6_final" in steps_emitted


def test_low_resource_mode_fallback():
    from enhancement.utils import config
    from enhancement.modules.resize import enhance_resolution

    # Force low resource mode
    original_mode = getattr(config, "LOW_RESOURCE_MODE", False)
    config.LOW_RESOURCE_MODE = True
    try:
        img = np.random.randint(50, 200, (100, 100, 3), dtype=np.uint8)
        upscaled = enhance_resolution(img, scale=2)
        assert upscaled is not None
        assert upscaled.shape[0] == 200
        assert upscaled.shape[1] == 200
    finally:
        config.LOW_RESOURCE_MODE = original_mode


def test_upscale_timeout_guard_fallback():
    from enhancement.utils import config
    from enhancement.modules.resize import enhance_resolution

    # Set artificial tiny timeout to trigger fallback immediately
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
