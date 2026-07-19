@echo off
REM Build VideoTextExtractor.exe locally on Windows.
REM Requires: Python 3.9+, and Tesseract-OCR installed
REM   (https://github.com/UB-Mannheim/tesseract/wiki), default path
REM   "C:\Program Files\Tesseract-OCR".

setlocal
set TESSERACT_DIR=C:\Program Files\Tesseract-OCR

pip install -r requirements.txt

if exist "%TESSERACT_DIR%\tesseract.exe" (
    pyinstaller --noconfirm --onefile --windowed --name VideoTextExtractor ^
        --add-data "%TESSERACT_DIR%;tesseract" ^
        video_text_extractor.py
) else (
    echo Tesseract-OCR not found at "%TESSERACT_DIR%".
    echo Building without bundling it - install Tesseract-OCR separately on any machine that runs the exe.
    pyinstaller --noconfirm --onefile --windowed --name VideoTextExtractor video_text_extractor.py
)

echo.
echo Build complete: dist\VideoTextExtractor.exe
endlocal
