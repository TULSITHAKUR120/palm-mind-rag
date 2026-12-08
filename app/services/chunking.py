
def fixed_size_chunk(
    text: str,
    chunk_size: int = 500,
    overlap: int = 50
) -> list[str]:
    """Split text into fixed-size chunks with overlap."""

    if chunk_size <= 0:
        raise ValueError("Chunk size must be positive.")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("Overlap must be smaller than chunk size.")

    chunks = []
    step = chunk_size - overlap

    for start in range(0, len(text), step):
        chunk = text[start:start + chunk_size]

        if chunk.strip():
            chunks.append(chunk)

    return chunks


def recursive_chunk(
    text: str,
    chunk_size: int = 500
) -> list[str]:
    """Split text using natural separators while preserving content."""

    if chunk_size <= 0:
        raise ValueError("Chunk size must be positive.")

    separators = ["\n\n", "\n", ". ", " "]

    def split_recursively(
        content: str,
        remaining_separators: list[str]
    ) -> list[str]:

        if len(content) <= chunk_size:
            return [content] if content.strip() else []

        for index, separator in enumerate(remaining_separators):

            if separator not in content:
                continue

            parts = content.split(separator)

            parts = [
                part + separator for part in parts[:-1]
            ] + [parts[-1]]

            chunks = []
            current = ""

            for part in parts:

                if len(part) > chunk_size:
                    if current:
                        chunks.append(current)
                        current = ""

                    chunks.extend(
                        split_recursively(
                            part,
                            remaining_separators[index + 1:]
                        )
                    )

                elif len(current) + len(part) <= chunk_size:
                    current += part

                else:
                    if current:
                        chunks.append(current)

                    current = part

            if current:
                chunks.append(current)

            return chunks

        return [
            content[i:i + chunk_size]
            for i in range(0, len(content), chunk_size)
            if content[i:i + chunk_size].strip()
        ]

    return split_recursively(text, separators)
