#!/bin/bash

# Install required build tools
sudo apt-get update
sudo apt-get install -y python3-dev build-essential

# Create a virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Install required Python packages
pip install setuptools wheel

# Build the extension
python setup.py build_ext --inplace

# Move the built extension to the correct location
mv othello_ai*.so src/

echo "Build complete! The extension has been installed in the src directory." 