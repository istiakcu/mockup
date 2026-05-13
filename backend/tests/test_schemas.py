import pytest
from pydantic import ValidationError

from app.schemas.composite import BlendMode, CompositeRequestParams, QuadPoint


def test_composite_request_params_accept_valid_planar_request() -> None:
    params = CompositeRequestParams.model_validate(
        {
            "quad": [
                {"x": 10.0, "y": 20.0},
                {"x": 110.0, "y": 20.0},
                {"x": 110.0, "y": 120.0},
                {"x": 10.0, "y": 120.0},
            ],
            "blend_mode": BlendMode.multiply,
            "opacity": 0.85,
            "brightness": 0.0,
            "contrast": 1.0,
            "shadow_strength": 0.8,
            "texture_strength": 0.35,
            "feather_radius": 8,
            "return_intermediates": False,
        }
    )

    assert params.quad[0] == QuadPoint(x=10.0, y=20.0)


def test_composite_request_params_reject_invalid_ranges() -> None:
    with pytest.raises(ValidationError):
        CompositeRequestParams.model_validate(
            {
                "quad": [
                    {"x": 0.0, "y": 0.0},
                    {"x": 1.0, "y": 0.0},
                    {"x": 1.0, "y": 1.0},
                    {"x": 0.0, "y": 1.0},
                ],
                "blend_mode": "screen",
                "opacity": 1.5,
                "brightness": 0.0,
                "contrast": 1.0,
                "shadow_strength": 0.8,
                "texture_strength": 0.35,
                "feather_radius": 8,
                "return_intermediates": True,
            }
        )
