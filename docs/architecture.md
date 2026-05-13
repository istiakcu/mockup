# Architecture

## V1 scope

Projecraft V1 is a planar compositing system for commercially believable mockup
generation. Supported targets include billboards, painted walls, storefront
signage, framed posters, flat packaging faces, glass panels, and flat signage
boards.

## Boundary decisions

- Backend rendering is the source of truth.
- Frontend does not simulate final composite quality.
- V1 assumes planar geometry and manual quad placement.
- `/api/analyze` is intentionally excluded from this scaffold.

## Runtime split

### Frontend

- Next.js
- React
- TypeScript
- Tailwind
- Konva for interactive manual placement

The frontend owns upload flow, parameter controls, quad editing, and render
inspection.

### Backend

- FastAPI
- OpenCV
- NumPy
- Pillow
- Pydantic

The backend owns file decoding, validation, planar warp, lighting transfer,
texture transfer, blend math, mask feathering, encoding, and diagnostics.

## Internal image convention

The compositor uses one internal image convention only:

- RGB or RGBA channel order
- float32 dtype
- values normalized to `[0, 1]`

OpenCV is still used for decoding, color conversion, warping, and filtering, but
all decoded inputs are converted immediately into this normalized RGB/RGBA
representation before the compositing stages run.

## Rendering pipeline

1. Decode surface and artwork inputs
2. Warp artwork to the manual target quad
3. Transfer macro lighting from the scene
4. Inject micro texture from the surface
5. Apply Photoshop-like blend mode math
6. Feather mask edges
7. Encode final PNG and optional intermediates
