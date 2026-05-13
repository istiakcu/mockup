# API Contracts

## POST `/api/composite`

Multipart form endpoint for planar compositing.

### Inputs

- `surface_image`: uploaded surface photograph
- `artwork_image`: uploaded artwork or branding image
- `quad`: JSON array of four ordered points, each shaped as `{ "x": number, "y": number }`
- `blend_mode`: one of `multiply`, `overlay`, `soft_light`, `screen`, `linear_burn`
- `opacity`: `0.0` to `1.0`
- `brightness`: `-1.0` to `1.0`
- `contrast`: `0.0` to `2.0`
- `shadow_strength`: `0.0` to `2.0`
- `texture_strength`: `0.0` to `2.0`
- `feather_radius`: integer `0` to `256`
- `return_intermediates`: boolean

### Current scaffold behavior

The endpoint now runs the real V1 planar pipeline.

- If `return_intermediates=false`, the response is a binary `image/png`.
- If `return_intermediates=true`, the response is JSON with:
  - `image`: final composited PNG as a data URL
  - `intermediates`: data URLs for warped artwork, mask, luminance map, and texture map
  - `metadata`: render metadata including output dimensions and internal color-space note

### Intended production response

- composited PNG
- optional intermediate artifacts:
  - warped artwork
  - mask
  - luminance map
  - texture map

## Out of scope

- `/api/analyze`
- non-planar surface inference
- AI model-assisted placement
