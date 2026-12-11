from pathlib import Path
import re
import yaml


DOCUMENTS_DIR = Path("data/documents")


def parse_markdown_file(file_path: Path) -> dict:
    """Read a Markdown document and extract its front matter."""

    content = file_path.read_text(encoding="utf-8")

    if not content.startswith("---"):
        raise ValueError(f"Missing YAML front matter: {file_path.name}")

    match = re.match(
        r"\A---\s*\n(.*?)\n---\s*\n?(.*)\Z",
        content,
        re.DOTALL,
    )

    if not match:
        raise ValueError(f"Invalid YAML front matter: {file_path.name}")

    metadata = yaml.safe_load(match.group(1)) or {}
    body = match.group(2)

    required_fields = ["title", "doc_id", "team", "date", "version"]

    missing = [
        field for field in required_fields
        if field not in metadata
    ]

    if missing:
        raise ValueError(
            f"{file_path.name} is missing metadata: {missing}"
        )

    return {
        "metadata": metadata,
        "body": body,
        "filename": file_path.name,
    }


def split_into_sections(body: str) -> list:
    """Split Markdown into content-bearing sections with heading hierarchy."""

    lines = body.splitlines()
    sections = []

    heading_stack = []
    current_lines = []

    def save_section():
        nonlocal current_lines

        content = "\n".join(current_lines).strip()

        # Ignore empty sections that contain only a heading.
        if content:
            sections.append({
                "section": (
                    heading_stack[-1]
                    if heading_stack
                    else "Introduction"
                ),
                "parent_section": " > ".join(heading_stack[:-1]),
                "section_path": " > ".join(heading_stack),
                "content": content,
            })

        current_lines = []

    for line in lines:
        heading_match = re.match(r"^(#{1,6})\s+(.+)$", line)

        if heading_match:
            save_section()

            level = len(heading_match.group(1))
            heading = heading_match.group(2).strip()

            heading_stack[:] = heading_stack[:level - 1]
            heading_stack.append(heading)
        else:
            current_lines.append(line)

    save_section()

    return sections


def load_documents() -> list:
    """Load all Markdown documents and their sections."""

    documents = []

    for file_path in sorted(DOCUMENTS_DIR.rglob("*.md")):
        parsed = parse_markdown_file(file_path)
        sections = split_into_sections(parsed["body"])

        for section in sections:
            documents.append({
                **parsed["metadata"],
                "filename": parsed["filename"],
                **section,
            })

    return documents


if __name__ == "__main__":
    documents = load_documents()

    print(f"Total sections loaded: {len(documents)}")

    for document in documents[:5]:
        print("\n-------------------------")
        print("Document:", document["title"])
        print("Team:", document["team"])
        print("Section:", document["section"])
        print("Parent:", document["parent_section"])
        print("Content:", document["content"][:150])
