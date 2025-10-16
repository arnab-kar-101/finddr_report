#!/bin/bash

################################################################################
# 00_setup_verify.sh
#
# Verify environment setup and prerequisites for FINDDR system
#
# Checks:
#   - Python 3.8+ installation
#   - Virtual environment
#   - Docker installation
#   - Directory structure
#   - File permissions
#
# Usage:
#   ./00_setup_verify.sh
################################################################################

set -e

# Source common functions
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/helpers/common.sh"

# Initialize
SCRIPT_NAME="00_setup_verify"
init_script "$SCRIPT_NAME"

################################################################################
# Check Python
################################################################################

print_section "Checking Python Installation"

if check_command python; then
    PYTHON_VERSION=$(python --version 2>&1 | awk '{print $2}')
    PYTHON_MAJOR=$(echo $PYTHON_VERSION | cut -d. -f1)
    PYTHON_MINOR=$(echo $PYTHON_VERSION | cut -d. -f2)

    print_info "Python version: $PYTHON_VERSION"

    if [ "$PYTHON_MAJOR" -ge 3 ] && [ "$PYTHON_MINOR" -ge 8 ]; then
        print_success "Python version meets requirements (>= 3.8)"
    else
        print_error "Python version must be >= 3.8"
        print_info "Please upgrade Python: brew upgrade python"
        exit 1
    fi
else
    print_error "Python not found"
    print_info "Install Python: brew install python"
    exit 1
fi

# Check pip
if check_command pip; then
    PIP_VERSION=$(pip --version | awk '{print $2}')
    print_info "pip version: $PIP_VERSION"
else
    print_error "pip not found"
    exit 1
fi

################################################################################
# Check Virtual Environment
################################################################################

print_section "Checking Virtual Environment"

check_virtual_env

# Check if finddr is installed
print_info "Checking FINDDR package installation..."
if python -c "import finddr" 2>/dev/null; then
    print_success "FINDDR package is installed"
    FINDDR_PATH=$(python -c "import finddr; print(finddr.__file__)")
    print_info "Location: $FINDDR_PATH"
else
    print_warning "FINDDR package not installed"
    print_info "Will be installed in: $SCRIPT_DIR/02_install_dependencies.sh"
fi

################################################################################
# Check Docker
################################################################################

print_section "Checking Docker Installation"

if check_command docker; then
    DOCKER_VERSION=$(docker --version | awk '{print $3}' | tr -d ',')
    print_info "Docker version: $DOCKER_VERSION"

    # Check if Docker daemon is running
    if docker ps >/dev/null 2>&1; then
        print_success "Docker daemon is running"
    else
        print_error "Docker daemon is not running"
        print_info "Start Docker Desktop or run: sudo systemctl start docker"
        exit 1
    fi
else
    print_error "Docker not found"
    print_info "Install Docker: https://docs.docker.com/get-docker/"
    exit 1
fi

################################################################################
# Check Directory Structure
################################################################################

print_section "Checking Directory Structure"

REQUIRED_DIRS=(
    "$PROJECT_ROOT"
    "$PROJECT_ROOT/context"
    "$PROJECT_ROOT/context/Graph-RAG"
    "$PROJECT_ROOT/context/data"
    "$PROJECT_ROOT/rag"
    "$PROJECT_ROOT/qa"
    "$PROJECT_ROOT/core"
    "$PROJECT_ROOT/models"
    "$PROJECT_ROOT/presentations"
    "$OUTPUT_DIR"
    "$LOGS_DIR"
    "$PROGRESS_DIR"
    "$SECTIONS_DIR"
    "$TEMP_DIR"
    "$REPORTS_DIR"
)

ALL_DIRS_OK=true
for dir in "${REQUIRED_DIRS[@]}"; do
    if check_directory "$dir"; then
        print_debug "Verified: $dir"
    else
        ALL_DIRS_OK=false
    fi
done

if [ "$ALL_DIRS_OK" = false ]; then
    print_error "Some required directories are missing"
    exit 1
fi

################################################################################
# Check Configuration Files
################################################################################

print_section "Checking Configuration Files"

CONFIG_FILES=(
    "$PROJECT_ROOT/config.yaml"
    "$PROJECT_ROOT/README.md"
    "$PROJECT_ROOT/README-run-flow.md"
)

for file in "${CONFIG_FILES[@]}"; do
    if check_file "$file"; then
        FILE_SIZE=$(ls -lh "$file" | awk '{print $5}')
        print_debug "Size: $FILE_SIZE"
    else
        print_warning "Configuration file not found: $file"
    fi
done

################################################################################
# Check Data Files
################################################################################

print_section "Checking Data Files"

DATA_FILES=(
    "$DATA_DIR/entity_relations_graph.csv"
    "$DATA_DIR/subjective_sections_for_rag.csv"
)

ALL_DATA_OK=true
for file in "${DATA_FILES[@]}"; do
    if check_file "$file"; then
        FILE_SIZE=$(ls -lh "$file" | awk '{print $5}')
        print_info "Size: $FILE_SIZE"

        # Check if CSV has content
        LINE_COUNT=$(wc -l < "$file")
        print_info "Lines: $LINE_COUNT"

        if [ "$LINE_COUNT" -lt 2 ]; then
            print_warning "File has very few lines: $file"
        fi
    else
        ALL_DATA_OK=false
    fi
done

if [ "$ALL_DATA_OK" = false ]; then
    print_error "Some data files are missing"
    print_info "Data files should be in: $DATA_DIR"
    exit 1
fi

################################################################################
# Check Optional Tools
################################################################################

print_section "Checking Optional Tools"

# Check jq (JSON processor)
if check_command jq; then
    JQ_VERSION=$(jq --version)
    print_info "Version: $JQ_VERSION"
else
    print_warning "jq not installed (recommended)"
    print_info "Install: brew install jq"
fi

# Check GraphViz (for diagram generation)
if check_command dot; then
    DOT_VERSION=$(dot -V 2>&1 | awk '{print $5}')
    print_info "GraphViz version: $DOT_VERSION"
else
    print_warning "GraphViz not installed (needed for diagrams)"
    print_info "Install: brew install graphviz"
fi

################################################################################
# Check File Permissions
################################################################################

print_section "Checking File Permissions"

# Check if scripts are executable
SCRIPT_FILES=(
    "$PROJECT_ROOT/run_end_to_end.sh"
    "$PROJECT_ROOT/presentations/generate_all.sh"
)

for script in "${SCRIPT_FILES[@]}"; do
    if [ -f "$script" ]; then
        if [ -x "$script" ]; then
            print_success "Executable: $(basename $script)"
        else
            print_warning "Not executable: $(basename $script)"
            print_info "Run: chmod +x $script"
        fi
    fi
done

# Check write permissions for output directories
for dir in "$OUTPUT_DIR" "$LOGS_DIR" "$PROGRESS_DIR"; do
    if [ -w "$dir" ]; then
        print_success "Writable: $dir"
    else
        print_error "Not writable: $dir"
        exit 1
    fi
done

################################################################################
# Check System Resources
################################################################################

print_section "Checking System Resources"

# Check available disk space
if command -v df &>/dev/null; then
    DISK_AVAIL=$(df -h "$PROJECT_ROOT" | tail -1 | awk '{print $4}')
    print_info "Available disk space: $DISK_AVAIL"
fi

# Check memory
if [[ "$OSTYPE" == "darwin"* ]]; then
    # macOS
    TOTAL_MEM=$(sysctl hw.memsize | awk '{print $2 / 1024 / 1024 / 1024}')
    print_info "Total memory: ${TOTAL_MEM}GB"
elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
    # Linux
    TOTAL_MEM=$(free -g | awk 'NR==2{print $2}')
    print_info "Total memory: ${TOTAL_MEM}GB"
fi

################################################################################
# Summary
################################################################################

print_section "Verification Summary"

print_success "Python: $PYTHON_VERSION"
print_success "Virtual Environment: Active"
print_success "Docker: $DOCKER_VERSION"
print_success "Directory Structure: OK"
print_success "Data Files: OK"

echo ""
print_header "Environment Verification Complete!"

print_info "Next steps:"
echo "  1. Setup Neo4j: $SCRIPTS_DIR/01_setup_neo4j.sh"
echo "  2. Install dependencies: $SCRIPTS_DIR/02_install_dependencies.sh"
echo "  3. Verify data: $SCRIPTS_DIR/03_verify_data.sh"
echo ""
print_info "Or run all setup scripts:"
echo "  for script in $SCRIPTS_DIR/0{1..3}_*.sh; do \$script || break; done"

# Mark as complete
mark_complete "$SCRIPT_NAME"

print_success "Setup verification complete!"
