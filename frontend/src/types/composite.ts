export type BlendMode =
  | "multiply"
  | "overlay"
  | "soft_light"
  | "screen"
  | "linear_burn";

export type QuadPoint = {
  x: number;
  y: number;
};

export type CompositeRequestFormValues = {
  surfaceImage: File;
  artworkImage: File;
  quad: [QuadPoint, QuadPoint, QuadPoint, QuadPoint];
  blendMode: BlendMode;
  opacity: number;
  brightness: number;
  contrast: number;
  shadowStrength: number;
  textureStrength: number;
  featherRadius: number;
  returnIntermediates: boolean;
};
