"""
Parse DoclingDocument JSON format and extract structured content with metadata
"""
import json
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from pathlib import Path


@dataclass
class TextChunk:
    """Represents a text chunk with metadata"""
    text: str
    page_no: int
    section: Optional[str]
    label: str  # e.g., "text", "section_header", "paragraph"
    level: Optional[int]  # section level if header
    bbox: Optional[Dict[str, float]]
    chunk_id: str
    parent_ref: Optional[str]


@dataclass
class TableMetadata:
    """Represents table metadata"""
    table_id: str
    page_no: int
    section: Optional[str]
    bbox: Optional[Dict[str, float]]
    num_rows: int
    num_cols: int
    headers: List[str]
    caption: Optional[str]


class DoclingDocumentParser:
    """Parser for DoclingDocument JSON format"""

    def __init__(self, json_path: str):
        self.json_path = Path(json_path)
        with open(json_path, 'r', encoding='utf-8') as f:
            self.doc = json.load(f)

        self.texts = self.doc.get('texts', [])
        self.tables = self.doc.get('tables', [])
        self.groups = self.doc.get('groups', [])
        self.pages = self.doc.get('pages', [])

        # Build reference map for quick lookup
        self.ref_map = self._build_ref_map()

        # Track current section hierarchy
        self.section_stack = []

    def _build_ref_map(self) -> Dict[str, Any]:
        """Build a map of references to objects"""
        ref_map = {}

        for text in self.texts:
            ref_map[text['self_ref']] = text

        for table in self.tables:
            ref_map[table['self_ref']] = table

        for group in self.groups:
            ref_map[group['self_ref']] = group

        return ref_map

    def _get_page_no(self, item: Dict) -> int:
        """Extract page number from provenance"""
        prov = item.get('prov', [])
        if prov:
            return prov[0].get('page_no', 1)
        return 1

    def _get_bbox(self, item: Dict) -> Optional[Dict[str, float]]:
        """Extract bounding box from provenance"""
        prov = item.get('prov', [])
        if prov:
            return prov[0].get('bbox')
        return None

    def _update_section_context(self, text_item: Dict):
        """Update section hierarchy based on headers"""
        if text_item.get('label') == 'section_header':
            level = text_item.get('level', 1)
            section_name = text_item.get('text', '').strip()

            # Pop sections at same or higher level
            while self.section_stack and self.section_stack[-1][0] >= level:
                self.section_stack.pop()

            # Add new section
            self.section_stack.append((level, section_name))

    def _get_current_section(self) -> Optional[str]:
        """Get current section path"""
        if not self.section_stack:
            return None
        return " > ".join([sec[1] for sec in self.section_stack])

    def extract_text_chunks(self) -> List[TextChunk]:
        """Extract all text chunks with metadata"""
        chunks = []

        for idx, text_item in enumerate(self.texts):
            # Update section context
            self._update_section_context(text_item)

            text_content = text_item.get('text', '').strip()
            if not text_content:
                continue

            chunk = TextChunk(
                text=text_content,
                page_no=self._get_page_no(text_item),
                section=self._get_current_section(),
                label=text_item.get('label', 'text'),
                level=text_item.get('level'),
                bbox=self._get_bbox(text_item),
                chunk_id=f"text_{idx}",
                parent_ref=text_item.get('parent', {}).get('$ref')
            )
            chunks.append(chunk)

        return chunks

    def extract_table_metadata(self) -> List[TableMetadata]:
        """Extract table metadata"""
        table_list = []

        for idx, table_item in enumerate(self.tables):
            # Extract table data
            data = table_item.get('data', {})
            num_rows = data.get('num_rows', 0)
            num_cols = data.get('num_cols', 0)

            # Extract headers
            grid = data.get('grid', [])
            headers = []
            if grid and len(grid) > 0:
                header_row = grid[0]
                for cell in header_row:
                    if cell and 'text' in cell:
                        headers.append(cell['text'])

            table_meta = TableMetadata(
                table_id=f"table_{idx}",
                page_no=self._get_page_no(table_item),
                section=None,  # Will need to infer from context
                bbox=self._get_bbox(table_item),
                num_rows=num_rows,
                num_cols=num_cols,
                headers=headers,
                caption=None  # Extract from nearby text if available
            )
            table_list.append(table_meta)

        return table_list

    def create_enriched_chunks(self) -> List[Dict[str, Any]]:
        """Create enriched text chunks suitable for RAG ingestion"""
        text_chunks = self.extract_text_chunks()
        enriched = []

        for chunk in text_chunks:
            # Create enriched text with metadata
            metadata_text = f"[Page {chunk.page_no}]"
            if chunk.section:
                metadata_text += f" [Section: {chunk.section}]"
            if chunk.label == "section_header":
                metadata_text += f" [HEADER Level {chunk.level}]"

            enriched_text = f"{metadata_text}\n{chunk.text}"

            enriched_chunk = {
                "text": enriched_text,
                "original_text": chunk.text,
                "metadata": {
                    "chunk_id": chunk.chunk_id,
                    "page_no": chunk.page_no,
                    "section": chunk.section,
                    "label": chunk.label,
                    "level": chunk.level,
                    "bbox": chunk.bbox
                }
            }
            enriched.append(enriched_chunk)

        return enriched


def parse_document(json_path: str) -> DoclingDocumentParser:
    """Convenience function to parse document"""
    return DoclingDocumentParser(json_path)


if __name__ == "__main__":
    # Test the parser
    import sys

    if len(sys.argv) > 1:
        json_file = sys.argv[1]
    else:
        json_file = "../context/data/10.json"

    parser = parse_document(json_file)

    print(f"Document: {parser.doc.get('name')}")
    print(f"Total pages: {len(parser.pages)}")
    print(f"Total texts: {len(parser.texts)}")
    print(f"Total tables: {len(parser.tables)}")
    print()

    # Extract chunks
    chunks = parser.extract_text_chunks()
    print(f"Extracted {len(chunks)} text chunks")
    print("\nSample chunks:")
    for i, chunk in enumerate(chunks[:5]):
        print(f"\n{i+1}. [Page {chunk.page_no}] [{chunk.label}] {chunk.section or 'No section'}")
        print(f"   {chunk.text[:100]}...")

    # Extract tables
    tables = parser.extract_table_metadata()
    print(f"\n\nExtracted {len(tables)} tables")
    print("\nSample tables:")
    for i, table in enumerate(tables[:3]):
        print(f"\n{i+1}. Table {table.table_id} on page {table.page_no}")
        print(f"   Size: {table.num_rows} rows x {table.num_cols} cols")
        print(f"   Headers: {table.headers[:5]}")
