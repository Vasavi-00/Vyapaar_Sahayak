# Vyapaar Sahayak

**Voice-First AI Government Services Navigator for Indian MSMEs**

Vyapaar Sahayak helps Indian entrepreneurs, traders, manufacturers, food business operators, and service providers understand applicable registrations, check rule-based eligibility, prepare document checklists, and track application preparation progress in **English**, **Hindi**, and **Telugu**.

> **Important Disclaimer:** Vyapaar Sahayak is a guidance and preparation platform. It does **not** submit applications to government portals or provide legal advice. Always complete official filings on `.gov.in` portals, and never share Aadhaar numbers, OTPs, passwords, or bank credentials in AI chat.

---

## Architecture

### Backend (`backend/` — Django 6 + DRF + SimpleJWT + PostgreSQL + OpenAI)
- `core`: Health check endpoint with database connectivity verification (`/api/health/`).
- `accounts`: Registration, JWT login/refresh/logout, extended MSME `BusinessProfile`, progressive onboarding questions, completion % & recommendations (`/api/accounts/`).
- `assistant`: OpenAI Responses API multi-turn chat (`gpt-6-luna`), multipart audio transcription (`gpt-transcribe`), conversation & message persistence, sensitive-data detection/redaction, diagnostic 429 handling (`insufficient_quota` vs `rate_limit_exceeded`) (`/api/assistant/`).
- `government_services`: Multilingual service catalog, official portals, verified sources, step-by-step guides, mandatory/conditional document requirements (`/api/services/`).
- `eligibility`: Versioned, rule-based eligibility engine (Udyam `S.O. 1364(E)`, GST, FSSAI, Shops & Establishments) (`/api/eligibility/`).
- `documents`: Personalized checklist generator, completion tracking, sensitive-upload blocking, secure owner-only file uploads/downloads, and zero-dependency PDF export (`/api/documents/`).
- `applications`: 10-status preparation workflows, step tracking, notes, and manual external reference numbers (`/api/applications/`).
- `notifications`: In-app reminders and notification preference controls (`/api/notifications/`).
- `analytics`: RBAC-protected admin APIs (`IsVyapaarAdmin`), audit logs, and user feedback (`/api/admin-panel/`).

### Frontend (`frontend/` — React 19 + Vite + Tailwind v4 + React Router + Axios)
- Hands-free **Voice Assistant** with Web Audio API silence detection, OpenAI STT, multi-turn context, pluggable TTS (`src/services/tts.js`), auto-restart listening after TTS, and unified **Text Mode**.
- Complete 15+ route experience: Landing Page (`/`), Login (`/login`), Register (`/register`), Dashboard (`/dashboard`), AI Assistant (`/assistant`), History (`/conversations`), Business Profile (`/business-profile`), Government Services (`/government-services`), Service Details (`/government-services/:slug`), Eligibility Results (`/eligibility`), Document Checklist (`/documents`), Applications (`/applications`), Notifications (`/notifications`), Settings (`/settings`), and Admin Dashboard (`/admin-dashboard`).

---

## Local Setup (Windows PowerShell)

### 1. Environment files
```powershell
Copy-Item backend\.env.example backend\.env
Copy-Item frontend\.env.example frontend\.env
```
Fill in PostgreSQL credentials and `OPENAI_API_KEY` in `backend\.env`. Never expose `OPENAI_API_KEY` in the frontend.

*(For local development/testing without PostgreSQL, set `USE_SQLITE=True` in your shell or `backend\.env`.)*

### 2. Backend
```powershell
python -m venv backend\venv
.\backend\venv\Scripts\python.exe -m pip install -r backend\requirements.txt
.\backend\venv\Scripts\python.exe backend\manage.py migrate
.\backend\venv\Scripts\python.exe backend\manage.py seed_services
.\backend\venv\Scripts\python.exe backend\manage.py seed_eligibility_rules
.\backend\venv\Scripts\python.exe backend\manage.py createsuperuser
.\backend\venv\Scripts\python.exe backend\manage.py runserver
```

### 3. Frontend (new terminal)
```powershell
cd frontend
npm ci
npm run dev
```

---

## Running Automated Tests (No Paid OpenAI Calls)

```powershell
$env:DEBUG = "True"
$env:USE_SQLITE = "True"
.\backend\venv\Scripts\python.exe backend\manage.py test core accounts assistant government_services eligibility documents applications notifications analytics
```

Frontend lint & production build:
```powershell
npm --prefix frontend run lint
npm --prefix frontend run build
```

---

## Troubleshooting OpenAI HTTP 429 Errors

Both the backend console log and the UI error banner now distinguish the exact `code`:
- `insufficient_quota` — Billing balance/API credits on `platform.openai.com` are exhausted (note: a ChatGPT Plus/Pro subscription does **not** include API credits).
- `rate_limit_exceeded` — Temporary requests-per-minute or tokens-per-minute limit; wait briefly and retry.
- `authentication_error` — Invalid or missing `OPENAI_API_KEY` in `backend\.env`.

---

## Deployment

### Backend (Railway + PostgreSQL)
1. Push the repository to GitHub.
2. Create a Railway project from `backend/` and attach a PostgreSQL plugin.
3. Configure environment variables: `SECRET_KEY`, `DEBUG=False`, `SECURE_PROD=True`, `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`, `OPENAI_API_KEY`, `OPENAI_MODEL`, `OPENAI_TRANSCRIBE_MODEL`.
4. `railway.json` and `Procfile` automatically run migrations, idempotent seed commands, `collectstatic`, and `gunicorn`.

### Frontend (Vercel / Netlify)
1. Set root directory to `frontend/`.
2. Set environment variable `VITE_API_BASE_URL=https://<your-railway-backend>/api/`.
3. `vercel.json` and `netlify.toml` configure SPA fallback rewrites automatically.
