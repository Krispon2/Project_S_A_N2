import frontmatter
import os


def load_characters_from_markdown(folder_path=None):
    if folder_path is None:
        project_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        folder_path = os.path.join(project_dir, "characters")

    characters = []
    
    for filename in sorted(os.listdir(folder_path)):
        if filename.endswith(".md"):
            filepath = os.path.join(folder_path, filename)

            with open(filepath, "r", encoding="utf-8") as f:
                post = frontmatter.load(f)

            character = dict(post.metadata)
            character["body"] = post.content
            character["filename"] = filename

            characters.append(character)

    return characters


if __name__ == "__main__":
    characters = load_characters_from_markdown()

    print(f"Загружено персонажей: {len(characters)}")
    print()

    for character in characters:
        print(
            f"{character.get('name', 'Без имени')} "
            f"— {character.get('filename', 'без файла')}"
        )
