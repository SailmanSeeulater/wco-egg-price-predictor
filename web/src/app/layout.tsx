import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Egg price forecast",
  description: "What eggs, coffee and gas cost in the US, and what they are likely to cost next.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    // The script sets data-theme before React loads, so the saved theme never flashes.
    <html lang="en" suppressHydrationWarning>
      <head>
        <script
          dangerouslySetInnerHTML={{
            __html: `try{var t=localStorage.getItem("theme");if(t)document.documentElement.dataset.theme=t}catch(e){}`,
          }}
        />
      </head>
      <body>{children}</body>
    </html>
  );
}
