import { isProduct, type ProductId } from "./products";

/** A GET handler that answers for the product named in ?product=, or eggs. */
export function productRoute(
  answer: (product: ProductId, params: URLSearchParams) => Promise<unknown>,
) {
  return async (request: Request) => {
    const params = new URL(request.url).searchParams;
    const product = params.get("product") ?? "eggs";
    if (!isProduct(product)) return Response.json({ error: "Unknown product" }, { status: 404 });
    const result = await answer(product, params);
    return result instanceof Response ? result : Response.json(result);
  };
}
