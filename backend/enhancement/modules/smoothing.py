import cv2
from enhancement.utils import config


def gaussian_blur(image, kernel_size=(5, 5)):
    """Apply Gaussian Blur to reduce noise"""
    if image is None:
        return None
    return cv2.GaussianBlur(image, kernel_size, 0)


def denoise_image(image, strength=5):
    """
    Super-Light edge-preserving image denoising.
    Uses OpenCV bilateral filtering in super-light mode for micro-latency (~5ms),
    and fastNlMeans for heavy mode.
    """
    if image is None:
        return None

    if image.dtype != "uint8":
        image = image.clip(0, 255).astype("uint8")

    engine_mode = getattr(config, "ENGINE_MODE", "super_light")

    # In super-light mode, bilateral filtering is 50x faster and preserves sharp edges
    if engine_mode != "better_alternative":
        sigma = float(max(15, min(strength * 7, 50)))
        return cv2.bilateralFilter(image, d=5, sigmaColor=sigma, sigmaSpace=sigma)

    # In better_alternative mode, use full Non-Local Means
    try:
        return cv2.fastNlMeansDenoisingColored(
            image,
            None,
            strength,
            strength,
            7,
            21,
        )
    except Exception:
        return cv2.bilateralFilter(image, d=5, sigmaColor=35, sigmaSpace=35)
