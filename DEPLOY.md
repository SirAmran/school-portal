# Deploying the School Portal

The app is a full Django server (sessions, admin, MySQL→PostgreSQL, PDFs,
file uploads), so it needs a host that runs a web process. This setup uses:

| Piece | Service | Cost |
|---|---|---|
| Django app | **Render** web service | Free |
| Database | **Supabase** Postgres | Free |
| Uploaded files | **Supabase** Storage | Free (1 GB) |

Netlify cannot run this app — it only serves static files and serverless
functions, with no Python/Django runtime.

---

## 1. Create the Supabase database

1. Create a project at <https://supabase.com> and wait for provisioning.
2. Go to **Project Settings → Database → Connection string**.
3. Choose the **Session pooler** tab (port `5432`), not "Direct connection".
   Supabase's direct host is IPv6-only, and Render's free tier is IPv4.
4. Copy the URI, replace `[YOUR-PASSWORD]` with your database password, and
   make sure it ends with `?sslmode=require`. It looks like:

   ```
   postgresql://postgres.abcdefghijkl:<password>@aws-0-eu-west-1.pooler.supabase.com:5432/postgres?sslmode=require
   ```

   If the password contains `@`, `:`, `/`, or `#`, URL-encode it first.

That string is your `DATABASE_URL`.

> The app creates its own tables via `migrate` on first deploy. Nothing to
> set up manually.

## 2. Create the storage bucket (for uploads)

Render's filesystem is wiped on every deploy, so student photos, notes,
assignment files, and announcements must live in Supabase Storage.

1. **Storage → New bucket** → name it `media` → keep it **private**.
2. **Storage → S3 Connection** (a.k.a. S3 access keys) → create an access key.
3. Note the values:
   - Endpoint: `https://<project-ref>.supabase.co/storage/v1/s3`
   - Region: the region shown next to the endpoint (e.g. `eu-west-1`)
   - Access key ID and secret key

If you skip this, uploads still work but are lost on the next deploy.

## 3. Deploy on Render

1. Push this repo to GitHub.
2. In Render: **New + → Blueprint**, pick the repo. Render reads
   `render.yaml` and creates the service.
3. Fill in the environment variables it prompts for:

   | Variable | Value |
   |---|---|
   | `DATABASE_URL` | the Supabase session-pooler URI |
   | `SUPABASE_S3_ENDPOINT_URL` | `https://<ref>.supabase.co/storage/v1/s3` |
   | `SUPABASE_S3_ACCESS_KEY_ID` | from step 2 |
   | `SUPABASE_S3_SECRET_ACCESS_KEY` | from step 2 |
   | `SUPABASE_STORAGE_BUCKET` | `media` |
   | `SUPABASE_S3_REGION` | your project region |
   | `DJANGO_SUPERUSER_USERNAME` | the admin username you want, e.g. `admin` |
   | `DJANGO_SUPERUSER_EMAIL` | your email |
   | `DJANGO_SUPERUSER_PASSWORD` | a strong password |

   `DJANGO_SECRET_KEY` is generated automatically, and
   `DJANGO_DEBUG=False` is already set.

4. Deploy. The build runs `pip install`, `collectstatic`, `migrate`, and
   `bootstrap_admin`, which creates the Super Admin account above.

   > Free Render web services have **no Shell tab** (paid plans only), which
   > is why the admin is created from environment variables instead.

5. After the first successful deploy you can delete
   `DJANGO_SUPERUSER_PASSWORD` from Render — the command never resets an
   existing account's password.

6. Visit `https://<your-app>.onrender.com/accounts/login/` and sign in. The
   first login asks you to set a new password.

> Free Render services sleep after ~15 minutes idle; the first request after
> that takes 30–60 seconds. Supabase free projects pause after 7 days of no
> activity.

## 4. Custom domain / email

Add these in Render → Environment when you attach a domain or real email:

```
DJANGO_ALLOWED_HOSTS=portal.yourschool.edu.ng
DJANGO_CSRF_TRUSTED_ORIGINS=https://portal.yourschool.edu.ng

EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=you@yourschool.edu.ng
EMAIL_HOST_PASSWORD=app-password
DEFAULT_FROM_EMAIL=no-reply@yourschool.edu.ng
```

Without the email variables, password-reset emails are printed to the Render
logs instead of being sent.

## 5. Local development

```bash
cp .env.example .env      # then edit values
python -m venv venv
venv\Scripts\activate      # Windows
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

With no `DATABASE_URL`, the project falls back to SQLite (`db.sqlite3`), so
you can develop without touching Supabase.

## Moving existing MySQL data

The models are portable, but data is not copied automatically. If you have
real data in MySQL:

```bash
# on the old machine, with MySQL configured
python manage.py dumpdata --natural-foreign --natural-primary \
  -e contenttypes -e auth.Permission > data.json

# after migrating on the new database
python manage.py loaddata data.json
```

## Troubleshooting

- **`DJANGO_SECRET_KEY must be set`** — you ran with `DJANGO_DEBUG=False`
  outside Render. Set the variable.
- **`could not translate host name`** — use the Session pooler host, not
  `db.<ref>.supabase.co`.
- **DisallowedHost** — add the hostname to `DJANGO_ALLOWED_HOSTS`.
- **CSRF verification failed** — add the full `https://...` origin to
  `DJANGO_CSRF_TRUSTED_ORIGINS`.
- **Uploads disappear after redeploy** — the Supabase Storage variables are
  missing or wrong.
