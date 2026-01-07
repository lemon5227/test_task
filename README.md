# AITranslate — Docker one-click Chinese-English translation

This project is a minimal demo: Flask backend + React frontend. The backend uses the Zhipu AI GLM-4.5-Flash API for translations and keyword extraction.

Quick start (Docker one-click):

1. Create a `.env` at the repo root with your Zhipu API key (optional, can be set via Setup page):

```
ZHIPU_API_KEY=<your-zhipu-api-key>
```

2. Start with Docker Compose:

```bash
docker-compose up --build
```

3. Open the frontend at `http://localhost:3000`. Visit the Setup page to submit your API key.

Local dev (optional):

Backend:

```bash
cd backend
pip install -r requirements.txt
python app.py
```

Frontend:

```bash
cd frontend
npm install
npm start
```
