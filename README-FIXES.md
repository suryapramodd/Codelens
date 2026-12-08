# CodeLens persistence and theme fixes

This patch is based on the uploaded source archive. It changes these complete files:

- `src/components/ui.jsx` — makes the theme toggle derive its selected state from the explicit preference (and the resolved DOM theme only for `system`). Clicking alternates reliably between explicit light and dark modes.
- `src/lib/workspace.jsx` — reloads report history when the workspace mounts, after analysis, when the browser tab regains focus, and when it becomes visible. It also exposes a `reportsLoaded` state.
- `api-gateway/app/main.py` — requests jobs filtered by the verified Cognito subject and asks Job Management for up to 1,000 records. The existing API Gateway-side owner filter remains as defense in depth.
- `job-management/app/main.py` — scans DynamoDB page-by-page until all records are read, filters by `requested_by` before applying the result limit, and supports the owner filter for local mode too.

## Important

The backend changes rely on the API Gateway being the only caller that supplies `requested_by`. Do not expose the Job Management service publicly. Keep its ECS security group restricted to internal service traffic.

## Local validation

From the project root:

```powershell
python -m compileall .\services\api-gateway\app .\services\job-management\app
cd .\frontend
npm install
npm run build
```

Then run the local stack and verify:

1. Sign in as a Cognito user.
2. Open Reports and confirm previously completed jobs appear.
3. Refresh the page; the same reports should reappear.
4. Sign out, sign in as the same user, and open Reports again.
5. Sign in as a different user and confirm the first user's jobs are not visible.
6. Toggle light -> dark -> light on the landing page, login page, and workspace. Refresh each page and confirm the chosen theme persists.

## AWS deployment scope

Rebuild and deploy only these three images after local tests pass:

- `codelens-v2-job-management`
- `codelens-v2-api-gateway`
- `codelens-v2-frontend`

No report-service, database, table, bucket, Cognito, or infrastructure changes are required by this patch.
