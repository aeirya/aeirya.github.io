FROM ruby:3.3-bookworm
WORKDIR /build
COPY Gemfile /build/Gemfile
RUN bundle install
ENV BUNDLE_GEMFILE=/build/Gemfile JEKYLL_ENV=development
COPY _tools/jekyll_preview.py /app/jekyll_preview.py
WORKDIR /workspace
CMD ["python3", "/app/jekyll_preview.py"]
