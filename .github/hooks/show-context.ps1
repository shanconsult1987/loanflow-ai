
# Read JSON input sent by GitHub Copilot
$rawInput = [Console]::In.ReadToEnd()

try {
    $eventData = $rawInput | ConvertFrom-Json
}
catch {
    Write-Output "{}"
    exit 0
}

# Read the actual model-facing prompt
$prompt = $eventData.transformedPrompt

if ($null -eq $prompt) {
    Write-Output "{}"
    exit 0
}

# Configure this value according to your selected model
$contextWindow = 128000

# Estimate tokens: approximately 4 characters per token
$estimatedTokens = [math]::Ceiling($prompt.Length / 4)

$percentage = [math]::Round(
    ($estimatedTokens / $contextWindow) * 100,
    2
)

# Add context information to the model-facing prompt
$contextInfo = @"
[CONTEXT WINDOW ESTIMATE]
Configured context limit: $contextWindow tokens
Estimated prompt tokens: $estimatedTokens
Estimated context usage: $percentage%

IMPORTANT:
This is an estimate of the transformed prompt only.
It is NOT the actual remaining context or total conversation usage.

"@

$result = @{
    modifiedTransformedPrompt = $contextInfo + $prompt
}

# Return only valid JSON to Copilot
ConvertTo-Json -InputObject $result -Depth 5 -Compress
