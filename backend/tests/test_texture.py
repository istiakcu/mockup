import numpy as np

from app.services.compositor.texture import apply_micro_texture, extract_surface_texture


def test_extract_surface_texture_returns_zero_for_uniform_surface() -> None:
    surface = np.full((8, 8, 3), 0.5, dtype=np.float32)

    texture = extract_surface_texture(surface)

    assert texture.shape == (8, 8)
    assert np.allclose(texture, 0.0, atol=1e-6)


def test_apply_micro_texture_preserves_shape_and_changes_nonuniform_input() -> None:
    surface = np.zeros((8, 8, 3), dtype=np.float32)
    surface[:, 4:, :] = 1.0

    artwork = np.zeros((8, 8, 4), dtype=np.float32)
    artwork[:, :, :3] = 0.5
    artwork[:, :, 3] = 1.0

    textured, texture_map = apply_micro_texture(surface, artwork, 1.0)

    assert textured.shape == artwork.shape
    assert texture_map.shape == (8, 8)
    assert np.allclose(textured[:, :, 3], 1.0)
    assert not np.allclose(textured[:, :, :3], artwork[:, :, :3])
