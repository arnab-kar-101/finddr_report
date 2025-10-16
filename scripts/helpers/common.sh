#!/bin/bash

################################################################################
# Common Functions and Variables for FINDDR Scripts
#
# Source this file in your scripts:
#   source "$(dirname "$0")/helpers/common.sh"
################################################################################

# Color codes
export RED='\033[0;31m'
export GREEN='\033[0;32m'
export YELLOW='\033[1;33m'
export BLUE='\033[0;34m'
export MAGENTA='\033[0;35m'
export CYAN='\033[0;36m'
export NC='\033[0m' # No Color

# Project paths
export PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
export SCRIPTS_DIR="$PROJECT_ROOT/scripts"
export GRAPHRAG_DIR="$PROJECT_ROOT/context/Graph-RAG"
export DATA_DIR="$PROJECT_ROOT/context/data"
export OUTPUT_DIR="$PROJECT_ROOT/output"
export REPORTS_DIR="$OUTPUT_DIR/reports"
export LOGS_DIR="$OUTPUT_DIR/logs"
export PROGRESS_DIR="$OUTPUT_DIR/progress"
export SECTIONS_DIR="$OUTPUT_DIR/sections"
export TEMP_DIR="$OUTPUT_DIR/temp"

# Default configuration
export NEO4J_URI="${NEO4J_URI:-bolt://localhost:7687}"
export NEO4J_USER="${NEO4J_USER:-neo4j}"
export NEO4J_PASSWORD="${NEO4J_PASSWORD:-password123}"
export NEO4J_DATABASE="${NEO4J_DATABASE:-neo4j}"
export COMPANY_NAME="${COMPANY_NAME:-Garudafood (PT Garudafood Putra Putri Jaya Tbk)}"
export FISCAL_YEAR="${FISCAL_YEAR:-2024}"
export EMBEDDING_BACKEND="${EMBEDDING_BACKEND:-hf}"
export EMBEDDING_MODEL="${EMBEDDING_MODEL:-sentence-transformers/all-MiniLM-L6-v2}"

# Execution flags
export FINDDR_VERBOSE="${FINDDR_VERBOSE:-0}"
export FINDDR_DRY_RUN="${FINDDR_DRY_RUN:-0}"
export FINDDR_TEST_MODE="${FINDDR_TEST_MODE:-0}"
export SKIP_EXISTING="${SKIP_EXISTING:-0}"
export FORCE_RERUN="${FORCE_RERUN:-0}"

# Create required directories
mkdir -p "$LOGS_DIR" "$PROGRESS_DIR" "$SECTIONS_DIR" "$TEMP_DIR" "$REPORTS_DIR"

# Load custom config if exists
if [ -f "$SCRIPTS_DIR/config.env" ]; then
    source "$SCRIPTS_DIR/config.env"
fi

################################################################################
# Printing Functions
################################################################################

print_header() {
    echo ""
    echo -e "${BLUE}================================================================================${NC}"
    echo -e "${BLUE}$1${NC}"
    echo -e "${BLUE}================================================================================${NC}"
    echo ""
}

print_section() {
    echo ""
    echo -e "${CYAN}────────────────────────────────────────────────────────────────────────────────${NC}"
    echo -e "${CYAN}$1${NC}"
    echo -e "${CYAN}────────────────────────────────────────────────────────────────────────────────${NC}"
    echo ""
}

print_success() {
    echo -e "${GREEN}✓ $1${NC}"
}

print_error() {
    echo -e "${RED}✗ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠ $1${NC}"
}

print_info() {
    echo -e "${YELLOW}→ $1${NC}"
}

print_debug() {
    if [ "$FINDDR_VERBOSE" = "1" ]; then
        echo -e "${MAGENTA}[DEBUG] $1${NC}"
    fi
}

print_dry_run() {
    if [ "$FINDDR_DRY_RUN" = "1" ]; then
        echo -e "${CYAN}[DRY RUN] $1${NC}"
    fi
}

################################################################################
# Validation Functions
################################################################################

check_command() {
    local cmd=$1
    if ! command -v "$cmd" &> /dev/null; then
        print_error "$cmd not found"
        return 1
    fi
    print_success "$cmd found"
    return 0
}

check_file() {
    local file=$1
    if [ ! -f "$file" ]; then
        print_error "File not found: $file"
        return 1
    fi
    print_success "File exists: $file"
    return 0
}

check_directory() {
    local dir=$1
    if [ ! -d "$dir" ]; then
        print_error "Directory not found: $dir"
        return 1
    fi
    print_success "Directory exists: $dir"
    return 0
}

check_python_package() {
    local package=$1
    if python -c "import $package" 2>/dev/null; then
        print_success "Python package '$package' installed"
        return 0
    else
        print_error "Python package '$package' not installed"
        return 1
    fi
}

check_virtual_env() {
    if [[ "$VIRTUAL_ENV" != "" ]]; then
        print_success "Virtual environment active: $VIRTUAL_ENV"
        return 0
    else
        print_error "Virtual environment not activated"
        print_info "Please run: source venv/bin/activate"
        return 1
    fi
}

check_neo4j() {
    if docker ps | grep -q finddr-neo4j; then
        print_success "Neo4j container is running"
        return 0
    else
        print_error "Neo4j container not running"
        print_info "Run: $SCRIPTS_DIR/01_setup_neo4j.sh"
        return 1
    fi
}

################################################################################
# Progress Tracking
################################################################################

mark_complete() {
    local script_name=$1
    touch "$PROGRESS_DIR/${script_name}.done"
    echo "$(date '+%Y-%m-%d %H:%M:%S')" > "$PROGRESS_DIR/${script_name}.done"
    print_debug "Marked complete: $script_name"
}

is_complete() {
    local script_name=$1
    if [ -f "$PROGRESS_DIR/${script_name}.done" ]; then
        return 0
    else
        return 1
    fi
}

check_prerequisites() {
    local -n prereq_list=$1
    local all_met=true

    for prereq in "${prereq_list[@]}"; do
        if ! is_complete "$prereq"; then
            print_error "Prerequisite not met: $prereq"
            print_info "Run: $SCRIPTS_DIR/${prereq}.sh"
            all_met=false
        fi
    done

    if [ "$all_met" = false ]; then
        return 1
    fi

    return 0
}

################################################################################
# Logging Functions
################################################################################

setup_logging() {
    local script_name=$1
    export LOG_FILE="$LOGS_DIR/${script_name}.log"

    # Create log file with header
    {
        echo "================================================================================"
        echo "Script: $script_name"
        echo "Started: $(date '+%Y-%m-%d %H:%M:%S')"
        echo "================================================================================"
        echo ""
    } > "$LOG_FILE"

    print_debug "Logging to: $LOG_FILE"
}

log_message() {
    local message=$1
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $message" >> "$LOG_FILE"
}

log_command() {
    local cmd=$1
    log_message "CMD: $cmd"
    print_debug "Executing: $cmd"
}

################################################################################
# Execution Functions
################################################################################

run_command() {
    local cmd=$1
    local description=$2

    if [ -n "$description" ]; then
        print_info "$description"
    fi

    log_command "$cmd"

    if [ "$FINDDR_DRY_RUN" = "1" ]; then
        print_dry_run "$cmd"
        return 0
    fi

    if [ "$FINDDR_VERBOSE" = "1" ]; then
        eval "$cmd" 2>&1 | tee -a "$LOG_FILE"
        local exit_code=${PIPESTATUS[0]}
    else
        eval "$cmd" >> "$LOG_FILE" 2>&1
        local exit_code=$?
    fi

    if [ $exit_code -eq 0 ]; then
        log_message "SUCCESS: $cmd"
        return 0
    else
        log_message "FAILED: $cmd (exit code: $exit_code)"
        return $exit_code
    fi
}

run_python_script() {
    local script=$1
    shift
    local args="$@"

    run_command "python $script $args" "Running Python script: $(basename $script)"
}

################################################################################
# File Operations
################################################################################

safe_create_file() {
    local file=$1
    local content=$2

    if [ -f "$file" ] && [ "$FORCE_RERUN" != "1" ]; then
        print_warning "File exists: $file (use FORCE_RERUN=1 to overwrite)"
        return 1
    fi

    if [ "$FINDDR_DRY_RUN" = "1" ]; then
        print_dry_run "Would create: $file"
        return 0
    fi

    echo "$content" > "$file"
    print_success "Created: $file"
}

safe_remove_file() {
    local file=$1

    if [ ! -f "$file" ]; then
        print_warning "File not found: $file"
        return 0
    fi

    if [ "$FINDDR_DRY_RUN" = "1" ]; then
        print_dry_run "Would remove: $file"
        return 0
    fi

    rm "$file"
    print_success "Removed: $file"
}

################################################################################
# JSON Operations
################################################################################

get_json_value() {
    local file=$1
    local key=$2

    if ! check_command jq; then
        print_error "jq not installed (brew install jq)"
        return 1
    fi

    if [ ! -f "$file" ]; then
        print_error "JSON file not found: $file"
        return 1
    fi

    jq -r "$key" "$file" 2>/dev/null
}

validate_json() {
    local file=$1

    if ! check_command jq; then
        return 1
    fi

    if jq empty "$file" 2>/dev/null; then
        print_success "Valid JSON: $file"
        return 0
    else
        print_error "Invalid JSON: $file"
        return 1
    fi
}

################################################################################
# Timer Functions
################################################################################

start_timer() {
    export SCRIPT_START_TIME=$(date +%s)
}

end_timer() {
    local end_time=$(date +%s)
    local duration=$((end_time - SCRIPT_START_TIME))
    local minutes=$((duration / 60))
    local seconds=$((duration % 60))

    print_info "Execution time: ${minutes}m ${seconds}s"
}

################################################################################
# Cleanup Functions
################################################################################

cleanup_on_exit() {
    local exit_code=$?

    if [ $exit_code -eq 0 ]; then
        print_success "Script completed successfully"
    else
        print_error "Script failed with exit code: $exit_code"
        print_info "Check log: $LOG_FILE"
    fi

    end_timer
}

cleanup_on_interrupt() {
    print_error "Script interrupted by user"
    print_info "Partial results may be incomplete"
    exit 130
}

# Register cleanup handlers
trap cleanup_on_exit EXIT
trap cleanup_on_interrupt INT TERM

################################################################################
# Initialization
################################################################################

init_script() {
    local script_name=$1

    start_timer
    setup_logging "$script_name"

    print_header "$script_name"
    log_message "Script started"

    # Log environment
    log_message "PROJECT_ROOT: $PROJECT_ROOT"
    log_message "COMPANY_NAME: $COMPANY_NAME"
    log_message "FISCAL_YEAR: $FISCAL_YEAR"
    log_message "VERBOSE: $FINDDR_VERBOSE"
    log_message "DRY_RUN: $FINDDR_DRY_RUN"
}

################################################################################
# Utility Functions
################################################################################

wait_with_spinner() {
    local seconds=$1
    local message=${2:-"Waiting"}

    print_info "$message ($seconds seconds)..."

    for ((i=seconds; i>0; i--)); do
        printf "\r  Time remaining: %2d seconds" "$i"
        sleep 1
    done
    printf "\r  %-50s\n" "Done!"
}

prompt_yes_no() {
    local question=$1
    local default=${2:-"no"}

    while true; do
        if [ "$default" = "yes" ]; then
            read -p "$question [Y/n]: " answer
            answer=${answer:-Y}
        else
            read -p "$question [y/N]: " answer
            answer=${answer:-N}
        fi

        case $answer in
            [Yy]* ) return 0;;
            [Nn]* ) return 1;;
            * ) echo "Please answer yes or no.";;
        esac
    done
}

get_file_size_mb() {
    local file=$1
    if [ -f "$file" ]; then
        local size=$(ls -l "$file" | awk '{print $5}')
        echo "scale=2; $size / 1024 / 1024" | bc
    else
        echo "0"
    fi
}

################################################################################
# Export all functions
################################################################################

export -f print_header print_section print_success print_error print_warning print_info print_debug print_dry_run
export -f check_command check_file check_directory check_python_package check_virtual_env check_neo4j
export -f mark_complete is_complete check_prerequisites
export -f setup_logging log_message log_command
export -f run_command run_python_script
export -f safe_create_file safe_remove_file
export -f get_json_value validate_json
export -f start_timer end_timer
export -f cleanup_on_exit cleanup_on_interrupt
export -f init_script
export -f wait_with_spinner prompt_yes_no get_file_size_mb
