# Company deployment

One business, one server. A company profile (today `seguros-de-vida`) runs the same release as the personal site on
its own server, with its own database, Redis, files, search index, domain, users and keys. Nothing here touches the
personal server, and a merge to `main` never deploys a company server.

> Not rehearsed yet. The host, its cost and the domain are the owner's decision, and nothing has been created. The
> profile is a `beta`: it starts in production and cannot publish.

To try a company without a server, use the personal one: see
[Companies in the personal dashboard](../guides/dashboard-companies.md). It is for test companies only.

## What the application enforces

For any profile other than the personal one, startup fails and names the variable when:

- `BUSINESS_PROFILE_TENANTS` lists any company;
- a personal channel, credential or switch is set: `META_*`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_OWNER_CHAT_ID`,
  `TELEGRAM_WEBHOOK_SECRET`, `GROKBOT_*`, `CREDENTIALS_ENCRYPTION_KEY`, `AUTOPILOT_*`, `BOOST_*`,
  `IMAGE_BRIDGE_ENABLED`, `WRITING_STYLE_URLS` (full list: `bootstrap/deployment_isolation.py`);
- `ALLOWED_ORIGINS` or a public base URL is the personal site's;
- `PINECONE_INDEX_NAME` is the default index while a Pinecone key is set.

Chat, search, blog, Scout, autopilot, calendar and webhooks answer 404, and their background jobs do not start.

It cannot tell whether a key is shared. Use new ones for `SECRET_KEY`, `ANON_SECRET_KEY`, `POSTGRES_PASSWORD` and
`REDIS_PASSWORD`: with the same `SECRET_KEY`, a session of one deployment is accepted by the other. Give the company its
own AI, Pinecone and Langfuse projects too, or its cost and texts show up in the personal ones.

## Create

1. Install git and Docker and get the code as in the [deployment guide](DEPLOYMENT_GUIDE.md), sections 3.2 and 3.3,
   then check out the release: `git checkout <commit>`. Skip section 3.1: nginx runs in a container here, and one on the
   host would hold ports 80 and 443.
2. Nothing in front of this server may cut a request before 300 seconds. The fix button works for
   up to four minutes, and a proxied Cloudflare domain gives up after about 100 seconds, so use
   "DNS only" there. Put the certificate of the company's domain in `nginx/ssl/cert.pem` and `nginx/ssl/key.pem`.
3. Create `/opt/alter-ego/.env` with mode 600 (`umask 077`):

   ```bash
   BUSINESS_PROFILE_KEY=seguros-de-vida
   ENVIRONMENT=production
   ALLOWED_ORIGINS=https://<domain>
   CAROUSEL_PUBLIC_BASE_URL=https://<domain>
   IMAGE_BRIDGE_PUBLIC_BASE_URL=https://<domain>
   POSTGRES_USER=rag_user
   POSTGRES_DB=rag_db
   POSTGRES_PASSWORD=<new: openssl rand -hex 32>
   REDIS_PASSWORD=<new: openssl rand -hex 32>
   SECRET_KEY=<new: openssl rand -hex 32>
   ANON_SECRET_KEY=<new: openssl rand -hex 32>
   CAROUSEL_CHECKPOINT_BACKEND=postgres
   CAROUSEL_CHECKPOINT_POSTGRES_URL=postgresql://rag_user:<POSTGRES_PASSWORD>@postgres:5432/rag_db
   PINECONE_INDEX_NAME=seguros-de-vida
   PINECONE_API_KEY=<the company's>
   OPENAI_API_KEY=<the company's>
   GLM_API_KEY=<the company's>
   LLM_PROVIDER=<as on the personal server>
   GEMINI_API_KEY=
   ANTHROPIC_API_KEY=
   ```

   `IMAGE_BRIDGE_PUBLIC_BASE_URL` is needed although the bridge is off: left out, the compose file fills in the personal
   site's address and startup refuses it.

4. Start it in this order. The backend creates the application's tables in an empty database; the second command adds the
   queue's, which need them; without the queue's tables no carousel is generated:

   ```bash
   docker compose -f docker-compose.prod.yml up -d --build --wait backend
   docker compose -f docker-compose.prod.yml exec backend \
     python -m rag_backend.scripts.generation_queue_schema --apply --verify
   docker compose -f docker-compose.prod.yml up -d --build
   ```

5. Store the persona and the rubric, then create the first user:

   ```bash
   docker compose -f docker-compose.prod.yml exec backend \
     python -m rag_backend.scripts.profile_starter_kit seed
   docker compose -f docker-compose.prod.yml exec backend \
     python -m rag_backend.scripts.bootstrap_admin --email <email> --full-name "<name>"
   ```

6. Check: `https://<domain>/api/health` answers, `/blog` leads to the login page, `/api/search` answers 404, and the
   create screen shows the company's formats. `docker compose -f docker-compose.prod.yml ps` shows `generation-worker` as
   healthy and not restarting. Then take one carousel through every approval until its images show and its PDF downloads:
   the first approvals come before any image is stored.

## Rehearse a presentation

From a computer with the repository and `npm ci` done in `frontend/`, walk a new carousel from its topic to the
downloaded images and PDFs. It creates real carousels and uses the model plan, 20 to 30 minutes each:

```bash
npx playwright install chromium   # once per computer
REHEARSAL_URL=https://<domain> REHEARSAL_EMAIL=<email> REHEARSAL_PASSWORD=<password> \
  npm run test:e2e:company -- --repeat-each 2
```

When the voice check holds a slide, the walk uses the automatic fix, as a person would. The page for whoever presents is
[PRESENTER_SCRIPT.md](PRESENTER_SCRIPT.md).

## Back up and restore

Back up before every update, and daily. A backup is the database (carousels, users, workflow checkpoints and the queue)
plus the images:

```bash
C="docker compose -f docker-compose.prod.yml"
$C exec -T postgres pg_dump -Fc -U rag_user rag_db > db.dump
$C exec -T backend tar -C /app -cf - output > output.tar
```

Restore into a stopped application. This replaces what is there:

```bash
$C stop backend generation-worker frontend
$C exec -T postgres pg_restore --clean --if-exists -U rag_user -d rag_db < db.dump
$C run --rm --no-deps -T backend tar -C /app -xf - < output.tar
$C up -d
```

## Update

1. Back up. Note the current commit: `git rev-parse HEAD`.
2. `git fetch && git checkout <commit>`, then `docker compose -f docker-compose.prod.yml build`.
3. `bash scripts/deploy/drain-generation-worker.sh drain docker-compose.prod.yml 240 5`, so a carousel in progress stops
   at a safe point. It continues on the new version.
4. Run each database step that `.github/workflows/deploy.yml` runs before "Bring up the full stack", in the same order.
   They change nothing when already applied.
5. `docker compose -f docker-compose.prod.yml up -d`, then the checks above.

## Roll back

Check out the noted commit, build and start as in an update. Restore the backup only when the new version changed data
the old one cannot read: a restore loses everything made since.

## Remove

Take a last backup and give it to the company. Then `docker compose -f docker-compose.prod.yml down -v` (this deletes
the data), delete the search index, revoke every key, and remove the server and the DNS record.
