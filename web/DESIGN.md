---
# gstack: design-md-format=spec
name: Orqa V1 UI Design Tokens
description: Surface tokens measured from Orqa Design/webdesignreference.html (the exact visual reference) and docs/spec/08-step5-ui-spec.md §3. Dark is the default theme; [data-theme="light"] swaps the same variable names to the light-* values.
version: 1.0.0
colors:
  bg: "#09090b"
  bg-panel: "#18181b"
  bg-elevated: "#27272a"
  border: "#27272a"
  text: "#fafafa"
  text-muted: "#a1a1aa"
  accent: "#8b5cf6"
  accent-soft: "#8b5cf620"
  danger: "#ef4444"
  success: "#22c55e"
  warning: "#f59e0b"
  info: "#3b82f6"
  danger-soft: "#ef44441a"
  success-soft: "#22c55e1a"
  warning-soft: "#f59e0b1a"
  info-soft: "#3b82f61a"
  scrim: "rgba(0, 0, 0, 0.6)"
  on-accent: "#ffffff"
  brand-a: "#a78bfa"
  brand-b: "#8b5cf6"
  brand-c: "#6d28d9"
  light-bg: "#ffffff"
  light-bg-panel: "#f4f4f5"
  light-bg-elevated: "#ffffff"
  light-border: "#e4e4e7"
  light-text: "#18181b"
  light-text-muted: "#71717a"
  light-accent: "#7c3aed"
  light-accent-soft: "#7c3aed15"
  light-danger: "#dc2626"
  light-success: "#16a34a"
  light-warning: "#d97706"
  light-info: "#2563eb"
  light-danger-soft: "#dc262614"
  light-success-soft: "#16a34a14"
  light-warning-soft: "#d9770614"
  light-info-soft: "#2563eb14"
  light-scrim: "rgba(24, 24, 27, 0.4)"
typography:
  body:
    fontFamily: "Inter, system-ui, -apple-system, sans-serif"
    fontSize: "14px"
    fontWeight: 400
    lineHeight: 1.5
  secondary:
    fontFamily: "Inter, system-ui, -apple-system, sans-serif"
    fontSize: "13px"
    fontWeight: 400
    lineHeight: 1.5
  caption:
    fontFamily: "Inter, system-ui, -apple-system, sans-serif"
    fontSize: "12px"
    fontWeight: 400
    lineHeight: 1.45
  page-title:
    fontFamily: "Inter, system-ui, -apple-system, sans-serif"
    fontSize: "20px"
    fontWeight: 700
    letterSpacing: "-0.2px"
    lineHeight: 1.25
  section-title:
    fontFamily: "Inter, system-ui, -apple-system, sans-serif"
    fontSize: "16px"
    fontWeight: 700
    lineHeight: 1.35
  brand:
    fontFamily: "Inter, system-ui, -apple-system, sans-serif"
    fontSize: "17px"
    fontWeight: 700
    letterSpacing: "0.2px"
    lineHeight: 1.3
  mono:
    fontFamily: "JetBrains Mono, ui-monospace, SFMono-Regular, Menlo, monospace"
    fontSize: "12.5px"
    fontWeight: 400
    lineHeight: 1.6
  chat-user:
    fontFamily: "Inter, system-ui, -apple-system, sans-serif"
    fontSize: "13.5px"
    fontWeight: 400
    lineHeight: 1.6
  chat-agent:
    fontFamily: "Inter, system-ui, -apple-system, sans-serif"
    fontSize: "13.5px"
    fontWeight: 400
    lineHeight: 1.65
  composer:
    fontFamily: "Inter, system-ui, -apple-system, sans-serif"
    fontSize: "13.5px"
    fontWeight: 400
    lineHeight: 1.55
  chip:
    fontFamily: "JetBrains Mono, ui-monospace, SFMono-Regular, Menlo, monospace"
    fontSize: "11.5px"
    fontWeight: 400
    lineHeight: 1.5
  group-heading:
    fontFamily: "Inter, system-ui, -apple-system, sans-serif"
    fontSize: "12px"
    fontWeight: 700
    letterSpacing: "0.8px"
    lineHeight: 1.4
    textTransform: uppercase
rounded:
  xs: "4px"
  sm: "5px"
  md: "6px"
  lg: "8px"
  xl: "10px"
  composer: "14px"
  full: "999px"
  bubble-user: "12px 12px 3px 12px"
  bubble-agent: "3px 12px 12px 12px"
spacing:
  space-1: "4px"
  space-2: "8px"
  space-3: "12px"
  space-4: "16px"
  space-5: "20px"
  space-6: "24px"
  space-8: "32px"
  space-10: "40px"
  space-12: "48px"
  topbar: "48px"
  sidebar: "236px"
  page-gutter: "26px"
  page-column: "1180px"
  chat-column: "860px"
  changes-min: "300px"
components:
  button-primary:
    background: "{colors.accent}"
    color: "{colors.on-accent}"
    borderRadius: "{rounded.md}"
    padding: "7px 13px"
    fontSize: "13px"
    fontWeight: 600
    border: "1px solid transparent"
  button-secondary:
    background: "{colors.bg-elevated}"
    color: "{colors.text}"
    borderColor: "{colors.border}"
    borderRadius: "{rounded.md}"
    padding: "7px 13px"
    fontSize: "13px"
    fontWeight: 600
  button-danger:
    background: "{colors.danger}"
    color: "{colors.on-accent}"
    borderRadius: "{rounded.md}"
    padding: "7px 13px"
    fontSize: "13px"
    fontWeight: 600
  icon-button:
    width: "30px"
    height: "30px"
    borderRadius: "{rounded.md}"
    color: "{colors.text-muted}"
  chip:
    fontFamily: "JetBrains Mono, ui-monospace, SFMono-Regular, Menlo, monospace"
    fontSize: "{typography.chip.fontSize}"
    background: "{colors.bg-elevated}"
    borderColor: "{colors.border}"
    borderRadius: "{rounded.sm}"
    padding: "2px 8px"
    color: "{colors.text-muted}"
  status-pill:
    borderRadius: "{rounded.full}"
    padding: "2px 9px"
    fontSize: "12px"
    fontWeight: 600
    workingColor: "{colors.info}"
    waitingColor: "{colors.warning}"
    idleColor: "{colors.text-muted}"
    doneColor: "{colors.success}"
    exitedColor: "{colors.danger}"
  card:
    background: "{colors.bg-panel}"
    borderColor: "{colors.border}"
    borderWidth: "1px"
    borderRadius: "{rounded.xl}"
  modal:
    background: "{colors.bg-elevated}"
    borderColor: "{colors.border}"
    borderRadius: "{rounded.xl}"
    boxShadow: "0 12px 40px rgba(0, 0, 0, 0.5), 0 2px 8px rgba(0, 0, 0, 0.4)"
  input:
    background: "{colors.bg}"
    borderColor: "{colors.border}"
    borderRadius: "{rounded.lg}"
    padding: "8px 11px"
    fontSize: "14px"
  toast:
    background: "{colors.bg-elevated}"
    borderColor: "{colors.border}"
    borderRadius: "{rounded.lg}"
    padding: "10px 12px"
  chat-header:
    height: "40px"
    padding: "0 10px 0 14px"
    borderColor: "{colors.border}"
  user-bubble:
    background: "{colors.accent-soft}"
    borderColor: "{colors.accent}"
    color: "{colors.text}"
    borderRadius: "{rounded.bubble-user}"
    padding: "9px 13px"
    fontSize: "{typography.chat-user.fontSize}"
    lineHeight: 1.6
    maxWidth: "78%"
  agent-bubble:
    background: "{colors.bg-panel}"
    borderColor: "{colors.border}"
    color: "{colors.text}"
    borderRadius: "{rounded.bubble-agent}"
    padding: "10px 14px"
    fontSize: "{typography.chat-agent.fontSize}"
    lineHeight: 1.65
    maxWidth: "92%"
  agent-label:
    color: "{colors.accent}"
    fontSize: "11px"
    fontWeight: 700
    letterSpacing: "0.5px"
    textTransform: uppercase
  streaming-caret:
    background: "{colors.accent}"
    width: "7px"
    height: "14px"
    borderRadius: "1px"
  system-note:
    color: "{colors.text-muted}"
    fontSize: "12px"
  composer-shell:
    background: "{colors.bg-panel}"
    borderColor: "{colors.border}"
    borderRadius: "{rounded.composer}"
    padding: "6px"
  composer-input:
    background: "{colors.bg}"
    borderColor: "{colors.border}"
    borderRadius: "{rounded.xl}"
    padding: "8px 8px 6px"
  composer-send:
    width: "30px"
    height: "30px"
    borderRadius: "{rounded.full}"
    background: "{colors.accent}"
    color: "{colors.on-accent}"
  delivery-chip-failed:
    color: "{colors.danger}"
    background: "{colors.danger-soft}"
    borderRadius: "{rounded.full}"
    fontSize: "10.5px"
    fontWeight: 700
  delivery-chip-queued:
    color: "{colors.warning}"
    background: "{colors.warning-soft}"
    borderRadius: "{rounded.full}"
    fontSize: "10.5px"
    fontWeight: 700
  processing-indicator:
    color: "{colors.info}"
    fontSize: "12px"
    dotSize: "7px"
  jump-button:
    background: "{colors.accent}"
    color: "{colors.on-accent}"
    borderRadius: "{rounded.full}"
    fontSize: "12px"
    fontWeight: 700
    padding: "6px 13px"
  error-banner:
    background: "{colors.danger-soft}"
    color: "{colors.danger}"
    fontSize: "13px"
    padding: "8px 16px"
  chat-column:
    maxWidth: "860px"
    gap: "12px"
  chat-empty:
    iconSize: "74px"
    titleSize: "18px"
---

# Orqa V1 — Design Tokens

## Overview

Orqa is a compact, local-first developer tool: dense operational surfaces, hairline borders, a single violet accent, and near-black surfaces. The visual source of truth is `Orqa Design/webdesignreference.html`; the written spec is `docs/spec/08-step5-ui-spec.md` §3. All values in this file are copied verbatim from the reference's `:root` and `[data-theme="light"]` token blocks and its component CSS.

Dark is the default theme (`<html data-theme="dark">`); the light theme swaps the same CSS variable names for the `light-*` values. Theme selection lives in `localStorage` under `orqa.theme` and is mirrored on `data-theme`.

The reference's own token block remains the authority for the app stylesheet (`web/src/styles/ref.css`); this document records it so new Phase 13 surfaces (workspace header, chat, composer) reuse the same tokens instead of inventing new ones.

Measurement note: gstack's `design-measure site` engine could not run in this environment (`sharp` is not installed in the gstack install), so the palette was not pixel-sampled. The values below come directly from the reference's CSS custom properties, which are the exact authored tokens.

## Colors

| Token | Dark (default) | Light | Used for |
|---|---|---|---|
| `--bg` | `#09090b` | `#ffffff` | Page ground, input wells, code blocks |
| `--bg-panel` | `#18181b` | `#f4f4f5` | Cards, chat bubbles (agent), composer shell, sidebar tint |
| `--bg-elevated` | `#27272a` | `#ffffff` | Secondary buttons, chips, menus, modals, toasts |
| `--border` | `#27272a` | `#e4e4e7` | Hairlines on every surface |
| `--text` | `#fafafa` | `#18181b` | Primary text |
| `--text-muted` | `#a1a1aa` | `#71717a` | Secondary text, timestamps, icons |
| `--accent` | `#8b5cf6` | `#7c3aed` | Primary actions, active nav, agent label, caret |
| `--accent-soft` | `#8b5cf620` | `#7c3aed15` | User bubble fill, active nav fill, focus ring glow |
| `--danger` | `#ef4444` | `#dc2626` | Errors, failed delivery, exited status |
| `--success` | `#22c55e` | `#16a34a` | Done, success toasts, connected |
| `--warning` | `#f59e0b` | `#d97706` | Submitting delivery, queued chip, waiting status |
| `--info` | `#3b82f6` | `#2563eb` | Working status, processing indicator |
| `--danger-soft` | `#ef44441a` | `#dc262614` | Error banners, failed chips, danger hover |
| `--success-soft` | `#22c55e1a` | `#16a34a14` | Done pill, connected tints |
| `--warning-soft` | `#f59e0b1a` | `#d9770614` | Needs-you pill, queued chip, banners |
| `--info-soft` | `#3b82f61a` | `#2563eb14` | Working pill, info banners, ambient wash |
| `--scrim` | `rgba(0, 0, 0, 0.6)` | `rgba(24, 24, 27, 0.4)` | Modal overlay |
| `--on-accent` | `#ffffff` | `#ffffff` | Text and icons on filled accent surfaces |
| brand gradient | `#a78bfa` → `#8b5cf6` → `#6d28d9` | same | Orqa gem mark only |

Status colors are used consistently everywhere (pill, dot, border, group): working = info, waiting_for_human = warning, idle = text-muted, done = success, exited = danger, not_started = dashed border in text-muted.

## Typography

- UI face: `Inter` (variable), fallback `system-ui, -apple-system, sans-serif`.
- Code, paths, branches, chips, keycaps: `JetBrains Mono` (variable), fallback `ui-monospace, SFMono-Regular, Menlo, monospace`.
- Both fonts are loaded from `https://cdn.jsdelivr.net/fontsource/fonts/...` with `font-display: swap` (already in `ref.css`).
- Scale in use: 12 caption · 13 secondary · 13.5 chat/composer body · 14 app body · 16 section title · 20 page title · 17 brand. The spec's scale lists 24 for the brand; the reference renders the brand wordmark at 17px — the reference wins for rendered values.
- Headings are bold (700); labels/pills are 600; chat text is regular weight at 1.6–1.65 line-height.
- Chat body text is `13.5px`; user bubble line-height 1.6, agent bubble 1.65; the composer textarea is `13.5px` at 1.55.

## Layout

- App grid: 48px topbar, 236px sidebar, 1fr main; `grid-template-areas: "top top" / "side main"`; viewport locked at `100dvh`, `overflow: hidden` on body.
- Workspace (`/worktrees/:worktreeId`) is `.page.ws-mode`: fixed-height flex column — `.ws-head` (header) then `.ws-body` two-pane split.
- Two-pane split: chat pane ~60% and changes-pane ~40% (`--split: 60%`), changes-pane min-width 300px, 5px resize gutter, collapsible.
- Below 1024px: tabs `Chat | Changes` (`?tab=`), panes stack full width, split gutter hidden. Below 768px: page padding shrinks, composer sticks to the bottom.
- Chat content column max-width 860px, centered; list gap 12px; scroll padding 18px 18px 8px.
- Composer: outer 14px radius shell, 6px padding, 10px inner input box, toolbar row with 30px circular send button; textarea min-height 24px, max-height `min(40vh, 340px)`.
- Spacing grid: 4px (`4/8/12/16/20/24/32/40/48`); component padding values in the reference stay exact (e.g. button 7×13, bubble 9×13, agent bubble 10×14).
- Page shell: `.page-pad` max-width 1180px, padding 22px 26px 60px.
- Chat bubbles: user right-aligned (`max-width: 78%`), agent left-aligned (`max-width: 92%`).

## Elevation & Depth

- Cards, panels, chat bubbles, composer: 1px hairline border only, no shadow.
- Shadows appear only on floating layers: `.modal`, `.menu`, `.toast`, `#tooltip`, `.jumpbtn`, and the mobile sidebar drawer: `--shadow: 0 12px 40px rgba(0,0,0,0.5), 0 2px 8px rgba(0,0,0,0.4)` (light: `0 12px 40px rgba(24,24,27,0.18), 0 2px 8px rgba(24,24,27,0.1)`).
- Topbar uses `color-mix(in srgb, var(--bg) 82%, transparent)` + `backdrop-filter: blur(8px)`.
- Ambient page wash: fixed pseudo-element with two radial gradients (accent-soft top-left, info-soft top-right), pointer-events none.
- Modals sit over `--scrim` with `backdrop-filter: blur(3px)`.
- Focus: 2px `--accent` outline with 2px offset (`:focus-visible`); inputs use accent border + 3px accent-soft glow on focus.
- Status changes animate color only (150ms); no layout jumps.

## Shapes

- Radius scale: 4px (badges/keycaps), 5px (chips, copy buttons, menu items), 6px (buttons, icon buttons, inputs-in-line, nav links), 8px (inputs, textareas, selects, file lists, diff boxes, toasts, tool cards), 10px (cards, modals, permission cards), 14px (composer shell), 999px (pills, delivery chips, needs badge, send button, jump button, status dots are circles).
- Chat bubble corners are asymmetric: user `12px 12px 3px 12px`; agent `3px 12px 12px 12px`.
- Dots: 7px status pill dot, 8px sidebar status dot, both circles and `flex: none`.
- `--split: 60%` on `:root` (55% below 1280px).

## Components

- **Workspace header** (`.ws-head`): breadcrumb to project, worktree name, branch chip `${branch} ← ${baseBranch}`, `StatusPill`, action buttons; padding 10px 16px, hairline bottom, panel-tinted translucent background.
- **Chat scroll + list** (`.chat-wrap`, `.chat-scroll`, `.chat-list`): the only scroll region; max-width 860px centered; 12px gap between events; `fadein 0.18s` event entry.
- **User bubble** (`.ev-user`): right-aligned; accent-soft fill with accent-tinted border; 13.5px text; metadata row (timestamp + delivery chip) below, 11px muted.
- **Delivery states** (`.dchip`): `failed` = danger text on danger-soft with border (shows Retry button); the reference also styles `queued` (amber) but the FIFO queue is P15 scope — not built in P13.
- **Agent bubble** (`.ev-agent`): left-aligned; "ORQA" style accent uppercase label (11px, letter-spacing .5px); panel fill, hairline border, 13.5px/1.65 text; streaming caret (.caret 7×14 accent, blink 1s) appended while streaming; finalizes when the turn ends. Plain text only in P13 (`white-space: pre-wrap`, word-break).
- **System note** (`.ev-system`): centered 12px muted text with 34px hairlines on both sides.
- **Processing indicator** (`.proc`): above the composer, 12px info-colored row with pulsing 7px dot: "Agent is working…".
- **Composer** (`.composer`): panel-tinted top bar; centered 860px column; 14px-radius outer shell holding a 10px-radius bordered input box; borderless auto-grow textarea (max `min(40vh, 340px)`); toolbar with send button (30px accent circle) right-aligned; hint line under the box — `Enter to send · Shift+Enter for a new line`; disabled send when empty/disconnected; helper text appears when busy explanation is relevant (no queue UI in P13).
- **Jump-to-latest** (`.jumpbtn`): floating accent pill at bottom center, shown only when scrolled away from the bottom.
- **Chat empty state** (`.chat-empty`): centered gem box 74px radius 22px, wordmark, headline 18px.
- **Status pill** (`.pill` + `.st-*`): 12px/600, 2px 9px padding, full radius, 7px dot; pulsing dot only for working/waiting_for_human.
- **Buttons**: primary = accent fill + white text; secondary = elevated fill + hairline border; ghost = muted text; danger = danger fill; danger-outline = danger text + 45% danger border. Small 12px/4×9 padding, xs 11.5px/2×7.
- **Chips**: mono 11.5px, 2px 8px padding, 5px radius, elevated fill, hairline border, truncate via middle-ellipsis.
- **Modals / toasts / banners**: modal 10px radius on elevated; toast 8px radius, left 3px status border; banner full-width tinted strip with hairline bottom.

Phase 13 scope reminders: no tool-call cards, thinking blocks, plan cards, diffs (P16); no permission cards/strip (P14 — permission requests are rejected backend-side); no FIFO queue/lifecycle banners (P15).

## Do's and Don'ts

- Do use the existing CSS classes from `web/src/styles/ref.css` and the tokens above; do not invent new colors or radii.
- Do keep the chat column at 860px max and the workspace as a fixed-height two-pane layout (chat left, changes placeholder right) with the 1024px tabs breakpoint.
- Do keep user bubbles right-aligned with accent-soft fill and agent bubbles left-aligned with panel fill and hairline border.
- Do keep Enter = send and Shift+Enter = newline in the composer; disable sending when trimmed-empty or disconnected; double-send guarded.
- Do keep auto-scroll only when the user is near the bottom; otherwise show the floating jump button.
- Do render agent messages as plain text with `white-space: pre-wrap`; no markdown renderer in V1.
- Don't add a terminal, xterm, PTY or shell surface anywhere.
- Don't build P14 (permissions), P15 (queue/lifecycle banners) or P16 (rich chat renderers) features early.
- Don't use pure black/white for new colors outside the token block, don't add glow washes, and don't animate layout properties.
- Don't use raw hex values in new components — reference the existing CSS custom properties.
