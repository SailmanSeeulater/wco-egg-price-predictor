import { productRoute } from "@/lib/product-route";
import { getPrices } from "@/lib/queries";

/** GET /api/prices?product=eggs&from=2020-01-01 */
export const GET = productRoute(async (product, params) => {
  const from = params.get("from") ?? "";
  if (from && !/^\d{4}-\d{2}-\d{2}$/.test(from))
    return Response.json({ error: "from must look like 2020-01-01" }, { status: 400 });
  return getPrices(product, from);
});
