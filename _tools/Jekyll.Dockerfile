FROM ruby:3.3-bookworm
WORKDIR /build
COPY Gemfile /build/Gemfile
RUN bundle install
ENV BUNDLE_GEMFILE=/build/Gemfile JEKYLL_ENV=development
WORKDIR /workspace
CMD ["bundle", "exec", "jekyll", "serve", "--source", "/workspace", "--destination", "/tmp/site", "--host", "0.0.0.0", "--port", "4000", "--force_polling", "--safe"]
