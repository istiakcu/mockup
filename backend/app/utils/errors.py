class CompositePipelineError(Exception):
    """Base exception for recoverable compositing pipeline failures."""


class InvalidImageError(CompositePipelineError):
    """Raised when an uploaded image cannot be decoded safely."""


class UnsupportedImageError(InvalidImageError):
    """Raised when an upload is not a supported image format for V1."""


class InvalidQuadError(CompositePipelineError):
    """Raised when a target quadrilateral is invalid for planar warping."""
