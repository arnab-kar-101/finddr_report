"""
Parse RAG questions from markdown file
"""
import re
from typing import List, Dict, Any
from dataclasses import dataclass
from pathlib import Path

from config import QUESTIONS_FILE, REPORT_SECTIONS


@dataclass
class Question:
    """Represents a RAG question with metadata"""

    question_id: str
    section: str  # SECTION 1, SECTION 2, etc.
    subsection: str  # e.g., "1.1 Basic Information"
    question_code: str  # e.g., "Q1.1.1"
    query_type: List[str]  # e.g., ["V"], ["G"], ["H"], ["C"]
    is_base: bool  # True if base question, False if nested
    nesting_level: int  # 0 for base, 1+ for nested
    question_text: str  # The actual question


class QuestionParser:
    """Parse questions from complete_rag_questions.md"""

    def __init__(self, questions_file: str = None):
        self.questions_file = Path(questions_file or QUESTIONS_FILE)
        self.questions: List[Question] = []
        self.current_section = None
        self.current_subsection = None

    def parse(self) -> List[Question]:
        """Parse all questions from file"""
        with open(self.questions_file, "r", encoding="utf-8") as f:
            content = f.read()

        lines = content.split("\n")

        for i, line in enumerate(lines):
            # Track sections
            if line.startswith("# SECTION"):
                self.current_section = line.strip()
                continue

            # Track subsections
            if line.startswith("## "):
                self.current_subsection = line.strip("# ").strip()
                continue

            # Parse questions
            if line.startswith("### "):
                # Question header with code and type
                # e.g., "### Q1.1.1: Company Identification [V]"
                question = self._parse_question_block(lines, i)
                if question:
                    self.questions.append(question)

        return self.questions

    def _parse_question_block(self, lines: List[str], start_idx: int) -> Question:
        """Parse a question block starting at given index"""
        header_line = lines[start_idx]

        # Extract question code and title
        # e.g., "### Q1.1.1: Company Identification [V]"
        match = re.match(
            r"###\s+(Q[\d.]+):\s+(.+?)\s+\[([VGHC]+)\]", header_line.strip()
        )
        if not match:
            return None

        question_code = match.group(1)
        title = match.group(2)
        query_types = list(match.group(3))  # Split into list ['V', 'G', ...]

        # Look ahead for base question
        base_question = None
        nested_questions = []

        i = start_idx + 1
        while i < len(lines):
            line = lines[i].strip()

            if line.startswith("**Base:**"):
                # Extract base question
                base_question = line.replace("**Base:**", "").strip()
                i += 1
                continue

            if line.startswith("**Nested:**"):
                # Start of nested questions
                i += 1
                continue

            if line.startswith("- →"):
                # Nested question
                level = line.count("→")
                q_text = re.sub(r"^-\s+→+\s*", "", line)
                nested_questions.append((level, q_text))
                i += 1
                continue

            # Stop if we hit next question or section
            if line.startswith("###") or line.startswith("##") or line.startswith("#"):
                break

            i += 1

        # Create question objects
        questions = []

        # Base question
        if base_question:
            q = Question(
                question_id=f"{question_code}_base",
                section=self.current_section or "",
                subsection=self.current_subsection or "",
                question_code=question_code,
                query_type=query_types,
                is_base=True,
                nesting_level=0,
                question_text=base_question,
            )
            questions.append(q)

        # Nested questions
        for level, q_text in nested_questions:
            q = Question(
                question_id=f"{question_code}_nested_{len(questions)}",
                section=self.current_section or "",
                subsection=self.current_subsection or "",
                question_code=question_code,
                query_type=query_types,
                is_base=False,
                nesting_level=level,
                question_text=q_text,
            )
            questions.append(q)

        # Return first question (base) for now
        # In full implementation, return all
        return questions[0] if questions else None

    def get_questions_by_section(self, section: str) -> List[Question]:
        """Get all questions for a given section"""
        return [q for q in self.questions if section.lower() in q.section.lower()]

    def get_base_questions(self) -> List[Question]:
        """Get only base questions (not nested)"""
        return [q for q in self.questions if q.is_base]

    def map_to_report_sections(self) -> Dict[str, List[Question]]:
        """
        Map questions to report sections

        Returns:
            Dict mapping report section name to relevant questions
        """
        section_mapping = {section: [] for section in REPORT_SECTIONS}

        # Define mapping rules (can be made more sophisticated)
        mapping_rules = {
            "Executive Summary": ["SECTION 1", "SECTION 2", "SECTION 3"],
            "Company Overview": ["SECTION 1"],
            "Financial Performance": ["SECTION 2"],
            "Business Analysis": ["SECTION 3"],
            "Risk Factors": ["SECTION 4"],
            "Corporate Governance": ["SECTION 5"],
            "Future Outlook": ["SECTION 6"],
        }

        for report_section, rag_sections in mapping_rules.items():
            for rag_section in rag_sections:
                matching_questions = [
                    q
                    for q in self.questions
                    if rag_section.lower() in q.section.lower()
                ]
                section_mapping[report_section].extend(matching_questions)

        return section_mapping


def test_parser():
    """Test question parser"""
    parser = QuestionParser()
    questions = parser.parse()

    print(f"Total questions parsed: {len(questions)}")
    print(f"Base questions: {len(parser.get_base_questions())}")
    print()

    # Show sample questions
    print("Sample questions:")
    for q in questions[:5]:
        print(f"\n{q.question_code} [{', '.join(q.query_type)}]")
        print(f"  Section: {q.section}")
        print(f"  Subsection: {q.subsection}")
        print(f"  Base: {q.is_base}, Level: {q.nesting_level}")
        print(f"  Q: {q.question_text[:80]}...")

    # Show report section mapping
    print("\n\nReport section mapping:")
    mapping = parser.map_to_report_sections()
    for section, questions in mapping.items():
        print(f"\n{section}: {len(questions)} questions")


if __name__ == "__main__":
    test_parser()
