# Run RAGAS evaluation with cost optimization
# Usage: powershell -ExecutionPolicy Bypass -File run_ragas_with_key.ps1

$apiKey = @"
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
"@

$env:OPENAI_API_KEY = $apiKey.Trim()

Write-Host "🔑 API key set (session-only, will not persist)" -ForegroundColor Green
Write-Host "🚀 Starting RAGAS evaluation with GPT-3.5-turbo (cost-optimized)..." -ForegroundColor Cyan
Write-Host ""

python scripts/run_ragas_evaluation_cost_optimized.py --results results/experiments/all_experiments_results.csv --out_dir results/experiments --model gpt-3.5-turbo

Write-Host ""
Write-Host "✅ RAGAS evaluation completed" -ForegroundColor Green
Write-Host "💡 Note: API key is cleared when this PowerShell session closes" -ForegroundColor Yellow
