#!/bin/bash

################################################################################
# 01_setup_neo4j.sh
#
# Setup and start Neo4j database using Docker
#
# Actions:
#   - Pull Neo4j Docker image
#   - Create and start container
#   - Configure authentication
#   - Wait for startup
#   - Verify connectivity
#
# Usage:
#   ./01_setup_neo4j.sh [--restart] [--stop]
################################################################################

set -e

# Source common functions
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/helpers/common.sh"

# Initialize
SCRIPT_NAME="01_setup_neo4j"
init_script "$SCRIPT_NAME"

# Parse arguments
ACTION="start"
if [ "$1" = "--restart" ]; then
    ACTION="restart"
elif [ "$1" = "--stop" ]; then
    ACTION="stop"
fi

################################################################################
# Check Docker
################################################################################

print_section "Checking Docker"

if ! check_command docker; then
    print_error "Docker is required but not installed"
    print_info "Install: https://docs.docker.com/get-docker/"
    exit 1
fi

if ! docker ps >/dev/null 2>&1; then
    print_error "Docker daemon is not running"
    print_info "Start Docker Desktop or: sudo systemctl start docker"
    exit 1
fi

################################################################################
# Stop Neo4j (if requested)
################################################################################

if [ "$ACTION" = "stop" ]; then
    print_section "Stopping Neo4j"

    if docker ps -a | grep -q finddr-neo4j; then
        print_info "Stopping Neo4j container..."
        docker stop finddr-neo4j
        print_success "Neo4j stopped"

        if prompt_yes_no "Remove container?"; then
            docker rm finddr-neo4j
            print_success "Neo4j container removed"
        fi
    else
        print_info "Neo4j container not found"
    fi

    exit 0
fi

################################################################################
# Check Existing Container
################################################################################

print_section "Checking Existing Neo4j Container"

CONTAINER_EXISTS=false
CONTAINER_RUNNING=false

if docker ps -a | grep -q finddr-neo4j; then
    CONTAINER_EXISTS=true
    print_info "Neo4j container exists"

    if docker ps | grep -q finddr-neo4j; then
        CONTAINER_RUNNING=true
        print_success "Neo4j container is already running"

        if [ "$ACTION" != "restart" ]; then
            NEO4J_STATUS=$(docker ps --filter "name=finddr-neo4j" --format "{{.Status}}")
            print_info "Status: $NEO4J_STATUS"

            print_info "Neo4j is accessible at:"
            echo "  • Browser: http://localhost:7474"
            echo "  • Bolt: $NEO4J_URI"
            echo "  • Username: $NEO4J_USER"
            echo "  • Password: $NEO4J_PASSWORD"

            mark_complete "$SCRIPT_NAME"
            print_success "Neo4j is ready!"
            exit 0
        fi
    fi
fi

################################################################################
# Restart (if requested)
################################################################################

if [ "$ACTION" = "restart" ]; then
    print_section "Restarting Neo4j"

    if [ "$CONTAINER_EXISTS" = true ]; then
        print_info "Stopping existing container..."
        docker stop finddr-neo4j 2>/dev/null || true

        print_info "Removing existing container..."
        docker rm finddr-neo4j 2>/dev/null || true

        print_success "Container removed"
    fi
fi

################################################################################
# Pull Neo4j Image
################################################################################

print_section "Pulling Neo4j Docker Image"

print_info "Pulling neo4j:latest..."
if run_command "docker pull neo4j:latest" "Pulling Neo4j image"; then
    print_success "Neo4j image pulled successfully"
else
    print_error "Failed to pull Neo4j image"
    exit 1
fi

################################################################################
# Create and Start Container
################################################################################

print_section "Starting Neo4j Container"

print_info "Configuration:"
echo "  • Container name: finddr-neo4j"
echo "  • HTTP port: 7474"
echo "  • Bolt port: 7687"
echo "  • Username: $NEO4J_USER"
echo "  • Password: $NEO4J_PASSWORD"
echo ""

print_info "Starting Neo4j container..."

DOCKER_CMD="docker run -d \
  --name finddr-neo4j \
  -p 7474:7474 \
  -p 7687:7687 \
  -e NEO4J_AUTH=$NEO4J_USER/$NEO4J_PASSWORD \
  -e NEO4J_apoc_export_file_enabled=true \
  -e NEO4J_apoc_import_file_enabled=true \
  -e NEO4J_dbms_security_procedures_unrestricted=apoc.* \
  neo4j:latest"

if run_command "$DOCKER_CMD" "Creating Neo4j container"; then
    print_success "Neo4j container created and started"
else
    print_error "Failed to start Neo4j container"
    exit 1
fi

################################################################################
# Wait for Startup
################################################################################

print_section "Waiting for Neo4j to Start"

print_info "Neo4j needs ~30 seconds to initialize..."
echo ""

MAX_WAIT=60
WAITED=0
READY=false

while [ $WAITED -lt $MAX_WAIT ]; do
    printf "\r  Checking Neo4j status... (${WAITED}s / ${MAX_WAIT}s)"

    # Check if container is still running
    if ! docker ps | grep -q finddr-neo4j; then
        echo ""
        print_error "Neo4j container stopped unexpectedly"
        print_info "Check logs: docker logs finddr-neo4j"
        exit 1
    fi

    # Check if Neo4j is ready
    if docker exec finddr-neo4j cypher-shell -u $NEO4J_USER -p $NEO4J_PASSWORD "RETURN 1" >/dev/null 2>&1; then
        echo ""
        READY=true
        break
    fi

    sleep 2
    WAITED=$((WAITED + 2))
done

echo ""

if [ "$READY" = true ]; then
    print_success "Neo4j is ready! (took ${WAITED}s)"
else
    print_warning "Neo4j did not respond in time, but container is running"
    print_info "It may need more time to start. Check: docker logs finddr-neo4j"
fi

################################################################################
# Verify Connectivity
################################################################################

print_section "Verifying Connectivity"

# Test cypher-shell connection
print_info "Testing database connection..."

if docker exec finddr-neo4j cypher-shell -u $NEO4J_USER -p $NEO4J_PASSWORD "RETURN 'Connected' as status" 2>/dev/null | grep -q "Connected"; then
    print_success "Database connection successful"
else
    print_warning "Could not verify database connection"
    print_info "Container may still be initializing"
fi

# Get Neo4j version
NEO4J_VERSION=$(docker exec finddr-neo4j cypher-shell -u $NEO4J_USER -p $NEO4J_PASSWORD "CALL dbms.components() YIELD name, versions, edition UNWIND versions AS version RETURN version" 2>/dev/null | grep -v "version" | tr -d ' "' || echo "unknown")
if [ "$NEO4J_VERSION" != "unknown" ]; then
    print_info "Neo4j version: $NEO4J_VERSION"
fi

################################################################################
# Display Access Information
################################################################################

print_section "Neo4j Access Information"

print_success "Neo4j is running!"
echo ""
print_info "Access points:"
echo "  • Browser UI: http://localhost:7474"
echo "  • Bolt protocol: $NEO4J_URI"
echo ""
print_info "Credentials:"
echo "  • Username: $NEO4J_USER"
echo "  • Password: $NEO4J_PASSWORD"
echo ""
print_info "Useful commands:"
echo "  • View logs: docker logs finddr-neo4j"
echo "  • Stop Neo4j: docker stop finddr-neo4j"
echo "  • Restart: $0 --restart"
echo "  • Stop & remove: $0 --stop"
echo ""

################################################################################
# Create .env file for Graph-RAG
################################################################################

print_section "Creating .env Configuration"

GRAPHRAG_ENV="$GRAPHRAG_DIR/.env"

cat > "$GRAPHRAG_ENV" << EOF
# Neo4j Configuration
NEO4J_URI=$NEO4J_URI
NEO4J_USER=$NEO4J_USER
NEO4J_PASSWORD=$NEO4J_PASSWORD
NEO4J_DATABASE=$NEO4J_DATABASE

# Embeddings Configuration
EMBEDDING_BACKEND=$EMBEDDING_BACKEND
HF_MODEL_NAME=$EMBEDDING_MODEL

# Generated by: $SCRIPT_NAME
# Date: $(date '+%Y-%m-%d %H:%M:%S')
EOF

print_success "Created: $GRAPHRAG_ENV"
print_info "Graph-RAG will use these settings automatically"

# Mark as complete
mark_complete "$SCRIPT_NAME"

print_success "Neo4j setup complete!"
