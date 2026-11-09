"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import { NAV_ITEMS, isActiveNavItem } from "@/config/navigation";

export function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="sidebar">
      <Link href="/" className="brand" aria-label="CyberSentinel AI home">
        <span className="brand-mark" aria-hidden="true">
          CS
        </span>
        <span className="brand-text">
          <span className="brand-name">CyberSentinel AI</span>
          <span className="brand-sub">Threat detection &amp; response</span>
        </span>
      </Link>

      <nav aria-label="Primary">
        <ul className="nav-list">
          {NAV_ITEMS.map((item) => (
            <li key={item.slug}>
              <Link
                href={item.href}
                className="nav-link"
                aria-current={isActiveNavItem(item, pathname) ? "page" : undefined}
              >
                <span>{item.label}</span>
                <span className="nav-tag">Planned</span>
              </Link>
            </li>
          ))}
        </ul>
      </nav>

      <p className="sidebar-note">Navigation shows planned sections. None of them are implemented yet.</p>
    </aside>
  );
}
