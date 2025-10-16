#!/bin/bash

################################################################################
# 10_run_graphrag_ingestion.sh
#
# Graph-RAG Steps 1-2: Data Ingestion & Chunking
#
# Actions:
#   - Load CSV files with CSVLoader
#   - Create row-based chunks
#   - Save intermediate results
#
# Prerequisites:
#   - 00_setup_verify
#   - 01_setup_neo4j
#   - 02_install_dependencies
#   - 03_verify_data
#
# Output:
#   - context/Graph-RAG/temp/chunks.json
#   - output/logs/10_run_graphrag_ingestion.log
#
# Usage:
#   ./10_run_graphrag_ingestion.sh
################################################################################

set -e

# Source common functions
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/helpers/common.sh"

# Initialize
SCRIPT_NAME="10_run_graphrag_ingestion"
init_script "$SCRIPT_NAME"

################################################################################
# Check Prerequisites
################################################################################

print_section "Checking Prerequisites"

PREREQS=("00_setup_verify" "01_setup_neo4j" "02_install_dependencies" "03_verify_data")

if ! check_prerequisites PREREQS; then
    print_error "Prerequisites not met"
    exit 1
fi

print_success "All prerequisites met"

################################################################################
# Check if Already Complete
################################################################################

if [ "$SKIP_EXISTING" = "1" ] && is_complete "$SCRIPT_NAME"; then
    print_info "Script already completed (use FORCE_RERUN=1 to rerun)"
    exit 0
fi

################################################################################
# Verify Input Files
################################################################################

print_section "Verifying Input Files"

INPUT_FILES=(
    "$DATA_DIR/entity_relations_graph.csv"
    "$DATA_DIR/subjective_sections_for_rag.csv"
)

for file in "${INPUT_FILES[@]}"; do
    if ! check_file "$file"; then
        exit 1
    fi

    LINE_COUNT=$(wc -l < "$file")
    FILE_SIZE=$(ls -lh "$file" | awk '{print $5}')
    print_info "$(basename $file): $LINE_COUNT lines, $FILE_SIZE"
done

################################################################################
# Create Ingestion Script
################################################################################

print_section "Creating Ingestion Script"

TEMP_SCRIPT="$TEMP_DIR/ingest_and_chunk.py"

cat > "$TEMP_SCRIPT" << 'PYTHON_SCRIPT'
"""
Data ingestion and chunking script for Graph-RAG.
Steps 1-2 of the pipeline.
"""

import sys
import json
from pathlib import Path

# Add Graph-RAG to path
graphrag_path = Path(__file__).parent.parent.parent / "context" / "Graph-RAG"
sys.path.insert(0, str(graphrag_path))

from src.data_ingestion import DataIngestion
from src.chunking import CSVRowChunkingStrategy

def main():
    print("="*80)
    print("Graph-RAG: Data Ingestion & Chunking")
    print("="*80)
    print()

    data_dir = Path("context/data")
    output_dir = Path("context/Graph-RAG/temp")
    output_dir.mkdir(parents=True, exist_ok=True)

    # Step 1: Load documents
    print("[Step 1] Loading data files...")

    data_ingestion = DataIngestion()

    csv_files = [
        data_dir / "entity_relations_graph.csv",
        data_dir / "subjective_sections_for_rag.csv",
    ]

    documents = []
    for csv_file in csv_files:
        if csv_file.exists():
            print(f"  Loading: {csv_file.name}")
            doc = data_ingestion.load_document(str(csv_file))
            documents.append(doc)
            print(f"    ✓ Loaded: {len(doc['metadata'].get('rows', []))} rows")
        else:
            print(f"    ✗ Not found: {csv_file}")

    total_rows = sum(len(doc['metadata'].get('rows', [])) for doc in documents)
    print(f"\n✓ Loaded {len(documents)} documents with {total_rows} total rows")

    # Step 2: Create chunks
    print("\n[Step 2] Creating row-based chunks...")

    chunker = CSVRowChunkingStrategy()

    all_chunks = []
    for doc in documents:
        print(f"  Chunking: {doc['metadata']['filename']}")
        chunks = chunker.chunk(doc['content'], doc['metadata'])
        all_chunks.extend(chunks)
        print(f"    ✓ Created: {len(chunks)} chunks")

    print(f"\n✓ Total chunks created: {len(all_chunks)}")

    # Save chunks
    output_file = output_dir / "chunks.json"

    chunks_data = {
        'total_documents': len(documents),
        'total_rows': total_rows,
        'total_chunks': len(all_chunks),
        'chunks': [
            {
                'id': i,
                'text': chunk.text[:200] + "..." if len(chunk.text) > 200 else chunk.text,
                'full_text': chunk.text,
                'metadata': chunk.metadata,
                'length': len(chunk.text)
            }
            for i, chunk in enumerate(all_chunks)
        ]
    }

    with open(output_file, 'w') as f:
        json.dump(chunks_data, f, indent=2)

    print(f"\n✓ Saved chunks to: {output_file}")

    # Statistics
    print("\n" + "="*80)
    print("INGESTION SUMMARY")
    print("="*80)
    print(f"  Documents loaded: {len(documents)}")
    print(f"  Total rows: {total_rows}")
    print(f"  Chunks created: {len(all_chunks)}")
    print(f"  Average chunk length: {sum(len(c.text) for c in all_chunks) // len(all_chunks)} chars")
    print(f"  Output: {output_file}")
    print("="*80)

    return 0

if __name__ == "__main__":
    sys.exit(main())
PYTHON_SCRIPT

print_success "Created ingestion script: $TEMP_SCRIPT"

################################################################################
# Run Ingestion
################################################################################

print_section "Running Data Ingestion & Chunking"

print_info "This will load CSV files and create chunks..."
echo ""

cd "$PROJECT_ROOT"

if run_python_script "$TEMP_SCRIPT"; then
    print_success "Ingestion completed successfully"
else
    print_error "Ingestion failed"
    print_info "Check log: $LOG_FILE"
    exit 1
fi

################################################################################
# Verify Output
################################################################################

print_section "Verifying Output"

OUTPUT_FILE="$GRAPHRAG_DIR/temp/chunks.json"

if check_file "$OUTPUT_FILE"; then
    if validate_json "$OUTPUT_FILE"; then
        # Extract statistics
        TOTAL_CHUNKS=$(get_json_value "$OUTPUT_FILE" ".total_chunks")
        TOTAL_DOCS=$(get_json_value "$OUTPUT_FILE" ".total_documents")
        TOTAL_ROWS=$(get_json_value "$OUTPUT_FILE" ".total_rows")

        print_info "Statistics:"
        echo "  • Documents: $TOTAL_DOCS"
        echo "  • Rows: $TOTAL_ROWS"
        echo "  • Chunks: $TOTAL_CHUNKS"

        FILE_SIZE=$(get_file_size_mb "$OUTPUT_FILE")
        print_info "Output file size: ${FILE_SIZE}MB"

        print_success "Output verified successfully"
    else
        print_error "Output JSON is invalid"
        exit 1
    fi
else
    print_error "Output file not created"
    exit 1
fi

################################################################################
# Summary
################################################################################

print_section "Ingestion Complete"

print_success "Data ingestion and chunking completed!"
echo ""
print_info "Next step:"
echo "  $SCRIPTS_DIR/11_run_graphrag_extraction.sh"

# Mark as complete
mark_complete "$SCRIPT_NAME"

print_success "Step 10 complete!"
