from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class BlendMode(str, Enum):
    multiply = "multiply"
    overlay = "overlay"
    soft_light = "soft_light"
    screen = "screen"
    linear_burn = "linear_burn"


class QuadPoint(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    x: float = Field(ge=0.0)
    y: float = Field(ge=0.0)


class CompositeRequestParams(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    quad: list[QuadPoint] = Field(min_length=4, max_length=4)
    blend_mode: BlendMode
    opacity: float = Field(ge=0.0, le=1.0)
    brightness: float = Field(
        ge=-1.0,
        le=1.0,
        description="Scene-relative brightness adjustment before compositing.",
    )
    contrast: float = Field(
        ge=0.0,
        le=2.0,
        description="Artwork contrast multiplier before compositing.",
    )
    shadow_strength: float = Field(ge=0.0, le=2.0)
    texture_strength: float = Field(ge=0.0, le=2.0)
    feather_radius: int = Field(ge=0, le=256)
    return_intermediates: bool


class InputFileSummary(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    filename: str
    content_type: str


class IntermediateAssetMap(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    warped_artwork: str | None = None
    mask: str | None = None
    luminance_map: str | None = None
    texture_map: str | None = None


class CompositeRenderMetadata(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    planar_only: bool = True
    supported_in_v1: bool = True
    width: int = Field(gt=0)
    height: int = Field(gt=0)
    internal_color_space: Literal["RGB/RGBA float32 [0,1]"] = "RGB/RGBA float32 [0,1]"


class CompositeDiagnosticResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    status: Literal["ok"] = "ok"
    image: str
    intermediates: IntermediateAssetMap
    metadata: CompositeRenderMetadata
