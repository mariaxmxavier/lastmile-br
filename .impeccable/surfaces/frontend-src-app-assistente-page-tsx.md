---
version: 1
slug: "frontend-src-app-assistente-page-tsx"
primary_target: "frontend/src/app/assistente/page.tsx"
related_targets: ["frontend/src/features/assistant"]
---

# Assistente (/assistente)

Mode: Operate. Register: App (iFood Entregador). Build path: code-led. The task file (tasks/10-screen-assistant) is the user-confirmed brief.

## Direction contract

THESIS: A help chat that answers the courier's actual problem in one glance and offers the next tap. It refuses the scripted support menu ("Pergunte para o Jhow" shortcut grids) and the generic chatbot landing with a hero illustration; the conversation itself is the screen from the first frame.

OWN-WORLD: iFood App register only. Surface-50 field, white assistant bubbles with a 1px line-200 border, courier bubbles in red-50 with ink-900 text, iFood red reserved for quick-reply chip outlines, the send button and "Tentar de novo". Alert-500 marks an unsent message. System stack, 16/24 body, 13/16 uppercase screen header. No cream, no display type, no gradients.

STORY: The courier understands this is where route problems get solved, types or taps a starter ("Cliente não atende"), sees the answer and the next suggested step as chips, and keeps going without retyping. A failed send keeps their words and offers one retry.

FIRST VIEWPORT: Centered 13px uppercase header "ASSISTENTE" with a one-line subtitle, then the greeting bubble left-aligned at the top, three starter chips under it (48px, red outline, wrapping), and the composer pinned directly above the bottom nav: full-width 48px input plus a 48px round red send button. The primary action is the composer and the chips.

FORM: chat log with suggested replies; seed: none (pinned) "the visual world is ESTABLISHED and pinned by the user (iFood)". Signature interaction: tapping a chip sends it instantly, the chip row collapses, and a three-dot typing bubble holds the place where the reply lands. Motion grammar: 200ms ease-out rise-in for new bubbles; typing dots pulse; all motion off under prefers-reduced-motion.

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance
