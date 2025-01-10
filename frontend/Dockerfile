# Frontend Dockerfile
FROM node:14

RUN apt-get update && apt-get upgrade -y

WORKDIR /app/frontend

# Kopiert die package.json und package-lock.json in das Arbeitsverzeichnis
COPY package*.json .

# Installiert die Abhängigkeiten
RUN npm install

# Kopiert den Rest des Frontend-Codes ins Arbeitsverzeichnis
COPY . .

# Öffnet den Port für das React-Frontend
EXPOSE 3000

# Startet die React-Anwendung
CMD ["npm", "start"]
