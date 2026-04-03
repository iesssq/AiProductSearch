# Поиск товара по фото через OpenRouter

Учебный проект на `Python + Streamlit`, который ищет похожий товар по изображению через `OpenRouter`.

## Почему выбран OpenRouter

Эта версия сделана как более удобная альтернатива предыдущим вариантам:

- не нужен регион `Gemini API`
- не нужна публичная ссылка на фото, как в `SerpApi Google Lens`
- можно отправлять изображение прямо через загрузку файла
- можно использовать `openrouter/free` для бесплатного старта

## Что умеет приложение

- загрузка фото товара
- AI-анализ изображения
- определение товара и его признаков
- подготовка коротких поисковых запросов
- генерация ссылок на:
  - Kaspi
  - Ozon
  - Wildberries
  - Temu
  - Pinduoduo

## Структура проекта

```text
project/
├── app.py
├── requirements.txt
└── README.md
```

## Установка

```powershell
cd C:\Users\danik\Desktop\code
py -m pip install -r requirements.txt
```

## Запуск

```powershell
py -m streamlit run app.py
```

После запуска откройте:

```text
http://localhost:8501
```

## Как получить OpenRouter API key

1. Зарегистрируйтесь на [OpenRouter](https://openrouter.ai/)
2. Откройте раздел ключей
3. Создайте API key
4. Вставьте ключ в поле `OpenRouter API key` в sidebar

Официальная документация по API key:

- [OpenRouter API Authentication](https://openrouter.ai/docs/api-keys)
- [OpenRouter Create API Key](https://openrouter.ai/docs/api-reference/api-keys/create-api-key)

## Какая модель используется

По умолчанию приложение использует:

```text
openrouter/free
```

Это бесплатный роутер OpenRouter, который может выбирать доступную free-модель с поддержкой image understanding.

Если позже захотите, можно поменять модель вручную в sidebar.

## Как пользоваться

1. Загрузите фото товара
2. Вставьте `OpenRouter API key`
3. Если нужно, укажите бюджет и дополнительные требования
4. Нажмите `Найти по фото`
5. Откройте ссылки на маркетплейсы

## Secrets для Streamlit Cloud

Если хотите хранить ключ в секретах, создайте файл:

```text
.streamlit/secrets.toml
```

Пример:

```toml
OPENROUTER_API_KEY = "your_openrouter_key"
OPENROUTER_MODEL = "openrouter/free"
```

Приложение не падает без `secrets.toml`. Ключ можно вводить вручную.

## Публикация в Streamlit Community Cloud

1. Создайте новый репозиторий на GitHub, например `ai-photo-market-search`.
2. Загрузите в репозиторий файлы:
   - `app.py`
   - `requirements.txt`
   - `README.md`
   - `.gitignore`
   - папку `.streamlit`
3. Убедитесь, что главный файл приложения называется `app.py`.
4. Откройте [Streamlit Community Cloud](https://share.streamlit.io/).
5. Нажмите `New app`.
6. Выберите ваш GitHub-репозиторий.
7. В поле `Main file path` укажите `app.py`.
8. Откройте раздел `Advanced settings`.
9. Вставьте секреты в поле `Secrets`:

```toml
OPENROUTER_API_KEY = "ваш_ключ"
OPENROUTER_MODEL = "openrouter/free"
```

10. Нажмите `Deploy`.

После успешной публикации Streamlit выдаст публичную ссылку на приложение.

## Что сдавать преподавателю

- Название проекта: `Поиск товара по фото через OpenRouter`
- Краткое описание: веб-приложение на Streamlit, которое анализирует фото товара с помощью AI и строит ссылки поиска по нескольким маркетплейсам
- Ссылка на GitHub репозиторий
- Ссылка на опубликованное приложение в Streamlit Community Cloud
- Демонстрация работы: загрузка фото, AI-анализ, переход по ссылкам на маркетплейсы

## Что можно показать на защите

- загрузку изображения
- AI-анализ товара по фото
- автоматическую генерацию запросов
- ссылки для поиска по нескольким маркетплейсам

## Полезные официальные ссылки

 - [OpenRouter Quickstart](https://openrouter.ai/docs/)
- [OpenRouter Image Inputs](https://openrouter.ai/docs/features/multimodal/images)
- [OpenRouter Free Models Router](https://openrouter.ai/docs/guides/routing/routers/free-models-router)
