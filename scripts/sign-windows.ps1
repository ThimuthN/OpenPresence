# Run on a trusted signing workstation against staged release artifacts only.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Path,
    [Parameter(Mandatory)][ValidatePattern('^[A-Fa-f0-9]{40}$')][string]$Thumbprint,
    [uri]$TimestampUrl,
    [switch]$VerifyOnly
)
$ErrorActionPreference = 'Stop'
$file = Get-Item -LiteralPath $Path
if ($file.PSIsContainer -or $file.Extension -ne '.exe' -or
    ($file.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
    throw 'Expected a staged Windows executable.'
}
$tool = Get-ChildItem "${env:ProgramFiles(x86)}\Windows Kits\10\bin\*\x64\signtool.exe" |
    Sort-Object { [version]$_.Directory.Parent.Name } -Descending | Select-Object -First 1
if (!$tool) { throw 'Install the Windows SDK signing tools.' }
if (!$VerifyOnly) {
    if (!$TimestampUrl -or !$TimestampUrl.IsAbsoluteUri -or $TimestampUrl.Scheme -ne 'https' -or $TimestampUrl.UserInfo) {
        throw 'Supply the approved HTTPS RFC 3161 timestamp URL.'
    }
    $cert = Get-ChildItem Cert:\CurrentUser\My -CodeSigningCert |
        Where-Object { $_.Thumbprint -eq $Thumbprint -and $_.HasPrivateKey }
    if (!$cert -or !$cert.Verify()) { throw 'No trusted signing certificate with a private key matched.' }
    if ((Get-AuthenticodeSignature -LiteralPath $file.FullName).Status -ne 'NotSigned') {
        throw 'Refusing to overwrite an existing signature.'
    }
    & $tool.FullName sign /sha1 $Thumbprint /fd SHA256 /tr $TimestampUrl.AbsoluteUri /td SHA256 $file.FullName
    if ($LASTEXITCODE -ne 0) { throw 'Signing failed. Discard this staged copy.' }
}
& $tool.FullName verify /pa /all /tw $file.FullName
if ($LASTEXITCODE -ne 0) { throw 'Signature or timestamp verification failed.' }
$signature = Get-AuthenticodeSignature -LiteralPath $file.FullName
if ($signature.Status -ne 'Valid' -or !$signature.TimeStamperCertificate -or
    $signature.SignerCertificate.Thumbprint -ne $Thumbprint) {
    throw 'Expected a valid timestamped signature from the specified publisher certificate.'
}
Get-FileHash -Algorithm SHA256 -LiteralPath $file.FullName
