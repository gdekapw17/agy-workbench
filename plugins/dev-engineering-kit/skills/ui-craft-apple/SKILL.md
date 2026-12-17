---
name: ui-craft-apple
description: >-
  Universal UI/UX craft skill combining Apple Fluid Interface & Human Interface
  Design principles (instant response, interruptible spring motion, materials,
  optical typography, accessibility) with strict Anti-AI-Slop UI standards for
  web and mobile interfaces. Layer with any project-specific design system when
  present.
---

# UI Craft: Apple Fluid Interface & Anti-AI-Slop (`ui-craft-apple`)

Apply this skill whenever designing, prototyping, implementing, refactoring, or reviewing any user interface across web (HTML/CSS, React, Next.js, Vue, Svelte, Laravel Blade, Tailwind) or mobile (React Native/Expo, Flutter, native).

> **Project Design System Overlay:** If the active workspace already defines a design system, theme file, or token spec (e.g., `DESIGN_SYSTEM.md`, `theme.ts`, `tailwind.config.*`), treat the project's colors, typography, and brand tokens as authoritative while applying these interaction, layout, accessibility, and anti-slop standards.

---

## 1. Anti-AI-Slop UI Standards (Zero Generic AI Aesthetic)

Interfaces must look intentionally crafted for real users and their domain — never like a generic AI template.

### Forbidden (AI UI Slop)

- **Generic default aesthetics:** Never default to purple/indigo-to-cyan neon gradients, glowing background blobs, or arbitrary dark-mode glassmorphism unless the brand explicitly calls for it.
- **Card-inside-card soup:** Avoid wrapping every piece of content in nested bordered cards, redundant shadows, and repetitive uniform 3-column bento grids with no visual hierarchy.
- **Decorative noise:** Never scatter decorative emojis in UI headings (`🚀`, `✨`, `🔥`), meaningless sparkle icons, fake KPI counters, or ornamental badges that carry no real user value.
- **Bloated hero chrome on utility screens:** On dashboards, forms, and operational apps, put actionable content and real workflow above the fold — never bury utility under oversized marketing banners.
- **Vague generic copy:** Avoid lazy labels (`Home`, `Submit`, `More Info`, `Item 1`). Use direct, specific labels that name the object and action (`Projects`, `Save Invoice`, `Export PDF`).
- **Happy-path-only design:** Never ship a screen that only works with idealized short dummy text and ignores empty, loading, error, validation, and long-text overflow states.

### Required (Intentional Craft)

- **Restrained color & clear focal point:** Use a calm neutral canvas, **1** primary accent for the main action per screen, and semantic colors strictly for real meaning (success, warning, danger, info).
- **Hierarchy through space, weight, and contrast:** Group related elements by proximity; place every control directly next to what it affects. Use whitespace to separate sections before reaching for extra borders or dividers.
- **Complete real-world states:** Every interactive view must handle:
  1. **Empty state** (clear explanation + primary next action, never a blank screen).
  2. **Loading state** (layout-preserving skeleton or inline indicator, zero jarring jumps).
  3. **Inline validation & actionable errors** (tell the user *what* went wrong and *how* to fix or retry).
  4. **Long-text & narrow-viewport resilience** (`min-width: 0`, `text-overflow: ellipsis` / `numberOfLines`, responsive wrapping so labels, numbers, and buttons never collide).
- **Wayfinding:** Every screen clearly answers: *Where am I? What can I do here? How do I get back or undo?* Never trap the user.

---

## 2. Apple Human Interface Foundations

Reason about UI decisions using these eight foundations:

1. **Purpose:** Every element must earn its space. Remove anything that consumes attention without serving the user's goal.
2. **Agency & Forgiveness:** Keep the user in control. Prefer easy **Undo** over nagging confirmation modals; reserve confirmation dialogs strictly for genuinely destructive, irreversible actions.
3. **Responsibility:** Ask for permissions/data transparently at the moment of need, and guard risky actions with previews or clear warnings.
4. **Familiarity:** Honor platform conventions and consistent placement so elements that look the same behave the same everywhere in the app.
5. **Flexibility:** Adapt cleanly to the platform and input mode (touch ergonomics on mobile vs. dense keyboard/pointer workflows on desktop).
6. **Simplicity (Not Hollow Minimalism):** Strip clutter so the core task shines, without hiding essential context or burying frequent actions behind cryptic icons. Show the primary path first, advanced options one level deeper.
7. **Craft:** Every spacing step, alignment, radius, border, and state transition is deliberate — misaligned icons, jittery scrolls, or broken rotation/resize layouts erode trust.
8. **Delight:** Earned through speed, clarity, and fluid responsiveness — never tacked-on confetti or gimmicky animations.

---

## 3. Fluid Response, Direct Manipulation & Spring Motion

An interface feels physical and responsive when motion reacts immediately, carries momentum, and stays interruptible.

### Instant Response & Gestures

- **Respond on pointer/touch-down, not release:** Show press feedback immediately (`transform: scale(0.97)` / active highlight), then commit the action on release. Eliminate artificial delays and unnecessary debounces on direct input.
- **1:1 direct tracking:** Dragged elements (sheets, sliders, drawers) must move continuously with the pointer/finger from the exact grab offset — never snap to center or wait until release to animate.
- **Gesture hysteresis:** Require a small movement threshold (~10px) before locking a drag direction, and allow canceling a tap by dragging off-target before release.
- **Soft boundaries (rubber-banding):** Apply progressive resistance past scroll/drag edges instead of a jarring hard stop:
  `rubberband(overshoot, dim, c = 0.55) = (overshoot * dim * c) / (dim + c * |overshoot|)`

### Interruptible Springs Over Fixed Timers

- **Always interruptible:** Never lock out user input during a transition. Any moving sheet, modal, or panel must be redirectable mid-flight from its **live on-screen position**, never jumping from a stale logical target.
- **Spring defaults:**
  - **Standard UI movement / state change:** Critically damped (**no bounce**): `damping: 1.0`, `response: 0.3–0.4s` (or CSS subtle `150–220ms ease-out` for non-gesture micro-transitions).
  - **Momentum-driven gestures (flick, swipe, bottom-sheet throw):** Slight overshoot only because the user injected momentum: `damping: ~0.8`, `response: 0.3–0.4s`.
- **Velocity handoff & momentum projection:** Pass release velocity into the spring and snap to the target nearest the projected resting point:
  `projected = current + ((velocityPxPerSec / 1000) * d) / (1 - d)` (with `d ≈ 0.998` for natural scroll feel, `0.99` snappier).
- **Spatial consistency:** Enter and exit along the same path (slides in from right → dismisses to right), and anchor popovers/menus (`transform-origin`) to the control that triggered them.
- **Frame-level performance:** Animate only compositor-friendly properties (`transform`, `opacity`). Never animate `top`/`left`/`width`/`height` on interactive paths.

---

## 4. Materials, Depth & Visual Hierarchy

- **Purposeful translucency:** Use translucent layers (`backdrop-filter: blur()` + semi-transparent surface + subtle luminous edge) for floating toolbars, sticky headers, or sheets where content scrolls underneath — **never stack one translucent surface on top of another** (legibility collapses).
- **Dim to focus, offset to flow:** Pair blocking modals with a dimming scrim; use non-blocking side panels without a scrim when users should continue interacting with main content.
- **Soft scroll edges over harsh lines:** Prefer subtle shadow or edge-fade separation when scrolling under sticky chrome rather than heavy 1px divider boxes everywhere.
- **High-contrast vibrancy:** Over translucent or tinted surfaces, increase text contrast and weight slightly rather than using washed-out gray text.

---

## 5. Typography & Numerical Clarity

- **Size-specific tracking & leading:** Tighten letter-spacing slightly on large headings (`-0.02em` to `-0.03em`) with tight line-height (`1.05–1.2`); keep body copy near `0` tracking with comfortable line-height (`1.45–1.6`); add slight positive tracking on tiny uppercase labels (`+0.04em`).
- **Build hierarchy as a set:** Combine weight + size + color contrast + spacing rather than relying on font size alone.
- **Tabular numbers everywhere:** Always apply `font-variant-numeric: tabular-nums` (or platform equivalent) on currency amounts, tables, dates, timers, percentages, and counters so digits align vertically and never jitter when values update.
- **Respect user font scaling:** Prefer relative units (`rem`/`em` or platform Dynamic Type scaling) over rigid pixel containers so larger text settings never clip or overlap.
- **System font by default:** Use the platform's native system font stack (`system-ui`, `-apple-system`, San Francisco / Roboto) unless a deliberate project brand typeface is specified.

---

## 6. Accessibility & Ergonomics (Non-Negotiable)

Bake these into every component from the start — never as an afterthought:

- **Touch targets:** Minimum **`44×44px`** hit area for every interactive control (add invisible hit slop/padding if the visual icon is smaller).
- **Reduced motion (`prefers-reduced-motion: reduce`):** Replace slides, springs, and parallax with short opacity cross-fades (`~150–200ms`) or instant transitions; drop elastic overshoot while preserving status feedback.
- **Reduced transparency & high contrast:** Honor `prefers-reduced-transparency: reduce` (switch blur layers to solid surfaces) and `prefers-contrast: more` (stronger borders and text contrast).
- **Keyboard & focus clarity (Web/Desktop):** Preserve logical tab order, visible `:focus-visible` rings, `Escape` to dismiss overlays, and WCAG AA contrast (`>= 4.5:1` body text, `>= 3:1` large text and UI controls).

---

## 7. Quick Pre-Ship UI Craft Checklist

Before considering any UI task done, verify:

1. **No AI slop:** Neutral calm canvas, clear single focal action, zero decorative emoji clutter, zero unnecessary nested cards.
2. **Real states covered:** Empty, loading, inline validation, actionable error, and long-text ellipsis/wrap checked.
3. **Interactive feel:** Instant press feedback, interruptible transitions, symmetric enter/exit, compositor-only animations (`transform`/`opacity`).
4. **Typography & numbers:** Clear hierarchy, `tabular-nums` on all numeric/date values, no text collision on small screens.
5. **Accessibility:** `>= 44px` hit targets, `prefers-reduced-motion` fallback, clear contrast and keyboard focus.
