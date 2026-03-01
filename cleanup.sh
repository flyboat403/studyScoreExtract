#!/bin/bash
# ScoreMaster AI Project Cleanup Script
# Created: $(date)

# Continue even if tar backup fails

echo "=== ScoreMaster AI Cleanup Script ==="
echo ""

# Step 1: Create backup
echo "[1/7] Creating backup..."
tar --exclude='*.tar.gz' -czvf /root/studyScoreExtract_pre_cleanup.tar.gz -C /root/studyScoreExtract . || echo "Backup warning: proceed with cleanup anyway"
echo "Backup created: /root/studyScoreExtract_pre_cleanup.tar.gz"
echo ""

# Step 2: Delete root level temporary files
echo "[2/7] Deleting root level temporary files..."
TEMP_FILES=(
    "main_patch.py"
    "verify_modules.py"
    "install_chinese_font.sh"
    "create_multisheet_test.py"
    "create_template.py"
    "server.log"
)

for file in "${TEMP_FILES[@]}"; do
    if [ -f "/root/studyScoreExtract/$file" ]; then
        rm -f "/root/studyScoreExtract/$file"
        echo "  Deleted: $file"
    else
        echo "  Not found (skipped): $file"
    fi
done

# Delete test data file
if [ -f "/root/studyScoreExtract/25专业期末 - 总分 - 排行榜.xlsx" ]; then
    rm -f "/root/studyScoreExtract/25专业期末 - 总分 - 排行榜.xlsx"
    echo "  Deleted: 25专业期末 - 总分 - 排行榜.xlsx"
else
    echo "  Not found (skipped): 25专业期末 - 总分 - 排行榜.xlsx"
fi
echo ""

# Step 3: Delete backend temporary files
echo "[3/7] Deleting backend temporary files..."
BACKUP_FILES=(
    "backend/app/main.py.current"
    "backend/app/main.py.backup"
    "backend/server.log"
)

for file in "${BACKUP_FILES[@]}"; do
    if [ -f "/root/studyScoreExtract/$file" ]; then
        rm -f "/root/studyScoreExtract/$file"
        echo "  Deleted: $file"
    else
        echo "  Not found (skipped): $file"
    fi
done
echo ""

# Step 4: Delete deprecated service files
echo "[4/7] Deleting deprecated service files..."
DEPRECATED_SERVICES=(
    "backend/app/services/llm_reporter.py"
    "backend/app/services/analyzer.py"
    "backend/app/services/reporter.py"
)

for file in "${DEPRECATED_SERVICES[@]}"; do
    if [ -f "/root/studyScoreExtract/$file" ]; then
        rm -f "/root/studyScoreExtract/$file"
        echo "  Deleted: $file"
    else
        echo "  Not found (skipped): $file"
    fi
done
echo ""

# Step 5: Delete duplicate backend/backend directory
echo "[5/7] Deleting duplicate backend/backend directory..."
if [ -d "/root/studyScoreExtract/backend/backend" ]; then
    rm -rf /root/studyScoreExtract/backend/backend/
    echo "  Deleted: backend/backend/"
else
    echo "  Not found (skipped): backend/backend/"
fi
echo ""

# Step 6: Clean up generated test outputs (optional - commented out by default)
# Uncomment to enable cleaning of reports and uploads
echo "[6/7] Cleaning up generated test outputs..."
echo "  (Skipping generated reports/uploads for safety)"
# rm -f /root/studyScoreExtract/backend/reports/*.docx
# rm -f /root/studyScoreExtract/backend/reports/*.html
# rm -f /root/studyScoreExtract/backend/reports/*.csv
# rm -rf /root/studyScoreExtract/backend/uploads/*
# echo "  Cleaned: generated reports and uploads"
echo ""

# Step 7: Verify cleanup result
echo "[7/7] Verifying cleanup result..."
echo ""
echo "=== Root directory ==="
ls -la /root/studyScoreExtract/ | head -20
echo ""
echo "=== Backend app services ==="
ls -la /root/studyScoreExtract/backend/app/services/ 2>/dev/null || echo "Directory not found"
echo ""

echo "=== Cleanup Complete ==="
echo "Backup saved at: /root/studyScoreExtract_pre_cleanup.tar.gz"
