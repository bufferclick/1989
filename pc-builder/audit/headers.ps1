# Read-only, independent .NET PE/CLR metadata audit (never loads/executes an assembly).
param([Parameter(Mandatory)][string]$Project, [string]$Cache, [switch]$ExpectCorrected)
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
        $strong = $h.CorHeader.StrongNameSignatureDirectory
        $sigNonzero = $false
        if ($strong.Size -gt 0) {
            $sig = $reader.GetSectionData($strong.RelativeVirtualAddress).GetContent(0, $strong.Size)
            foreach ($b in $sig) { if ($b -ne 0) { $sigNonzero = $true; break } }
        }
        $after = $null
        # Predict the one-bit correction only on an unsigned, IL-only export. Do not
        # alter a signed image, managed entry point, public key, signature or metadata.
        if ($bits -eq 0x22 -and $h.CorHeader.EntryPointTokenOrRelativeVirtualAddress -eq 0 -and
            [int]$h.CorHeader.Flags -eq 1 -and !$sigNonzero -and $h.PEHeader.CertificateTableDirectory.Size -eq 0) {
            $copy = $bytes.Clone()
            $byteOffset = $h.CoffHeaderStartOffset + 19
            $copy[$byteOffset] = $copy[$byteOffset] -bor 0x20
            $after = ([Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($copy))).ToLowerInvariant()
        }
        [PSCustomObject]@{
            name=$File.Name; assembly=$md.GetString($ad.Name); sha=([Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($bytes))).ToLowerInvariant();
            bits=$bits; offset=$h.CoffHeaderStartOffset+18; entry=$h.CorHeader.EntryPointTokenOrRelativeVirtualAddress;
            dll=[bool]($bits -band 0x2000); flags=[int]$h.CorHeader.Flags; strong=$h.CorHeader.StrongNameSignatureDirectory.Size;
            cert=$h.PEHeader.CertificateTableDirectory.Size; publicKeyLength=$md.GetBlobBytes($ad.PublicKey).Length; signaturePresent=$sigNonzero; candidate=$after
        }
    } finally { $reader.Dispose(); $stream.Dispose() }
}
$originals = @(Get-ChildItem (Join-Path $Project Assets) -Recurse -File -Filter '*.dll' | Sort-Object Name | ForEach-Object { Read-Header $_ })
if ($ExpectCorrected) {
    $signed = @($originals | Where-Object { $_.name -eq 'Microsoft.Web.WebView2.Core.dll' })
    $bad = @($originals | Where-Object { $_.name -ne 'Microsoft.Web.WebView2.Core.dll' -and
        ($_.bits -ne 0x2022 -or !$_.dll -or $_.entry -ne 0 -or $_.flags -ne 1 -or $_.cert -ne 0 -or $_.signaturePresent) })
    if ($originals.Count -ne 8 -or $bad.Count -ne 0 -or $signed.Count -ne 1 -or
        $signed[0].sha -ne 'bb397d03342c76bd308ade82f5b7e8ced00df59459799ffc93a38c3a882b3398') {
        throw 'Post-repair .NET PE/CLR metadata check failed.'
    }
    Write-Output '::notice title=Verified corrected PC project::.NET PEReader identifies the seven retained exported plug-ins as managed libraries with no entry point; signed StreamingAssets DLL byte-identical. No Unity build.'
    return
}
$exportRows = $originals | ForEach-Object { "$($_.name) sha=$($_.sha) coff=$($_.bits) offset=$($_.offset) entry=$($_.entry) clr=$($_.flags) cert=$($_.cert) strong=$($_.strong) sigPresent=$($_.signaturePresent) pk=$($_.publicKeyLength) candidate=$($_.candidate)" }
Write-Output "::notice title=All managed input headers::$($exportRows -join '%0A')"
if ($Cache -and (Test-Path $Cache)) {
    $dlls = @(Get-ChildItem $Cache -Recurse -Filter '*.dll' -File)
    $roots = @(Get-ChildItem $Cache -Recurse -Filter '*.rsp' -File | Where-Object { $_.Length -lt 10MB -and (Select-String -LiteralPath $_.FullName -Pattern 'include-root-assembly|include-unity-root-assembly|/ManagedStripped' -Quiet) })
    $nonLibs = @($dlls | ForEach-Object { Read-Header $_ } | Where-Object { !$_.dll -and !$_.entry } | Sort-Object sha -Unique)
    Write-Output "::notice title=Cached linker evidence::$($dlls.Count) DLLs scanned; $($nonLibs.Count) distinct executable-kind managed DLLs with no entry point; $($roots.Count) linker response files."
    if ($nonLibs.Count) {
        $badRows = $nonLibs | ForEach-Object { "$($_.name) $($_.sha)" }
        Write-Output "::notice title=Cached executable-kind inputs::$($badRows -join '%0A')"
    }
    foreach ($rsp in $roots) {
        $text = [IO.File]::ReadAllText($rsp.FullName)
        $names = @($originals | Where-Object { $text.Contains($_.name, [StringComparison]::OrdinalIgnoreCase) } | ForEach-Object { $_.name })
        Write-Output "::notice title=Exported assemblies named in linker response::$($rsp.Name): $($names -join ', ')"
    }
}
