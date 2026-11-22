FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8013

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
        gcc default-libmysqlclient-dev pkg-config \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV MYSQL_HOST=mysql \
    MYSQL_PORT=3306 \
    MYSQL_USER=root \
    MYSQL_PASSWORD=VAri@1234 \
    MYSQL_DATABASE=mingos_orders \
    MENU_SERVICE_URL=http://menu-service:8010 \
    INVENTORY_SERVICE_URL=http://inventory-service:8011 \
    RECIPE_SERVICE_URL=http://recipe-service:8012 \
    ORDERS_SERVICE_URL=http://order-service:8013

EXPOSE 8013

CMD /bin/bash -c '\
  until python -c "import MySQLdb; MySQLdb.connect(host=\"${MYSQL_HOST}\", user=\"${MYSQL_USER}\", passwd=\"${MYSQL_PASSWORD}\", port=int(${MYSQL_PORT}))" 2>/dev/null; do \
    echo "Waiting for MySQL at ${MYSQL_HOST}:${MYSQL_PORT}..."; sleep 2; \
  done; \
  echo "MySQL is ready"; \
  python manage.py migrate --noinput; \
  python manage.py runserver 0.0.0.0:${PORT}'
