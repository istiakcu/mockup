import numpy as np
import pytest

from app.services.compositor.geometry import (
    validate_destination_quad,
    warp_artwork_to_quad,
)
from app.utils.errors import InvalidQuadError


def test_validate_destination_quad_accepts_ordered_convex_quad() -> None:
    quad = np.array(
        [[10.0, 10.0], [30.0, 10.0], [30.0, 30.0], [10.0, 30.0]],
        dtype=np.float32,
    )

    validated = validate_destination_quad(quad, (64, 64))

    assert np.allclose(validated, quad)


def test_validate_destination_quad_rejects_self_intersection() -> None:
    quad = np.array(
        [[10.0, 10.0], [30.0, 30.0], [30.0, 10.0], [10.0, 30.0]],
        dtype=np.float32,
    )

    with pytest.raises(InvalidQuadError):
        validate_destination_quad(quad, (64, 64))


def test_warp_artwork_to_quad_identity_preserves_rgba_content() -> None:
    artwork = np.zeros((4, 4, 4), dtype=np.float32)
    artwork[:, :, 0] = 1.0
    artwork[:, :, 3] = 1.0

    quad = np.array(
        [[0.0, 0.0], [3.0, 0.0], [3.0, 3.0], [0.0, 3.0]],
        dtype=np.float32,
    )

    warped, alpha = warp_artwork_to_quad(artwork, quad, (4, 4))

    assert warped.shape == (4, 4, 4)
    assert alpha.shape == (4, 4)
    assert np.allclose(warped[:, :, 0], 1.0, atol=1e-4)
    assert np.allclose(warped[:, :, 3], 1.0, atol=1e-4)
