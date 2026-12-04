@echo off
REM StockNova one-click setup (Windows)
py -m venv venv
call venv\Scripts\activate.bat
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python manage.py makemigrations core accounts products suppliers purchases sales reports
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
