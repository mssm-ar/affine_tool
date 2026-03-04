#!/bin/bash

# Change to the directory containing tmp_chute.py
cd /root/120_new/affine

# Run warmup continuously
while true; do
    echo "=========================================="
    echo "Starting warmup: $(date)"
    echo "=========================================="
    
    chutes warmup d12bbf72-e447-58ca-a6bd-83e47b1f9b17
    
    EXIT_CODE=$?
    echo ""
    echo "Warmup finished at: $(date)"
    echo "Exit code: $EXIT_CODE"
    echo ""
    
    # If warmup succeeds, no need to retry immediately
    if [ $EXIT_CODE -eq 0 ]; then
        echo "Warmup completed successfully. Waiting 10 seconds before next run..."
        sleep 10
    else
        echo "Warmup failed. Waiting 30 seconds before retry..."
        sleep 30
    fi
done
