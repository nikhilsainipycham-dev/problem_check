@echo off
cd /d "%~dp0"
echo Checking Hindi Piper voice models...
if exist "models\hi_IN-pratham-medium.onnx" (echo [OK] Male model) else (echo [MISSING] models\hi_IN-pratham-medium.onnx)
if exist "models\hi_IN-pratham-medium.onnx.json" (echo [OK] Male config) else (echo [MISSING] models\hi_IN-pratham-medium.onnx.json)
if exist "models\hi_IN-priyamvada-medium.onnx" (echo [OK] Female model) else (echo [MISSING] models\hi_IN-priyamvada-medium.onnx)
if exist "models\hi_IN-priyamvada-medium.onnx.json" (echo [OK] Female config) else (echo [MISSING] models\hi_IN-priyamvada-medium.onnx.json)
pause
