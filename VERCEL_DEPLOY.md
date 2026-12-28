# Deploy RightsPulse AI to Vercel Hobby

The project is configured for Vercel's FastAPI/Python runtime. The Hobby plan is listed at $0/month and is suitable for personal portfolio projects within its usage limits.

1. Sign in to Vercel with GitHub.
2. Choose **Add New → Project**.
3. Import `kingsleyjosephm2026-sudo/rightspulse-ai`.
4. Keep the repository root as the project root.
5. Do not add build commands or environment variables.
6. Deploy.
7. Verify the generated URL at `/`, `/docs`, and `/api/health`.

`pyproject.toml` points Vercel to `app.main:app`; `vercel.json` bundles the read-only SQLite database and dashboard assets. The runtime requirements are intentionally lightweight. Training, ETL, and test dependencies are separate.

The application database is a bundled synthetic-data snapshot. Vercel's function filesystem is not a persistent database, so data changes require a redeploy. A deployment is not considered complete until the live URL and health endpoint are verified. Hobby use is subject to Vercel's current plan terms and quotas.
