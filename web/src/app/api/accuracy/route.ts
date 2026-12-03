import { productRoute } from "@/lib/product-route";
import { getAccuracy } from "@/lib/queries";

export const GET = productRoute(getAccuracy);
