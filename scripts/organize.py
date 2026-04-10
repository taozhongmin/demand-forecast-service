#!/usr/bin/env python3
"""
organize.py - Organize demand-forecast folder for GitHub push
Run with: python organize.py
"""

import os
import shutil
from pathlib import Path

def organize_project():
    """Organize project folder structure."""
    
    print("📁 Organizing demand-forecast folder...")
    
    # Create directories
    print("\nCreating directories...")
    os.makedirs('docs', exist_ok=True)
    os.makedirs('examples', exist_ok=True)
    
    # Move documentation to docs/
    print("Moving documentation to docs/...")
    moves = {
        'COMPLETE_SETUP_GUIDE.md': 'docs/SETUP_GUIDE.md',
        'CI-CD-README.md': 'docs/CI_CD_README.md',
        'MONTHLY_REFRESH_README.md': 'docs/MONTHLY_REFRESH.md',
    }
    
    for src, dst in moves.items():
        if Path(src).exists():
            shutil.move(src, dst)
            print(f"  ✓ {src} → {dst}")
    
    # Move examples to examples/
    print("\nMoving examples to examples/...")
    example_moves = {
        'USAGE_EXAMPLES.py': 'examples/basic_usage.py',
        'test_auto_mode.py': 'examples/test_auto_mode.py',
        'demo_monthly_refresh.py': 'examples/demo_monthly_refresh.py',
    }
    
    for src, dst in example_moves.items():
        if Path(src).exists():
            shutil.move(src, dst)
            print(f"  ✓ {src} → {dst}")
    
    # Add .gitkeep files
    print("\nAdding .gitkeep files...")
    for folder in ['models', 'dashboard_data', 'sales_data']:
        gitkeep = Path(folder) / '.gitkeep'
        if not gitkeep.exists():
            gitkeep.touch()
            print(f"  ✓ {folder}/.gitkeep")
    
    # Create LICENSE if it doesn't exist
    if not Path('LICENSE').exists():
        print("\nCreating LICENSE file...")
        license_text = """MIT License

Copyright (c) 2024

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT.
"""
        with open('LICENSE', 'w') as f:
            f.write(license_text)
        print("  ✓ LICENSE")
    
    # Print summary
    print("\n" + "="*60)
    print("✅ Organization complete!")
    print("="*60)
    print("\n📂 Folder structure:")
    print("  docs/               - Documentation")
    print("  examples/           - Example scripts")
    print("  tests/              - Test files")
    print("  sales_data/         - Training data")
    print("  models/             - Trained models (Git ignored)")
    print("  dashboard_data/     - Dashboard exports (Git ignored)")
    print("  .github/workflows/  - CI/CD pipelines")
    print("\n🚀 Ready to push to GitHub!")
    print("\n📋 Next steps:")
    print("  1. Review structure:  dir (Windows) or ls -la (Mac/Linux)")
    print("  2. Check git status:  git status")
    print("  3. Stage changes:     git add .")
    print("  4. Commit:            git commit -m 'Organize project structure'")
    print("  5. Push:              git push -u origin main")
    print("\n" + "="*60 + "\n")

if __name__ == '__main__':
    organize_project()
