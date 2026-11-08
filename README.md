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

## Запуск проекта

1. Клонируйте репозиторий:

```bash
git clone <ссылка на репозиторий>
cd python_django_diploma-master
```

2. Создайте и активируйте виртуальное окружение:

```bash
python -m venv test-venv
```

Windows PowerShell:

```bash
.\test-venv\Scripts\Activate.ps1
```

3. Установите зависимости:

```bash
pip install -r requirements.txt
```

4. Примените миграции:

```bash
python shop/manage.py migrate
```

5. Загрузите фикстуры:

```bash
python shop/manage.py loaddata fixtures/*.json
```

6. Создайте суперпользователя:

```bash
python shop/manage.py createsuperuser
```

7. Запустите сервер:

```bash
python shop/manage.py runserver
```

8. Откройте сайт:

http://127.0.0.1:8000/

Админ-панель:

http://127.0.0.1:8000/admin/