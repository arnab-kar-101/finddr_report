#!/bin/bash

################################################################################
# list_scripts.sh
#
# List all available modular scripts with their status
#
# Usage:
#   ./list_scripts.sh [--verbose]
################################################################################

# Source common functions
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/helpers/common.sh"

VERBOSE=false
if [ "$1" = "--verbose" ] || [ "$1" = "-v" ]; then
    VERBOSE=true
fi

print_header "FINDDR Modular Scripts"

# Get all scripts
SCRIPTS=($(ls -1 "$SCRIPT_DIR"/{00..99}_*.sh 2>/dev/null | grep -v "run_all.sh" | grep -v "list_scripts.sh" | sort))

if [ ${#SCRIPTS[@]} -eq 0 ]; then
    print_error "No scripts found"
    exit 1
fi

echo "Found ${#SCRIPTS[@]} scripts"
echo ""

# Phases
print_section "Phase 0: Setup (00-03)"
for script in "${SCRIPTS[@]}"; do
    script_name=$(basename "$script")
    script_num="${script_name:0:2}"

    if [[ "$script_num" < "04" ]]; then
        script_id="${script_name%.sh}"

        # Check status
        if is_complete "$script_id"; then
            status="${GREEN}✓${NC}"
        else
            status="${YELLOW}○${NC}"
        fi

        echo -e "  $status $script_name"

        if [ "$VERBOSE" = true ]; then
            # Read description from script
            desc=$(grep -m 1 "^# " "$script" | head -2 | tail -1 | sed 's/# //')
            if [ -n "$desc" ]; then
                echo "      $desc"
            fi
        fi
    fi
done
echo ""

print_section "Phase 1: Graph-RAG Pipeline (10-14)"
for script in "${SCRIPTS[@]}"; do
    script_name=$(basename "$script")
    script_num="${script_name:0:2}"

    if [[ "$script_num" >= "10" ]] && [[ "$script_num" <= "14" ]]; then
        script_id="${script_name%.sh}"

        if is_complete "$script_id"; then
            status="${GREEN}✓${NC}"
        else
            status="${YELLOW}○${NC}"
        fi

        echo -e "  $status $script_name"

        if [ "$VERBOSE" = true ]; then
            desc=$(grep -m 1 "^# " "$script" | head -2 | tail -1 | sed 's/# //')
            if [ -n "$desc" ]; then
                echo "      $desc"
            fi
        fi
    fi
done
echo ""

print_section "Phase 2: FINDDR Report Generation (20-27)"
for script in "${SCRIPTS[@]}"; do
    script_name=$(basename "$script")
    script_num="${script_name:0:2}"

    if [[ "$script_num" >= "20" ]] && [[ "$script_num" <= "27" ]]; then
        script_id="${script_name%.sh}"

        if is_complete "$script_id"; then
            status="${GREEN}✓${NC}"
        else
            status="${YELLOW}○${NC}"
        fi

        echo -e "  $status $script_name"

        if [ "$VERBOSE" = true ]; then
            desc=$(grep -m 1 "^# " "$script" | head -2 | tail -1 | sed 's/# //')
            if [ -n "$desc" ]; then
                echo "      $desc"
            fi
        fi
    fi
done
echo ""

print_section "Phase 3: Verification & Utilities (30-99)"
for script in "${SCRIPTS[@]}"; do
    script_name=$(basename "$script")
    script_num="${script_name:0:2}"

    if [[ "$script_num" >= "30" ]]; then
        script_id="${script_name%.sh}"

        if is_complete "$script_id"; then
            status="${GREEN}✓${NC}"
        else
            status="${YELLOW}○${NC}"
        fi

        echo -e "  $status $script_name"

        if [ "$VERBOSE" = true ]; then
            desc=$(grep -m 1 "^# " "$script" | head -2 | tail -1 | sed 's/# //')
            if [ -n "$desc" ]; then
                echo "      $desc"
            fi
        fi
    fi
done
echo ""

# Progress summary
TOTAL=${#SCRIPTS[@]}
COMPLETED=$(ls -1 "$PROGRESS_DIR"/*.done 2>/dev/null | wc -l | tr -d ' ')
PERCENTAGE=$((COMPLETED * 100 / TOTAL))

print_section "Progress"
echo "  Completed: $COMPLETED / $TOTAL ($PERCENTAGE%)"
echo ""

print_info "Legend:"
echo -e "  ${GREEN}✓${NC} = Completed"
echo -e "  ${YELLOW}○${NC} = Not run"
echo ""

print_info "Quick commands:"
echo "  • Run all: ./run_all.sh"
echo "  • Run phase 0: ./run_all.sh --from 00 --to 03"
echo "  • Run phase 1: ./run_all.sh --from 10 --to 14"
echo "  • Run phase 2: ./run_all.sh --from 20 --to 27"
echo "  • Reset progress: rm -rf output/progress/*.done"
echo ""

print_info "For detailed descriptions:"
echo "  ./list_scripts.sh --verbose"
