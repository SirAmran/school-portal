#!/usr/bin/env bash
# Render build script.
set -o errexit

pip install -r requirements.txt

# Collect static files for WhiteNoise to serve.
python manage.py collectstatic --noinput

# Apply migrations. Safe to run on every deploy; Django only applies new ones.
python manage.py migrate --noinput
