#!/bin/bash
# Quick activation script for the virtual environment

source "$(cd "$(dirname "$0")" && pwd)/venv/bin/activate"
echo "✓ Virtual environment activated!"
echo "To deactivate, run: deactivate"
