# Multi-arch (linux/arm64 + linux/amd64) compatible for Oracle Cloud Ampere A1
FROM node:22-alpine AS build
WORKDIR /app
COPY web-admin/package.json ./
RUN npm install
COPY web-admin/ ./
RUN npm run build

FROM nginx:1.27-alpine
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
