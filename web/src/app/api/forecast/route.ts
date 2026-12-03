import { productRoute } from "@/lib/product-route";
import { getForecast } from "@/lib/queries";

export const GET = productRoute(getForecast);
