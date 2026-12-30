import { readFeatures } from "./features";

export const prerender = true;

export function GET() {
  const { areas, features, labels } = readFeatures();
  return Response.json({ areas, features, labels });
}
