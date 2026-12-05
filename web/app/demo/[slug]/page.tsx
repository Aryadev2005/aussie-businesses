import { notFound } from "next/navigation";
import type { Metadata } from "next";
import { getBusiness, listSlugs, publicView } from "@/lib/businesses";
import DemoClient from "./DemoClient";

export function generateStaticParams() {
  return listSlugs().map((slug) => ({ slug }));
}

export async function generateMetadata({ params }: { params: Promise<{ slug: string }> }): Promise<Metadata> {
  const { slug } = await params;
  const b = getBusiness(slug);
  return {
    title: b ? `Built for ${b.name}` : "Demo",
    robots: { index: false, follow: false }, // private pitch pages, keep them out of Google
  };
}

export default async function Page({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const b = getBusiness(slug);
  if (!b) notFound();
  return (
    <DemoClient
      b={publicView(b)}
      bookingUrl={process.env.NEXT_PUBLIC_BOOKING_URL || ""}
      whatsapp={process.env.NEXT_PUBLIC_WHATSAPP || "447576232092"}
    />
  );
}
