import type { Metadata } from "next";
import { Inter } from "next/font/google";
import { ThemeProvider } from "@/components/providers/ThemeProvider";
import { QueryProvider } from "@/components/providers/QueryProvider";
import { AuthProvider } from "@/components/providers/AuthProvider";
import { Toaster } from "react-hot-toast";
import "./globals.css";

const inter = Inter({ subsets: ["latin"], variable: "--font-inter" });

export const metadata: Metadata = {
  title: "AI Trading Intelligence — Smart Market Analysis",
  description:
    "AI-powered trading intelligence platform with explainable signals, sentiment analysis, and human-in-the-loop verification. Not financial advice.",
  keywords: ["AI trading", "market analysis", "sentiment analysis", "trading signals", "risk management"],
  robots: "index, follow",
  openGraph: {
    title: "AI Trading Intelligence",
    description: "AI-powered market analysis with explainable AI signals",
    type: "website",
  },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body className={`${inter.variable} font-sans antialiased`}>
        <ThemeProvider attribute="class" defaultTheme="dark" enableSystem>
          <QueryProvider>
            <AuthProvider>
              {children}
              <Toaster
                position="top-right"
                toastOptions={{
                  className: "dark:bg-gray-800 dark:text-white",
                  duration: 4000,
                }}
              />
            </AuthProvider>
          </QueryProvider>
        </ThemeProvider>
      </body>
    </html>
  );
}
