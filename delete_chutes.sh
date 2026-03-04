#!/bin/bash

CHUTES=(
    "c4b052ab-27db-5a46-872c-b72cba1cbd5c"
    "eb4e24f5-c602-5b81-9163-ffc08369d66f"
    "9859a6d3-3927-524a-be84-7156177660e3"
    "8ad32c21-097f-5edb-a892-514ca3bb92bc"
    "32566300-1471-5450-a4f8-76441678527a"
    "60b35fff-42d6-58d3-93a4-509307ac2c20"
    "c21f0995-d65e-59d8-a236-59af8475c1b5"
    "b645efc7-e5c3-51c2-bed3-2386a047e73e"
    "8802dfb2-0dd3-5ee7-8b94-6bc1c2eef2e1"
    "1d40c0e3-ac47-5751-a6c6-4459b5a5268c"
    "e7fa0ad7-51c2-5620-a698-f81fa833d899"
    "bee14ba1-f715-5185-99ee-407c381dcc7c"
    "3fbe508e-3f57-576f-a4c1-c30b90b994cf"
    "a566ab12-895b-5f4a-9a24-7d17ea28f268"
    "e5aa6e8f-0442-5158-b15c-e8acde2052a8"
    "cfc75441-bfa4-547f-bf63-22efe7daa848"
    "db6de196-947b-5238-969e-7bb415dff67a"
    "1ca69a89-01ea-595e-96e8-f543e3d372f5"
    "0c23bb87-7864-5a02-9622-c002a90a0efb"
    "04cbe760-0667-57f2-b0ff-73bc8fb1e19d"
)

echo "========================================================================"
echo "🗑️  DELETING ${#CHUTES[@]} CHUTES"
echo "========================================================================"
echo ""

SUCCESS=0
FAILED=0

for i in "${!CHUTES[@]}"; do
    CHUTE_ID="${CHUTES[$i]}"
    NUM=$((i + 1))
    
    echo "[$NUM/${#CHUTES[@]}] Deleting: $CHUTE_ID"
    
    if chutes delete "$CHUTE_ID" 2>&1 | grep -q "Successfully"; then
        echo "    ✅ Deleted successfully"
        ((SUCCESS++))
    else
        echo "    ⚠️  Failed or already deleted"
        ((FAILED++))
    fi
    
    # Small delay to avoid rate limiting
    sleep 0.5
done

echo ""
echo "========================================================================"
echo "📊 DELETION SUMMARY"
echo "========================================================================"
echo "Total chutes: ${#CHUTES[@]}"
echo "✅ Successfully deleted: $SUCCESS"
echo "⚠️  Failed/Already deleted: $FAILED"
echo "========================================================================"
