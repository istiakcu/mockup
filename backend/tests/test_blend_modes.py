import numpy as np

from app.schemas.composite import BlendMode
from app.services.blend_modes.blend import apply_blend_mode


def test_blend_modes_match_expected_values() -> None:
    base = np.array([[[0.25, 0.5, 0.75]]], dtype=np.float32)
    blend = np.array([[[0.5, 0.25, 0.5]]], dtype=np.float32)

    multiply = apply_blend_mode(base, blend, BlendMode.multiply)
    screen = apply_blend_mode(base, blend, BlendMode.screen)
    overlay = apply_blend_mode(base, blend, BlendMode.overlay)
    linear_burn = apply_blend_mode(base, blend, BlendMode.linear_burn)
    soft_light = apply_blend_mode(base, blend, BlendMode.soft_light)

    assert np.allclose(multiply, [[[0.125, 0.125, 0.375]]], atol=1e-6)
    assert np.allclose(screen, [[[0.625, 0.625, 0.875]]], atol=1e-6)
    assert np.allclose(overlay, [[[0.25, 0.25, 0.75]]], atol=1e-6)
    assert np.allclose(linear_burn, [[[0.0, 0.0, 0.25]]], atol=1e-6)
    assert np.allclose(soft_light, [[[0.25, 0.375, 0.75]]], atol=1e-6)


def test_soft_light_uses_high_blend_branch() -> None:
    base = np.array([[[0.25]]], dtype=np.float32)
    blend = np.array([[[0.75]]], dtype=np.float32)

    result = apply_blend_mode(base, blend, BlendMode.soft_light)

    assert np.allclose(result, [[[0.375]]], atol=1e-6)
