FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir PyYAML==6.0.2
COPY photo_editor.py website_editor.py git-credential-photo /app/
RUN chmod 755 /app/git-credential-photo
ENV PYTHONDONTWRITEBYTECODE=1 GIT_TERMINAL_PROMPT=0 HOME=/tmp
WORKDIR /workspace
CMD ["python", "/app/website_editor.py", "--bind", "0.0.0.0"]
