"""
Pytest configuration for tests.
Sets up Python path to include src directory for imports.
"""

import sys
from pathlib import Path

# Add src directory to path so imports work correctly
src_path = Path(__file__).parent.parent / 'src'
sys.path.insert(0, str(src_path))
