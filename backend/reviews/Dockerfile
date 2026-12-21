FROM node:24.22.3-alpine
WORKDIR /app
COPY --chmod=644 dist/* ./
USER node
CMD ["node", "api.cjs"]
