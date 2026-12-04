#!/usr/bin/env bash
# StockNova one-click setup (macOS / Linux)
python3 -m venv venv && source venv/bin/activate
python -m pip install --upgrade pip && python -m pip install -r requirements.txt
python manage.py makemigrations core accounts products suppliers purchases sales reports
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
