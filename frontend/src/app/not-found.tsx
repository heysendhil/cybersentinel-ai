import Link from "next/link";

import { PageHeader } from "@/components/PageHeader";

export default function NotFound() {
  return (
    <>
      <PageHeader title="Page not found" subtitle="This page does not exist." />
      <section className="panel">
        <p>
          <Link href="/">Return to the overview</Link>
        </p>
      </section>
    </>
  );
}
