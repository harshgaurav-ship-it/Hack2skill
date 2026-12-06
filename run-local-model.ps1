$ErrorActionPreference = "Stop"

$projectRoot = $PSScriptRoot
$python = Join-Path $projectRoot ".venv\Scripts\python.exe"
$ollamaHome = Join-Path $env:LOCALAPPDATA "Programs\Ollama"
$ollama = Join-Path $ollamaHome "ollama.exe"
$dockerHome = Join-Path $env:LOCALAPPDATA "Programs\DockerDesktop\resources\bin"
$modelName = "taskforge-qwen2.5-coder:3b"

if (-not (Test-Path -LiteralPath $python)) {
    throw "TaskForge's virtual environment was not found at $python."
}
if (-not (Test-Path -LiteralPath $ollama)) {
    throw "Ollama is not installed at $ollama."
}

try {
    $tags = Invoke-RestMethod -Uri "http://127.0.0.1:11434/api/tags" -TimeoutSec 5
} catch {
    throw "Ollama is not running. Start Ollama Desktop or run 'ollama serve', then run this script again."
}
if (-not ($tags.models | Where-Object { $_.name -eq $modelName })) {
    throw "The TaskForge model profile is not installed. Run 'ollama create $modelName -f ollama/Modelfile' from this project folder."
}

# These process-only settings select local Ollama and leave the user's .env file untouched.
$env:TASKFORGE_MODEL_API_BASE = "http://127.0.0.1:11434/v1"
$env:TASKFORGE_MODEL_API_KEY = ""
$env:TASKFORGE_MODEL_NAME = $modelName
$pathEntries = @($projectRoot + "\.venv\Scripts", $ollamaHome)
if (Test-Path -LiteralPath $dockerHome) {
    $pathEntries += $dockerHome
}
$env:Path = (($pathEntries + $env:Path) -join ";")

& $python (Join-Path $projectRoot "run.py")
