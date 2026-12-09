import os
import networkx as nx
import matplotlib.pyplot as plt

from parser import load_characters_from_markdown


BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


GRAPH_IMAGE = os.path.join(BASE_DIR, "graph_full.png")
GRAPHML_FILE = os.path.join(BASE_DIR, "graph_full.graphml")


def as_list(value):
    """
    Превращает значение в список.
    """

    if value is None:
        return []

    if isinstance(value, list):
        return value

    return [value]


def add_entity(graph, entity_id, name, entity_type):
    """
    Добавляет сущность в граф.
    """

    graph.add_node(
        entity_id,
        name=str(name),
        type=entity_type
    )


def add_relation(graph, source, target, relation):
    """
    Добавляет связь между двумя сущностями.
    """

    if source != target:
        graph.add_edge(
            source,
            target,
            relation=relation
        )


def build_graph():


    graph = nx.MultiDiGraph()


    characters = load_characters_from_markdown()

    print(f"Получено персонажей: {len(characters)}")



    character_ids = {}

    for character in characters:

        character_name = character.get("name")

        if not character_name:
            print("Пропущен персонаж без имени")
            continue

        character_id = f"character:{character.get('id', character_name)}"


        character_ids[character_name] = character_id

        add_entity(
            graph,
            character_id,
            character_name,
            "персонаж"
        )


    for character in characters:

        character_name = character.get("name")

        if not character_name:
            continue

        character_id = character_ids.get(character_name)

        if not character_id:
            continue



        for work in as_list(character.get("work")):

            if not work:
                continue

            work_id = f"work:{work}"

            add_entity(
                graph,
                work_id,
                work,
                "произведение"
            )

            add_relation(
                graph,
                character_id,
                work_id,
                "появляется_в"
            )

        for faction in as_list(character.get("faction")):

            if not faction:
                continue

            faction_id = f"faction:{faction}"

            add_entity(
                graph,
                faction_id,
                faction,
                "фракция"
            )

            add_relation(
                graph,
                character_id,
                faction_id,
                "состоит_в"
            )


        for location in as_list(character.get("location")):

            if not location:
                continue

            location_id = f"location:{location}"

            add_entity(
                graph,
                location_id,
                location,
                "локация"
            )

            add_relation(
                graph,
                character_id,
                location_id,
                "находится_в"
            )



        for ability in as_list(character.get("abilities")):

            if not ability:
                continue

            ability_id = f"ability:{ability}"

            add_entity(
                graph,
                ability_id,
                ability,
                "способность"
            )

            add_relation(
                graph,
                character_id,
                ability_id,
                "обладает"
            )



        for weapon in as_list(character.get("weapons")):

            if not weapon:
                continue

            weapon_id = f"weapon:{weapon}"

            add_entity(
                graph,
                weapon_id,
                weapon,
                "оружие"
            )

            add_relation(
                graph,
                character_id,
                weapon_id,
                "использует"
            )


        for relative in as_list(character.get("relatives")):

            if not relative:
                continue


            if relative in character_ids:

                relative_id = character_ids[relative]

            else:

                relative_id = f"external_character:{relative}"

                add_entity(
                    graph,
                    relative_id,
                    relative,
                    "персонаж"
                )

            add_relation(
                graph,
                character_id,
                relative_id,
                "родственник"
            )


        for familiar in as_list(character.get("familiar")):

            if not familiar:
                continue

            if familiar in character_ids:

                familiar_id = character_ids[familiar]

            else:

                familiar_id = f"external_character:{familiar}"

                add_entity(
                    graph,
                    familiar_id,
                    familiar,
                    "персонаж"
                )

            add_relation(
                graph,
                character_id,
                familiar_id,
                "связан_с"
            )



        for associate in as_list(character.get("associates")):

            if not associate:
                continue

            if associate in character_ids:

                associate_id = character_ids[associate]

            else:

                associate_id = f"external_character:{associate}"

                add_entity(
                    graph,
                    associate_id,
                    associate,
                    "персонаж"
                )

            add_relation(
                graph,
                character_id,
                associate_id,
                "связан_с"
            )

    return graph


def draw_graph(graph):

    """
    Создаёт изображение графа.
    """

    characters = [
        node
        for node, data in graph.nodes(data=True)
        if data.get("type") == "персонаж"
    ]


    works = [
        node
        for node, data in graph.nodes(data=True)
        if data.get("type") == "произведение"
    ]


    factions = [
        node
        for node, data in graph.nodes(data=True)
        if data.get("type") == "фракция"
    ]

    # Локации
    locations = [
        node
        for node, data in graph.nodes(data=True)
        if data.get("type") == "локация"
    ]

    abilities = [
        node
        for node, data in graph.nodes(data=True)
        if data.get("type") == "способность"
    ]

    weapons = [
        node
        for node, data in graph.nodes(data=True)
        if data.get("type") == "оружие"
    ]


    pos = nx.spring_layout(
        graph,
        seed=42,
        k=1.0,
        iterations=150
    )

    plt.figure(figsize=(32, 24))


    nx.draw_networkx_nodes(
        graph,
        pos,
        nodelist=characters,
        node_size=900,
        node_shape="o"
    )


    nx.draw_networkx_nodes(
        graph,
        pos,
        nodelist=works,
        node_size=1100,
        node_shape="s"
    )


    nx.draw_networkx_nodes(
        graph,
        pos,
        nodelist=factions,
        node_size=850,
        node_shape="D"
    )


    nx.draw_networkx_nodes(
        graph,
        pos,
        nodelist=locations,
        node_size=700,
        node_shape="^"
    )


    nx.draw_networkx_nodes(
        graph,
        pos,
        nodelist=abilities,
        node_size=450,
        node_shape="."
    )


    nx.draw_networkx_nodes(
        graph,
        pos,
        nodelist=weapons,
        node_size=450,
        node_shape="P"
    )

    nx.draw_networkx_edges(
        graph,
        pos,
        arrows=True,
        arrowsize=10,
        alpha=0.25,
        width=0.8
    )


    labels = {}

    for node in graph.nodes:

        node_type = graph.nodes[node].get("type")

        if node_type in {
            "персонаж",
            "произведение",
            "фракция"
        }:

            labels[node] = graph.nodes[node].get("name")

    nx.draw_networkx_labels(
        graph,
        pos,
        labels=labels,
        font_size=7
    )

    plt.title(
        "Интеллектуальная база знаний: граф персонажей",
        fontsize=20
    )

    plt.axis("off")
    plt.tight_layout()


    plt.savefig(
        GRAPH_IMAGE,
        dpi=200,
        bbox_inches="tight"
    )

    plt.close()


def main():


    graph = build_graph()

    # Выводим статистику
    print(f"Узлов: {graph.number_of_nodes()}")
    print(f"Связей: {graph.number_of_edges()}")


    nx.write_graphml(
        graph,
        GRAPHML_FILE
    )

    draw_graph(graph)

    print()
    print("Граф построен.")
    print(f"Изображение: {GRAPH_IMAGE}")
    print(f"GraphML: {GRAPHML_FILE}")


if __name__ == "__main__":
    main()
