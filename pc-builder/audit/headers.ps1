# Read-only, independent .NET PE/CLR metadata audit (never loads/executes an assembly).
param([Parameter(Mandatory)][string]$Project, [string]$Cache)
$ErrorActionPreference = 'Stop'
function Read-Header([System.IO.FileInfo]$File) {
    $bytes = [IO.File]::ReadAllBytes($File.FullName)
    $stream = [IO.MemoryStream]::new($bytes, $false)
    $reader = [System.Reflection.PortableExecutable.PEReader]::new($stream)
    try {
        $h = $reader.PEHeaders
        if (!$reader.HasMetadata -or $null -eq $h.CorHeader) { return }
        $md = [System.Reflection.Metadata.PEReaderExtensions]::GetMetadataReader($reader)
        if (!$md.IsAssembly) { return }
        $ad = $md.GetAssemblyDefinition()
        $bits = [int]$h.CoffHeader.Characteristics
        [PSCustomObject]@{
            name=$File.Name; assembly=$md.GetString($ad.Name); sha=([Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($bytes))).ToLowerInvariant();
            bits=$bits; offset=$h.CoffHeaderStartOffset+18; entry=$h.CorHeader.EntryPointTokenOrRelativeVirtualAddress;
            dll=[bool]($bits -band 0x2000); flags=[int]$h.CorHeader.Flags; strong=$h.CorHeader.StrongNameSignatureDirectory.Size;
            cert=$h.PEHeader.CertificateTableDirectory.Size; publicKeyLength=$md.GetBlobBytes($ad.PublicKey).Length
        }
    } finally { $reader.Dispose(); $stream.Dispose() }
}
$originals = @(Get-ChildItem (Join-Path $Project Assets) -Recurse -File -Filter '*.dll' | Sort-Object Name | ForEach-Object { Read-Header $_ })
foreach ($r in $originals) { Write-Output "::notice title=Source assembly header::$(ConvertTo-Json $r -Compress)" }
if ($Cache -and (Test-Path $Cache)) {
    $dlls = @(Get-ChildItem $Cache -Recurse -Filter '*.dll' -File)
    $roots = @(Get-ChildItem $Cache -Recurse -Filter '*.rsp' -File | Where-Object { $_.Length -lt 10MB -and (Select-String -LiteralPath $_.FullName -Pattern 'include-root-assembly|include-unity-root-assembly|/ManagedStripped' -Quiet) })
    $nonLibs = @($dlls | ForEach-Object { Read-Header $_ } | Where-Object { !$_.dll -and !$_.entry } | Sort-Object sha -Unique)
    Write-Output "::notice title=Cached linker evidence::$($dlls.Count) DLLs scanned; $($nonLibs.Count) distinct executable-kind managed DLLs with no entry point; $($roots.Count) linker response files."
    foreach ($r in $nonLibs) { Write-Output "::notice title=Cached executable-kind input::$($r.name) $($r.sha)" }
    foreach ($rsp in $roots) {
        $text = [IO.File]::ReadAllText($rsp.FullName)
        $names = @($originals | Where-Object { $text.Contains($_.name, [StringComparison]::OrdinalIgnoreCase) } | ForEach-Object { $_.name })
        Write-Output "::notice title=Exported assemblies named in linker response::$($rsp.Name): $($names -join ', ')"
    }
}
