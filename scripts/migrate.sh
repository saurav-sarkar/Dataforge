#!/bin/bash
#
# DataForge AI DASM - Migration Helper Script
# Manages migrations for both Platform and Client Data databases
#

set -e  # Exit on error

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

cd "$PROJECT_DIR"

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Function to print colored output
print_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Function to run migration on a specific database
migrate_db() {
    local db_name=$1
    local command=$2
    local args=$3
    
    print_info "Running migration on ${db_name} database: ${command} ${args}"
    alembic -x db=${db_name} ${command} ${args}
}

# Function to show usage
usage() {
    cat << EOF
Usage: $0 <command> [args]

Commands:
    upgrade [revision]    - Upgrade databases to specified revision (default: head)
    downgrade [revision]  - Downgrade databases to specified revision
    current               - Show current revision for each database
    history               - Show migration history
    stamp <revision>      - Mark databases as being at specified revision (without running migrations)
    
    platform <cmd> [args] - Run command only on Platform database
    client <cmd> [args]   - Run command only on Client Data database

Examples:
    $0 upgrade head                    # Upgrade both databases to latest
    $0 downgrade -1                    # Downgrade both databases by one revision
    $0 current                         # Show current revision for both
    $0 platform upgrade head           # Upgrade only Platform database
    $0 client current                  # Show current revision of Client Data database

EOF
    exit 1
}

# Parse command
if [ $# -eq 0 ]; then
    usage
fi

COMMAND=$1
shift

case "$COMMAND" in
    upgrade)
        REVISION=${1:-head}
        print_info "Upgrading both databases to: $REVISION"
        migrate_db "platform" "upgrade" "$REVISION"
        migrate_db "client_data" "upgrade" "$REVISION"
        print_info "✅ Both databases upgraded successfully!"
        ;;
        
    downgrade)
        if [ $# -eq 0 ]; then
            print_error "Downgrade requires a revision argument"
            usage
        fi
        REVISION=$1
        print_warn "Downgrading both databases to: $REVISION"
        read -p "Are you sure? This may result in data loss. (yes/no) " -n 3 -r
        echo
        if [[ $REPLY =~ ^yes$ ]]; then
            migrate_db "client_data" "downgrade" "$REVISION"
            migrate_db "platform" "downgrade" "$REVISION"
            print_info "✅ Both databases downgraded"
        else
            print_info "Cancelled"
        fi
        ;;
        
    current)
        print_info "Platform Database:"
        migrate_db "platform" "current" ""
        echo ""
        print_info "Client Data Database:"
        migrate_db "client_data" "current" ""
        ;;
        
    history)
        print_info "Migration history (both databases share same versions):"
        alembic history
        ;;
        
    stamp)
        if [ $# -eq 0 ]; then
            print_error "Stamp requires a revision argument"
            usage
        fi
        REVISION=$1
        print_warn "Marking both databases as: $REVISION"
        migrate_db "platform" "stamp" "$REVISION"
        migrate_db "client_data" "stamp" "$REVISION"
        print_info "✅ Both databases stamped"
        ;;
        
    platform)
        if [ $# -eq 0 ]; then
            print_error "Platform command requires additional arguments"
            usage
        fi
        SUB_COMMAND=$1
        shift
        ARGS="$*"
        migrate_db "platform" "$SUB_COMMAND" "$ARGS"
        ;;
        
    client)
        if [ $# -eq 0 ]; then
            print_error "Client command requires additional arguments"
            usage
        fi
        SUB_COMMAND=$1
        shift
        ARGS="$*"
        migrate_db "client_data" "$SUB_COMMAND" "$ARGS"
        ;;
        
    *)
        print_error "Unknown command: $COMMAND"
        usage
        ;;
esac
