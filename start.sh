#!/bin/bash

# AJE Chatbot - Quick Start Script
# This script helps to quickly set up and run the AJE Chatbot

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print colored output
print_color() {
    echo -e "${2}${1}${NC}"
}

# Function to check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Header
print_color "=====================================" "$GREEN"
print_color "   AJE Chatbot - Quick Start Setup   " "$GREEN"
print_color "=====================================" "$GREEN"
echo

# Check prerequisites
print_color "Checking prerequisites..." "$YELLOW"

if ! command_exists docker; then
    print_color "Error: Docker is not installed" "$RED"
    echo "Please install Docker from https://docs.docker.com/get-docker/"
    exit 1
fi

if ! command_exists docker-compose; then
    print_color "Error: Docker Compose is not installed" "$RED"
    echo "Please install Docker Compose from https://docs.docker.com/compose/install/"
    exit 1
fi

print_color "✓ Docker and Docker Compose are installed" "$GREEN"

# Check for .env file
if [ ! -f .env ]; then
    print_color "Creating .env file from template..." "$YELLOW"
    cp .env.example .env
    
    print_color "⚠️  Please edit .env file and add your OpenAI API key" "$YELLOW"
    echo "Opening .env file for editing..."
    
    # Try to open with default editor
    if command_exists nano; then
        nano .env
    elif command_exists vim; then
        vim .env
    else
        print_color "Please manually edit .env file and add your OPENAI_API_KEY" "$YELLOW"
        echo "Press Enter when done..."
        read
    fi
fi

# Check if OpenAI API key is set
if grep -q "your_openai_api_key_here" .env; then
    print_color "Warning: OpenAI API key not configured in .env file" "$RED"
    echo "The application will not work without a valid API key"
    echo "Do you want to continue anyway? (y/n)"
    read -r response
    if [[ ! "$response" =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

print_color "Starting in DEVELOPMENT mode..." "$GREEN"
docker-compose up --build -d
COMPOSE_FILE="docker-compose.yml"

# Wait for services to be ready
print_color "Waiting for services to start..." "$YELLOW"
sleep 10

# Check service health
print_color "Checking service health..." "$YELLOW"

# Check backend
if curl -f http://localhost:8000/health >/dev/null 2>&1; then
    print_color "✓ Backend is running" "$GREEN"
else
    print_color "⚠ Backend might still be starting..." "$YELLOW"
fi

# Check frontend
if curl -f http://localhost:3000 >/dev/null 2>&1; then
    print_color "✓ Frontend is running" "$GREEN"
else
    print_color "⚠ Frontend might still be starting..." "$YELLOW"
fi

# Auto trigger processing of local sample data endpoints (optional, comment to skip)
print_color "Triggering sample data processing (PDF & images)..." "$YELLOW"
curl -s -X POST http://localhost:8000/api/v1/process/sample-pdf >/dev/null || true
curl -s -X POST http://localhost:8000/api/v1/process/sample-images >/dev/null || true

# Show access information
echo
print_color "=====================================" "$GREEN"
print_color "   AJE Chatbot is now running! 🚀    " "$GREEN"
print_color "=====================================" "$GREEN"
echo
print_color "Access the application at:" "$YELLOW"
print_color "  • Frontend: http://localhost:3000" "$GREEN"
print_color "  • API Docs: http://localhost:8000/docs" "$GREEN"
print_color "  • API:      http://localhost:8000/api/v1" "$GREEN"
echo
print_color "Useful commands:" "$YELLOW"
echo "  • View logs:        docker-compose -f $COMPOSE_FILE logs -f"
echo "  • Stop services:    docker-compose -f $COMPOSE_FILE down"
echo "  • Restart services: docker-compose -f $COMPOSE_FILE restart"
echo
print_color "Enjoy using AJE Chatbot! 🎉" "$GREEN"
