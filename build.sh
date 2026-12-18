#!/usr/bin/env bash
# Script de build para Render: instala dependencias y recolecta estáticos.
set -o errexit
set -o pipefail
set -o nounset

pip install --upgrade pip
pip install -r requirements.txt
python manage.py collectstatic --noinput
