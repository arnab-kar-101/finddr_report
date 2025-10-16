#!/bin/bash

################################################################################
# run_all.sh
#
# Run all modular scripts in sequence
#
# Usage:
#   ./run_all.sh [--from SCRIPT] [--to SCRIPT] [--skip-errors]
#
# Options:
#   --from SCRIPT    Start from specific script (e.g., --from 10)
#   --to SCRIPT      Stop at specific script (e.g., --to 14)
#   --skip-errors    Continue even if a script fails
#
# Examples:
#   ./run_all.sh                  # Run all scripts
#   ./run_all.sh --from 10        # Run from script 10 onwards
#   ./run_all.sh --from 10 --to 14  # Run scripts 10-14
#   ./run_all.sh --skip-errors    # Continue on errors
################################################################################

set -e

# Source common functions
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/helpers/common.sh"

# Parse arguments
START_FROM="00"
STOP_AT="99"
SKIP_ERRORS=false

while [[ $# -gt 0 ]]; do
    case $1 in
        --from)
            START_FROM="$2"
            shift 2
            ;;
        --to)
            STOP_AT="$2"
            shift 2
            ;;
        --skip-errors)
            SKIP_ERRORS=true
            shift
            ;;
        *)
            print_error "Unknown option: $1"
            exit 1
            ;;
    esac
done

print_header "FINDDR Modular Pipeline Execution"

print_info "Configuration:"
echo "  • Start from: ${START_FROM}_*.sh"
echo "  • Stop at: ${STOP_AT}_*.sh"
echo "  • Skip errors: $SKIP_ERRORS"
echo ""

# Get list of scripts
SCRIPTS=($(ls -1 "$SCRIPT_DIR"/{00..99}_*.sh 2>/dev/null | sort))

if [ ${#SCRIPTS[@]} -eq 0 ]; then
    print_error "No scripts found in $SCRIPT_DIR"
    exit 1
fi

print_info "Found ${#SCRIPTS[@]} scripts to execute"
echo ""

# Filter scripts based on range
FILTERED_SCRIPTS=()
for script in "${SCRIPTS[@]}"; do
    script_name=$(basename "$script")
    script_num="${script_name:0:2}"

    if [[ "$script_num" < "$START_FROM" ]]; then
        continue
    fi

    if [[ "$script_num" > "$STOP_AT" ]]; then
        break
    fi

    FILTERED_SCRIPTS+=("$script")
done

print_info "Executing ${#FILTERED_SCRIPTS[@]} scripts"
echo ""

# Confirm execution
if ! prompt_yes_no "Start execution?"; then
    print_info "Execution cancelled"
    exit 0
fi

# Execute scripts
SUCCESSFUL=0
FAILED=0
SKIPPED=0

start_timer

for script in "${FILTERED_SCRIPTS[@]}"; do
    script_name=$(basename "$script")

    print_section "Executing: $script_name"

    # Check if already complete
    script_id="${script_name%.sh}"
    if is_complete "$script_id" && [ "$FORCE_RERUN" != "1" ]; then
        print_info "Already completed (use FORCE_RERUN=1 to rerun)"
        SKIPPED=$((SKIPPED + 1))
        continue
    fi

    # Execute script
    if bash "$script"; then
        print_success "$script_name completed"
        SUCCESSFUL=$((SUCCESSFUL + 1))
    else
        print_error "$script_name failed"
        FAILED=$((FAILED + 1))

        if [ "$SKIP_ERRORS" = false ]; then
            print_error "Stopping execution due to error"
            break
        else
            print_warning "Continuing despite error (--skip-errors)"
        fi
    fi

    echo ""
done

# Summary
print_header "Execution Summary"

echo "Results:"
echo "  ✓ Successful: $SUCCESSFUL"
if [ $FAILED -gt 0 ]; then
    echo "  ✗ Failed: $FAILED"
fi
if [ $SKIPPED -gt 0 ]; then
    echo "  ⊘ Skipped: $SKIPPED"
fi
echo ""

end_timer

if [ $FAILED -eq 0 ]; then
    print_success "All scripts completed successfully!"
    exit 0
else
    print_error "Some scripts failed"
    exit 1
fi
