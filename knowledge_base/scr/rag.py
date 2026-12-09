import os

from openai import OpenAI

from search import (
    create_database,
    hybrid_search,
    is_relation_query,
    extract_character_from_relation_query,
    graph_relation_search
)

from graph import build_graph


MODEL_NAME = "openrouter/free"

BASE_DIR = os.path.dirname(
    os.path.dirname(
        os.path.abspath(__file__)
    )
)

KEY_FILE = os.path.join(
    BASE_DIR,
    "key.env"
)


try:

    with open(
        KEY_FILE,
        "r",
        encoding="utf-8"
    ) as file:

        line = file.read().strip()


except FileNotFoundError:

    print("Ошибка: файл key.env не найден.")

    print(
        f"Ожидаемый путь: {KEY_FILE}"
    )

    exit()



if "=" not in line:

    print(
        "Ошибка: неправильный формат файла key.env."
    )

    print(
        "Нужно записать:"
    )

    print(
        "OPENROUTER_API_KEY=ваш_ключ"
    )

    exit()



API_KEY = line.split(
    "=",
    1
)[1].strip()


if not API_KEY:

    print(
        "Ошибка: API-ключ в key.env пустой."
    )

    exit()


print("API-ключ загружен.")



client = OpenAI(
    api_key=API_KEY,
    base_url="https://openrouter.ai/api/v1"
)



def create_character_context(character):

    lines = []

    fields = [
        ("Имя", "name"),
        ("Произведение", "work"),
        ("Пол", "gender"),
        ("Возраст", "age"),
        ("Раса", "race"),
        ("Роль", "role"),
        ("Происхождение", "origin"),
        ("Статус", "status"),
        ("Способности", "abilities"),
        ("Оружие", "weapons"),
        ("Фракции", "faction"),
        ("Локации", "location"),
        ("Родственники", "relatives"),
        ("Знакомые", "familiar"),
        ("Связанные персонажи", "associates")
    ]


    for title, field in fields:

        value = character.get(
            field,
            ""
        )

        if value:

            lines.append(
                f"{title}: {value}"
            )


    body = character.get(
        "body",
        ""
    )

    if body:

        lines.append("")

        lines.append(
            "Описание:"
        )

        lines.append(
            body
        )


    return "\n".join(lines)

def get_context(
    collection,
    characters,
    graph,
    query
):


    

    if is_relation_query(query):

        character = extract_character_from_relation_query(
            query,
            characters
        )


        if character is None:

            return (
                "Персонаж из запроса "
                "не найден в базе знаний."
            )


        relations = graph_relation_search(
            graph,
            character
        )


        if not relations:

            return (
                f"Персонаж "
                f"{character.get('name', '')} найден, "
                f"но связанные персонажи не найдены."
            )


        context = []

        context.append(
            f"Персонаж: "
            f"{character.get('name', '')}"
        )

        context.append(
            "Связанные персонажи:"
        )


        for relation in relations:

            context.append(
                f"- {relation['name']}"
            )


        return "\n".join(context)


    results = hybrid_search(
        collection,
        characters,
        query,
        count=5
    )


    if not results:

        return (
            "В базе знаний "
            "ничего не найдено."
        )


    context = []


    for result in results:

        character = result["character"]


        context.append(
            "================================"
        )


        context.append(
            create_character_context(
                character
            )
        )


    return "\n".join(context)




def create_prompt(
    query,
    context
):

    prompt = f"""
Ты — обычный дружелюбный помощник,
который отвечает на вопросы о персонажах
видеоигр и аниме.

Тебе предоставлена информация,
на основе которой нужно ответить
на вопрос пользователя.

Главные правила:

1. Отвечай естественно, как человек
в обычном разговоре.

2. Не говори пользователю о том,
что ты используешь базу знаний,
контекст, RAG, поиск или документы.

3. Не используй Markdown-разметку.
Не используй символы **, ##, ``` и подобные
элементы оформления.

4. Не начинай ответ с фраз вроде:
"Согласно базе знаний..."
"В предоставленном контексте..."
"По данным базы..."
Просто сразу отвечай на вопрос.

5. Не повторяй вопрос пользователя.

6. Используй только информацию,
которая есть в предоставленном контексте.

7. Не придумывай отсутствующие факты.

8. Если нужной информации нет,
просто скажи:
"У меня нет информации об этом."

9. Отвечай на русском языке.

10. Не делай ответы слишком официальными.
Формулируй их естественно и понятно.

11. Если вопрос простой,
дай короткий прямой ответ.

12. Если вопрос требует объяснения,
дай несколько предложений.

Информация, которой можно пользоваться:

--------------------------------
{context}
--------------------------------

Вопрос пользователя:

{query}

Ответь естественно и непосредственно:
"""

    return prompt

def ask_model(
    query,
    context
):

    prompt = create_prompt(
        query,
        context
    )


    response = client.chat.completions.create(

        model=MODEL_NAME,

        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ],

        temperature=0.7
    )


    return response.choices[0].message.content


def main():

    print("=" * 60)

    print(
        "RAG — ИНТЕЛЛЕКТУАЛЬНАЯ БАЗА ЗНАНИЙ"
    )

    print("=" * 60)


    collection, characters = create_database()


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
            "Введите вопрос "
            "(или 0 для выхода): "
        )


        if query == "0":

            print(
                "Работа завершена."
            )

            break

        

        if not query.strip():

            print(
                "Вопрос не должен быть пустым."
            )

            continue


        print()

        print(
            "Поиск информации..."
        )

        

        context = get_context(
            collection,
            characters,
            graph,
            query
        )


        print(
            "Информация найдена."
        )
        

        print(
            "Формирование ответа..."
        )


        try:

            answer = ask_model(
                query,
                context
            )


            print()

            print(
                "=" * 60
            )

            print(
                "ОТВЕТ"
            )

            print(
                "=" * 60
            )

            print()

            print(answer)


        except Exception as error:

            print()

            print(
                "Ошибка при обращении "
                "к OpenRouter:"
            )

            print(error)



if __name__ == "__main__":

    main()