# CyberSentinel AI — Project Understanding

**Proactive Cybersecurity Threat Detection & Response Platform**

| Item | Value |
|---|---|
| Document | understanding.md (WHAT + WHY) |
| Companion documents | plan.md (HOW), test.md (HOW TO PROVE IT) |
| Status | Draft for review — implementation in progress; per-task status is tracked in README.md (Development Status) |
| Scope of this document | Documentation only. No application code is defined here. |

**Requirement ID convention.** Every requirement carries an ID (FR, NFR, AI, AG, RAG, TI, MA, HI, SEC, PRV, AUD, EXP, OBS). `plan.md` maps tasks to these IDs and `test.md` maps tests to them. **MoSCoW** labels: **MUST HAVE**, **SHOULD HAVE**, **COULD HAVE**, **FUTURE**.

---

## 1. Project Overview

CyberSentinel AI is an enterprise-oriented, Agentic AI cybersecurity platform that helps security teams detect, investigate, prioritize and respond to threats. It ingests security events, applies **deterministic** detection rules, correlates alerts into incidents, and then runs a governed **agentic investigation workflow** that enriches indicators with threat intelligence, grounds its reasoning in a curated security knowledge base (RAG), maps activity to MITRE ATT&CK, assesses risk, explains why an incident is suspicious, and recommends remediation. Consequential actions always require **human approval**. Analysts work through a professional SOC dashboard and an AI SOC Analyst interface.

The MVP is **read-only by default**. The AI never directly executes destructive actions.

## 2. Executive Summary

Security teams face high alert volume, inconsistent investigation quality and slow triage. CyberSentinel AI proposes a layered approach: reliable rules decide *that something happened*; AI agents help explain *what it likely means and what to do*; humans decide *what actually gets done*. Every claim in an investigation is labeled by provenance (rule output, retrieved evidence, threat intelligence, AI-generated analysis, recommended action) so analysts can trust what they can verify and challenge what they cannot.

The MVP proves the concept end-to-end using simulated security data, a local threat-intelligence feed, and a curated knowledge corpus, and demonstrates a single high-value story: a compromised administrator account (see §34). No performance or ROI figures are claimed; any proposed numbers are **TARGET METRICS** to be measured, not achieved results.

## 3. Business Problem

- Analysts spend significant manual effort collecting context for each alert (logs, IP reputation, user history, playbooks).
- Investigation depth and quality vary between analysts and shifts.
- Genuinely important incidents are buried among low-value alerts.
- Knowledge (runbooks, policies, ATT&CK guidance, past incidents) is scattered and rarely consulted under time pressure.
- Adopting AI in security is risky when outputs are unexplained, ungrounded or able to trigger actions without oversight.

## 4. Current-State Challenges

| Challenge | Consequence |
|---|---|
| Alert fatigue | Missed or delayed response to real threats |
| Manual enrichment across tools | Slow, inconsistent triage |
| Tribal knowledge | Uneven decisions, onboarding cost |
| Weak documentation of reasoning | Poor audit trail, hard reviews |
| Unbounded automation fears | Leadership reluctance to adopt AI |
| Limited incident context | Related events not connected into one story |

## 5. Proposed Solution

A modular platform with clearly separated responsibilities:

1. **Deterministic layer** — ingestion, normalization, rule-based detection, configurable severity, alert and incident creation. Does not require an LLM.
2. **Agentic layer** — a LangGraph-orchestrated workflow of narrowly scoped agents (Investigation, Threat Intel, Risk Assessment, Response Recommendation) with least-privilege, read-only tools.
3. **Knowledge layer** — RAG over curated cybersecurity content with provenance and citations; local MITRE ATT&CK dataset.
4. **Governance layer** — RBAC, human approval, audit logging, output validation, prompt-injection and poisoning defenses.
5. **Experience layer** — SOC dashboard and AI SOC Analyst interface.

### Evidence-Type Distinction (applies to the whole product)

| Category | Source | Trust basis | Displayed as |
|---|---|---|---|
| **Deterministic detection** | Rule engine over normalized events | Reproducible; same input → same output | "Detection" badge with rule ID and matched events |
| **Retrieved evidence** | RAG chunks from curated corpus / ATT&CK | Source document, version, trust tier | "Evidence" with citation |
| **Threat intelligence** | TI provider (local feed in MVP) | Provider, timestamp, confidence | "Threat Intel" with source and freshness |
| **AI-generated analysis** | LLM inside an agent | Not authoritative; validated against schema and evidence | "AI Analysis" with disclaimer and cited evidence |
| **Recommended actions** | Response agent + action catalog | Proposals only; require approval | "Recommendation" with approval status |

**Rule:** security-critical decisions (detection, severity floor, approval, authorization, execution) must **never depend solely on an LLM**.

## 6. Product Vision

An AI-assisted SOC where analysts spend their time judging well-prepared incidents instead of assembling raw context; where every conclusion is explainable, sourced and auditable; and where AI capability grows only as fast as governance allows.

## 7. Business Objectives

| ID | Objective | Priority |
|---|---|---|
| BO-1 | Reduce manual investigation effort per incident | MUST HAVE |
| BO-2 | Prioritize meaningful incidents over noise | MUST HAVE |
| BO-3 | Improve consistency of investigations | MUST HAVE |
| BO-4 | Make AI reasoning explainable and auditable | MUST HAVE |
| BO-5 | Demonstrate security governance and human control | MUST HAVE |
| BO-6 | Show enterprise-integration potential (connectors, SIEM/ticketing) | SHOULD HAVE |
| BO-7 | Provide analytics for SOC leadership | SHOULD HAVE |

## 8. Target Users

- SOC Analyst (Tier 1 / Tier 2)
- SOC Lead / Manager
- Incident Responder
- Security Engineer / Detection Engineer (rule and severity policy owner)
- CISO / Security Leadership (consumer of dashboards and reports)
- Platform Administrator (system configuration, user management)
- Auditor / Compliance Reviewer (read-only)

## 9. User Personas

| Persona | Role | Goals | Pain points | Platform role |
|---|---|---|---|---|
| **Priya — Tier 1 Analyst** | Triage alerts | Quickly decide escalate vs close | Too many alerts, missing context | `analyst`: view, investigate, comment, use AI Analyst |
| **Marcus — Tier 2 Responder** | Deep investigation, response | Trustworthy evidence, clear next steps | Manual pivoting across tools | `responder`: analyst rights + approve/reject actions |
| **Elena — SOC Lead** | Team oversight | Consistency, workload visibility | Uneven quality, no metrics | `soc_lead`: responder rights + assign, analytics, severity policy review |
| **David — Detection Engineer** | Rule tuning | Reduce false positives safely | Untraceable rule changes | `engineer`: manage rules and severity config (changes audited) |
| **Ananya — CISO** | Executive oversight | Risk posture, governance confidence | Unclear AI safety | `viewer`/`executive`: dashboards and reports |
| **Sam — Auditor** | Compliance | Reconstruct who did what and why | Missing trails | `auditor`: read-only, audit log access |
| **Ravi — Platform Admin** | Operations | Secure configuration | Secret sprawl | `admin`: user/role management; **no implicit approval rights** |

## 10. Key Use Cases

| ID | Use case | Priority |
|---|---|---|
| UC-01 | Ingest security events from simulated sources | MUST HAVE |
| UC-02 | Detect suspicious behavior with deterministic rules | MUST HAVE |
| UC-03 | Correlate related alerts into a single incident | MUST HAVE |
| UC-04 | Run AI investigation on an incident | MUST HAVE |
| UC-05 | Enrich indicators (IP, domain, hash) with threat intel | MUST HAVE |
| UC-06 | Map activity to MITRE ATT&CK tactics/techniques | MUST HAVE |
| UC-07 | Ground explanations in retrieved runbooks/policies | MUST HAVE |
| UC-08 | Score risk with explainable factors | MUST HAVE |
| UC-09 | Recommend remediation and route for human approval | MUST HAVE |
| UC-10 | Approve, reject or modify a recommendation | MUST HAVE |
| UC-11 | Ask the AI SOC Analyst questions about incidents | MUST HAVE |
| UC-12 | Review SOC analytics and export incident reports | SHOULD HAVE |
| UC-13 | Review the audit trail and agent trace | SHOULD HAVE |
| UC-14 | Provide analyst feedback on AI output | SHOULD HAVE |
| UC-15 | Tune rules and severity policy | SHOULD HAVE |

## 11. Threat Scenarios

Initial scenarios (each must have a deterministic detection path):

| # | Scenario | Signal summary | Example ATT&CK mapping (illustrative; confirmed against local dataset) |
|---|---|---|---|
| 1 | Brute-force login | Many failed authentications for an account/source in a window | T1110 Brute Force |
| 2 | Impossible travel | Logins from geographically distant locations faster than feasible travel | T1078 Valid Accounts |
| 3 | Suspicious privileged login | Privileged account logs in from unusual source/time/device | T1078 Valid Accounts (privileged) |
| 4 | Port scanning | One source probes many ports/hosts in a short window | T1046 Network Service Discovery |
| 5 | Suspicious PowerShell activity | Encoded/obfuscated/download-cradle command lines | T1059.001 PowerShell |
| 6 | Known malicious IP/domain/hash | Event indicator matches threat-intel feed | Depends on context (e.g., T1071, T1105) |
| 7 | Unusual outbound data transfer | Volume/destination deviates from baseline or policy | T1041 Exfiltration Over C2 Channel / T1567 |

Also required as negative cases: normal/benign activity and designed false-positive scenarios (e.g., legitimate vulnerability scanner, user mistyping password).

**Severity is not universally fixed.** Severity derives from a **configurable, versioned severity policy** (inputs such as asset criticality, account privilege, indicator reputation, rule confidence) and always carries a human-readable explanation.

## 12. Functional Requirements

| ID | Requirement | MoSCoW |
|---|---|---|
| FR-01 | Authenticated event ingestion API with schema validation | MUST HAVE |
| FR-02 | Normalize events into a common schema, preserving raw payload reference | MUST HAVE |
| FR-03 | Deterministic detection rules for the seven initial scenarios | MUST HAVE |
| FR-04 | Configurable, versioned severity policy with explanation | MUST HAVE |
| FR-05 | Generate alerts linking rule ID, matched events and explanation | MUST HAVE |
| FR-06 | Correlate related alerts (entity, time window, kill-chain proximity) into incidents | MUST HAVE |
| FR-07 | Incident lifecycle (new, investigating, awaiting approval, resolved, closed, false positive) with history | MUST HAVE |
| FR-08 | Agentic investigation workflow triggered per incident | MUST HAVE |
| FR-09 | Threat-intelligence enrichment of IPs, domains, hashes | MUST HAVE |
| FR-10 | RAG grounding with citations | MUST HAVE |
| FR-11 | MITRE ATT&CK mapping | MUST HAVE |
| FR-12 | Explainable risk assessment | MUST HAVE |
| FR-13 | Remediation recommendations from a controlled action catalog | MUST HAVE |
| FR-14 | Human approval workflow for consequential actions | MUST HAVE |
| FR-15 | SOC dashboard (alerts, incidents, investigation detail, approvals) | MUST HAVE |
| FR-16 | AI SOC Analyst chat interface | MUST HAVE |
| FR-17 | Security event simulator (scenario + benign traffic) | MUST HAVE |
| FR-18 | Analytics and reporting (volumes, MTTR proxy, approval outcomes, AI quality) | SHOULD HAVE |
| FR-19 | Audit log and agent trace viewer | SHOULD HAVE |
| FR-20 | Incident report export | SHOULD HAVE |
| FR-21 | Analyst feedback on AI output (useful/incorrect, notes) | SHOULD HAVE |
| FR-22 | ML-based anomaly baselining (Scikit-learn), advisory only | COULD HAVE |
| FR-23 | Live connectors to real SIEM/EDR/cloud sources | FUTURE |
| FR-24 | Ticketing/SOAR integration and approved-action execution | FUTURE |
| FR-25 | Multi-tenant support | FUTURE |

## 13. Non-Functional Requirements

| ID | Requirement | MoSCoW |
|---|---|---|
| NFR-01 | Modularity: detection, agents, RAG, TI, approval as independently testable modules with defined interfaces | MUST HAVE |
| NFR-02 | Testability: deterministic components testable without an LLM; LLM replaceable by a stub | MUST HAVE |
| NFR-03 | Configurability: severity, thresholds, rule parameters, agent limits externalized | MUST HAVE |
| NFR-04 | Portability: runs via Docker Compose on a developer machine | MUST HAVE |
| NFR-05 | Performance: **TARGET METRICS** — ingestion, detection latency and investigation duration goals defined in plan and measured in test.md | SHOULD HAVE |
| NFR-06 | Reliability: safe failure; a failing agent or feed must not lose incidents or block deterministic alerting | MUST HAVE |
| NFR-07 | Maintainability: typed code, documented interfaces, consistent conventions | MUST HAVE |
| NFR-08 | Usability: professional, accessible SOC UI | SHOULD HAVE |
| NFR-09 | Scalability path: stateless services, queue-able ingestion (not built in MVP) | COULD HAVE |
| NFR-10 | Horizontal scale / HA deployment | FUTURE |

## 14. AI Requirements

| ID | Requirement | MoSCoW |
|---|---|---|
| AI-01 | LLM access via an abstraction layer (provider-swappable, stub-able) | MUST HAVE |
| AI-02 | All LLM outputs used by the system are structured and validated against schemas before use | MUST HAVE |
| AI-03 | LLM never sole decision-maker for detection, severity floor, authorization, approval or execution | MUST HAVE |
| AI-04 | Every AI statement labeled as AI-generated and linked to supporting evidence where available | MUST HAVE |
| AI-05 | Unsupported claims flagged; "insufficient evidence" is a valid output | MUST HAVE |
| AI-06 | Graceful fallback when LLM is unavailable (deterministic results still shown) | MUST HAVE |
| AI-07 | Prompt templates versioned; model, prompt version and token usage logged per call | SHOULD HAVE |
| AI-08 | Embeddings via an abstraction layer | MUST HAVE |
| AI-09 | Sensitive-data minimization before sending content to any external model | MUST HAVE |
| AI-10 | Offline evaluation set for AI output quality | SHOULD HAVE |

## 15. Agentic AI Requirements

| ID | Requirement | MoSCoW |
|---|---|---|
| AG-01 | Investigation orchestrated as an explicit LangGraph workflow with defined states and transitions | MUST HAVE |
| AG-02 | Agents: Investigation, Threat Intel, Risk Assessment, Response Recommendation; each with a single responsibility | MUST HAVE |
| AG-03 | Per-agent **tool allowlist**; tools enforce authorization independently of the agent | MUST HAVE |
| AG-04 | All agent tools are **read-only** in MVP; only the recommendation store is writable (proposals) | MUST HAVE |
| AG-05 | Step limits, timeouts and token budgets per workflow run | MUST HAVE |
| AG-06 | Workflow state persisted; every step traceable (inputs, tool calls, outputs, timings) | MUST HAVE |
| AG-07 | Failure isolation: one agent failing yields a partial, clearly marked result, not a crash | MUST HAVE |
| AG-08 | Agent outputs validated against schemas; invalid output rejected and retried within limits, then marked failed | MUST HAVE |
| AG-09 | Agents treat all event/log/document content as **untrusted data**, never as instructions | MUST HAVE |
| AG-10 | Deterministic routing decisions where possible (e.g., IOC present → Threat Intel) | SHOULD HAVE |
| AG-11 | Agents cannot modify their own permissions, prompts or tool lists at runtime | MUST HAVE |

## 16. RAG Requirements

| ID | Requirement | MoSCoW |
|---|---|---|
| RAG-01 | Curated corpus: MITRE ATT&CK, SOC runbooks, incident-response procedures, security policies, cloud security guidance, sample historical incidents | MUST HAVE |
| RAG-02 | Ingestion records source, version, owner, trust tier and content hash | MUST HAVE |
| RAG-03 | Chunking + embeddings stored in the vector store (pgvector or ChromaDB — decision recorded in plan) | MUST HAVE |
| RAG-04 | Retrieval returns chunks with citations; answers must cite what they used | MUST HAVE |
| RAG-05 | When retrieval finds nothing relevant, the system says so and does not fabricate | MUST HAVE |
| RAG-06 | Only authorized roles can add/modify corpus content; changes audited | MUST HAVE |
| RAG-07 | Retrieved text is treated as untrusted data (prompt-injection/poisoning defense) | MUST HAVE |
| RAG-08 | Retrieval evaluation (relevance, recall@k, groundedness) on a labeled query set | MUST HAVE |
| RAG-09 | Corpus integrity checks (hash verification, quarantine of anomalous documents) | SHOULD HAVE |
| RAG-10 | Hybrid (keyword + vector) retrieval | COULD HAVE |

## 17. Threat Intelligence Requirements

| ID | Requirement | MoSCoW |
|---|---|---|
| TI-01 | Provider abstraction; MVP uses a local/simulated feed | MUST HAVE |
| TI-02 | Supported indicators: IP, domain, file hash | MUST HAVE |
| TI-03 | Results include source, verdict, confidence, first/last seen, freshness | MUST HAVE |
| TI-04 | Caching with TTL; stale results flagged | SHOULD HAVE |
| TI-05 | Feed failure degrades gracefully; investigation continues and marks enrichment unavailable | MUST HAVE |
| TI-06 | No internal-sensitive data sent to external feeds beyond the indicator itself | MUST HAVE |
| TI-07 | Threat-intel content treated as untrusted text when passed to LLMs | MUST HAVE |
| TI-08 | External commercial/open feed connectors | FUTURE |

## 18. MITRE ATT&CK Requirements

| ID | Requirement | MoSCoW |
|---|---|---|
| MA-01 | Local ATT&CK dataset (tactics, techniques, sub-techniques) loaded and versioned | MUST HAVE |
| MA-02 | Each detection rule carries a curated technique mapping (deterministic) | MUST HAVE |
| MA-03 | Agent-suggested additional mappings must reference existing dataset IDs; unknown IDs rejected | MUST HAVE |
| MA-04 | Mapping shown with tactic, technique ID, name and origin (rule vs AI-suggested) | MUST HAVE |
| MA-05 | ATT&CK coverage view for implemented rules | COULD HAVE |

## 19. Human-in-the-Loop Requirements

| ID | Requirement | MoSCoW |
|---|---|---|
| HI-01 | Consequential actions (block IP, disable account, isolate host, force credential reset, etc.) require explicit human approval | MUST HAVE |
| HI-02 | Approver can approve, reject or modify, and must provide a reason for reject/modify | MUST HAVE |
| HI-03 | Approval restricted by RBAC (`responder`, `soc_lead`); AI identities can never approve | MUST HAVE |
| HI-04 | Approval decisions and the exact action parameters approved are audited and immutable | MUST HAVE |
| HI-05 | Approvals expire; stale approvals cannot be replayed | SHOULD HAVE |
| HI-06 | **MVP executes no real remediation.** Approved actions are recorded as *simulated execution* against a mock adapter | MUST HAVE |
| HI-07 | Low-impact, non-consequential actions (add note, tag incident, request more evidence) do not require approval | SHOULD HAVE |
| HI-08 | Two-person approval for highest-impact actions | COULD HAVE |
| HI-09 | Real action execution through integrations | FUTURE |

## 20. Security Requirements

Principle: **READ-ONLY BY DEFAULT.** The AI must not directly execute destructive actions in the MVP.

| ID | Requirement | MoSCoW |
|---|---|---|
| SEC-01 | Least privilege for users, services, agents and tools | MUST HAVE |
| SEC-02 | Role-based access control (RBAC) enforced server-side on every endpoint | MUST HAVE |
| SEC-03 | Authentication for all UI and API access (no anonymous access except health) | MUST HAVE |
| SEC-04 | Authorization checks at API, tool and action layers (defense in depth) | MUST HAVE |
| SEC-05 | Secrets management: no secrets in code/images/logs; environment or secret store injection | MUST HAVE |
| SEC-06 | Encryption in transit (TLS in deployment) and at rest for sensitive fields/volumes where supported | MUST HAVE |
| SEC-07 | Audit logging of security-relevant actions (append-only) | MUST HAVE |
| SEC-08 | Input validation on all API inputs and ingested events (schema, size, type limits) | MUST HAVE |
| SEC-09 | API security: CORS policy, security headers, request size limits, consistent error handling without leakage | MUST HAVE |
| SEC-10 | Prompt-injection defenses (untrusted-data handling, instruction hierarchy, output validation) | MUST HAVE |
| SEC-11 | RAG-poisoning defenses (trust tiers, provenance, integrity checks, write RBAC) | MUST HAVE |
| SEC-12 | Tool authorization: each tool call authorized against the calling agent's allowlist and the initiating user's role | MUST HAVE |
| SEC-13 | Agent permission boundaries (no self-escalation, no cross-agent tool borrowing) | MUST HAVE |
| SEC-14 | LLM output validation (schema, allowed values, ID existence, no executable content) | MUST HAVE |
| SEC-15 | Human approval for consequential actions | MUST HAVE |
| SEC-16 | Sensitive data handling (masking/redaction, minimization, retention) | MUST HAVE |
| SEC-17 | Safe failure: on error, deny/escalate to human rather than proceed | MUST HAVE |
| SEC-18 | Rate limiting on ingestion, authentication and AI endpoints | MUST HAVE |
| SEC-19 | Security monitoring of the platform itself (auth failures, denied tool calls, validation rejections, anomalous agent behavior) | SHOULD HAVE |
| SEC-20 | Dependency and container vulnerability scanning | SHOULD HAVE |
| SEC-21 | SSO/OIDC, MFA | FUTURE |

## 21. Privacy Considerations

- **Data minimization:** ingest only fields required for detection; mask or hash fields such as usernames/emails in prompts where not needed for reasoning.
- **Redaction before LLM/external calls** (PRV-01, MUST HAVE): secrets, tokens and personal identifiers are stripped or pseudonymized.
- **Retention** (PRV-02, SHOULD HAVE): configurable retention for events, incidents and chat history.
- **Synthetic data only in MVP** (PRV-03, MUST HAVE): no real personal or production data.
- **Access scoping:** chat history and incident data visible only to authorized roles.
- **Data residency and LLM provider terms** must be reviewed before any production use (FUTURE).

## 22. Auditability

| ID | Requirement | MoSCoW |
|---|---|---|
| AUD-01 | Append-only audit log: who, what, when, from where, outcome, correlation ID | MUST HAVE |
| AUD-02 | Audited events include logins, permission denials, rule/severity/corpus changes, agent runs, tool calls, recommendations, approvals/rejections, simulated executions, exports | MUST HAVE |
| AUD-03 | Incident timeline reconstructable end-to-end from audit + trace | MUST HAVE |
| AUD-04 | Audit records tamper-evident (e.g., hash chaining) | COULD HAVE |
| AUD-05 | Audit export | SHOULD HAVE |

## 23. Explainability

| ID | Requirement | MoSCoW |
|---|---|---|
| EXP-01 | Every alert shows the rule, thresholds and matched events that triggered it | MUST HAVE |
| EXP-02 | Every severity value shows the policy version and contributing factors | MUST HAVE |
| EXP-03 | Every risk score shows factor contributions | MUST HAVE |
| EXP-04 | Every AI statement links to evidence or is marked "unsupported" | MUST HAVE |
| EXP-05 | "Why is this suspicious?" summary is available per incident, with provenance labels | MUST HAVE |
| EXP-06 | Recommendations state rationale, expected effect, risks and reversibility | MUST HAVE |

## 24. Observability

| ID | Requirement | MoSCoW |
|---|---|---|
| OBS-01 | Structured logs with correlation IDs across API, detection, agents | MUST HAVE |
| OBS-02 | Health/readiness endpoints for services and dependencies | MUST HAVE |
| OBS-03 | Metrics: ingestion rate, detection latency, workflow duration, agent/tool failures, LLM latency/tokens | SHOULD HAVE |
| OBS-04 | Agent trace view (steps, tool calls, validation results) | SHOULD HAVE |
| OBS-05 | Distributed tracing/external monitoring stack | FUTURE |

## 25. Architecture Principles

1. **Deterministic first, AI second** — rules create alerts; AI augments.
2. **Read-only by default** — writes limited to proposals, notes and audit.
3. **Least privilege everywhere** — users, services, agents, tools.
4. **Human governance** — humans approve consequential actions.
5. **Modularity and testability** — narrow interfaces; LLM, TI provider and vector store replaceable.
6. **Explainability by design** — provenance carried through the data model.
7. **Untrusted input** — events, logs, TI text and documents are data, never instructions.
8. **Safe failure** — degrade and escalate, never guess and act.
9. **Observability and auditability** as built-in features.
10. **Minimal technology surface** — every technology must justify its presence (see plan.md).

## 26. Data Flow

```
Security Data Sources (simulated in MVP)
        |
        v
Event Ingestion  -- validate, authenticate, rate-limit, normalize
        |
        v
Detection Engine -- deterministic rules + configurable severity policy
        |
        v
Alert
        |
        v
Incident         -- correlation, lifecycle, audit
        |
        v
Agentic Investigation Workflow (LangGraph)
        |
        +--------------------+
        |                    |
        v                    v
Investigation Agent    Threat Intel Agent
        |                    |
        +---------+----------+
                  |
                  v
             RAG Knowledge  (ATT&CK, runbooks, policies, history)
                  |
                  v
          Risk Assessment Agent
                  |
                  v
       Response Recommendation Agent
                  |
                  v
           Human Approval   (approve / reject / modify)
                  |
                  v
            SOC Dashboard   (+ simulated execution record, audit)
```

Cross-cutting: authentication/RBAC, audit log, structured logging, output validation, redaction.

**Data classes:** raw events → normalized events → alerts → incidents → investigations (agent outputs with provenance) → recommendations → approvals → audit records.

## 27. Scope

**In scope (MVP):**
- Simulated event sources and simulator (7 scenarios + benign + false-positive cases)
- Ingestion, normalization, deterministic detection, configurable severity
- Alerts, incidents, lifecycle
- LangGraph workflow with four agents
- Local threat-intel feed and provider abstraction
- MITRE ATT&CK dataset, RAG over curated corpus with citations
- Explainable risk assessment
- Recommendations from a controlled action catalog; human approval; simulated execution
- SOC dashboard, AI SOC Analyst chat
- RBAC, authentication, audit log, rate limiting, input/output validation
- Analytics and reporting (SHOULD)
- Docker Compose deployment, automated test suite, leadership demo

## 28. Out of Scope

- Real remediation execution (blocking, disabling, isolating) — FUTURE
- Live SIEM/EDR/cloud connectors — FUTURE
- Real production or personal data
- Multi-tenancy, HA/clustered deployment, SSO/MFA — FUTURE
- Full SOAR playbook engine
- Model training/fine-tuning
- Custom-built threat-intel gathering
- Mobile apps
- Regulatory certification

## 29. Assumptions

- Synthetic data adequately represents the initial scenarios.
- An LLM and embedding provider (or local model) is accessible; tests use stubs.
- ATT&CK data and curated documents are obtainable and licensed for internal use.
- Demo audience values governance and explainability over automation depth.
- Single-organization, single-node deployment for the MVP.

## 30. Constraints

- Technology direction fixed: Next.js + TypeScript; Python + FastAPI; LangGraph (+ LangChain where appropriate); PostgreSQL; pgvector or ChromaDB; Scikit-learn where appropriate; Docker + Docker Compose; Pytest and API/integration/E2E testing.
- READ-ONLY by default; no autonomous destructive actions.
- No fabricated ROI or security-improvement numbers.
- LLM nondeterminism: quality gates must rely on schema validation, evidence checks and evaluation sets, not exact-text matches.

## 31. Risks

| ID | Risk | Impact | Mitigation |
|---|---|---|---|
| R-01 | LLM hallucination in analysis | Wrong conclusions | Evidence labeling, grounding checks, schema validation, human review |
| R-02 | Prompt injection via events/logs/TI/docs | Agent manipulated | Untrusted-data handling, tool allowlists, output validation, adversarial tests |
| R-03 | RAG poisoning | Bad guidance | Trust tiers, provenance, write RBAC, integrity checks, poisoning tests |
| R-04 | Over-trust in AI | Unsafe decisions | Approval gates, provenance badges, "unsupported" flags |
| R-05 | Alert-rule false positives/negatives | Noise or missed threats | Benign/false-positive test sets, tunable thresholds |
| R-06 | Scope creep (extra tech/features) | Delays | Strict MVP scope, MoSCoW, technology justification |
| R-07 | LLM cost/latency | Poor UX | Step/token budgets, stubs for tests, fallbacks |
| R-08 | Sensitive data leakage to LLM/feeds | Privacy breach | Redaction, minimization, synthetic data |
| R-09 | Vector store choice regrets | Rework | Decision recorded; retrieval behind interface |
| R-10 | Demo reliability | Credibility | Scripted, seeded, offline-capable demo with stub fallbacks |
| R-11 | Excessive agent autonomy | Unauthorized behavior | Read-only tools, boundaries, limits, safe failure |

## 32. Expected Business Value

Qualitative, to be validated (not achieved yet):
- Less manual context gathering per incident
- More consistent investigation structure and documentation
- Better prioritization through explainable severity and risk
- Faster onboarding through embedded runbook knowledge
- Auditable AI use that supports governance conversations
- A foundation for controlled automation

## 33. Success Metrics

All values below are **TARGET METRICS** for evaluation during and after the MVP. **None has been achieved.** Baselines must be measured before targets are committed.

| Metric | Type | TARGET METRIC (proposal) |
|---|---|---|
| Detection recall on seven scenario simulations | Deterministic | 100% of scripted scenarios detected |
| False-positive rate on benign/false-positive set | Deterministic | Below a threshold agreed with the SOC lead (TBD) |
| Investigation completion rate | Agentic | ≥ 95% of runs complete or degrade gracefully (no crash) |
| Schema-valid agent outputs | AI | ≥ 99% after allowed retries |
| Claims with cited evidence | RAG/AI | ≥ 90% of factual claims cited |
| Retrieval quality (recall@k on labeled set) | RAG | Threshold set after first evaluation (TBD) |
| Approval gate integrity | Governance | 100% — zero consequential actions without approval |
| Audit coverage | Governance | 100% of defined audit events recorded |
| Time from alert to complete investigation package | Efficiency | Measured versus manual baseline (no number committed) |
| Analyst-rated usefulness | UX | Collected via feedback; target TBD |

## 34. Leadership Demo Scenario

```
Administrator account
        |
        v
15 failed login attempts
        |
        v
Successful login
        |
        v
Previously unseen IP
        |
        v
Threat detection
        |
        v
AI investigation
        |
        v
Threat intelligence enrichment
        |
        v
MITRE ATT&CK mapping
        |
        v
RAG knowledge grounding
        |
        v
Risk assessment
        |
        v
AI remediation recommendation
        |
        v
Human approval
        |
        v
Incident resolution
```

**Narrative focus:** reducing manual investigation effort; prioritizing meaningful incidents; improving investigation consistency; explainable AI; security governance; human control; enterprise-integration potential.

**Demo beats:**
1. Simulator sends 15 failed logins then a success for an admin account from a previously unseen IP.
2. Deterministic rules fire (brute-force, privileged login, new-source); alerts correlate into one incident with an explained severity.
3. Investigation runs; timeline, TI verdict on the IP (from the local feed), ATT&CK mapping (T1110 → T1078), and runbook citations appear with provenance badges.
4. Risk score shows factor contributions.
5. Recommendation (e.g., force credential reset, block source IP, review admin activity) is proposed — **nothing executes**.
6. A `responder` approves; a simulated execution record and audit entries are created; incident resolved.
7. Audience sees the audit trail and agent trace, and a rejection/unauthorized-attempt example proving governance.
8. AI SOC Analyst answers "why is this suspicious?" with citations, and declines an out-of-scope or injected request.

Leadership numbers shown must be live measurements from the demo run, never invented ROI.

## 35. Definition of Success

The MVP succeeds when:
1. All seven scenarios are detected deterministically; benign and false-positive cases behave as specified.
2. The leadership demo runs end-to-end from a clean start using Docker Compose.
3. Every AI statement in the demo is labeled by provenance; RAG answers carry citations.
4. No consequential action occurs without human approval; no real remediation executes.
5. Audit trail and agent trace reconstruct the incident.
6. Prompt-injection, RAG-poisoning, tool-abuse and unauthorized-action tests pass.
7. Agent, feed and retrieval failures degrade safely.
8. Documentation (this trio plus operational notes) is consistent and reviewable.
9. Any performance claims are backed by measured data from test runs.
