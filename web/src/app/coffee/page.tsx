import type { Metadata } from "next";
import { ProductPage } from "@/components/product-page";

export const metadata: Metadata = { title: "Coffee price forecast" };

export default function Page() {
  return <ProductPage id="coffee" />;
}
