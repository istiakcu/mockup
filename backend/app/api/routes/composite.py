import json
from typing import Annotated

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status
from fastapi.responses import JSONResponse, Response
from pydantic import ValidationError

from app.schemas.composite import (
    BlendMode,
    CompositeDiagnosticResponse,
    CompositeRequestParams,
)
from app.services.diagnostics.intermediates import build_intermediate_asset_map
from app.services.image_io.encoder import encode_png_data_url
from app.services.compositor.pipeline import run_composite_pipeline
from app.utils.errors import (
    CompositePipelineError,
    InvalidImageError,
    InvalidQuadError,
    UnsupportedImageError,
)

router = APIRouter(prefix="/api", tags=["composite"])


def _parse_bool(raw_value: str) -> bool:
    normalized = raw_value.strip().lower()
    if normalized in {"true", "1", "yes"}:
        return True
    if normalized in {"false", "0", "no"}:
        return False
    raise ValueError("return_intermediates must be a boolean string.")


def _normalize_quad_payload(raw_quad: object) -> list[dict[str, float]]:
    if not isinstance(raw_quad, list):
        raise ValueError("quad must be a JSON array of four points.")

    normalized: list[dict[str, float]] = []
    for point in raw_quad:
        if isinstance(point, dict):
            normalized.append(point)
            continue

        if isinstance(point, list | tuple) and len(point) == 2:
            normalized.append({"x": float(point[0]), "y": float(point[1])})
            continue

        raise ValueError(
            "Each quad point must be either an object with x/y keys or a two-item [x, y] array."
        )

    return normalized


@router.post(
    "/composite",
    response_model=None,
    summary="Run the V1 planar compositing pipeline",
)
async def composite(
    surface_image: Annotated[UploadFile, File(description="Surface photograph")],
    artwork_image: Annotated[UploadFile, File(description="Artwork or logo to project")],
    quad: Annotated[
        str,
        Form(
            description=(
                "JSON array of four ordered [x, y] points describing the target plane."
            )
        ),
    ],
    blend_mode: Annotated[str, Form()],
    opacity: Annotated[float, Form(ge=0.0, le=1.0)],
    brightness: Annotated[float, Form(ge=-1.0, le=1.0)],
    contrast: Annotated[float, Form(ge=0.0, le=2.0)],
    shadow_strength: Annotated[float, Form(ge=0.0, le=2.0)],
    texture_strength: Annotated[float, Form(ge=0.0, le=2.0)],
    feather_radius: Annotated[int, Form(ge=0, le=256)],
    return_intermediates: Annotated[str, Form()],
) -> Response | JSONResponse:
    try:
        params = CompositeRequestParams.model_validate(
            {
                "quad": _normalize_quad_payload(json.loads(quad)),
                "blend_mode": BlendMode(blend_mode),
                "opacity": opacity,
                "brightness": brightness,
                "contrast": contrast,
                "shadow_strength": shadow_strength,
                "texture_strength": texture_strength,
                "feather_radius": feather_radius,
                "return_intermediates": _parse_bool(return_intermediates),
            }
        )
    except (json.JSONDecodeError, ValidationError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={"code": "invalid_request", "message": str(exc)},
        ) from exc

    try:
        result = run_composite_pipeline(
            surface_image=surface_image,
            artwork_image=artwork_image,
            params=params,
        )
    except InvalidQuadError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "invalid_quad", "message": str(exc)},
        ) from exc
    except UnsupportedImageError as exc:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail={"code": "unsupported_image", "message": str(exc)},
        ) from exc
    except InvalidImageError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "invalid_image", "message": str(exc)},
        ) from exc
    except CompositePipelineError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"code": "pipeline_failure", "message": str(exc)},
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"code": "pipeline_failure", "message": "Unexpected pipeline failure."},
        ) from exc

    if not params.return_intermediates:
        return Response(content=result.png_bytes, media_type="image/png")

    diagnostics = CompositeDiagnosticResponse(
        image=encode_png_data_url(result.final_rgba),
        intermediates=build_intermediate_asset_map(
            warped_artwork=result.warped_artwork_rgba,
            mask=result.mask,
            luminance_map=result.luminance_map,
            texture_map=result.texture_map,
        ),
        metadata=result.metadata,
    )
    return JSONResponse(content=diagnostics.model_dump())
