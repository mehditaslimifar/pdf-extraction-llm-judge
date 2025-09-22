@echo off
echo Creating GitHub repository and pushing code...

cd C:\Projects\UBS\Docupload\pdf_extraction_poc

echo.
echo Step 1: Authenticating with GitHub
echo Please follow the prompts to authenticate...
"C:\Program Files\GitHub CLI\gh.exe" auth login

echo.
echo Step 2: Creating repository on GitHub...
"C:\Program Files\GitHub CLI\gh.exe" repo create pdf-extraction-llm-judge --public --description "PDF Extraction LLM Judge System - Evaluates PDF extraction methods using GPT-4o" --source=. --remote=origin --push

echo.
echo Done! Your repository should now be available at:
echo https://github.com/mehditaslimifar/pdf-extraction-llm-judge
echo.
pause