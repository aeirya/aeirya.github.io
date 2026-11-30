---
title: "Photos"
layout: single
permalink: /photos/
author_profile: false
classes:
  - photos-page
---

<div class="photo-grid">
  {% for photo in site.data.photos %}
    <a class="photo-card" href="{{ photo.image | relative_url }}">
      {% assign thumbnail = site.data.photo_thumbnails[photo.image] %}
      <img src="{{ thumbnail.src | default: photo.image | relative_url }}"
           {% if thumbnail %}width="{{ thumbnail.width }}" height="{{ thumbnail.height }}"{% endif %}
           alt="{{ photo.alt | default: photo.caption | escape }}"
           {% unless forloop.first %}loading="lazy"{% endunless %} decoding="async">

      {% if photo.caption %}
        <span class="photo-caption">{{ photo.caption | escape }}</span>
      {% endif %}
    </a>
  {% endfor %}
</div>