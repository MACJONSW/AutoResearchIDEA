"""PDF document parser using basic text extraction.

Docling integration can be added later for more advanced parsing.
For now, we use a simple approach that extracts text and basic metadata.
"""

import logging
import re

logger = logging.getLogger(__name__)


class DocumentParser:
    """Parses PDF documents into structured content."""

    async def parse(self, file_path: str) -> dict:
        """Parse a PDF file and return structured content.

        Returns:
            dict with keys: full_text, sections, metadata, figures
        """
        try:
            text = await self._extract_text(file_path)
            sections = self._split_sections(text)
            metadata = self._extract_metadata(text, sections)

            return {
                "full_text": text,
                "sections": sections,
                "metadata": metadata,
                "figures": [],
            }
        except Exception as e:
            logger.error(f"Failed to parse {file_path}: {e}")
            raise

    async def _extract_text(self, file_path: str) -> str:
        """Extract text from PDF. Uses PyMuPDF if available, falls back to basic."""
        try:
            import fitz  # PyMuPDF

            doc = fitz.open(file_path)
            text_parts = []
            for page in doc:
                text_parts.append(page.get_text())
            doc.close()
            return "\n".join(text_parts)
        except ImportError:
            logger.warning("PyMuPDF not installed. Install with: pip install pymupdf")
            return f"[PDF text extraction requires PyMuPDF. File: {file_path}]"

    def _split_sections(self, text: str) -> list[dict]:
        """Split text into sections based on common paper headings."""
        section_patterns = [
            r"(?i)^#{0,3}\s*(abstract)\s*$",
            r"(?i)^#{0,3}\s*(\d+\.?\s*introduction)\s*$",
            r"(?i)^#{0,3}\s*(\d+\.?\s*related\s+work)\s*$",
            r"(?i)^#{0,3}\s*(\d+\.?\s*method(?:ology|s)?)\s*$",
            r"(?i)^#{0,3}\s*(\d+\.?\s*experiment(?:s|al)?(?:\s+(?:results|setup))?)\s*$",
            r"(?i)^#{0,3}\s*(\d+\.?\s*results?(?:\s+and\s+discussion)?)\s*$",
            r"(?i)^#{0,3}\s*(\d+\.?\s*discussion)\s*$",
            r"(?i)^#{0,3}\s*(\d+\.?\s*conclusion(?:s)?)\s*$",
            r"(?i)^#{0,3}\s*(\d+\.?\s*limitation(?:s)?)\s*$",
            r"(?i)^#{0,3}\s*(references|bibliography)\s*$",
        ]

        lines = text.split("\n")
        sections = []
        current_section = {"title": "preamble", "content": ""}

        for line in lines:
            matched = False
            for pattern in section_patterns:
                if re.match(pattern, line.strip()):
                    if current_section["content"].strip():
                        sections.append(current_section)
                    current_section = {"title": line.strip(), "content": ""}
                    matched = True
                    break
            if not matched:
                current_section["content"] += line + "\n"

        if current_section["content"].strip():
            sections.append(current_section)

        return sections

    def _extract_metadata(self, text: str, sections: list[dict]) -> dict:
        """Extract basic metadata from paper text."""
        lines = text.strip().split("\n")
        title = lines[0] if lines else "Untitled"

        abstract = ""
        for section in sections:
            if "abstract" in section["title"].lower():
                abstract = section["content"].strip()[:2000]
                break

        return {
            "title": title,
            "abstract": abstract,
        }


doc_parser = DocumentParser()
