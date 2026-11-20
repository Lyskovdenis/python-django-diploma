# Интернет-магазин на Django

Учебный проект интернет-магазина на Django.

## Возможности

- Каталог товаров с категориями и подкатегориями
- Поиск, фильтрация по цене, производителю и характеристикам
- Сортировка товаров
- Карточка товара и отзывы
- Корзина для авторизованных и неавторизованных пользователей
- Оформление заказа
- История заказов пользователя
- Профиль пользователя
- Django Admin
- Мягкое удаление данных
- Загрузка демонстрационных данных из фикстур

## Требования

- Python 3.12+
- pip

## Установка

1. Клонируйте репозиторий:

```bash
git clone <ссылка-на-репозиторий>
cd python_django_diploma-master/shop
```

2. Создайте и активируйте виртуальное окружение:

```bash
python -m venv venv
venv\Scripts\activate
```

3. Установите зависимости:

```bash
pip install -r requirements.txt
```

4. Создайте файл `.env` на основе `.env.example` и укажите необходимые переменные окружения.

## Миграции и фикстуры

Примените миграции:

```bash
python manage.py migrate
```

Загрузите пользователей:

```bash
python manage.py loaddata fixtures/users.json
```

Загрузите каталог:

```bash
python manage.py loaddata catalog/fixtures/catalog.json
```

Загрузите отзывы:

```bash
python manage.py loaddata fixtures/reviews.json
```

Загрузите характеристики товаров:

```bash
python manage.py loaddata catalog/fixtures/catalog_attributes.json
```

## Создание суперпользователя

```bash
python manage.py createsuperuser
```

## Запуск проекта

```bash
python manage.py runserver
```

Сайт будет доступен по адресу:

```text
http://127.0.0.1:8000/
```

Django Admin:

```text
http://127.0.0.1:8000/admin/
```

## Тесты

```bash
python manage.py test
```