import type { Metadata } from "next";
import { Inter, Plus_Jakarta_Sans, Source_Code_Pro } from "next/font/google";
import { AuthProvider } from "@/providers/AuthProvider";
import "./globals.css";

const plusJakartaSans = Plus_Jakarta_Sans({
  variable: "--font-plus-jakarta",
  subsets: ["latin"],
  weight: ["600", "700"],
});

const inter = Inter({
  variable: "--font-inter",
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
});

const sourceCodePro = Source_Code_Pro({
  variable: "--font-source-code-pro",
  subsets: ["latin"],
  weight: ["500", "600"],
});

export const metadata: Metadata = {
  title: "ArthaQuant — Proprietary Indian Algorithmic Trading Platform",
  description:
    "Explore proprietary algorithmic trading strategies developed and operated in-house for Indian markets (NSE & BSE). Evaluate historical backtests, drawdown risk, and centralized risk controls.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html
      lang="en"
      className={`${plusJakartaSans.variable} ${inter.variable} ${sourceCodePro.variable} h-full scroll-smooth antialiased`}
    >
      <head>
        {/* eslint-disable-next-line @next/next/no-page-custom-font */}
        <link
          href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:wght,FILL@100..700,0..1&display=block"
          rel="stylesheet"
        />
      </head>
      <body className="min-h-full flex flex-col bg-light-surface text-light-on-surface font-body">
        <AuthProvider>{children}</AuthProvider>
      </body>
    </html>
  );
}
