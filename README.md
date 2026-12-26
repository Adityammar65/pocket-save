# Pocket Save

Pocket Save is a self-hosted media downloader project for YouTube, Instagram, Facebook, and TikTok. The current application provides a frontend for choosing a platform and selecting MP4 video or MP3 audio output.

> The download backend is not connected yet. Submitting a link currently validates that a link was entered and displays the selected platform and format; it does not download media.

## Features

- Select YouTube, Instagram, Facebook, or TikTok.
- Select Video (MP4) or Audio (MP3).
- Choose an MP4 maximum resolution from 144p through 2160p, or use Native for the best available quality.
- Completed downloads are saved automatically in the configured server-side destination (defaults to the project-root `downloads/` folder).
- Output filenames use the media title; duplicate titles receive an incrementing suffix.
- A custom destination can be any writable path accessible to the backend. `~/Downloads` expands to the backend user's home directory. In Docker, mount the host folder into the backend container and configure its container path in Settings. The browser folder picker cannot pass a host path to the backend, so enter the server/container path manually.
- Responsive React interface.
- Vite development server exposed on port `14000`.

## Requirements

### Local development

- Node.js 22 or later
- npm

### Docker

- Docker Engine
- Docker Compose plugin

## Run with Docker Compose

From the project root, build and start the frontend:

```sh
docker compose up --build
```

Open [http://localhost:14000](http://localhost:14000).

Stop the service with `Ctrl+C`. To remove the started containers, run:

```sh
docker compose down
```

## Run locally

From the project root, install frontend dependencies and start the Vite development server:

```sh
cd frontend
npm install
npm run dev
```

Open [http://localhost:14000](http://localhost:14000).

To create a production build:

```sh
npm run build
```

To preview the production build locally:

```sh
npm run preview
```

## Project structure

```text
frontend/
├── index.html
├── logo.png
├── package.json
├── src/
│   ├── App.jsx
│   ├── assets/
│   │   └── index.js
│   ├── index.css
│   └── main.jsx
└── vite.config.js
```

The planned backend uses FastAPI for the API and job management, yt-dlp for downloading, and FFmpeg for media conversion. Backend setup and download functionality are not included yet.
