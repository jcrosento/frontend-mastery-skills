# How to judge a redesign

## Choose a direction from evidence

Start with the guest's hardest decision, the owner's promise, the real content and the project's written rules. A screenshot of today's site is a baseline. Record a short source list with each reference's creator, URL or local file, date, permission, principle to borrow and what to avoid. Label a proposal as a hypothesis until it is tested.

| Source | What to learn | What to keep separate |
| --- | --- | --- |
| Existing brand guide, identity, photos, CSS, product data | Recognizable assets, working patterns, operational constraints | Approved rules versus legacy exceptions |
| A direct alternative and a best-in-class example from another industry | How they explain the choice, establish trust or recover from mistakes | Observed facts versus assumptions about performance |
| Owner-provided references or licensed libraries | Scale, typography, image crops, rhythm and interaction patterns | Reusing principles versus reusing someone else's artwork |

Use `fe-competitor` to examine public alternatives, `fe-inspect` to measure an approved reference and `fe-inspire` or `fe-pinterest` for supplied boards or saved pages under their access rules. Do not assume a gallery connector or media rights. If no external references are available, name that gap. Do not claim any searches you did not run.

Show three options using the same content, task and device. A narrow change can stay within the existing brand.

1. **Preserve.** Keep the approved identity and fix a demonstrable obstacle.
2. **Refine.** Normalize semantic tokens and component hierarchy. Explain which exceptions remain.
3. **Explore.** For a requested rebrand, use `fe-concept` to compare alternatives and shortlist one distinctive treatment. Give the reference, rationale and risk. Keep a plain fallback.

A useful motif explains something. For a two-way crossing, a line joining the departure, overnight stops and arrival can reverse with the route selector. Preserve the ordered text if decoration or animation is removed. Check whether people can still identify the port, total and next action without coaching.

The report's global settings editor is a specimen. Use the actual product page and a second template to test a chosen direction before a broad rollout. Export separate `brand.json` files for alternatives, including the motif, voice and source notes. Reopen a selected file with `--brand`. CSS exports are proposed variables, never an instruction to install a font or apply a global change.

## What to borrow from a visual builder

Use the [Bricks Style Manager](https://academy.bricksbuilder.io/builder/features/style-manager/), [Theme Styles](https://academy.bricksbuilder.io/builder/styling/theme-styles/), [components](https://academy.bricksbuilder.io/builder/features/components/) and [templates](https://academy.bricksbuilder.io/builder/features/an-intro-to-templates/) as a model for organizing decisions. Keep the current stack unless migration is explicitly requested.

| Layer | Implementation rule | Check before rollout |
| --- | --- | --- |
| Variables and scales | Map primitives to semantic roles such as text, surface, action, link, focus, success and error. Express size, spacing and radius as a small scale. | Check every text and control state on its actual background. A palette alone has no accessibility score. |
| Theme styles | Set typography, links, forms, media, default gutters and breakpoints once. Scope exceptions to the smallest context. | Identify winning declarations at each breakpoint. Keep a global change out of a single-page fix. |
| Classes and components | Give recurring patterns one owner, named variants, typed content and accessible states. | Exercise short, long, omitted, unavailable, loading and failed data. |
| Conditional templates | Record the predicate, priority, exclusions and fallback for the shell, archive and detail templates. | Enumerate affected URLs and detect holes or overlapping matches. Review language variants. |
| Dynamic content | Bind repeated cards, prices, dates, imagery and policy links to the existing source. | Change one fixture and check list, detail, checkout summary and structured data together. |
| Local exceptions | Name the reason, scope, owner and expiry of one-off overrides. | Review the generated diff and prove unaffected templates stayed stable. |

For an existing Bricks site, use `fe-wp-audit` and the site's authorized editing surface on staging. A public crawl cannot reconstruct the saved template conditions, WordPress database or editor permissions. For code sites, use `fe-system` and `fe-editable`, with page data kept separate from rendering.

## Evidence before making a quality claim

| Claim | Minimum evidence | When missing |
| --- | --- | --- |
| The source matches production | Exact domain, configured repository and branch, successful canonical deployment and full GitHub revision | Say unknown or different. Confirm the actual source before an edit based on that deployment. |
| The implementation works | Same data on base and candidate, mobile and desktop before/after, actual task assertions, error and back paths, no changed backend behavior | List untested paths. A 200 response or screenshot cannot establish a completed transaction. |
| The interface is accessible and fast | Keyboard, focus order, zoom, reduced motion, semantic checks and automated accessibility checks. Repeated lab measurements on comparable devices and field data when available. | Record devices, tools, scope and missing field coverage separately. |
| The design is preferred | Independent human review or `fe-second-eye` blind comparison in both orders. Use the same task and content. | Say self-reviewed or inconclusive. The builder's score cannot stand in for the reviewer. |
| The result improves the business | Predefined success event and guardrail, observed user tasks, eligible denominator and comparable cohorts or a controlled experiment | State the hypothesis. Do not infer a lift from clicks, deployment status, passing tests or aesthetics. |

Before a broad rollout, pick an outcome and a constraint. For a booking site use confirmed paid bookings per eligible session, with wrong-route support contacts and cancellations as guardrails. Keep payments, tracking and customer data out of the visual prototype. Record errors and task success on a representative phone. Use `fe-last-eye` for the existing merge process. Its score does not demonstrate a revenue change.

## What the agent can change and learn

A bare URL yields a private review. For an explicit implementation request, verify the target, permissions, project rules and existing branch policy. Prepare one reversible change to a representative journey, preserve URLs and contracts, and compare the same tests before and after. Use a preview or sandbox with fixtures. Avoid mutating customer records. A request to edit is distinct from permission to publish or merge.

Save the selected settings and evidence with the project. Record accepted decisions, rejected alternatives, failures and their causes in `fe-memory`, then update the project's knowledge index and lessons with sanitized, reusable rules. On the next run, read those records before inventing another layout. Recheck findings after a template, traffic source or offer changes. This is a reviewable project history. No model training or automatic cross-client sharing occurs.

A hosted editor is optional. The report runs locally. For team use, put a private front end behind authentication with server-side, least-privilege connectors and isolated scan jobs. Keep reports and credentials outside public build output. Protect preview deployments too. No hosted service is installed by this feature.
