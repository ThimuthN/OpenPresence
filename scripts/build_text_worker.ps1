# Run from a Visual Studio x64 developer shell. Headers match the pinned Vulkan archive.
param([Parameter(Mandatory)][string]$Headers)
$ErrorActionPreference = 'Stop'
$digests = @{
    'ggml-alloc.h' = 'D114067F9099C4A0E2BBC0625C676D4894D9CF0EA27168EE072C7DE0E71BB51D'
    'ggml-backend.h' = '31879E16308B7894F2156D34D0FB4FBF62E919C11799EBE656E5F9B2D2415052'
    'ggml-cpu.h' = '316279E004CDEB8E6EF78599ACB602BF79A8ABDF897FED9FD1914808C1518C6E'
    'ggml-opt.h' = '3586DE1BC8A934B5C72339E2B6937B0641E8F149B512231E666F67DE0736EEA2'
    'ggml.h' = '2C37AE7E63C6B1DB28891FEA892D5001D24C27B9BC13DFAD8B487F3909B2BA35'
    'gguf.h' = '108CB431B4E2C04E1FF1F1F21A8588A019DA7D1F24CECA610D0D1FF0E24769FA'
    'llama.h' = '95139E4ABB8300C3D2B13B37499A834BF8CF1A3BB00A53B93F133AB48632C8A4'
}
$revision = '88405c1afe4557e6e90e078650d94d61a3a568aa'
$base = "https://raw.githubusercontent.com/ggml-org/llama.cpp/$revision"
$dir = New-Item -ItemType Directory -Path $Headers -Force
foreach ($entry in $digests.GetEnumerator()) {
    $file = Join-Path $dir.FullName $entry.Key
    if (!(Test-Path -LiteralPath $file)) {
        $sub = if ($entry.Key -eq 'llama.h') { 'include' } else { 'ggml/include' }
        Invoke-WebRequest "$base/$sub/$($entry.Key)" -OutFile $file
    }
    if ((Get-FileHash -LiteralPath $file).Hash -ne $entry.Value) {
        throw "Unexpected header digest for $file"
    }
}
$native = Join-Path $PSScriptRoot '../native'
$bin = New-Item -ItemType Directory -Path "$native/bin" -Force
& cl.exe /nologo /std:c++17 /EHsc /O2 /MT /I $dir.FullName "$native/text_worker.cpp" "/Fo:$($bin.FullName)/text_worker.obj" "/Fe:$($bin.FullName)/op-text.exe"
if ($LASTEXITCODE -ne 0) { throw 'Text worker build failed' }
