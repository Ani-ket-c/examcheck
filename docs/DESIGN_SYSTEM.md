# Calm Paper Design System

## Product feel

Quiet, warm, readable for long grading sessions. Keep the scanned answer and rubric central; keep navigation and system status restrained. Use familiar grading patterns: question-first navigation, a stable rubric beside the answer, clear marks entry, and unobtrusive progress. Reference: [Gradescope grading workflow](https://www.gradescope.com/get_started#grading-simple).

## Tokens

| Token | Light | Dark |
|---|---|---|
| Background | `#F6F5F1` | `#15191C` |
| Card | `#FBFAF7` | `#1C2226` |
| Border | `#E4E1D8` | `#2B343A` |
| Text | `#26303A` | `#E4E8EA` |
| Muted | `#5E6B76` | `#9AA7AF` |
| Primary | `#3F7D75` | `#6FB3A9` |
| Primary soft | `#E3EFEC` | `#253B38` |
| Sand | `#E9DFC9` | `#3A342A` |
| Success | `#5B8F6B` | `#76A985` |
| Warning | `#C98F3A` | `#D5A653` |
| Danger | `#B5524A` | `#D27A70` |
| Red pen (marks only) | `#B3402F` | `#E07867` |

No pure black/white. Pair status color with text/icon. Verify text contrast to WCAG AA before signoff.

## Type and spacing

- Self-host Inter for interface text; Noto Sans Devanagari fallback for Indian names/scripts. No font CDN.
- 15–16px base size, 1.6 line-height; tabular figures for marks.
- 8px spacing scale; 10–12px corners; tonal surfaces, fine borders and soft shadows.
- 150–200ms ease-out transitions. Respect `prefers-reduced-motion`.

## Shared components and behavior

- Reuse installed shadcn-svelte components and Lucide icons; avoid emoji as controls.
- Shared role-aware sidebar, breadcrumb, search/command palette, notifications, theme and account menu.
- Use skeletons, specific validation messages, empty-state illustrations, visible focus and accessible labels.
- Light, dark and system theme; font scale, reduced motion, high contrast.
- Grading comfort controls: scan brightness/warmth, focus mode, persistent keyboard shortcut help.
- Region overlays: thin 1.5px strokes, ~12% fill, 2.5px selected outline; color-safe question palette; hatch crossed-out regions, dash unreadable regions.

## Responsive rules

- Desktop: resizable full-height scan and grading panes.
- Tablet: maintain usable scan and rubric widths; allow deliberate stacked mode with persistent page/question navigation.
- Never shrink mark entry or scan controls below comfortable touch/keyboard targets.

## Current implementation gap

The app now has warm paper surfaces, a restrained teal accent, shared light/dark tokens, system theme support, font scaling, a higher-contrast preference, reduced motion, and role-specific navigation: a desktop sidebar, a compact top bar, and a small-screen navigation menu. The sign-in and professor overview were captured at desktop and phone widths in the system-dark theme; the professor overview was also checked in light theme.

The full brief is not finished yet. The desktop sidebar does not collapse; breadcrumbs, command search, notification count, self-hosted Inter/Noto Sans fonts, scan brightness/warmth controls, and grading focus mode still need work. Contrast has not been measured and accessibility has not been certified. Several older role pages and the grading workspace still need a page-by-page visual pass.
