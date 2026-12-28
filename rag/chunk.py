"""Turn exported Sanity documents into chunks ready for embedding.

Run with: uv run python -m rag.chunk
"""

import json
import re
from pathlib import Path

MAX_CHARS = 3500
MIN_CHARS = 200

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def clean_excerpt(excerpt):
    if not excerpt:
        return None
    text = re.sub(r"\s*…?\s*Read more\b.*\Z", "", excerpt, flags=re.DOTALL)
    text = re.sub(r"…\s*\Z", "", text).strip()
    return text if len(text) > 40 else None


def image_to_text(image):
    return " - ".join(filter(None, [image.get("alt"), image.get("caption")]))


def block_to_text(block):
    """Return a block's text, or None if it has nothing worth embedding."""
    match block["_type"]:
        case "block":
            text = block.get("text") or ""
            if not text.strip():
                return None
            style = block.get("style") or ""
            if style.startswith("h"):
                return "#" * int(style[1]) + " " + text
            return "- " + text if block.get("listItem") else text
        case "image":
            return image_to_text(block) or None
        case "gallery":
            images = map(image_to_text, block.get("images") or [])
            return "\n".join(filter(None, images)) or None
        case "dataTable":
            rows = block.get("rows") or []
            return "\n".join(" | ".join(c or "" for c in row or []) for row in rows) or None
        case "collapsible":
            return "\n".join(filter(None, [block.get("title"), block.get("text")])) or None
        case _:
            return None


def split_long(text, max_chars=MAX_CHARS):
    """Split text over max_chars after sentences or newlines, keeping the separators."""
    if len(text) <= max_chars:
        return [text]
    parts = []
    current = ""
    for piece in re.split(r"(?<=[.!?]\s)|(?<=\n)", text):
        if current and len(current) + len(piece) > max_chars:
            parts.append(current.strip())
            current = ""
        current += piece
    if current.strip():
        parts.append(current.strip())
    return parts


def block_to_lines(block):
    """One block becomes one or more lines. Links go on the first line only."""
    text = block_to_text(block)
    if not text:
        return []
    # Repeat a collapsible's title on each later part so it keeps its context.
    title = ""
    if block["_type"] == "collapsible" and block.get("title"):
        title = block["title"] + "\n"
    is_major_heading = block["_type"] == "block" and block.get("style") in ("h1", "h2")
    links = [link for link in block.get("links") or [] if link]
    return [
        {
            "text": title + part if i > 0 else part,
            "links": links if i == 0 else [],
            "is_major_heading": is_major_heading,
        }
        for i, part in enumerate(split_long(text, MAX_CHARS - len(title)))
    ]


def group_lines(lines):
    """Group lines into chunks, starting a new one at major headings or the size limit."""
    chunks = []
    current = []
    size = 0

    def flush():
        nonlocal current, size
        if current:
            chunks.append(
                {
                    "text": "\n\n".join(line["text"] for line in current),
                    "links": [link for line in current for link in line["links"]],
                }
            )
        current = []
        size = 0

    for line in lines:
        length = len(line["text"])
        if (line["is_major_heading"] and size > MIN_CHARS) or size + length > MAX_CHARS:
            flush()
        current.append(line)
        size += length + 2
    flush()

    # Fold very short chunks into the one before.
    merged = []
    for chunk in chunks:
        if merged and len(chunk["text"]) < MIN_CHARS:
            merged[-1]["text"] += "\n\n" + chunk["text"]
            merged[-1]["links"] += chunk["links"]
        else:
            merged.append(chunk)
    return merged


def chunk_document(doc):
    lines = [line for block in doc.get("blocks") or [] for line in block_to_lines(block)]
    chunks = group_lines(lines)

    authors = doc.get("authors") or []
    topics = doc.get("topics") or []
    header = [f"# {doc['title']}"]
    if authors:
        header.append(f"By {', '.join(authors)}")
    header.append(f"Published {doc['publishedAt'][:10]}")
    if topics:
        header.append(f"Topics: {', '.join(topics)}")
    base = "\n".join(header)
    excerpt = clean_excerpt(doc.get("excerpt"))

    result = []
    for i, chunk in enumerate(chunks):
        intro = f"{base}\n{excerpt}" if i == 0 and excerpt else base
        result.append(
            {
                "id": f"{doc['_id']}#{i}",
                "text": f"{intro}\n\n---\n\n{chunk['text']}",
                "metadata": {
                    "documentId": doc["_id"],
                    "type": doc["_type"],
                    "title": doc["title"],
                    "url": doc["url"],
                    "publishedAt": doc["publishedAt"],
                    "authors": authors,
                    "topics": topics,
                    "links": list(dict.fromkeys(chunk["links"])),
                    "chunkIndex": i,
                    "chunkCount": len(chunks),
                },
            }
        )
    return result


def main():
    docs = json.loads((DATA_DIR / "chunks-input.json").read_text(encoding="utf-8"))
    chunks = [chunk for doc in docs for chunk in chunk_document(doc)]
    (DATA_DIR / "chunks.json").write_text(
        json.dumps(chunks, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    sizes = [len(chunk["text"]) for chunk in chunks]
    print(f"{len(docs)} documents -> {len(chunks)} chunks")
    if sizes:
        print(f"chars: min {min(sizes)}, max {max(sizes)}, avg {round(sum(sizes) / len(sizes))}")


if __name__ == "__main__":
    main()
