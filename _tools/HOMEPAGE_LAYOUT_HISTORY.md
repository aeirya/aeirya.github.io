# Homepage layout history

The homepage layout selector preserves Original, Compact v1, and Compact v2 as live modes. Git tags preserve the exact source trees of each milestone, independently of later homepage content or theme changes.

| Milestone | Reference | Design |
| --- | --- | --- |
| Original (before compact) | [homepage-layout-original](https://github.com/aeirya/aeirya.github.io/tree/homepage-layout-original) | Original full sidebar and footer, before the layout selector. |
| Compact v1 | [homepage-layout-compact-v1](https://github.com/aeirya/aeirya.github.io/tree/homepage-layout-compact-v1) | Icon rail, small portrait and hover overlay; compact social links. |
| Compact v2 initial | [homepage-layout-compact-v2-initial](https://github.com/aeirya/aeirya.github.io/tree/homepage-layout-compact-v2-initial) | Folding sidebar with larger portrait and original typography. |
| Compact v2 | [homepage-layout-compact-v2](https://github.com/aeirya/aeirya.github.io/tree/homepage-layout-compact-v2) | Docked animated drawer, left-edge hover, grouped footer and stable content alignment; approved spacing defaults. |

## Evolution

- [#37](https://github.com/aeirya/aeirya.github.io/pull/37): initial compact icon rail.
- [#38](https://github.com/aeirya/aeirya.github.io/pull/38): v2 folding profile.
- [#39](https://github.com/aeirya/aeirya.github.io/pull/39): docked rather than floating expansion.
- [#40](https://github.com/aeirya/aeirya.github.io/pull/40): narrower rail, icon alignment, footer stability.
- [#41](https://github.com/aeirya/aeirya.github.io/pull/41): smoother motion, centered icons, larger portrait and grouped footer.
- [#42](https://github.com/aeirya/aeirya.github.io/pull/42) / [#43](https://github.com/aeirya/aeirya.github.io/pull/43): screen-edge hover and balanced rail positioning.
- [#44](https://github.com/aeirya/aeirya.github.io/pull/44): interactive spacing controls.
- Final v2: sidebar margin 0.70, article alignment 0.30; consume existing whitespace before pushing content; hide the toolkit by default.

## Layout toolkit

Open https://aeirya.github.io/?layout-tools=1 on desktop to preview v2 and adjust its spacing.
The sliders range from 0 to 1. Sidebar margin is a fraction of the original left margin.
Main content alignment sets the folded-state article position between the rail and the right edge; the expanded drawer only pushes it far enough to avoid overlap. Article width remains unchanged.
The pin checkbox holds the drawer open. Reset restores 0.70 / 0.30.
Experimental values are stored locally for toolkit sessions only; the normal homepage uses the approved defaults. Removing the query parameter returns to normal use and preserves the user's ordinary layout selection.

For future layout changes, record the design decision and pull request here, and tag significant milestones without moving older tags. Tags are source snapshots, not separately hosted websites.

## Audience lenses and portrait refinement

The normal homepage now defaults to Compact v2 and hides the layout selector. The original and Compact v1 remain available via the layout toolkit, and their source tags are unchanged.
The compact portrait is larger while the white icon rail retains its previous width.
The audience widget offers General visitor, Researcher, Developer, Language enthusiast and Gamer lenses. Each specialist lens adds a curated introduction and relevant links while leaving the common homepage content and navigation available. The selection is stored locally, not used as an access restriction.

## Switching the View as component

The compact footer is the default. To restore the original sidebar for everyone, change
`view_as: footer` to `view_as: legacy` in the front matter of `index.md` and publish.
Both placements keep the Compact v2 profile drawer and share the saved audience choice.

Use [legacy sidebar](https://aeirya.github.io/?view-as=legacy) or
[compact footer](https://aeirya.github.io/?view-as=footer) to override the placement for one URL.
The [desktop layout toolkit](https://aeirya.github.io/?layout-tools=1) also has a View as location picker.
Opening the plain homepage restores the published default.
