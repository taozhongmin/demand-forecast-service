#!/bin/bash
# organize.sh - Organize demand-forecast folder for GitHub push
# Run this script: bash organize.sh

echo "📁 Organizing demand-forecast folder..."

# Create directories
echo "Creating directories..."
mkdir -p docs examples

# Move documentation to docs/
echo "Moving documentation to docs/..."
[ -f "COMPLETE_SETUP_GUIDE.md" ] && mv COMPLETE_SETUP_GUIDE.md docs/SETUP_GUIDE.md
[ -f "CI-CD-README.md" ] && mv CI-CD-README.md docs/CI_CD_README.md
[ -f "MONTHLY_REFRESH_README.md" ] && mv MONTHLY_REFRESH_README.md docs/MONTHLY_REFRESH.md

# Move examples to examples/
echo "Moving examples to examples/..."
[ -f "USAGE_EXAMPLES.py" ] && mv USAGE_EXAMPLES.py examples/basic_usage.py
[ -f "test_auto_mode.py" ] && mv test_auto_mode.py examples/test_auto_mode.py
[ -f "demo_monthly_refresh.py" ] && mv demo_monthly_refresh.py examples/demo_monthly_refresh.py

# Add .gitkeep files
echo "Adding .gitkeep files..."
touch models/.gitkeep
touch dashboard_data/.gitkeep
touch sales_data/.gitkeep

# Create LICENSE if it doesn't exist
if [ ! -f "LICENSE" ]; then
    echo "Creating LICENSE file..."
    cat > LICENSE << 'EOF'
MIT License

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
EOF
fi

echo ""
echo "✅ Organization complete!"
echo ""
echo "📂 Folder structure:"
echo "  docs/               - Documentation"
echo "  examples/           - Example scripts"
echo "  tests/              - Test files"
echo "  sales_data/         - Training data"
echo "  models/             - Trained models (Git ignored)"
echo "  dashboard_data/     - Dashboard exports (Git ignored)"
echo "  .github/workflows/  - CI/CD pipelines"
echo ""
echo "🚀 Ready to push to GitHub!"
echo ""
echo "Next steps:"
echo "  1. Review the organized structure: ls -la"
echo "  2. Stage changes: git add ."
echo "  3. Commit: git commit -m 'Organize project structure for GitHub'"
echo "  4. Push: git push -u origin main"
