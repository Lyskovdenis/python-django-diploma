# Интернет-магазин

Django-проект интернет-магазина с каталогом товаров, корзиной, оформлением заказов, профилем пользователя, отзывами и оплатой.

## Технологии

- Python 3
- Django
- SQLite
- HTML, CSS, JavaScript
- Vue.js
- Axios
- jQuery

## Установка и запуск

### 1. Клонируйте репозиторий

```bash
git clone git@gitlab.skillbox.ru:denis_lyskov/python_django_diploma.git
cd python_django_diploma
```

### 2. Создайте виртуальное окружение

```bash
python3 -m venv venv
```

Активируйте его:

```bash
source venv/bin/activate
```

### 3. Установите зависимости

```bash
pip install -r requirements.txt
```

### 4. Примените миграции

```bash
python3 shop/manage.py migrate
```

### 5. Загрузите фикстуры

```bash
python3 shop/manage.py loaddata shop/catalog/fixtures/catalog.json
python3 shop/manage.py loaddata shop/fixtures/users.json
python3 shop/manage.py loaddata shop/fixtures/reviews.json
```

### 6. Создайте суперпользователя

```bash
python3 shop/manage.py createsuperuser
```

### 7. Запустите сервер

```bash
python3 shop/manage.py runserver
```

### 8. Откройте сайт

Сайт:

[http://127.0.0.1:8000/](http://127.0.0.1:8000/)

Админ-панель:

[http://127.0.0.1:8000/admin/](http://127.0.0.1:8000/admin/)

## Структура фикстур

- `shop/catalog/fixtures/catalog.json` — категории и товары
- `shop/fixtures/users.json` — пользователи и администратор
- `shop/fixtures/reviews.json` — отзывы

## Примечание

Пароли пользователей в фикстурах хранятся в зашифрованном виде. Для входа в админ-панель используйте данные, созданные командой `createsuperuser`.