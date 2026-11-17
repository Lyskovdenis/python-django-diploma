# Интернет-магазин

Django-проект интернет-магазина с каталогом товаров, корзиной, оформлением заказов,
профилем пользователя, отзывами и оплатой.

## Возможности

- Главная страница с избранными категориями, популярными и ограниченными товарами.
- Каталог товаров с фильтрацией по названию, цене, производителю и характеристикам.
- Сортировка товаров по популярности, цене, отзывам и новизне.
- Страница товара с описанием, отзывами и формой добавления отзыва.
- Корзина и оформление заказа.
- Выбор доставки и способа оплаты.
- Личный кабинет с профилем и историей заказов.
- Доступ покупателя только к своим заказам.
- Административная панель Django Admin.
- Мягкое удаление записей.
- Тестовые данные в фикстурах.

## Технологии

- Python 3
- Django 6.1
- SQLite
- HTML, CSS, JavaScript
- Vue.js
- Axios
- jQuery
- Pillow
- python-dotenv

## Установка и запуск

### 1. Клонируйте репозиторий

```bash
git clone git@gitlab.skillbox.ru:denis_lyskov/python_django_diploma.git
cd python_django_diploma
```

### 2. Создайте виртуальное окружение

```bash
python -m venv venv
```

Активируйте его.

**Windows PowerShell:**

```powershell
venv\Scripts\activate
```

**Linux / macOS:**

```bash
source venv/bin/activate
```

### 3. Установите зависимости

```bash
pip install -r shop/requirements.txt
```

### 4. Настройте переменные окружения

Перейдите в папку Django-проекта:

```bash
cd shop
```

Создайте файл `.env` из примера.

**Windows PowerShell:**

```powershell
copy .env.example .env
```

**Linux / macOS:**

```bash
cp .env.example .env
```

Для локального запуска оставьте в файле `.env` следующее значение:

```env
DEBUG=True
```

При `DEBUG=True` встроенный сервер разработки Django автоматически обслуживает статические
файлы: CSS, JavaScript и изображения фронтенда. Это предотвращает ошибки загрузки стилей
и скриптов при локальном запуске проекта.

Для публичного сервера значение `DEBUG` должно быть `False`. В этом случае статические файлы
нужно раздавать через веб-сервер или предварительно собрать командой:

```bash
python manage.py collectstatic
```

### 5. Примените миграции

```bash
python manage.py migrate
```

### 6. Загрузите фикстуры

```bash
python manage.py loaddata catalog/fixtures/catalog.json
python manage.py loaddata catalog/fixtures/catalog_attributes.json
python manage.py loaddata fixtures/users.json
python manage.py loaddata fixtures/reviews.json
```

### 7. Создайте суперпользователя

```bash
python manage.py createsuperuser
```

### 8. Запустите сервер разработки

```bash
python manage.py runserver
```

Сайт будет доступен по адресу:

[http://127.0.0.1:8000/](http://127.0.0.1:8000/)

Админ-панель:

[http://127.0.0.1:8000/admin/](http://127.0.0.1:8000/admin/)

## Запуск тестов

Находясь в папке `shop`, выполните:

```bash
python manage.py test
```

## Структура проекта

- `shop/catalog/` — товары, категории, производители, характеристики, отзывы, корзина и заказы.
- `shop/frontend/` — страницы магазина, API и пользовательские сценарии.
- `shop/cart/` — вспомогательное приложение корзины.
- `shop/catalog/fixtures/` — тестовые данные каталога.
- `shop/fixtures/` — тестовые пользователи и отзывы.

## Структура фикстур

- `shop/catalog/fixtures/catalog.json` — категории, производители и товары.
- `shop/catalog/fixtures/catalog_attributes.json` — характеристики товаров.
- `shop/fixtures/users.json` — пользователи и администратор.
- `shop/fixtures/reviews.json` — отзывы.

## Конфигурация

Проект читает настройки из файла `shop/.env`:

```env
DEBUG=True
SECRET_KEY=your-secret-key
ALLOWED_HOSTS=127.0.0.1,localhost
```

Для локальной разработки используйте `DEBUG=True`.

Для развёртывания на публичном сервере установите `DEBUG=False`, используйте уникальный
`SECRET_KEY` и настройте отдельную раздачу статических файлов.

## Мягкое удаление

Удаление основных сущностей выполняется мягко: запись остаётся в базе данных, но получает
флаг `is_deleted` и время удаления `deleted_at`.

Удалённые товары, категории, отзывы, позиции корзины и заказы не отображаются в активных
списках и API.

## Примечание

Пароли пользователей в фикстурах хранятся в зашифрованном виде. Для входа в админ-панель
используйте данные, созданные командой `createsuperuser`.