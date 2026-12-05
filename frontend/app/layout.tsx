import type { Metadata } from "next";
import "./globals.css";
import { SidebarShell } from "@/components/layout/SidebarShell";

export const metadata: Metadata = {
  title: "Brasswork | Intelligent Application Review",
  description: "AI-assisted application review and human decision support platform for Brasswork Makerspace.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <SidebarShell>{children}</SidebarShell>
      </body>
    </html>
  );
}
