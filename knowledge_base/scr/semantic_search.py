import os

import chromadb
from sentence_transformers import SentenceTransformer

from parser import load_characters_from_markdown

BASE_DIR = os.path.dirname(
    os.path.dirname(
        os.path.abspath(__file__)
    )
)


CHROMA_DIR = os.path.join(
    BASE_DIR,
    "chroma_db"
)

MODEL_NAME = "paraphrase-multilingual-MiniLM-L12-v2"

model = SentenceTransformer(MODEL_NAME)


def create_text(character):
    """
    Собирает информацию о персонаже
    в один текст для семантического поиска.
    """

    text = []

    text.append(
        f"Имя персонажа: "
        f"{character.get('name', '')}"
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

    # Добавляем основной текст Markdown-файла
    text.append(
        character.get("body", "")
    )

    return "\n".join(text)


def create_database():
    """
    Загружает персонажей,
    создаёт embeddings
    и сохраняет их в ChromaDB.
    """

    characters = load_characters_from_markdown()

    print()
    print(
        f"Загружено персонажей: "
        f"{len(characters)}"
    )

    client = chromadb.PersistentClient(
        path=CHROMA_DIR
    )

    collection = client.get_or_create_collection(
        name="characters_multilingual"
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
            "Ошибка: персонажи "
            "не были загружены."
        )

        return collection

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

    return collection


def search_characters(
    collection,
    query,
    count=5
):
    """
    Выполняет семантический поиск.
    """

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


def show_results(results):
    """
    Показывает результаты поиска.
    """

    print()
    print("=" * 60)
    print("РЕЗУЛЬТАТЫ СЕМАНТИЧЕСКОГО ПОИСКА")
    print("=" * 60)

    metadatas = results.get(
        "metadatas",
        [[]]
    )[0]

    distances = results.get(
        "distances",
        [[]]
    )[0]

    if not metadatas:

        print()
        print("Ничего не найдено.")

        return

    for i, metadata in enumerate(metadatas):

        name = metadata.get(
            "name",
            "Без имени"
        )

        print()
        print(
            f"{i + 1}. {name}"
        )

        if i < len(distances):

            print(
                f"Расстояние: "
                f"{distances[i]:.4f}"
            )


def main():
    """
    Основная функция программы.
    """

    print("=" * 60)
    print(
        "СЕМАНТИЧЕСКИЙ ПОИСК "
        "ПО БАЗЕ ЗНАНИЙ"
    )
    print("=" * 60)

    collection = create_database()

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

        results = search_characters(
            collection,
            query,
            count=5
        )

        show_results(results)


if __name__ == "__main__":
    main()