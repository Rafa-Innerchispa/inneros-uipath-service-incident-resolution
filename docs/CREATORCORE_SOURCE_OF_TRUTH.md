# CreatorCore source-of-truth for InnerOS Mission Control

> Source recovery audit, 2026-11-24. This is a reference map, not an authorization to alter CreatorCore production or reuse private backups publicly.

## Exact first-party codebase found

- GitHub repository: [Rafa-Innerchispa/creatorcore-website](https://github.com/Rafa-Innerchispa/creatorcore-website) (PRIVATE).
- **Do not use `main` as the definitive visual baseline**. Main is an earlier archived production baseline (`6effcda33734851cac54fdc2a641caeac7f6a237`).
- Current visually refined work is retained on branch [`codex/creatorcore-labels-and-display`](https://github.com/Rafa-Innerchispa/creatorcore-website/tree/codex/creatorcore-labels-and-display); Notion documents deployed static code commit `48042d95f1e885d4b5d0b90594eb2933493d45d5` on 2026-11-14. A branch head can differ from deployed commit. Audit live site before claiming exact synchronization.
- Relevant staged ancestors:
  - `codex/creatorcore-photo-finish` PR #5, immersive photographic hero.
  - `codex/creatorcore-living-components` PR #6, animated components.
  - `codex/creatorcore-labels-and-display` PR #7, localized glowing glass display and labels.

## Reuse these **real** files and design decisions

| Source file in reference branch | What it provides |
| --- | --- |
| `site/index.html` | Existing CreatorCore production information architecture, original headline/hero/CTA and bilingual routing |
| `site/en/index.html` | Real English version; adjust InnerOS's default to EN |
| `site/assets/site.css` | Primary corporate design system: `--ink:#192127; --paper:#f5f4ef; --muted:#626d74; --line:#d9ded9; --night:#11171d; --cyan:#a4e4de; --coral:#f1a18a; --violet:#bab4ef; --radius:5px`, DM typography, headings and editorial layout |
| `site/assets/home-20261106.css` | Full-art hero image positioning and responsive masks, preserving original 1672x941 composition |
| `site/assets/site.js` | Responsive menu, keyboard escape, data-node map controls, filtering |
| `site/assets/creatorcore-motion/site-motion-54cf07d37931.css` | Existing authentic motion component styling, pause, progressive text, brand core, mobile fallbacks |
| `site/assets/creatorcore-motion/site-motion-2390c0d162d9.js` | Existing authentic reduced-motion pause/orchestration and dynamic effects; avoid breaking consent/runtime |

**Notion documentation**:
- [CreatorCore recovered baseline and Living Lab](https://app.notion.com/p/410cb2deeb0f81228f75e58816b03095)
- [CreatorCore label polish release](https://github.com/Rafa-Innerchispa/creatorcore-website/blob/codex/creatorcore-labels-and-display/docs/RELEASE-LABEL-POLISH.md)
- [CreatorCore living components release](https://github.com/Rafa-Innerchispa/creatorcore-website/blob/codex/creatorcore-living-components/docs/RELEASE-LIVING-COMPONENTS.md)

## Visual direction for Mission Control

1. Recover CreatorCore's *composition*, not just its palette. Its identity uses a dark immersive hero illustration with controlled motion, large negative space, restrained type and strong hierarchy, not piles of audit cards.
2. Reuse approved CSS design tokens and original-owned imagery where appropriate; do not substitute a generic fabricated icosahedron for CreatorCore's polished composition.
3. Use one powerful art-directed hero with meaningful action. Move detailed run logs, JSON receipts and the 14-node BPMN to subordinate screens/tabs. Preserve honest distinctions: historical UiPath Cloud run #759796922 uses SIMULATED_SANDBOX remediation, independent hosting test genuinely operated in isolated cPanel folder.
4. English by default for new visitors; full Spanish option. Keep JS-generated messages, errors, map labels and aria content localized.
5. Reference real CreatorCore motion strategy: photo base + subtle timed layers and fallback to real image under prefers-reduced-motion or disabled effects.
6. Implement in this isolated Mission Control branch; do **not** deploy to CreatorCore, alter its PRs, or ship its private server backups in public artifacts.
7. Verify real screenshots desktop/mobile and source/deployment parity before any Mission Control production change.

## Immediate engineering caveats

- Readable frontend source and CSS are accessible via GitHub connector; local AMD server shell and the host deployment filesystem are **not** directly exposed by current RalfIA Small allowlisted capabilities to ChatGPT. Agent-side execution must be delegated or gateway access explicitly established.
- Mission Control itself still needs independent authenticated Cloud E2E verification before claiming the cloud flow directly remediated the hosting.
