# PROJECT_AUDIT.md – LASAK EDU (Phase 0 Audit)

> **Status:** Initial Planning Baseline  
> **Target Repository:** GitHub `adhithyan2` (exact repo URL pending confirmation)  
> **Reference Source:** `https://github.com/Akilesh1708/padimate.git` (not cloned per user instruction)  
> **Design Reference:** Google Stitch Project `7939609544731329575`

## 1. Current Workspace State
- Local workspace path: `c:\Users\acer\OneDrive\文档\p1`
- Current contents: Empty (no existing source files, `package.json`, database schema, or git remote configured yet).
- Because the workspace is currently empty and the upstream PadiMate repo was not cloned, **no existing code has been audited directly yet**. Once the `adhithyan2` repository URL or existing source code is added to this workspace, this audit will be updated with file-by-file findings.

## 2. Audit Scope Checklist (To Verify Once Code Is Present)
- [ ] Frontend framework, routing, state management, and styling system
- [ ] Backend framework, API routes, and middleware
- [ ] Database engine, ORM/schema, and migration setup
- [ ] Authentication, session handling, and RBAC implementation
- [ ] Existing student, staff/mentor, and admin features
- [ ] Reusable UI components (cards, modals, charts, navigation)
- [ ] Existing AI integrations and environment variables
- [ ] Deployment configuration (Vercel / CI / env vars)
- [ ] Test suite and coverage baseline

## 3. Initial Gap Assessment (Target: LASAK EDU vs Typical LMS Baseline)
1. **Features Likely Reusable (Pending Code Inspection):** Auth flow, basic user profiles, base layout shell, dashboard widgets, routing structure.
2. **Features Needing Customization:** Branding (PadiMate → LASAK EDU), dark-navy/electric-blue/purple/teal/gold Stitch design system, digital marketing terminology and metrics.
3. **Missing Core Features (To Build):**
   - Candy Crush-inspired 4-phase, 18-module Course World Map
   - 6-step Topic Learning Engine (Learn → Watch → Explore → Practice → Challenge → Results)
   - Digital Marketing Simulation Engine (SEO Detective, Keyword Research, Google Ads, Meta Ads, GA4, Email, Social Media, AI Fact-Check)
   - Context-aware AI Tutor (English + optional Tamil)
   - Visual AI Agent Workflow Builder (sandboxed simulation)
   - Practical Assignment System with Staff Review Queue
   - Boss Challenges & Final Capstone Workspace
   - Certificate Generation & Verification
4. **Security Concerns to Enforce:**
   - Server-side validation for scores, XP, streaks, and level unlocks (idempotent XP transactions)
   - No client-side secrets or arbitrary server-side execution of student workflows
   - Strict RBAC for Student, Staff/Mentor, and Admin routes
   - Input & file upload validation, audit logs for approvals and certificate issuance

## 4. Major Technical Risks
| Risk | Impact | Mitigation |
| --- | --- | --- |
| No existing source code in workspace yet | High | Confirm `adhithyan2` repo URL or copy starter code before Phase 1 |
| Client-side XP/score tampering | High | Compute scores, XP, and unlocks exclusively on backend inside DB transactions |
| Confusing simulated vs real ad/GA4 data | Medium | Clearly badge all simulation screens as "Simulated Educational Data" |
| Arbitrary workflow execution | High | Execute student AI workflows only via safe, declarative node simulator |
| Scope creep across 18 modules + simulations | High | Build reusable templates/engines first, then seed modular content |
