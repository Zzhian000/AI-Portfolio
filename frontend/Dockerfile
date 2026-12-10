FROM node:24-alpine AS build
WORKDIR /app
ARG VITE_ENABLE_LOCAL_LOGIN=false
ENV VITE_ENABLE_LOCAL_LOGIN=$VITE_ENABLE_LOCAL_LOGIN
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM nginx:1.27-alpine
ARG ALPINE_MIRROR=""
RUN if [ -n "$ALPINE_MIRROR" ]; then \
      sed -i "s|https://dl-cdn.alpinelinux.org/alpine|$ALPINE_MIRROR|g" \
        /etc/apk/repositories; \
    fi \
    && apk upgrade --no-cache \
    && chown -R 101:101 /usr/share/nginx/html /var/cache/nginx /var/run /etc/nginx/conf.d \
    && touch /var/run/nginx.pid \
    && chown 101:101 /var/run/nginx.pid
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build --chown=101:101 /app/dist /usr/share/nginx/html
USER 101:101
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD wget -q -O - http://127.0.0.1:8080/healthz | grep -q ok
ENTRYPOINT ["nginx", "-g", "daemon off;"]
