# PROPOSED_ARCHITECTURE.md – LASAK EDU

## 1. High-Level Architecture
```
[Client Browser - Responsive Desktop/Tablet/Mobile]
        │
        ▼
[Frontend Application - React / Next.js + TypeScript + Tailwind CSS]
  ├── Student Portal (Dashboard, World Map, Topic Player, Simulations, AI Tutor, Workflow Builder, Capstone)
  ├── Staff / Mentor Portal (Assigned Students, Submission Review Queue, Analytics)
  └── Admin Portal (Users, RBAC, CMS for 18 Modules, Gamification Rules, Reports, Certificates)
        │
        ▼ (REST / Server Actions + Strict RBAC Middleware)
[Backend API Layer]
  ├── Auth & RBAC Service
  ├── Course & Progression Engine (Server-validated unlocks)
  ├── Assessment & Gamification Engine (Idempotent XP, Badges, Streaks)
  ├── Simulation Data & Scoring Engine (Labeled educational datasets)
  ├── AI Tutor Proxy Service (Context-injected, rate-limited, no client keys)
  ├── Safe Workflow Simulator (Declarative node runner, no arbitrary code exec)
  ├── Assignment & Review Service (Uploads, URLs, Staff approvals)
  └── Certificate & Verification Service
        │
        ▼
[Relational Database (PostgreSQL / Prisma ORM recommended)]
  └── Users, Roles, Courses, Phases, Modules, Topics, Progress, Attempts,
      Assignments, Submissions, Reviews, XP Transactions, Badges, Notifications,
      AI Conversations, Workflows, Executions, Capstone Projects, Certificates, Audit Logs
```

## 2. Design System (Google Stitch Reference)
- **Theme:** Dark navy background (`#0B1020` / `#0F172A`), glassmorphism cards (`rgba(255,255,255,0.04)` with subtle border).
- **Accents:** Electric Blue (`#3B82F6`), Purple Gradient (`#8B5CF6` → `#6366F1`), Teal (`#14B8A6`), Gold (`#F59E0B` for Boss nodes & achievements).
- **Node States:**
  - `COMPLETED`: Green indicator + checkmark
  - `CURRENT`: Glowing blue/purple pulse
  - `LOCKED`: Muted grey + lock icon
  - `BOSS`: Large gold special node

## 3. Core Course Structure (4 Phases, 18 Modules)
- **Phase 1 – Master Digital Marketing:** Modules 01–09 (Fundamentals, Website/Landing Pages, SEO, Content, Social Media, Google Ads, Meta Ads, Email Marketing, Web Analytics & GA4)
- **Phase 2 – Understand & Apply AI:** Modules 10–11 (AI Tools & Fact-Check, Marketing Prompt Library)
- **Phase 3 – Learn AI Agents for Marketing:** Modules 12–17 (Paper Design, AI Agents for DM, First Automated Workflow, Weekly Report Agent, Lead Management System, Security & Risk Plan)
- **Phase 4 – Build Your Capstone:** Module 18 (Final Capstone – AI-Powered Digital Marketing Agent)

## 4. Key API Groups
- `/api/auth/*` – Register, login, logout, session, profile
- `/api/courses/*` – Phases, modules, topics, world map state
- `/api/progress/*` – Topic step completion, video progress, unlock check
- `/api/assessments/*` – Quiz/challenge submission, server-side scoring, attempt history
- `/api/simulations/*` – Simulation datasets, action evaluation, simulated results
- `/api/gamification/*` – XP ledger, badges, streaks, leaderboard
- `/api/assignments/*` – Student submissions, file/URL uploads
- `/api/staff/*` – Assigned students, review queue, approve/revision/reject
- `/api/admin/*` – CRUD for users, roles, courses, modules, topics, XP rules, reports
- `/api/ai-tutor/*` – Context-aware chat (rate-limited, English/Tamil)
- `/api/workflows/*` – Save/validate/simulate AI agent workflows, execution logs
- `/api/capstone/*` – 15-deliverable workspace save/submit/review
- `/api/certificates/*` – Generate, download, public verification by ID

## 5. Security Principles
- Never trust client-side scores, XP, or unlock flags.
- Idempotent XP transaction table (`source_type` + `source_id` unique per user).
- File upload validation (size, MIME type, safe storage).
- Rate limiting on AI Tutor and auth endpoints.
- Declarative workflow simulation only (no `eval` or arbitrary server code).
- Audit logging for approvals, rejections, role changes, and certificates.
