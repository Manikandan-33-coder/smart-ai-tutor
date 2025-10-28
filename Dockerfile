# ------------------------
# Frontend Dockerfile
# ------------------------
FROM node:18

WORKDIR /app

COPY package*.json ./
RUN npm install

COPY . .

# Build the production-ready React app
RUN npm run build

# Serve using a lightweight web server
RUN npm install -g serve

EXPOSE 3000

CMD ["serve", "-s", "build"]
