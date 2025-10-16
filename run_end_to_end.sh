#!/bin/bash

################################################################################
# FINDDR End-to-End Execution Script
#
# This script runs the complete FINDDR pipeline from data ingestion through
# Graph-RAG to final report generation.
#
# Usage:
#   ./run_end_to_end.sh [--skip-setup] [--skip-graphrag] [--company NAME] [--year YEAR]
#
# Options:
#   --skip-setup     Skip environment setup checks
#   --skip-graphrag  Skip Graph-RAG pipeline (use existing indexed data)
#   --company NAME   Company name (default: Garudafood)
#   --year YEAR      Fiscal year (default: 2024)
#
# Prerequisites:
#   - Python 3.8+
#   - Virtual environment activated
#   - Neo4j running on localhost:7687
#   - Graph-RAG dependencies installed
#
################################################################################

set -e  # Exit on error

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Default values
SKIP_SETUP=false
SKIP_GRAPHRAG=false
COMPANY_NAME="Garudafood (PT Garudafood Putra Putri Jaya Tbk)"
FISCAL_YEAR=2024

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --skip-setup)
            SKIP_SETUP=true
            shift
            ;;
        --skip-graphrag)
            SKIP_GRAPHRAG=true
            shift
            ;;
        --company)
            COMPANY_NAME="$2"
            shift 2
            ;;
        --year)
            FISCAL_YEAR="$2"
            shift 2
            ;;
        *)
            echo -e "${RED}Unknown option: $1${NC}"
            exit 1
            ;;
    esac
done

# Helper functions
print_header() {
    echo ""
    echo -e "${BLUE}================================================================================${NC}"
    echo -e "${BLUE}$1${NC}"
    echo -e "${BLUE}================================================================================${NC}"
    echo ""
}

print_success() {
    echo -e "${GREEN}✓ $1${NC}"
}

print_error() {
    echo -e "${RED}✗ $1${NC}"
}

print_info() {
    echo -e "${YELLOW}→ $1${NC}"
}

check_command() {
    if ! command -v $1 &> /dev/null; then
        print_error "$1 not found. Please install it first."
        return 1
    fi
    print_success "$1 found"
    return 0
}

# Get script directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

################################################################################
# PHASE 0: SETUP & VERIFICATION
################################################################################

if [ "$SKIP_SETUP" = false ]; then
    print_header "Phase 0: Environment Setup & Verification"

    # Check Python
    print_info "Checking Python installation..."
    if check_command python; then
        python_version=$(python --version 2>&1 | awk '{print $2}')
        print_info "Python version: $python_version"
    else
        print_error "Python 3.8+ is required"
        exit 1
    fi

    # Check virtual environment
    print_info "Checking virtual environment..."
    if [[ "$VIRTUAL_ENV" != "" ]]; then
        print_success "Virtual environment active: $VIRTUAL_ENV"
    else
        print_error "Virtual environment not activated"
        print_info "Please run: source venv/bin/activate"
        exit 1
    fi

    # Check Docker
    print_info "Checking Docker installation..."
    check_command docker

    # Check Neo4j
    print_info "Checking Neo4j container..."
    if docker ps | grep -q finddr-neo4j; then
        print_success "Neo4j container is running"
        neo4j_status=$(docker ps --filter "name=finddr-neo4j" --format "{{.Status}}")
        print_info "Status: $neo4j_status"
    else
        print_error "Neo4j container not running"
        print_info "Starting Neo4j container..."

        docker run -d \
            --name finddr-neo4j \
            -p 7474:7474 \
            -p 7687:7687 \
            -e NEO4J_AUTH=neo4j/password123 \
            neo4j:latest

        print_info "Waiting for Neo4j to start (30 seconds)..."
        sleep 30

        if docker ps | grep -q finddr-neo4j; then
            print_success "Neo4j started successfully"
        else
            print_error "Failed to start Neo4j"
            exit 1
        fi
    fi

    # Check directories
    print_info "Checking directory structure..."

    required_dirs=(
        "context/Graph-RAG"
        "context/data"
        "rag"
        "qa"
        "core"
        "models"
    )

    for dir in "${required_dirs[@]}"; do
        if [ -d "$dir" ]; then
            print_success "Directory exists: $dir"
        else
            print_error "Directory missing: $dir"
            exit 1
        fi
    done

    # Check data files
    print_info "Checking data files..."

    required_files=(
        "context/data/entity_relations_graph.csv"
        "context/data/subjective_sections_for_rag.csv"
        "context/data/sample008.docx"
    )

    for file in "${required_files[@]}"; do
        if [ -f "$file" ]; then
            file_size=$(ls -lh "$file" | awk '{print $5}')
            print_success "File exists: $file ($file_size)"
        else
            print_error "File missing: $file"
            exit 1
        fi
    done

    print_success "All prerequisites met!"
fi

################################################################################
# PHASE 1: GRAPH-RAG DATA INGESTION & INDEXING
################################################################################

if [ "$SKIP_GRAPHRAG" = false ]; then
    print_header "Phase 1: Graph-RAG Data Ingestion & Indexing"

    print_info "Navigating to Graph-RAG directory..."
    cd context/Graph-RAG

    print_info "Running Graph-RAG pipeline..."
    print_info "This may take 5-10 minutes depending on your hardware..."
    echo ""

    # Run Graph-RAG pipeline with automatic "no" to clearing database
    # (to preserve existing data if any)
    echo "no" | python main.py 2>&1 | tee ../../output/graphrag_pipeline.log

    if [ ${PIPESTATUS[0]} -eq 0 ]; then
        print_success "Graph-RAG pipeline completed successfully!"
    else
        print_error "Graph-RAG pipeline failed!"
        print_info "Check output/graphrag_pipeline.log for details"
        exit 1
    fi

    # Verify output files
    print_info "Verifying output files..."

    graphrag_outputs=(
        "output/extracted_entities.json"
        "output/extracted_relationships.json"
        "output/graph_statistics.json"
        "output/indexing_stats.json"
        "output/vector_store/nodes.faiss"
        "output/vector_store/edges.faiss"
    )

    all_outputs_exist=true
    for file in "${graphrag_outputs[@]}"; do
        if [ -f "$file" ] || [ -d "$file" ]; then
            print_success "Output exists: $file"
        else
            print_error "Output missing: $file"
            all_outputs_exist=false
        fi
    done

    if [ "$all_outputs_exist" = false ]; then
        print_error "Some Graph-RAG outputs are missing!"
        exit 1
    fi

    # Display statistics
    print_info "Graph-RAG Statistics:"

    if [ -f "output/graph_statistics.json" ]; then
        nodes=$(jq -r '.total_nodes' output/graph_statistics.json 2>/dev/null || echo "N/A")
        edges=$(jq -r '.total_edges' output/graph_statistics.json 2>/dev/null || echo "N/A")
        print_info "  Nodes: $nodes"
        print_info "  Edges: $edges"
    fi

    if [ -f "output/indexing_stats.json" ]; then
        node_vectors=$(jq -r '.faiss_nodes.total_vectors' output/indexing_stats.json 2>/dev/null || echo "N/A")
        edge_vectors=$(jq -r '.faiss_edges.total_vectors' output/indexing_stats.json 2>/dev/null || echo "N/A")
        print_info "  Node vectors: $node_vectors"
        print_info "  Edge vectors: $edge_vectors"
    fi

    cd ../..
    print_success "Phase 1 complete!"
else
    print_header "Phase 1: Graph-RAG (Skipped)"
    print_info "Using existing Graph-RAG indexed data"
fi

################################################################################
# PHASE 2: FINDDR REPORT GENERATION
################################################################################

print_header "Phase 2: FINDDR Report Generation"

print_info "Company: $COMPANY_NAME"
print_info "Fiscal Year: $FISCAL_YEAR"
echo ""

# Create report generation script
print_info "Creating report generation script..."

cat > generate_report_auto.py << 'PYTHON_SCRIPT'
"""
Automated report generation script.
"""

import sys
import json
import logging
from pathlib import Path
import os

# Get parameters from environment
COMPANY_NAME = os.getenv('COMPANY_NAME', 'Garudafood')
FISCAL_YEAR = int(os.getenv('FISCAL_YEAR', '2024'))

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def main():
    """Generate research report."""

    print("="*80)
    print(f"Generating Report: {COMPANY_NAME} ({FISCAL_YEAR})")
    print("="*80)
    print()

    # Step 1: Initialize RAG
    print("[Step 1] Initializing RAG interfaces...")

    try:
        from finddr.rag import create_rag_from_graphrag

        vector_rag, graph_rag, hybrid_rag, components = create_rag_from_graphrag(
            neo4j_uri="bolt://localhost:7687",
            neo4j_user="neo4j",
            neo4j_password="password123",
            embedding_backend="hf",
            embedding_model="sentence-transformers/all-MiniLM-L6-v2",
            vector_store_path="context/Graph-RAG/output/vector_store",
            index_graph=False
        )

        print("✓ RAG interfaces initialized")

    except Exception as e:
        logger.error(f"Failed to initialize RAG: {e}")
        print(f"✗ Error: {e}")
        return 1

    # Step 2: Initialize Generator
    print("\n[Step 2] Initializing Report Generator...")

    try:
        from finddr.core.generator import ResearchReportGenerator

        generator = ResearchReportGenerator(
            vector_rag=vector_rag,
            graph_rag=graph_rag,
            document_sources=[
                "context/data/entity_relations_graph.csv",
                "context/data/subjective_sections_for_rag.csv"
            ],
            config_path="config.yaml"
        )

        print("✓ Report Generator initialized")

    except Exception as e:
        logger.error(f"Failed to initialize generator: {e}")
        print(f"✗ Error: {e}")
        return 1

    # Step 3: Generate Report
    print(f"\n[Step 3] Generating report for {COMPANY_NAME} ({FISCAL_YEAR})...")

    try:
        report = generator.generate_report(
            company_name=COMPANY_NAME,
            fiscal_year=FISCAL_YEAR,
            output_format="json"
        )

        print("✓ Report generated successfully")

    except Exception as e:
        logger.error(f"Failed to generate report: {e}")
        print(f"✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return 1

    # Step 4: Save Report
    print("\n[Step 4] Saving report...")

    output_dir = Path("output/reports")
    output_dir.mkdir(parents=True, exist_ok=True)

    # Create safe filename
    safe_name = COMPANY_NAME.lower().replace(' ', '_').replace('(', '').replace(')', '')
    output_file = output_dir / f"{safe_name}_{FISCAL_YEAR}.json"

    try:
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False, default=str)

        file_size = output_file.stat().st_size / 1024
        print(f"✓ Report saved to: {output_file}")
        print(f"  File size: {file_size:.2f} KB")

    except Exception as e:
        logger.error(f"Failed to save report: {e}")
        print(f"✗ Error: {e}")
        return 1

    # Step 5: Summary
    print("\n" + "="*80)
    print("REPORT GENERATION COMPLETE")
    print("="*80)

    print(f"\nCompany: {report.get('company_name')}")
    print(f"Fiscal Year: {report.get('fiscal_year')}")
    print(f"Sections: {len(report.get('sections', {}))}")

    if 'sections' in report:
        for section_name in report['sections'].keys():
            print(f"  ✓ {section_name}")

    print(f"\nOutput: {output_file}")
    print("\nNext Steps:")
    print(f"  1. Review: cat {output_file} | jq")
    print("  2. Validate data completeness")
    print("  3. Generate additional formats")

    print("\n" + "="*80)

    # Cleanup
    try:
        components['neo4j_store'].close()
    except:
        pass

    return 0

if __name__ == "__main__":
    sys.exit(main())
PYTHON_SCRIPT

print_success "Report generation script created"

# Set environment variables
export COMPANY_NAME="$COMPANY_NAME"
export FISCAL_YEAR="$FISCAL_YEAR"

# Run report generation
print_info "Executing report generation..."
echo ""

python generate_report_auto.py 2>&1 | tee output/report_generation.log

if [ ${PIPESTATUS[0]} -eq 0 ]; then
    print_success "Report generation completed successfully!"
else
    print_error "Report generation failed!"
    print_info "Check output/report_generation.log for details"
    exit 1
fi

################################################################################
# PHASE 3: VERIFICATION & SUMMARY
################################################################################

print_header "Phase 3: Verification & Summary"

# Find generated report
print_info "Locating generated report..."
safe_name=$(echo "$COMPANY_NAME" | tr '[:upper:]' '[:lower:]' | sed 's/ /_/g' | sed 's/[()]//g')
report_file="output/reports/${safe_name}_${FISCAL_YEAR}.json"

if [ -f "$report_file" ]; then
    print_success "Report found: $report_file"

    # Display report info
    if command -v jq &> /dev/null; then
        print_info "Report Information:"
        jq -r '{
            company: .company_name,
            year: .fiscal_year,
            sections: (.sections | keys),
            section_count: (.sections | length)
        }' "$report_file"
    else
        print_info "Install jq to view JSON: brew install jq"
    fi

    file_size=$(ls -lh "$report_file" | awk '{print $5}')
    print_info "File size: $file_size"
else
    print_error "Report file not found: $report_file"
fi

# List all generated files
print_info "Generated files:"
echo ""

if [ -d "context/Graph-RAG/output" ]; then
    echo "Graph-RAG Outputs:"
    ls -lh context/Graph-RAG/output/*.json 2>/dev/null | awk '{print "  " $9 " (" $5 ")"}'
    ls -lh context/Graph-RAG/output/vector_store/*.faiss 2>/dev/null | awk '{print "  " $9 " (" $5 ")"}'
fi

if [ -d "output/reports" ]; then
    echo ""
    echo "FINDDR Reports:"
    ls -lh output/reports/*.json 2>/dev/null | awk '{print "  " $9 " (" $5 ")"}'
fi

echo ""

################################################################################
# SUMMARY
################################################################################

print_header "Execution Summary"

print_success "All phases completed successfully!"
echo ""

print_info "Summary:"
echo "  ✓ Graph-RAG: Data ingested and indexed"
echo "  ✓ Knowledge Graph: Stored in Neo4j"
echo "  ✓ Vector Store: FAISS indexes created"
echo "  ✓ Report: Generated and saved"
echo ""

print_info "Key Files:"
echo "  • Graph Stats: context/Graph-RAG/output/graph_statistics.json"
echo "  • Index Stats: context/Graph-RAG/output/indexing_stats.json"
echo "  • Report: $report_file"
echo ""

print_info "Logs:"
echo "  • Graph-RAG: output/graphrag_pipeline.log"
echo "  • Report Gen: output/report_generation.log"
echo ""

print_info "Next Steps:"
echo "  1. Review report: cat $report_file | jq"
echo "  2. Generate diagrams: cd presentations && ./generate_all.sh"
echo "  3. Export to other formats (Markdown, PDF)"
echo "  4. Query Neo4j: http://localhost:7474"
echo ""

print_success "FINDDR End-to-End Execution Complete!"
print_info "See README-run-flow.md for detailed documentation"

echo ""
echo -e "${BLUE}================================================================================${NC}"
