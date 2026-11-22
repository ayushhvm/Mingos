FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8000

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV MENU_SERVICE_URL=http://menu-service:8010 \
    INVENTORY_SERVICE_URL=http://inventory-service:8011 \
    RECIPE_SERVICE_URL=http://recipe-service:8012 \
    ORDERS_SERVICE_URL=http://order-service:8013 \
    ANALYTICS_SERVICE_URL=http://analytics-service:8014

EXPOSE 8000

CMD python manage.py runserver 0.0.0.0:${PORT}
