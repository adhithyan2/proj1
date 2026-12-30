# LASAK XP Economy (Increment 7)

All XP is awarded once via the ledger (`lasak_xp_transactions`,
unique idempotency key). Retries never farm XP.

## XP available course-wide (seeded defaults)

| Source | Per item | Count | Total |
|---|---:|---:|---:|
| Topic steps (6 steps split topic reward) | 60–120/topic | 63 topics | 5,400 |
| Practice activities (first pass) | 20 | 63 | 1,260 |
| Challenge activities (first pass) | 40 | 63 | 2,520 |
| Boss activities (first pass) | 100 | 17 | 1,700 |
| Module 10 fact-check activity | 60 | 1 | 60 |
| Assignments (staff approved) | 50 | 18 | 900 |
| Module completion bonuses | 200–600 | 18 | 5,540 |
| Google Ads simulation boss mastery | 300 | 1 | 300 |
| P1 simulations (first mastery each) | 200 | 5 | 1,000 |
| Capstone approval | 500 | 1 | 500 |
| Badges | 50–300 | 7 | 950 |
| **Total** | | | **≈20,130** |

A typical 4-topic module yields ≈1,010 XP (360 steps + 80 practice
+ 160 challenge + 100 boss + 50 assignment + ~260 module bonus).

## Level curve

`level_xp` setting default **1000** (was 500 before Increment 7,
which levelled roughly twice per module and topped out near level
41). At 1000 XP/level a student levels about once per module and
finishes the course around **level 21**. Level 1 starts at 0 XP;
`level = xp // level_xp + 1`. Admins can change `level_xp`
(50–100000) in settings; existing XP totals are unaffected, only
the displayed level/next-level distance changes. Seed migration:
an existing setting still at the old 500 default is moved to 1000;
any other admin-chosen value is left alone.

## Badges

Seeded badge XP rewards (previously 0): First Steps 50; SEO
Explorer / Content Creator / Social Star 100; Ads Strategist /
Agent Builder 150; Capstone Champion 300. Scaled by the
`badge_xp_multiplier` setting (default 1), awarded once per badge.

## Balancing notes

- Assessment XP (practice/challenge/boss/simulations ≈6,840) is
  ~34% of total, so mastery matters more than clicking through
  steps, but completion still progresses the map.
- Module bonuses (5,540) reward finishing whole modules; capstone
  module bonus (600) + approval (500) makes the finale the single
  biggest milestone.
- Revisit after a student pilot: watch median XP/module, level
  distribution at module boundaries, and whether assignment XP
  (staff-dependent) creates waiting frustration.
