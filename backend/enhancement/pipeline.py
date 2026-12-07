import logging
from enhancement.modules.conversion import apply_clahe_hsv
from enhancement.modules.smoothing import denoise_image
from enhancement.modules.resize import enhance_resolution, cap_input_size
from enhancement.modules.sharpening import sharpen_image
from enhancement.modules.color_enhance import boost_saturation, adjust_brightness_contrast
from enhancement.utils import config
from enhancement.utils.analyzer import analyze_image

logger = logging.getLogger("emagine.pipeline")


def _select_adaptive_parameters(analysis: dict) -> dict:
    """Derive adaptive filter parameters from image statistics."""
    brightness = analysis["brightness"]
    noise = analysis["noise"]
    sharpness = analysis["sharpness"]

    denoise_strength = 3 if noise < 50 else 5 if noise < 150 else 8
    clahe_clip = 2.5 if brightness < 80 else 1.8 if brightness < 150 else 1.2
    saturation = 1.2 if brightness < 80 else 1.05 if brightness > 180 else 1.1
    sharpen_strength = 2.0 if sharpness < 50 else 1.5 if sharpness < 150 else 1.0

    return {
        "denoise_strength": denoise_strength,
        "clahe_clip": clahe_clip,
        "saturation": saturation,
        "sharpen_strength": sharpen_strength,
    }


def process_pipeline_stream(image):
    """
    Generator executing the 6-stage progressive enhancement pipeline.
    Yields (step_name, image_copy) after each stage.
    """
    if image is None:
        raise ValueError("process_pipeline requires a valid image array")

    # Bound working resolution so downstream steps remain within memory/time limits.
    image = cap_input_size(image)

    analysis = analyze_image(image)
    params = _select_adaptive_parameters(analysis)
    logger.debug("Image analysis=%s params=%s", analysis, params)

    # 1. Adaptive Denoise
    image = denoise_image(image, strength=params["denoise_strength"])
    yield ("1_denoise", image.copy())

    # 2. Upscale
    image = enhance_resolution(image, scale=config.UPSCALE_FACTOR)
    yield ("2_upscale", image.copy())

    # 3. Adaptive CLAHE
    image = apply_clahe_hsv(
        image,
        clip_limit=params["clahe_clip"],
        tile_size=config.CLAHE_TILE_SIZE,
    )
    yield ("3_clahe", image.copy())

    # 4. Adaptive Color
    image = boost_saturation(image, scale=params["saturation"])
    image = adjust_brightness_contrast(
        image,
        brightness=config.BRIGHTNESS,
        contrast=config.CONTRAST,
    )
    yield ("4_color", image.copy())

    # 5. Sharpen
    image = sharpen_image(image, strength=params["sharpen_strength"])
    yield ("5_sharpen", image.copy())

    # 6. Final Master
    yield ("6_final", image.copy())


def process_pipeline(image):
    """
    Synchronous wrapper around process_pipeline_stream.
    Returns (final_image, results_dict) with identical output guarantees.
    """
    results = {}
    final_image = None
    for step_name, step_img in process_pipeline_stream(image):
        results[step_name] = step_img
        final_image = step_img
    return final_image, results
