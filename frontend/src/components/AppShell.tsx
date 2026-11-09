import type { ReactNode } from "react";

import { Sidebar } from "@/components/Sidebar";

export function AppShell({ children }: { readonly children: ReactNode }) {
  return (
    <div className="shell">
      <a className="skip-link" href="#main">
        Skip to content
      </a>
      <Sidebar />
      <main id="main" className="content" tabIndex={-1}>
        {children}
      </main>
    </div>
  );
}
