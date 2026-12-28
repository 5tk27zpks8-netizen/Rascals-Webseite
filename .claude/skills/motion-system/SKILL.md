---
name: motion-system
description: Motion-Tokens des 3D-Teamshops (Dauer/Easing aus Briefing §6) anwenden und prüfen; GSAP-Muster für unterbrechbare Bewegungen, Trägheit, Einrasten, reduzierte Bewegung. Verwenden beim Bauen oder Ändern von Animationen in teamshop-3d.
---

# Motion-System

Einzige Quelle: `teamshop-3d/src/motion/tokens.ts` (`motion.<token>`, `physics.*`, `token(name)` liefert bei `prefers-reduced-motion` eine 0,2-s-Überblendung).

| Token | Dauer | Easing | Wofür |
|---|---|---|---|
| hoverTurn | 0,45 s | power3.out | Hover Seite → Front |
| neighbourShift | 0,5 s | power3.out | Nachbarn weichen aus |
| flight | 0,75 s | expo.inOut | Stange → Detail |
| dimOthers | 0,4 s | power2.out | Andere dimmen/Unschärfe |
| infoIn | 0,35 s ab 65 % des Flugs, Versatz 0,05 s | power2.out | Text |
| variant | 0,8 s | power2.inOut | Farb-/Variantenwechsel |
| carousel | 0,7 s | power3.inOut | Karussell |
| blurSwap | 0,4 s | power2.out | Blur-Swap |
| gate | 1,2 s | power2.inOut | Rolltor |
| enterStore | 1,6 s | expo.inOut | Kamera in den Laden |

## Regeln
- **Unterbrechbar:** `gsap.to(obj, { ...token('hoverTurn'), overwrite: 'auto' })` – nie auf das Ende warten; Zustände sind Ziele, keine Abläufe.
- **Ziehen:** Geschwindigkeit messen, beim Loslassen mit `physics.dragFriction` ausrollen und auf das nächste Teil/0°/180° einrasten (`gsap.utils.snap`). Pendel ≤ `physics.maxSwingDeg`.
- **Überlappung:** Text startet bei `flight.duration * infoIn.startAt`.
- **Stoff schwingt** über den Vertex-Shader (`uSway`, `uTime`), nicht über Knochen.
- **Reduzierte Bewegung:** `token()` benutzen; Flüge werden Überblendungen.

## Prüfen
`cd teamshop-3d && node ../.claude/skills/motion-system/scripts/check_tokens.mjs` vergleicht `tokens.ts` mit `scripts/spec.json` und meldet fest verdrahtete Dauern im Code.
