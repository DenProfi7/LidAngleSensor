#!/bin/bash

# Lid Angle Sensor Installation Script
# This script builds and installs the Lid Angle Sensor application

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print colored messages
print_success() {
    echo -e "${GREEN}✓ $1${NC}"
}

print_error() {
    echo -e "${RED}✗ $1${NC}"
}

print_info() {
    echo -e "${YELLOW}ℹ $1${NC}"
}

echo "================================================"
echo "  Lid Angle Sensor Installation Script"
echo "================================================"
echo ""

# Check if Xcode is installed
print_info "Checking for Xcode installation..."
if ! command -v xcodebuild &> /dev/null; then
    print_error "Xcode is not installed or xcodebuild is not in PATH"
    echo ""
    echo "Please install Xcode from:"
    echo "  - Mac App Store, or"
    echo "  - https://developer.apple.com/xcode/"
    echo ""
    echo "After installing Xcode, run:"
    echo "  sudo xcode-select --switch /Applications/Xcode.app/Contents/Developer"
    exit 1
fi
print_success "Xcode found"

# Check if we're in the right directory
if [ ! -f "LidAngleSensor.xcodeproj/project.pbxproj" ]; then
    print_error "LidAngleSensor.xcodeproj not found in current directory"
    echo "Please run this script from the repository root directory"
    exit 1
fi

# Clean any previous builds
print_info "Cleaning previous builds..."
xcodebuild clean -project LidAngleSensor.xcodeproj -scheme LidAngleSensor -configuration Release > /dev/null 2>&1 || true
print_success "Clean complete"

# Build the application
print_info "Building LidAngleSensor..."
echo "This may take a few minutes..."
if xcodebuild -project LidAngleSensor.xcodeproj \
              -scheme LidAngleSensor \
              -configuration Release \
              build > /tmp/lidangle_build.log 2>&1; then
    print_success "Build successful"
else
    print_error "Build failed"
    echo "Check the log file at /tmp/lidangle_build.log for details"
    tail -n 20 /tmp/lidangle_build.log
    exit 1
fi

# Find the built application
print_info "Locating built application..."
APP_PATH=$(find ~/Library/Developer/Xcode/DerivedData -name "LidAngleSensor.app" -path "*/Release/*" 2>/dev/null | xargs ls -t 2>/dev/null | head -n 1)

if [ -z "$APP_PATH" ]; then
    print_error "Could not find built application"
    echo "The app should be in ~/Library/Developer/Xcode/DerivedData/LidAngleSensor-*/Build/Products/Release/"
    exit 1
fi
print_success "Found application at: $APP_PATH"

# Check if Applications folder is writable
INSTALL_PATH="/Applications/LidAngleSensor.app"
if [ -w "/Applications" ]; then
    USE_SUDO=""
else
    print_info "Administrator privileges required to copy to /Applications"
    USE_SUDO="sudo"
fi

# Remove old version if exists
if [ -d "$INSTALL_PATH" ]; then
    print_info "Found existing installation at $INSTALL_PATH"
    read -p "Remove existing installation? (y/N): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        print_info "Removing existing installation..."
        $USE_SUDO rm -rf "$INSTALL_PATH"
    else
        print_error "Installation cancelled by user"
        exit 1
    fi
fi

# Copy the application
print_info "Installing to /Applications..."
if [ -n "$USE_SUDO" ]; then
    echo "Administrator password may be required..."
fi

if $USE_SUDO cp -R "$APP_PATH" "$INSTALL_PATH" 2>/dev/null; then
    print_success "Installation successful!"
else
    EXIT_CODE=$?
    if [ $EXIT_CODE -eq 1 ] && [ -n "$USE_SUDO" ]; then
        print_error "Installation failed - sudo operation was cancelled or permission denied"
    else
        print_error "Installation failed with exit code $EXIT_CODE"
    fi
    exit 1
fi

# Remove quarantine attribute (helps with Gatekeeper)
print_info "Removing quarantine attributes..."
$USE_SUDO xattr -cr "$INSTALL_PATH" 2>/dev/null || true

echo ""
echo "================================================"
print_success "Installation Complete!"
echo "================================================"
echo ""
echo "The application has been installed to:"
echo "  $INSTALL_PATH"
echo ""
echo "To run the application:"
echo "  1. Open Finder and go to Applications"
echo "  2. Find 'LidAngleSensor'"
echo "  3. Right-click and select 'Open' (first time only)"
echo "  4. Click 'Open' in the security dialog"
echo ""
echo "For more information, see:"
echo "  - INSTALL.md (English)"
echo "  - INSTALL_RU.md (Russian)"
echo ""
