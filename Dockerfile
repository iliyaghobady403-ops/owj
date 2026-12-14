# Owj — created by @qyyur (https://t.me/qyyur)
FROM python:3.12-slim AS build
WORKDIR /src
COPY pyproject.toml README.md LICENSE NOTICE DESIGN.md ./
COPY src ./src
RUN pip install --no-cache-dir build && python -m build --wheel --outdir /dist

FROM python:3.12-slim
LABEL org.opencontainers.image.title="Owj" \
      org.opencontainers.image.description="Cross-platform trend discovery for content creators" \
      org.opencontainers.image.source="https://github.com/iliyaghobady403-ops/owj" \
      org.opencontainers.image.authors="@qyyur (https://t.me/qyyur)" \
      org.opencontainers.image.licenses="MIT"
COPY --from=build /dist/*.whl /tmp/
RUN pip install --no-cache-dir /tmp/*.whl && rm -f /tmp/*.whl \
 && useradd -m -u 10001 owj
USER owj
WORKDIR /work
ENV XDG_CACHE_HOME=/home/owj/.cache \
    PYTHONUNBUFFERED=1 \
    OWJ_HOST=0.0.0.0 \
    OWJ_PORT=8080
EXPOSE 8080
ENTRYPOINT ["owj"]
CMD ["serve"]
