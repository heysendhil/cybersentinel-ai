import type { Metadata } from "next";
import { notFound } from "next/navigation";

import { PlaceholderPage } from "@/components/PlaceholderPage";
import { NAV_ITEMS, findNavItem } from "@/config/navigation";

// Only the planned sections exist; any other path is a 404.
export const dynamicParams = false;

type SectionPageProps = {
  readonly params: Promise<{ section: string }>;
};

export function generateStaticParams() {
  return NAV_ITEMS.map((item) => ({ section: item.slug }));
}

export async function generateMetadata({ params }: SectionPageProps): Promise<Metadata> {
  const { section } = await params;
  return { title: findNavItem(section)?.label ?? "Not found" };
}

export default async function SectionPage({ params }: SectionPageProps) {
  const { section } = await params;
  const item = findNavItem(section);
  if (!item) {
    notFound();
  }
  return <PlaceholderPage item={item} />;
}
