import type { Metadata } from "next";
import { Barlow_Condensed } from "next/font/google";
import "./globals.css";
import { BottomNav } from "../ui/BottomNav";
import { PhoneFrame } from "../ui/PhoneFrame";
import { ConsoleShell } from "../features/simulation/ui/ConsoleShell";

// Campaign register only (Missões, Ranking, reward moments). App screens use the system stack.
const campaignFont = Barlow_Condensed({
  weight: ["200", "600", "800"],
  subsets: ["latin"],
  variable: "--font-campaign",
  display: "swap",
});

export const metadata: Metadata = {
  title: "LastMile BR",
  description: "Mockup do app do entregador. Dados simulados.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="pt-BR" className={campaignFont.variable}>
      <body>
        <ConsoleShell>
          <PhoneFrame>
            <main className="screen">{children}</main>
            <BottomNav />
          </PhoneFrame>
        </ConsoleShell>
      </body>
    </html>
  );
}
