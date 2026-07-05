import re
from dataclasses import dataclass
from pathlib import Path

WORDS_PER_CHUNK = 350
OVERLAP_WORDS = 50
SUPPORTED_SUFFIXES = {".md", ".txt", ".pdf"}
_HEADING_RE = re.compile(r"^#{1,6}\s+(.*)$")


@dataclass
class Chunk:
    text: str
    source: str
    section: str

    @property
    def label(self) -> str:
        return f"{self.source} › {self.section}" if self.section else self.source


def load_document(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix in (".md", ".txt"):
        return path.read_text(encoding="utf-8")
    if suffix == ".pdf":
        import fitz

        with fitz.open(path) as doc:
            return "\n\n".join(page.get_text() for page in doc)
    raise ValueError(f"unsupported file type: {suffix}")


def _split_into_sections(text: str) -> list[tuple[str, str]]:
    sections: list[tuple[str, str]] = []
    heading, buffer = "", []
    for line in text.splitlines():
        m = _HEADING_RE.match(line)
        if m:
            if buffer:
                sections.append((heading, "\n".join(buffer).strip()))
                buffer = []
            heading = m.group(1).strip()
        else:
            buffer.append(line)
    if buffer:
        sections.append((heading, "\n".join(buffer).strip()))
    return [(h, b) for h, b in sections if b]


def _window(words: list[str]) -> list[str]:
    if len(words) <= WORDS_PER_CHUNK:
        return [" ".join(words)]
    step = WORDS_PER_CHUNK - OVERLAP_WORDS
    return [" ".join(words[i : i + WORDS_PER_CHUNK]) for i in range(0, len(words), step)]


def chunk_document(text: str, source: str) -> list[Chunk]:
    chunks: list[Chunk] = []
    for heading, body in _split_into_sections(text):
        for piece in _window(body.split()):
            if piece.strip():
                chunks.append(Chunk(text=piece.strip(), source=source, section=heading))
    return chunks


def chunk_paths(paths: list[Path]) -> list[Chunk]:
    out: list[Chunk] = []
    for path in paths:
        if path.suffix.lower() in SUPPORTED_SUFFIXES:
            out.extend(chunk_document(load_document(path), path.name))
    return out
