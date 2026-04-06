from __future__ import annotations

import base64
import json
import os
import re
from typing import Any
from urllib.parse import quote

import requests
import streamlit as st


MARKETPLACES = {
    "kaspi": {
        "name": "Kaspi",
        "default_language": "ru",
        "search_url": "https://kaspi.kz/shop/search/?text={query}",
        "tip": "Для Kaspi лучше работают короткие русскоязычные запросы с 1-2 характеристиками.",
    },
    "ozon": {
        "name": "Ozon",
        "default_language": "ru",
        "search_url": "https://www.ozon.ru/search/?text={query}",
        "tip": "Для Ozon полезно указывать бренд, модель, цвет, объем или размер.",
    },
    "wildberries": {
        "name": "Wildberries",
        "default_language": "ru",
        "search_url": "https://www.wildberries.ru/catalog/0/search.aspx?search={query}",
        "tip": "На Wildberries хорошо работают категория товара, цвет, размер и материал.",
    },
    "temu": {
        "name": "Temu",
        "default_language": "en",
        "search_url": "https://www.temu.com/search_result.html?search_key={query}",
        "tip": "Для Temu делайте короткий запрос на английском языке.",
    },
    "pinduoduo": {
        "name": "Pinduoduo",
        "default_language": "en",
        "search_url": "https://mobile.yangkeduo.com/search_result.html?search_key={query}",
        "tip": "Для Pinduoduo чаще лучше работает короткое английское название товара.",
    },
}

DEFAULT_MARKETPLACES = ["kaspi", "ozon", "wildberries", "temu"]
DEFAULT_MODEL = "openrouter/free"

SYSTEM_PROMPT = """
You are an AI visual shopping assistant inside a Streamlit app.
Analyze the uploaded product image and prepare marketplace-ready search queries.

Return valid JSON only. No markdown. No extra explanation.

Required JSON schema:
{
  "detected_product": "string",
  "short_summary": "string",
  "visual_attributes": ["string"],
  "possible_brands": ["string"],
  "confidence_note": "string",
  "filters": {
    "budget": "string",
    "must_have_specs": ["string"],
    "preferred_brands": ["string"],
    "avoid": ["string"]
  },
  "marketplaces": [
    {
      "id": "kaspi|ozon|wildberries|temu|pinduoduo",
      "query": "string",
      "language": "string",
      "why_this_query": "string",
      "search_tips": ["string"]
    }
  ],
  "shopping_checklist": ["string"],
  "next_step_advice": "string"
}

Rules:
- Analyze the image first, then combine it with the user's text hint.
- If uncertain, mention it in confidence_note, but still provide the best useful guess.
- Kaspi, Ozon and Wildberries queries must be in Russian.
- Temu and Pinduoduo queries should be in English.
- Queries should be short and practical for marketplace search bars.
- Return only the marketplaces requested by the user.
""".strip()


def normalize_text(value: str) -> str:
    return re.sub(r"\s+", " ", (value or "")).strip()


def ensure_list(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    cleaned: list[str] = []
    for item in value:
        text = normalize_text(str(item))
        if text:
            cleaned.append(text)
    return cleaned


def get_secret(name: str, default: str = "") -> str:
    try:
        if name in st.secrets:
            return str(st.secrets[name])
    except Exception:
        pass
    return str(os.getenv(name, default))


def build_search_url(marketplace_id: str, query: str) -> str:
    return MARKETPLACES[marketplace_id]["search_url"].format(query=quote(query))


def build_data_url(image_bytes: bytes, mime_type: str) -> str:
    encoded = base64.b64encode(image_bytes).decode("utf-8")
    return f"data:{mime_type};base64,{encoded}"


def extract_json(raw_text: str) -> dict[str, Any]:
    match = re.search(r"\{.*\}", raw_text, re.DOTALL)
    if not match:
        raise ValueError("API не вернул JSON-ответ. Попробуйте снова или смените модель.")
    return json.loads(match.group(0))


def fallback_query(user_hint: str, preferences: str) -> str:
    parts = [normalize_text(user_hint), normalize_text(preferences)]
    query = " ".join(part for part in parts if part)
    return normalize_text(query) or "товар по фото"


def sanitize_marketplaces(
    raw_marketplaces: Any,
    selected_marketplaces: list[str],
    fallback: str,
) -> list[dict[str, Any]]:
    indexed: dict[str, dict[str, Any]] = {}
    if isinstance(raw_marketplaces, list):
        for item in raw_marketplaces:
            if isinstance(item, dict) and item.get("id") in MARKETPLACES:
                indexed[item["id"]] = item

    result: list[dict[str, Any]] = []
    for marketplace_id in selected_marketplaces:
        meta = MARKETPLACES[marketplace_id]
        item = indexed.get(marketplace_id, {})
        query = normalize_text(str(item.get("query", ""))) or fallback
        result.append(
            {
                "id": marketplace_id,
                "name": meta["name"],
                "query": query,
                "language": normalize_text(
                    str(item.get("language", meta["default_language"]))
                )
                or meta["default_language"],
                "why_this_query": normalize_text(
                    str(
                        item.get(
                            "why_this_query",
                            "Запрос сокращен до короткой формы, удобной для строки поиска.",
                        )
                    )
                ),
                "search_tips": ensure_list(item.get("search_tips"))[:3] or [meta["tip"]],
                "search_url": build_search_url(marketplace_id, query),
            }
        )
    return result


def sanitize_result(
    raw_plan: dict[str, Any],
    user_hint: str,
    budget: str,
    preferences: str,
    selected_marketplaces: list[str],
    model_used: str,
) -> dict[str, Any]:
    raw_filters = raw_plan.get("filters")
    filters = raw_filters if isinstance(raw_filters, dict) else {}
    query_fallback = fallback_query(user_hint, preferences)

    return {
        "model_used": model_used,
        "detected_product": normalize_text(str(raw_plan.get("detected_product", "")))
        or "Не удалось точно определить товар",
        "short_summary": normalize_text(str(raw_plan.get("short_summary", "")))
        or "OpenRouter проанализировал изображение и подготовил поисковые запросы.",
        "visual_attributes": ensure_list(raw_plan.get("visual_attributes"))[:8],
        "possible_brands": ensure_list(raw_plan.get("possible_brands"))[:5],
        "confidence_note": normalize_text(str(raw_plan.get("confidence_note", "")))
        or "Результат основан на визуальном анализе изображения.",
        "filters": {
            "budget": normalize_text(str(filters.get("budget", budget))),
            "must_have_specs": ensure_list(filters.get("must_have_specs"))
            or ensure_list(re.split(r"[,\n;]", preferences))[:5],
            "preferred_brands": ensure_list(filters.get("preferred_brands"))[:5],
            "avoid": ensure_list(filters.get("avoid"))[:5],
        },
        "marketplaces": sanitize_marketplaces(
            raw_plan.get("marketplaces", []),
            selected_marketplaces=selected_marketplaces,
            fallback=query_fallback,
        ),
        "shopping_checklist": ensure_list(raw_plan.get("shopping_checklist"))[:6]
        or [
            "Сравните несколько предложений на разных площадках.",
            "Проверьте отзывы с реальными фотографиями.",
            "Уточните гарантию, доставку и условия возврата.",
        ],
        "next_step_advice": normalize_text(str(raw_plan.get("next_step_advice", "")))
        or "Откройте ссылки на маркетплейсы и сравните самые похожие варианты.",
    }


def analyze_with_openrouter(
    api_key: str,
    model: str,
    image_bytes: bytes,
    mime_type: str,
    user_hint: str,
    budget: str,
    preferences: str,
    location: str,
    selected_marketplaces: list[str],
) -> dict[str, Any]:
    user_payload = {
        "user_hint": normalize_text(user_hint),
        "budget": normalize_text(budget),
        "preferences": normalize_text(preferences),
        "location": normalize_text(location),
        "requested_marketplaces": selected_marketplaces,
    }
    response = requests.post(
        "https://openrouter.ai/api/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "http://localhost:8501",
            "X-Title": "AI Marketplace Photo Search",
        },
        json={
            "model": model,
            "temperature": 0.2,
            "max_tokens": 1800,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": (
                                "Проанализируй это фото товара и подготовь JSON-план поиска по маркетплейсам. "
                                f"Параметры пользователя: {json.dumps(user_payload, ensure_ascii=False)}"
                            ),
                        },
                        {
                            "type": "image_url",
                            "image_url": {"url": build_data_url(image_bytes, mime_type)},
                        },
                    ],
                },
            ],
        },
        timeout=90,
    )
    response.raise_for_status()
    data = response.json()
    if data.get("error"):
        message = data["error"].get("message", "Неизвестная ошибка OpenRouter.")
        raise ValueError(str(message))
    choices = data.get("choices", [])
    if not choices:
        raise ValueError("OpenRouter не вернул вариантов ответа.")
    message = choices[0].get("message", {})
    content = message.get("content", "")
    if isinstance(content, list):
        text_parts = []
        for item in content:
            if isinstance(item, dict) and item.get("type") == "text":
                text_parts.append(str(item.get("text", "")))
        content = "\n".join(text_parts)
    raw_plan = extract_json(str(content))
    model_used = normalize_text(str(data.get("model", model))) or model
    return sanitize_result(
        raw_plan=raw_plan,
        user_hint=user_hint,
        budget=budget,
        preferences=preferences,
        selected_marketplaces=selected_marketplaces,
        model_used=model_used,
    )


def render_filter_table(filters: dict[str, Any]) -> None:
    rows = []
    if filters.get("budget"):
        rows.append({"Параметр": "Бюджет", "Значение": filters["budget"]})
    if filters.get("must_have_specs"):
        rows.append(
            {
                "Параметр": "Нужные характеристики",
                "Значение": ", ".join(filters["must_have_specs"]),
            }
        )
    if filters.get("preferred_brands"):
        rows.append(
            {
                "Параметр": "Предпочтительные бренды",
                "Значение": ", ".join(filters["preferred_brands"]),
            }
        )
    if filters.get("avoid"):
        rows.append(
            {
                "Параметр": "Что исключить",
                "Значение": ", ".join(filters["avoid"]),
            }
        )
    if rows:
        st.markdown("**Фильтры для поиска**")
        st.table(rows)


def render_marketplaces(marketplaces: list[dict[str, Any]]) -> None:
    st.subheader("Готовые ссылки на маркетплейсы")
    columns = st.columns(2)
    for index, marketplace in enumerate(marketplaces):
        with columns[index % 2]:
            with st.container(border=True):
                st.markdown(f"### {marketplace['name']}")
                st.caption(f"Язык запроса: {marketplace['language']}")
                st.code(marketplace["query"])
                st.write(marketplace["why_this_query"])
                st.markdown("**Советы**")
                for tip in marketplace["search_tips"]:
                    st.write(f"- {tip}")
                st.link_button(
                    f"Открыть поиск в {marketplace['name']}",
                    marketplace["search_url"],
                    use_container_width=True,
                )


st.set_page_config(page_title="VexorSearch", layout="wide")

st.title("Поиск товара по фото")
st.write(
    "Приложение анализирует загруженное изображение через OpenRouter и помогает найти похожий товар "
    "на Kaspi, Ozon, Wildberries, Temu и Pinduoduo."
)

with st.sidebar:
    st.header("Настройки")
    openrouter_api_key = st.text_input(
        "OpenRouter API key",
        value=get_secret("OPENROUTER_API_KEY"),
        type="password",
        help="OpenRouter не требует публичную ссылку на изображение: фото можно отправлять прямо из upload.",
    )
    model = st.text_input(
        "Модель",
        value=get_secret("OPENROUTER_MODEL", DEFAULT_MODEL),
        help="По умолчанию используется openrouter/free. Если будут ошибки, можно позже поставить конкретную vision-модель.",
    )
    location = st.text_input("Страна / город покупки", value="Казахстан")
    selected_marketplaces = st.multiselect(
        "Маркетплейсы",
        options=list(MARKETPLACES.keys()),
        default=DEFAULT_MARKETPLACES,
        format_func=lambda marketplace_id: MARKETPLACES[marketplace_id]["name"],
    )
    st.markdown("---")
    st.caption(
        "Если бесплатный роутер временно не ответит, подождите немного."
    )

with st.expander("Как это работает"):
    st.write("1. Вы загружаете фото товара.")
    st.write("2. OpenRouter выбирает vision-модель и анализирует изображение.")
    st.write("3. Приложение формирует короткие запросы для маркетплейсов.")
    st.write("4. Вы переходите по готовым ссылкам и сравниваете предложения.")

uploaded_file = st.file_uploader(
    "Загрузите фото товара",
    type=["jpg", "jpeg", "png", "webp"],
    help="Поддерживаются JPG, PNG и WEBP.",
)

if uploaded_file is not None:
    st.image(uploaded_file, caption="Загруженное изображение", use_container_width=True)

user_hint = st.text_area(
    "Подсказка для поиска",
    placeholder="Например: хочу такой же товар, черный цвет, размер M, до 30000 тенге",
    height=120,
)

col1, col2 = st.columns(2)
with col1:
    budget = st.text_input("Бюджет", placeholder="Например: до 25000 тенге")
with col2:
    preferences = st.text_input(
        "Дополнительные требования",
        placeholder="Например: натуральная кожа, доставка в Казахстан, размер 42",
    )

search_button = st.button("Найти по фото", type="primary", use_container_width=True)

if search_button:
    if uploaded_file is None:
        st.error("Сначала загрузите фотографию товара.")
    elif not selected_marketplaces:
        st.error("Выберите хотя бы один маркетплейс.")
    elif not normalize_text(openrouter_api_key):
        st.error("Введите OpenRouter API key в sidebar.")
    else:
        st.session_state["result"] = None
        st.session_state["error_message"] = ""
        with st.spinner("OpenRouter анализирует изображение..."):
            try:
                result = analyze_with_openrouter(
                    api_key=normalize_text(openrouter_api_key),
                    model=normalize_text(model) or DEFAULT_MODEL,
                    image_bytes=uploaded_file.getvalue(),
                    mime_type=uploaded_file.type or "image/jpeg",
                    user_hint=user_hint,
                    budget=budget,
                    preferences=preferences,
                    location=location,
                    selected_marketplaces=selected_marketplaces,
                )
                st.session_state["result"] = result
            except Exception as exc:
                st.session_state["error_message"] = str(exc)

result = st.session_state.get("result")
error_message = st.session_state.get("error_message", "")

if error_message:
    st.error(f"Ошибка: {error_message}")

if result:
    st.subheader("Результат")
    st.success(result["short_summary"])
    st.caption(f"Модель/роутер: {result['model_used']}")

    overview_col1, overview_col2 = st.columns(2)
    with overview_col1:
        st.markdown("**Определенный товар**")
        st.write(result["detected_product"])
        if result.get("visual_attributes"):
            st.markdown("**Видимые характеристики**")
            st.write(", ".join(result["visual_attributes"]))
        if result.get("possible_brands"):
            st.markdown("**Возможные бренды**")
            st.write(", ".join(result["possible_brands"]))
    with overview_col2:
        st.markdown("**Примечание по точности**")
        st.write(result["confidence_note"])
        st.markdown("**Что делать дальше**")
        st.write(result["next_step_advice"])

    render_filter_table(result["filters"])
    render_marketplaces(result["marketplaces"])

    checklist = result.get("shopping_checklist", [])
    if checklist:
        st.subheader("Чек-лист перед покупкой")
        for item in checklist:
            st.write(f"- {item}")

st.markdown("""
<style>
.footer {
    position: fixed;
    bottom: 0;
    left: 0;
    width: 100%;
    background-color: #0e1117;
    color: white;
    text-align: center;
    padding: 10px;
    border-top: 1px solid #333;
}
.footer a {
    color: #00c3ff;
    text-decoration: none;
    margin: 0 10px;
}
</style>

<div class="footer">
    <a href="https://t.me/iesssq" target="_blank">Telegram</a> |
    <a href="https://wa.me/7020676931" target="_blank">WhatsApp</a>
</div>
""", unsafe_allow_html=True)






