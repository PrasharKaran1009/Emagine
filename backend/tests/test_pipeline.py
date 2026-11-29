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
