# Builds dist\Avatar-Swipe.exe (single file, own window, no console)
$d = $PSScriptRoot
$data = 'index.html','icon.ico','meta.json','sprites.json' | ForEach-Object { '--add-data', "$d\$_;." }
python -m PyInstaller --noconfirm --onefile --windowed --name Avatar-Swipe --icon "$d\icon.ico" @data `
  --workpath "$env:TEMP\as-build" --specpath "$env:TEMP\as-build" --distpath "$d\dist" "$d\app.py"
