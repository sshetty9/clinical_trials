# Clinical Trial Comparator

Look up a clinical trial by NCT ID and see its full ClinicalTrials.gov record, next to the
therapeutic area and indication stored in your own Supabase database. The app also lists up
to 20 similar trials from ClinicalTrials.gov, matched on that indication. Only signed-in users
can use it.

```
frontend/   React + Vite site (login, search, results)
backend/    FastAPI API: calls ClinicalTrials.gov and Supabase, checks the login
supabase/   SQL to create the trials table and its access rules
vercel.json Hosts both on one Vercel project (/api/* goes to the backend)
```

## How it works

1. The user signs in with an email and password (Supabase Auth).
2. They enter an NCT ID. The site calls `GET /api/trials/{nct_id}` with their login token.
3. The backend rejects the request without a valid login. Otherwise it fetches the trial from
   the ClinicalTrials.gov API v2 and reads `therapeutic_area` and `indication` from the
   Supabase `trials` table as that user.
4. `GET /api/trials/{nct_id}/similar` searches ClinicalTrials.gov using the indication from
   Supabase. If the trial isn't in your table, it uses the trial's own listed conditions.

## Supabase setup (once)

1. In the SQL Editor, run `supabase/schema.sql`. It creates the `trials` table, allows reads
   by signed-in users only, and adds one sample row.
   If you set the table up before login was added, also run `supabase/002_auth_only.sql`.
2. Go to Authentication → Sign In / Providers and turn off **Allow new users to sign up**.
3. **To add a teammate:** go to Authentication → Users → **Add user**, then enter their email
   and a password.
4. Add trial rows in Table Editor → `trials`. The NCT ID must look like `NCT01234567`.

## Environment variables

Copy `.env.example` to `.env` in the project root and fill it in from Supabase → Project
Settings → API Keys.

| Variable | Used by | Value |
|---|---|---|
| `SUPABASE_URL` | backend | Project URL |
| `SUPABASE_ANON_KEY` | backend | **Publishable** key (`sb_publishable_…`) or legacy anon key |
| `VITE_SUPABASE_URL` | frontend | Same as `SUPABASE_URL` |
| `VITE_SUPABASE_ANON_KEY` | frontend | Same as `SUPABASE_ANON_KEY` |

Never use the secret or `service_role` key here. It ignores the table's access rules, and
Supabase blocks it in browsers. Never commit `.env`.

## Run locally

You need Python 3.12 and Node 20 or later. Use two terminals:

```bash
# Terminal 1: API on http://localhost:8000
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --port 8000 --reload
```

```bash
# Terminal 2: site on http://localhost:5173 (forwards /api to port 8000)
cd frontend
npm install
npm run dev
```

## Checks

```bash
cd backend && .venv/bin/python -m pytest   # API tests (no network or Supabase needed)
cd frontend && npm run build && npm run lint
```

## Deploy (Vercel)

The repo deploys as one Vercel project, using Vercel Services (beta) and `vercel.json`.

1. Push the repo to GitHub.
2. In Vercel, go to **Add New → Project** and import the repo. Leave the root directory as the
   repo root.
3. Under **Environment Variables**, add all four variables from the table above, for
   Production and Preview.
4. Click **Deploy**. Every push to `main` redeploys.
5. In Supabase, go to Authentication → URL Configuration and set **Site URL** to the Vercel URL.

After you change an environment variable in Vercel, redeploy. Running deployments keep
their old values.
