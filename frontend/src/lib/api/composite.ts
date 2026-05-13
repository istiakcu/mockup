import { CompositeRequestFormValues } from "@/types/composite";

import { API_BASE_URL } from "./client";

export async function submitCompositeRequest(
  values: CompositeRequestFormValues,
): Promise<Response> {
  const formData = new FormData();

  formData.set("surface_image", values.surfaceImage);
  formData.set("artwork_image", values.artworkImage);
  formData.set("quad", JSON.stringify(values.quad.map(({ x, y }) => ({ x, y }))));
  formData.set("blend_mode", values.blendMode);
  formData.set("opacity", String(values.opacity));
  formData.set("brightness", String(values.brightness));
  formData.set("contrast", String(values.contrast));
  formData.set("shadow_strength", String(values.shadowStrength));
  formData.set("texture_strength", String(values.textureStrength));
  formData.set("feather_radius", String(values.featherRadius));
  formData.set("return_intermediates", String(values.returnIntermediates));

  return fetch(`${API_BASE_URL}/api/composite`, {
    method: "POST",
    body: formData,
  });
}
