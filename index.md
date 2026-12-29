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

<div class="home-audience-view" data-audience-view="language" hidden>
  <h2>Languages, scripts &amp; learning</h2>
  <p>Explore writing systems, interactive language-learning experiments, and projects celebrating linguistic diversity.</p>
  <div class="home-audience-links">
    <a href="{{ '/learn-writing-systems/' | relative_url }}"><i class="fas fa-fw fa-language" aria-hidden="true"></i> Script Atlas</a>
    <a href="{{ '/language-learner/' | relative_url }}"><i class="fas fa-fw fa-book-open" aria-hidden="true"></i> Language Learner (experimental)</a>
    <a href="{{ '/birds-eye-czech/' | relative_url }}">Bird’s-eye Czech</a>
    <a href="{{ '/esponyol-inator/' | relative_url }}">Spanish practice</a>
    <a href="{{ '/gilaki/' | relative_url }}">Gilaki projects</a>
  </div>
</div>

<div class="home-audience-view" data-audience-view="gamer" hidden>
  <h2>Games &amp; interactive worlds</h2>
  <p>Explore my game-development experiments, from elemental combat to tabletop-inspired strategy. Both games are in early development.</p>
  <div class="home-audience-links">
    <a href="https://github.com/aeirya/elements-2d"><i class="fas fa-fw fa-fire" aria-hidden="true"></i> Elements 2D (private repo)</a>
    <a href="{{ '/strategy-boardgame/' | relative_url }}"><i class="fas fa-fw fa-chess" aria-hidden="true"></i> Ērān</a>
    <a href="{{ '/vibed/' | relative_url }}"><i class="fas fa-fw fa-gamepad" aria-hidden="true"></i> Interactive projects</a>
  </div>
</div>

<div class="home-audience-widget" role="group" aria-labelledby="home-audience-heading" hidden>
  <div class="home-audience-heading" id="home-audience-heading"><i class="fas fa-fw fa-user-circle" aria-hidden="true"></i> View as</div>
  <div class="home-audience-options">
    <button type="button" data-audience="general" aria-pressed="true" aria-label="General visitor" title="General visitor — explore, read and discover"><i class="fas fa-fw fa-compass" aria-hidden="true"></i><span>General visitor</span></button>
    <button type="button" data-audience="researcher" aria-pressed="false" aria-label="Researcher" title="Researcher — research, NLP and academic work"><i class="fas fa-fw fa-book-open" aria-hidden="true"></i><span>Researcher</span></button>
    <button type="button" data-audience="developer" aria-pressed="false" aria-label="Developer" title="Developer — projects, source code and systems"><i class="fas fa-fw fa-code" aria-hidden="true"></i><span>Developer</span></button>
    <button type="button" data-audience="language" aria-pressed="false" aria-label="Language enthusiast" title="Language enthusiast — languages, scripts and learning"><i class="fas fa-fw fa-language" aria-hidden="true"></i><span>Language enthusiast</span></button>
    <button type="button" data-audience="gamer" aria-pressed="false" aria-label="Gamer" title="Gamer — games and interactive worlds"><i class="fas fa-fw fa-gamepad" aria-hidden="true"></i><span>Gamer</span></button>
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
