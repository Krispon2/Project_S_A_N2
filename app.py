import os
import sys
import traceback

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
SCR_DIR = os.path.join(CURRENT_DIR, "scr")
KB_DIR = os.path.join(CURRENT_DIR, "knowledge_base")
KB_SCR_DIR = os.path.join(KB_DIR, "scr")

for path in (CURRENT_DIR, SCR_DIR, KB_DIR, KB_SCR_DIR):
    if os.path.isdir(path) and path not in sys.path:
        sys.path.insert(0, path)

import streamlit as st
import networkx as nx

try:
    from streamlit_agraph import agraph, Node, Edge, Config
    HAS_AGRAPH = True
except Exception:
    HAS_AGRAPH = False

from graph import build_graph
from parser import load_characters_from_markdown
from search import create_database, hybrid_search, find_character
from rag import get_context, ask_model


st.set_page_config(
    page_title="База знаний: аниме и видеоигры",
    page_icon="🕸️",
    layout="wide",
)

st.title("🕸️ Интерактивная база знаний по персонажам")
st.caption("Граф связей, гибридный поиск и RAG-ассистент на основе карточек персонажей")


@st.cache_resource(show_spinner="Загрузка базы знаний и графа...")
def init_knowledge_base():
    graph = build_graph()
    collection, characters = create_database()
    return graph, collection, characters


try:
    graph, collection, characters = init_knowledge_base()
except Exception as exc:
    st.error("Не удалось инициализировать базу знаний.")
    with st.expander("Подробности ошибки"):
        st.code(traceback.format_exc())
    st.stop()


# Боковая панель управления
st.sidebar.header("🎛️ Настройки")

view_mode = st.sidebar.radio(
    "Режим графа:",
    [
        "Только персонажи",
        "Персонажи + произведения",
        "Окружение одного персонажа",
        "Всё подряд",
    ],
    index=0,
)

max_nodes = st.sidebar.slider(
    "Максимум узлов на графе:",
    min_value=10,
    max_value=400,
    value=100,
    step=10,
)

all_characters = sorted(
    {
        str(data.get("name", node_id))
        for node_id, data in graph.nodes(data=True)
        if data.get("type") == "персонаж"
    }
)

selected_character = st.sidebar.selectbox(
    "Персонаж для режима «Окружение»:",
    options=["— Не выбрано —"] + all_characters,
)


def filter_graph(full_graph, mode, limit, char_name):
    if mode == "Только персонажи":
        nodes_to_keep = [
            n for n, d in full_graph.nodes(data=True)
            if d.get("type") == "персонаж"
        ]
    elif mode == "Персонажи + произведения":
        nodes_to_keep = [
            n for n, d in full_graph.nodes(data=True)
            if d.get("type") in ("персонаж", "произведение")
        ]
    elif mode == "Окружение одного персонажа":
        if not char_name or char_name == "— Не выбрано —":
            return full_graph.subgraph([]).copy(), False
        target_id = None
        for n, d in full_graph.nodes(data=True):
            if d.get("type") == "персонаж" and str(d.get("name", n)) == char_name:
                target_id = n
                break
        if target_id is None:
            return full_graph.subgraph([]).copy(), True
        neighbors = set(full_graph.neighbors(target_id)) | set(full_graph.predecessors(target_id)) | {target_id}
        nodes_to_keep = list(neighbors)
    else:
        nodes_to_keep = list(full_graph.nodes())

    nodes_to_keep = nodes_to_keep[:limit]
    return full_graph.subgraph(nodes_to_keep).copy(), False


def get_node_style(node_type):
    styles = {
        "персонаж": ("#FF6B6B", 24),
        "произведение": ("#4ECDC4", 28),
        "фракция": ("#FFE66D", 20),
        "локация": ("#95E1D3", 16),
        "способность": ("#C7B3E5", 12),
        "оружие": ("#FFB347", 12),
    }
    return styles.get(node_type, ("#CCCCCC", 12))


def render_graph_view(sub_graph, missing_selection):
    st.write(
        f"**Показано:** {sub_graph.number_of_nodes()} узлов | "
        f"**Связей:** {sub_graph.number_of_edges()} | "
        f"**Всего в базе:** {graph.number_of_nodes()} узлов"
    )

    if sub_graph.number_of_nodes() == 0:
        if missing_selection:
            st.warning("Выберите персонажа в боковой панели для просмотра окружения.")
        else:
            st.info("Нет узлов для отображения. Измените фильтры в боковой панели.")
        return

    if HAS_AGRAPH:
        nodes = []
        for node_id, data in sub_graph.nodes(data=True):
            color, size = get_node_style(data.get("type", ""))
            label = str(data.get("name", node_id))
            nodes.append(
                Node(
                    id=str(node_id),
                    label=label,
                    size=size,
                    color=color,
                    title=f"{data.get('type', 'узел')}: {label}",
                )
            )

        edges = []
        for source, target, data in sub_graph.edges(data=True):
            edges.append(
                Edge(
                    source=str(source),
                    target=str(target),
                    label=str(data.get("relation", "")),
                )
            )

        config = Config(
            width=1300,
            height=750,
            directed=True,
            physics=True,
            hierarchical=False,
            nodeHighlightBehavior=True,
            highlightColor="#F7A7A6",
            collapsible=False,
            node={"labelProperty": "label"},
            link={"labelProperty": "label", "renderLabel": False},
        )
        agraph(nodes=nodes, edges=edges, config=config)
        st.caption("Совет: перетаскивайте узлы мышкой, приближайте колёсиком и переключайте режимы слева.")
    else:
        import matplotlib.pyplot as plt

        st.info("Пакет `streamlit_agraph` не установлен — используется резервная отрисовка через `matplotlib`.")
        fig, ax = plt.subplots(figsize=(12, 7))
        pos = nx.spring_layout(sub_graph, k=0.6, iterations=50, seed=42)
        node_colors = [get_node_style(d.get("type", ""))[0] for _, d in sub_graph.nodes(data=True)]
        labels = {n: str(d.get("name", n)) for n, d in sub_graph.nodes(data=True)}
        nx.draw(
            sub_graph,
            pos,
            ax=ax,
            with_labels=True,
            labels=labels,
            node_color=node_colors,
            node_size=600,
            font_size=8,
            edge_color="#888888",
            arrows=True,
        )
        st.pyplot(fig)


tab_graph, tab_rag, tab_search = st.tabs(
    ["🕸️ Граф связей", "💬 Вопрос ассистенту (RAG)", "🔎 Поиск по персонажам"]
)

with tab_graph:
    filtered_graph, missing_selection = filter_graph(
        graph, view_mode, max_nodes, selected_character
    )
    render_graph_view(filtered_graph, missing_selection)

with tab_rag:
    st.subheader("Задать вопрос по базе персонажей")
    question = st.text_input(
        "Ваш вопрос:",
        placeholder="Например: Какие связи есть у Райдена? Или: Кто такой Веном Снейк?",
    )
    show_debug_context = st.checkbox("Показать найденный контекст", value=False)

    if st.button("Спросить", type="primary"):
        if not question.strip():
            st.warning("Введите вопрос перед отправкой.")
        else:
            with st.spinner("Ищу информацию и формирую ответ..."):
                context = get_context(collection, characters, graph, question)
                try:
                    answer = ask_model(question, context)
                    st.markdown("### Ответ")
                    st.write(answer)
                except Exception as exc:
                    st.error("Ошибка при обращении к модели через OpenRouter.")
                    with st.expander("Подробности ошибки"):
                        st.code(traceback.format_exc())

                if show_debug_context:
                    st.markdown("### Контекст")
                    st.text(context)

with tab_search:
    st.subheader("Поиск персонажей")
    search_query = st.text_input(
        "Запрос для поиска:",
        placeholder="Например: киборг меч или вампир Врата Балдура",
    )
    top_k = st.slider("Количество результатов:", min_value=1, max_value=15, value=5)

    if st.button("Найти"):
        if not search_query.strip():
            st.warning("Введите поисковый запрос.")
        else:
            exact_char = find_character(search_query, characters)
            if exact_char:
                st.success(f"Найдено точное совпадение: **{exact_char.get('name', 'Без имени')}**")
                st.write(exact_char.get("body", ""))

            results = hybrid_search(collection, characters, search_query, count=top_k)
            if not results:
                st.info("Подходящих персонажей не найдено.")
            else:
                for idx, item in enumerate(results, start=1):
                    char_data = item.get("character", {})
                    name = char_data.get("name", "Без имени")
                    score = item.get("score")
                    title = f"{idx}. {name}" + (f" (релевантность: {score:.4f})" if isinstance(score, (int, float)) else "")
                    with st.expander(title, expanded=(idx == 1)):
                        for field_label, key in [
                            ("Произведение", "work"),
                            ("Роль", "role"),
                            ("Раса", "race"),
                            ("Статус", "status"),
                            ("Фракции", "faction"),
                            ("Способности", "abilities"),
                            ("Оружие", "weapons"),
                        ]:
                            val = char_data.get(key)
                            if val:
                                st.write(f"**{field_label}:** {val}")
                        if char_data.get("body"):
                            st.write(char_data["body"])
