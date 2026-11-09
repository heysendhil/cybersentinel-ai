import Link from "next/link";

import { BackendStatus } from "@/components/BackendStatus";
import { PageHeader } from "@/components/PageHeader";
import { type BadgeTone, StatusBadge } from "@/components/StatusBadge";
import { NAV_ITEMS } from "@/config/navigation";
import { CURRENT_PHASE, NOT_YET_IMPLEMENTED, PHASES, STATUS_LABELS, type TaskStatus } from "@/config/project-status";
import { getApiBaseUrl } from "@/lib/env";

const STATUS_TONES: Readonly<Record<TaskStatus, BadgeTone>> = {
  complete: "complete",
  "in-progress": "neutral",
  "not-started": "planned",
};

export default function HomePage() {
  const apiBaseUrl = getApiBaseUrl();

  return (
    <>
      <PageHeader
        title="CyberSentinel AI"
        subtitle="Proactive Cybersecurity Threat Detection & Response Platform"
        badge={<StatusBadge tone="neutral">{CURRENT_PHASE}</StatusBadge>}
      />

      <section className="panel notice" role="note" aria-label="Foundation notice">
        <h2>Foundation build — no security data</h2>
        <p>
          This is the application shell only. Detection, alerts, incidents, AI investigation and every other
          platform capability are not implemented yet, so this application shows no security data. Nothing on
          this page is a live metric or a real incident.
        </p>
      </section>

      <section className="panel" aria-labelledby="status-heading">
        <h2 id="status-heading">Implementation status</h2>
        <p className="muted">
          Current phase: <strong>{CURRENT_PHASE}</strong>. Project progress below is maintained manually and is not
          system data.
        </p>
        {PHASES.map((phase) => (
          <div key={phase.name}>
            <h3>{phase.name}</h3>
            <table className="status-table">
              <caption className="visually-hidden">{phase.name} task status</caption>
              <thead>
                <tr>
                  <th scope="col">Task</th>
                  <th scope="col">Description</th>
                  <th scope="col">Status</th>
                </tr>
              </thead>
              <tbody>
                {phase.tasks.map((task) => (
                  <tr key={task.id}>
                    <td>{task.id}</td>
                    <td>
                      {task.name}
                      {task.note ? <p className="muted small">{task.note}</p> : null}
                    </td>
                    <td>
                      <StatusBadge tone={STATUS_TONES[task.status]}>{STATUS_LABELS[task.status]}</StatusBadge>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ))}
        <p className="muted">Task IDs and titles follow plan.md. Phases 3–16 have not started.</p>
      </section>

      <section className="panel" aria-labelledby="planned-heading">
        <h2 id="planned-heading">Planned sections</h2>
        <p className="muted">Each link opens a labelled placeholder page.</p>
        <ul className="card-grid">
          {NAV_ITEMS.map((item) => (
            <li key={item.slug} className="card">
              <div className="card-title-row">
                <Link href={item.href}>{item.label}</Link>
                <StatusBadge tone="planned">Planned</StatusBadge>
              </div>
              <p>{item.description}</p>
              <p className="muted small">{item.plannedPhase}</p>
            </li>
          ))}
        </ul>
      </section>

      <section className="panel" aria-labelledby="not-implemented-heading">
        <h2 id="not-implemented-heading">Not implemented yet</h2>
        <ul className="plain-list">
          {NOT_YET_IMPLEMENTED.map((capability) => (
            <li key={capability}>{capability}</li>
          ))}
        </ul>
      </section>

      <section className="panel" aria-labelledby="config-heading">
        <h2 id="config-heading">Configuration</h2>
        <dl className="facts">
          <div>
            <dt>Backend API URL</dt>
            <dd>
              <code>{apiBaseUrl}</code>
            </dd>
          </div>
          <div>
            <dt>Backend connection (health check only)</dt>
            <dd>
              <BackendStatus apiBaseUrl={apiBaseUrl} />
            </dd>
          </div>
        </dl>
      </section>
    </>
  );
}
