import os
import re

import chromadb
from sentence_transformers import SentenceTransformer

from parser import load_characters_from_markdown
from graph import build_graph


BASE_DIR = os.path.dirname(
    os.path.dirname(
        os.path.abspath(__file__)
    )
)

CHROMA_DIR = os.path.join(
    BASE_DIR,
    "chroma_db"
)

MODEL_NAME = "all-MiniLM-L6-v2"

model = SentenceTransformer(MODEL_NAME)


def create_text(character):
    text = []

    text.append(
        f"Имя персонажа: "
        f"{character.get('name', '')}"
    )

    text.append(
        f"Псевдонимы: "
        f"{character.get('aliases', '')}"
    )

    text.append(
        f"Произведения: "
        f"{character.get('work', '')}"
    )

    text.append(
        f"Пол: "
        f"{character.get('gender', '')}"
    )

    text.append(
        f"Возраст: "
        f"{character.get('age', '')}"
    )

    text.append(
        f"Раса: "
        f"{character.get('race', '')}"
    )

    text.append(
        f"Роль: "
        f"{character.get('role', '')}"
    )

    text.append(
        f"Происхождение: "
        f"{character.get('origin', '')}"
    )

    text.append(
        f"Статус: "
        f"{character.get('status', '')}"
    )

    text.append(
        f"Способности: "
        f"{character.get('abilities', '')}"
    )

    text.append(
        f"Оружие: "
        f"{character.get('weapons', '')}"
    )

    text.append(
        f"Фракции: "
        f"{character.get('faction', '')}"
    )

    text.append(
        f"Локации: "
        f"{character.get('location', '')}"
    )

    text.append(
        f"Родственники: "
        f"{character.get('relatives', '')}"
    )

    text.append(
        f"Знакомые: "
        f"{character.get('familiar', '')}"
    )

    text.append(
        f"Связанные персонажи: "
        f"{character.get('associates', '')}"
    )

    text.append(
        character.get("body", "")
    )

    return "\n".join(text)



def create_database():
    characters = load_characters_from_markdown()

    
    print(
        f"Загружено персонажей: "
        f"{len(characters)}"
    )

    client = chromadb.PersistentClient(
        path=CHROMA_DIR
    )

    collection = client.get_or_create_collection(
        name="characters_hybrid"
    )

    documents = []
    ids = []
    metadatas = []

    for character in characters:

        character_id = character.get("id")

        if not character_id:
            character_id = character.get(
                "filename"
            )

        if not character_id:
            continue

        document = create_text(character)

        documents.append(document)

        ids.append(
            str(character_id)
        )

        metadatas.append({
            "name": str(
                character.get(
                    "name",
                    ""
                )
            ),
            "filename": str(
                character.get(
                    "filename",
                    ""
                )
            )
        })

    if not documents:

        print(
            "Ошибка: персонажи не найдены."
        )

        return collection, []

    print()
    print(
        "Создание embeddings..."
    )

    embeddings = model.encode(
        documents,
        normalize_embeddings=True
    )

    collection.upsert(
        ids=ids,
        documents=documents,
        embeddings=embeddings.tolist(),
        metadatas=metadatas
    )

    print(
        f"В базу добавлено персонажей: "
        f"{len(documents)}"
    )

    return collection, characters



def normalize_text(text):
    text = str(text).lower()

    text = text.replace(
        "ё",
        "е"
    )

    text = re.sub(
        r"[^а-яa-z0-9\s]",
        " ",
        text
    )

    text = re.sub(
        r"\s+",
        " ",
        text
    )

    return text.strip()



# ПОИСК ПЕРСОНАЖА ПО ИМЕНИ


def find_character(
    query,
    characters
):
    """
    Ищет персонажа по имени или псевдониму.
    """

    query = normalize_text(query)

    if not query:
        return None

    

    for character in characters:

        name = normalize_text(
            character.get(
                "name",
                ""
            )
        )

        if query == name:
            return character
    

    for character in characters:

        aliases = character.get(
            "aliases",
            []
        )

        if not isinstance(
            aliases,
            list
        ):
            aliases = [aliases]

        for alias in aliases:

            alias = normalize_text(
                alias
            )

            if query == alias:
                return character

    

    for character in characters:

        name = normalize_text(
            character.get(
                "name",
                ""
            )
        )

        if query in name:
            return character

    return None

def keyword_score(
    query,
    character
):
    query = normalize_text(
        query
    )

    if not query:
        return 0

    name = normalize_text(
        character.get(
            "name",
            ""
        )
    )

    aliases = character.get(
        "aliases",
        []
    )

    if not isinstance(
        aliases,
        list
    ):
        aliases = [aliases]

    normalized_aliases = []

    for alias in aliases:

        normalized_aliases.append(
            normalize_text(alias)
        )

    if query == name:
        return 100

    if query in normalized_aliases:
        return 90

    if query in name:
        return 70

    for alias in normalized_aliases:

        if query in alias:
            return 60


    

    document = normalize_text(
        create_text(character)
    )

    query_words = query.split()

    stop_words = {
        "кто",
        "что",
        "какой",
        "какая",
        "какие",
        "какое",
        "который",
        "которая",
        "которые",
        "является",
        "являются",
        "имеет",
        "имеют",
        "есть",
        "у",
        "из",
        "в",
        "во",
        "на",
        "и",
        "или",
        "с",
        "со",
        "для",
        "про",
        "о",
        "об",
        "к",
        "по"
    }

    useful_words = []

    for word in query_words:

        if (
            word not in stop_words
            and len(word) > 2
        ):
            useful_words.append(word)

    score = 0

    if query in document:
        score += 20

    for word in useful_words:

        if word in document:
            score += 5

    return score

def semantic_search(
    collection,
    query,
    count=41
):
    query_embedding = model.encode(
        [query],
        normalize_embeddings=True
    )[0]

    results = collection.query(
        query_embeddings=[
            query_embedding.tolist()
        ],
        n_results=count
    )

    return results


def hybrid_search(
    collection,
    characters,
    query,
    count=5
):
    """
    Поиск по ключевым словам +
    семантический поиск.
    """

    semantic_results = semantic_search(
        collection,
        query,
        count=len(characters)
    )

    semantic_metadatas = (
        semantic_results
        .get(
            "metadatas",
            [[]]
        )[0]
    )

    semantic_distances = (
        semantic_results
        .get(
            "distances",
            [[]]
        )[0]
    )

    semantic_scores = {}

    for i, metadata in enumerate(
        semantic_metadatas
    ):

        filename = metadata.get(
            "filename",
            ""
        )

        if i < len(
            semantic_distances
        ):

            distance = (
                semantic_distances[i]
            )

            score = 1 / (
                1 + distance
            )

            semantic_scores[
                filename
            ] = score

    results = []

    for character in characters:

        filename = character.get(
            "filename",
            ""
        )

        keyword = keyword_score(
            query,
            character
        )

        semantic = semantic_scores.get(
            filename,
            0
        )

        final_score = (
            keyword * 0.9
            + semantic * 0.1
        )

        results.append({
            "name": character.get(
                "name",
                "Без имени"
            ),
            "filename": filename,
            "keyword_score": keyword,
            "semantic_score": semantic,
            "final_score": final_score,
            "character": character
        })

    results.sort(
        key=lambda item:
        item["final_score"],
        reverse=True
    )

    return results[:count]


def is_relation_query(query):
    """
    Проверяет, является ли запрос
    вопросом о связях персонажей.
    """

    query = normalize_text(
        query
    )

    relation_phrases = [
        "кто связан с",
        "кто знаком с",
        "кто родственник",
        "кто является родственником",
        "кто брат",
        "кто сестра",
        "кто отец",
        "кто мать",
        "кто друг",
        "кто друзья",
        "с кем связан",
        "с кем знаком",
        "с кем дружит"
    ]

    for phrase in relation_phrases:

        if phrase in query:
            return True

    return False

def extract_character_from_relation_query(
    query,
    characters
):
    """
    Пытается найти персонажа,
    о котором спрашивают.
    """

    query = normalize_text(
        query
    )

    for character in characters:

        name = normalize_text(
            character.get(
                "name",
                ""
            )
        )

        if name and name in query:
            return character

        aliases = character.get(
            "aliases",
            []
        )

        if not isinstance(
            aliases,
            list
        ):
            aliases = [aliases]

        for alias in aliases:

            alias = normalize_text(
                alias
            )

            if alias and alias in query:
                return character

    return None




def graph_relation_search(
    graph,
    character
):
    """
    Находит персонажей,
    связанных с указанным персонажем.
    """

    character_name = character.get(
        "name"
    )

    if not character_name:
        return []

    character_id = None
    

    for node, data in graph.nodes(
        data=True
    ):

        if data.get("type") != "персонаж":
            continue

        node_name = data.get(
            "name",
            ""
        )

        if normalize_text(
            node_name
        ) == normalize_text(
            character_name
        ):

            character_id = node
            break

    if character_id is None:
        return []
    

    relations = []

    for target in graph.successors(
        character_id
    ):

        data = graph.nodes[
            target
        ]

        if data.get("type") == "персонаж":

            relations.append({
                "name": data.get(
                    "name",
                    "Без имени"
                ),
                "relation": graph.get_edge_data(
                    character_id,
                    target
                )
            })

    for source in graph.predecessors(
        character_id
    ):

        data = graph.nodes[
            source
        ]

        if data.get("type") == "персонаж":

            already_exists = False

            for relation in relations:

                if (
                    relation["name"]
                    == data.get("name")
                ):
                    already_exists = True
                    break

            if not already_exists:

                relations.append({
                    "name": data.get(
                        "name",
                        "Без имени"
                    ),
                    "relation": graph.get_edge_data(
                        source,
                        character_id
                    )
                })

    return relations




def show_graph_results(
    character,
    relations
):
    print()
    print("=" * 60)
    print(
        "РЕЗУЛЬТАТ ПО ГРАФУ"
    )
    print("=" * 60)

    print()

    print(
        f"Персонаж: "
        f"{character.get('name', 'Без имени')}"
    )

    print()

    if not relations:

        print(
            "Связанные персонажи "
            "не найдены."
        )

        return

    print(
        "Связанные персонажи:"
    )

    for i, relation in enumerate(
        relations,
        start=1
    ):

        print(
            f"{i}. "
            f"{relation['name']}"
        )


def show_results(results):

    print()
    print("=" * 60)
    print(
        "РЕЗУЛЬТАТЫ ГИБРИДНОГО ПОИСКА"
    )
    print("=" * 60)

    if not results:

        print(
            "Ничего не найдено."
        )

        return

    for i, result in enumerate(
        results,
        start=1
    ):

        print()

        print(
            f"{i}. "
            f"{result['name']}"
        )

        print(
            f"   Итоговый балл: "
            f"{result['final_score']:.4f}"
        )

        print(
            f"   Совпадение слов: "
            f"{result['keyword_score']:.2f}"
        )

        print(
            f"   Семантический балл: "
            f"{result['semantic_score']:.4f}"
        )

def main():

    print("=" * 60)
    print(
        "ГИБРИДНЫЙ ПОИСК "
        "ПО БАЗЕ ЗНАНИЙ"
    )
    print("=" * 60)

    collection, characters = (
        create_database()
    )


    print()
    print(
        "Построение графа..."
    )

    graph = build_graph()

    print(
        f"Узлов в графе: "
        f"{graph.number_of_nodes()}"
    )

    print(
        f"Связей в графе: "
        f"{graph.number_of_edges()}"
    )


    while True:

        print()

        query = input(
            "Введите запрос "
            "(или 0 для выхода): "
        )


        if query == "0":

            print(
                "Поиск завершён."
            )

            break

        if not query.strip():

            print(
                "Запрос не должен "
                "быть пустым."
            )

            continue

        if is_relation_query(
            query
        ):

            character = (
                extract_character_from_relation_query(
                    query,
                    characters
                )
            )

            if character is None:

                print()
                print(
                    "Не удалось определить "
                    "персонажа из запроса."
                )

                continue

            relations = (
                graph_relation_search(
                    graph,
                    character
                )
            )

            show_graph_results(
                character,
                relations
            )

            continue


        results = hybrid_search(
            collection,
            characters,
            query,
            count=5
        )

        show_results(
            results
        )

if __name__ == "__main__":
    main()