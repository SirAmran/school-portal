#!/usr/bin/env bash
# Render build script.
set -o errexit

pip install -r requirements.txt

# Collect static files for WhiteNoise to serve.
python manage.py collectstatic --noinput

# Apply migrations. Safe to run on every deploy; Django only applies new ones.
python manage.py migrate --noinput

# Create the first Super Admin from env vars (no-op after the first run, and
# a no-op if the vars are not set). Free Render services have no Shell, so
# this is how the initial login gets created.
python manage.py bootstrap_admin
