---
layout: home
author_profile: true
classes:
  - home-page
---

<div class="home-layout-switch" role="group" aria-label="Homepage layout" hidden>
  <button type="button" class="home-compact-toggle" data-layout="original" aria-pressed="true">Original</button>
  <button type="button" class="home-compact-toggle" data-layout="v1" aria-pressed="false">Compact v1</button>
  <button type="button" class="home-compact-toggle" data-layout="v2" aria-pressed="false">Compact v2</button>
</div>

<div class="home-layout-tuning" hidden>
  <div class="home-layout-tuning__heading"><strong>Layout toolkit</strong> <button type="button" data-layout-reset>Reset</button></div>
  <label for="home-sidebar-offset">Expanded sidebar left margin <output id="home-sidebar-value">0.70</output></label>
  <input id="home-sidebar-offset" type="range" min="0" max="1" step="0.01" value="0.7">
  <label for="home-content-align">Main content alignment <output id="home-content-value">0.30</output></label>
  <input id="home-content-align" type="range" min="0" max="1" step="0.01" value="0.3">
  <div class="home-layout-tuning__hint">0 = adjacent to folded sidebar · 1 = right screen edge. Expanded drawer only pushes content as needed.</div>
  <label class="home-layout-tuning__pin"><input type="checkbox" id="home-drawer-preview"> Keep sidebar expanded while adjusting</label>
</div>

<div class="home-clean-links" markdown="1">

[Master's student](https://lct-master.org) with focus on [__computational linguistics__](/research/) for __low-resource__ languages like [Gilaki](/gilaki/).

<!-- | **📌 Featured** | **[&#127760; Gilaki Language Technologies](/gilaki/)**| -->
<!-- | **Recent** | [Gilaki Verb Morphological Analyzer (WIP)](https://github.com/aeirya/gilaki-inflection)| -->

| **Featured** | [Learn Writing Systems](/learn-writing-systems/) |
| **Explore** | [&#128188; Portfolio](/portfolio/) · [&#128218; Research](/research/) · [&#128187; Code](https://github.com/aeirya) |

<!-- · [🗂️ CV](/shortcv/) -->
<!--  <br> [&#129414; About](/aboutme/) -->
<!-- [&#128221; Blogs](/blogs/) -->

[Selected work](/portfolio/){: .btn .btn--primary}
[All projects](/projects/){: .btn .btn--primary}
[Read my posts](/posts/){: .btn .btn--primary}


</div>

{% include vibed-projects.html compact=true %}
