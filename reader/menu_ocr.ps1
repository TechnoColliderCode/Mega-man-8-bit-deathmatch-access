# Menu OCR helper for the MM8BDM Access reader.
# Reads image paths from stdin (one per line) and prints the text lines found
# in each image:  T<TAB>x<TAB>y<TAB>w<TAB>h<TAB>text   ...  END
param()
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
function Await($WinRtTask, $ResultType) {
  $asTask = $asTaskGeneric.MakeGenericMethod($ResultType)
  $netTask = $asTask.Invoke($null, @($WinRtTask))
  $netTask.Wait(-1) | Out-Null
  $netTask.Result
}
$null = [Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics.Imaging, ContentType = WindowsRuntime]
$null = [Windows.Media.Ocr.OcrEngine, Windows.Media.Ocr, ContentType = WindowsRuntime]
$engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
if (-not $engine) {
  Write-Output 'E'
  Write-Output 'END'
  [Console]::Out.Flush()
  exit 1
}
while ($true) {
  $path = [Console]::In.ReadLine()
  if ($path -eq $null) { break }
  $path = $path.Trim()
  if ($path -eq '') { continue }
  try {
    $file = Await ([Windows.Storage.StorageFile]::GetFileFromPathAsync($path.Replace('/', '\'))) ([Windows.Storage.StorageFile])
    $stream = Await ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
    $decoder = Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
    $bitmap = Await ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
    $result = Await ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
    $bitmap.Dispose()
    $stream.Dispose()
    foreach ($line in $result.Lines) {
      $minx = 1e9; $miny = 1e9; $maxx = 0; $maxy = 0
      foreach ($w in $line.Words) {
        $r = $w.BoundingRect
        if ($r.X -lt $minx) { $minx = $r.X }
        if ($r.Y -lt $miny) { $miny = $r.Y }
        if ($r.X + $r.Width -gt $maxx) { $maxx = $r.X + $r.Width }
        if ($r.Y + $r.Height -gt $maxy) { $maxy = $r.Y + $r.Height }
      }
      $text = ($line.Words | ForEach-Object { $_.Text }) -join ' '
      Write-Output ("T`t{0}`t{1}`t{2}`t{3}`t{4}" -f [int]$minx, [int]$miny, [int]($maxx - $minx), [int]($maxy - $miny), $text)
    }
  } catch {
    Write-Output ("E`t" + $_.Exception.Message)
  }
  Write-Output 'END'
  [Console]::Out.Flush()
}
