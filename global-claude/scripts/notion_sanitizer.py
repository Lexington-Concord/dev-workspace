#!/usr/bin/env python3
"""Sanitize markdown content for Notion API compatibility."""


def sanitize_for_notion(blocks: list[dict]) -> list[dict]:
    """Sanitize blocks for Notion API.

    Notion's API has issues with:
    - Unicode box-drawing characters (├─└│┌┐▼┬┴┤┼╔╗╚╝║═╠╣╦╩╬)
    - Invalid code block languages
    - Some other special characters

    Args:
        blocks: List of Notion block objects

    Returns:
        Sanitized blocks with safe ASCII alternatives
    """
    # Language mappings for Notion
    language_map = {
        "text": "plain text",
        "plaintext": "plain text",
        "txt": "plain text",
        "ini": "toml",  # Notion doesn't have INI, use TOML
        "conf": "plain text",
        "config": "plain text",
        "yml": "yaml",
    }
    # Box-drawing character mappings
    box_chars = {
        "├": "|--",
        "─": "-",
        "└": "`--",
        "│": "|",
        "┌": ".",
        "┐": ".",
        "┘": "'",
        "┴": "+",
        "┤": "+",
        "┬": "+",
        "┼": "+",
        "▼": "v",
        "▲": "^",
        "►": ">",
        "◄": "<",
        # Double-line box chars
        "╔": ".",
        "╗": ".",
        "╚": "`",
        "╝": "'",
        "║": "|",
        "═": "=",
        "╠": "|",
        "╣": "|",
        "╦": "+",
        "╩": "+",
        "╬": "+",
    }

    def sanitize_text(text: str) -> str:
        """Replace box-drawing chars with ASCII."""
        for unicode_char, ascii_char in box_chars.items():
            text = text.replace(unicode_char, ascii_char)
        return text

    def sanitize_rich_text(rich_text_array: list) -> list:
        """Sanitize rich text content."""
        for item in rich_text_array:
            if "text" in item and "content" in item["text"]:
                item["text"]["content"] = sanitize_text(item["text"]["content"])
        return rich_text_array

    # Process each block
    sanitized = []
    for block in blocks:
        block_copy = block.copy()
        block_type = block["type"]

        # Sanitize based on block type
        if block_type in ["paragraph", "heading_1", "heading_2", "heading_3"]:
            if "rich_text" in block[block_type]:
                block_copy[block_type]["rich_text"] = sanitize_rich_text(
                    block[block_type]["rich_text"]
                )
        elif block_type == "code":
            if "rich_text" in block["code"]:
                block_copy["code"]["rich_text"] = sanitize_rich_text(
                    block["code"]["rich_text"]
                )
            # Fix language
            if "language" in block["code"]:
                lang = block["code"]["language"]
                block_copy["code"]["language"] = language_map.get(lang, lang)
        elif block_type in ["bulleted_list_item", "numbered_list_item", "to_do"]:
            if "rich_text" in block[block_type]:
                block_copy[block_type]["rich_text"] = sanitize_rich_text(
                    block[block_type]["rich_text"]
                )

        sanitized.append(block_copy)

    return sanitized


if __name__ == "__main__":
    # Test
    test_blocks = [
        {
            "type": "code",
            "code": {
                "rich_text": [
                    {
                        "type": "text",
                        "text": {"content": "├── folder\n│   └── file.txt"},
                    }
                ],
                "language": "bash",
            },
        }
    ]

    sanitized = sanitize_for_notion(test_blocks)
    print(sanitized[0]["code"]["rich_text"][0]["text"]["content"])
    # Should output: |-- folder
    #                |   `-- file.txt
