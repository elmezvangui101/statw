import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";
import Navbar from "@/components/layout/Navbar";
import Footer from "@/components/layout/Footer";
import { QueryProvider } from "@/lib/query-provider";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-sans",
});

export const metadata: Metadata = {
  title: "StatW - The Advanced Stats Platform the WNBA Deserves",
  description: "Professional WNBA statistics platform with advanced analytics, player comparisons, fantasy tools, and betting insights.",
  keywords: "WNBA, statistics, analytics, player comparison, fantasy basketball, betting props",
  authors: [{ name: "StatW Team" }],
  openGraph: {
    title: "StatW - Advanced WNBA Statistics",
    description: "The most comprehensive WNBA statistics platform with unique advanced metrics",
    type: "website",
    locale: "en_US",
  },
  twitter: {
    card: "summary_large_image",
    title: "StatW - Advanced WNBA Statistics",
    description: "The most comprehensive WNBA statistics platform",
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className={`${inter.variable} antialiased`}>
        <QueryProvider>
          <div className="flex flex-col min-h-screen">
            <a href="#main-content" className="skip-to-main">
              Skip to main content
            </a>
            <Navbar />
            <main id="main-content" className="flex-1">
              {children}
            </main>
            <Footer />
          </div>
        </QueryProvider>
      </body>
    </html>
  );
}
