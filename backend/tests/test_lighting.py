import numpy as np

from app.services.compositor.lighting import apply_macro_lighting


def test_macro_lighting_preserves_alpha_and_modulates_luminance() -> None:
    artwork = np.zeros((2, 2, 4), dtype=np.float32)
    artwork[:, :, :3] = 0.5
    artwork[:, :, 3] = 1.0

    bright_surface = np.ones((2, 2, 3), dtype=np.float32)
    dark_surface = np.zeros((2, 2, 3), dtype=np.float32)

    bright_result, bright_map = apply_macro_lighting(bright_surface, artwork, 1.0)
    dark_result, dark_map = apply_macro_lighting(dark_surface, artwork, 1.0)

    assert bright_result.shape == artwork.shape
    assert bright_map.shape == (2, 2)
    assert np.allclose(bright_result[:, :, 3], 1.0)
    assert np.all(bright_result[:, :, 0] > artwork[:, :, 0])
    assert np.allclose(dark_result[:, :, :3], 0.0, atol=1e-6)
    assert np.all(dark_map <= bright_map)
