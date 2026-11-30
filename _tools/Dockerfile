FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir PyYAML==6.0.2 \
    && useradd --create-home --uid 10001 editor \
    && mkdir -p /data && chown editor:editor /data
COPY photo_editor.py /app/photo_editor.py
COPY docker-entrypoint.sh /app/docker-entrypoint.sh
COPY git-credential-photo /app/git-credential-photo
RUN chmod 755 /app/docker-entrypoint.sh /app/git-credential-photo
USER editor
ENV PHOTO_EDITOR_ROOT=/data/repo \
    PHOTO_EDITOR_PASSWORD_FILE=/run/secrets/editor_password \
    GIT_TERMINAL_PROMPT=0 \
    PYTHONDONTWRITEBYTECODE=1
EXPOSE 8765
ENTRYPOINT ["/app/docker-entrypoint.sh"]
