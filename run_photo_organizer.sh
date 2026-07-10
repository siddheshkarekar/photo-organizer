#!/bin/bash

# Photo Organizer Launcher for Mac/Linux

echo "Starting Photo Organizer..."
echo ""

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "ERROR: Python 3 is not installed"
    echo ""
    echo "Install Python using:"
    echo "  macOS: brew install python3"
    echo "  Ubuntu/Debian: sudo apt-get install python3"
    echo "  Fedora: sudo dnf install python3"
    exit 1
fi

# Check if Pillow is installed, install if needed
python3 -c "import PIL" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "Installing required package (Pillow)..."
    pip3 install Pillow --break-system-packages 2>/dev/null || pip3 install Pillow
fi

# Run the application
python3 photo_organizer.py
