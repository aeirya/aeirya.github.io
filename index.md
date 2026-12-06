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

<div class="home-audience-view" data-audience-view="researcher" hidden>
  <h2>Research &amp; language technology</h2>
  <p>I work on low-resource NLP, morphology and language diversity, with a particular interest in computational tools for Gilaki.</p>
  <div class="home-audience-links">
    <a href="{{ '/research/' | relative_url }}"><i class="fas fa-fw fa-microscope" aria-hidden="true"></i> Research interests</a>
    <a href="{{ '/gilaki/' | relative_url }}"><i class="fas fa-fw fa-language" aria-hidden="true"></i> Gilaki projects</a>
    <a href="https://github.com/aeirya/gilaki-inflection"><i class="fab fa-fw fa-github" aria-hidden="true"></i> Morphology code</a>
    <a href="{{ '/shortcv/' | relative_url }}"><i class="fas fa-fw fa-file-alt" aria-hidden="true"></i> Academic CV</a>
  </div>
</div>

<div class="home-audience-view" data-audience-view="developer" hidden>
  <h2>Software &amp; systems</h2>
  <p>Explore my engineering work across developer tooling, open-source infrastructure, compilers and language technology.</p>
  <div class="home-audience-links">
    <a href="{{ '/projects/ojs/' | relative_url }}"><i class="fas fa-fw fa-server" aria-hidden="true"></i> OJS infrastructure</a>
    <a href="{{ '/projects/opfel/' | relative_url }}"><i class="fas fa-fw fa-terminal" aria-hidden="true"></i> Local LLM tooling</a>
    <a href="https://github.com/aeirya/Compiler"><i class="fas fa-fw fa-code" aria-hidden="true"></i> C++ compiler</a>
    <a href="https://github.com/aeirya"><i class="fab fa-fw fa-github" aria-hidden="true"></i> GitHub repositories</a>
  </div>
</div>

<div class="home-audience-widget" hidden>
  <button type="button" class="home-audience-trigger" aria-expanded="false" aria-controls="home-audience-options">
    <i class="fas fa-fw fa-user-circle" aria-hidden="true"></i>
    <span>Viewing as: <strong data-audience-current>General visitor</strong></span>
    <i class="fas fa-chevron-up home-audience-chevron" aria-hidden="true"></i>
  </button>
  <div class="home-audience-options" id="home-audience-options" hidden>
    <p>What brings you here?</p>
    <button type="button" data-audience="general" aria-pressed="true"><i class="fas fa-fw fa-compass" aria-hidden="true"></i><span><strong>General visitor</strong><small>Explore, read and discover</small></span></button>
    <button type="button" data-audience="researcher" aria-pressed="false"><i class="fas fa-fw fa-microscope" aria-hidden="true"></i><span><strong>Researcher</strong><small>Research, NLP and academic work</small></span></button>
    <button type="button" data-audience="developer" aria-pressed="false"><i class="fas fa-fw fa-code" aria-hidden="true"></i><span><strong>Developer</strong><small>Projects, source code and systems</small></span></button>
  </div>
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
