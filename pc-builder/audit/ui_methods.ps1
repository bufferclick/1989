# Distinguish serialized MonoBehaviours from functioning renderers. Read IL lengths and
# the return shape of just the relevant engine callbacks; never load the game DLLs.
param([Parameter(Mandatory)][string]$Project)
$ErrorActionPreference = 'Stop'
foreach ($name in 'UnityEngine.UI','Unity.TextMeshPro','Unity.Postprocessing.Runtime','Unity.AI.Navigation') {
    $stream = [IO.File]::OpenRead((Join-Path $Project "Assets/Plugins/$name.dll"))
    $pe = [Reflection.PortableExecutable.PEReader]::new($stream)
    try {
        $md = [Reflection.Metadata.PEReaderExtensions]::GetMetadataReader($pe)
        $rows = foreach ($tid in $md.TypeDefinitions) {
            $type = $md.GetTypeDefinition($tid); $t = $md.GetString($type.Name)
            if ($t -notin 'Graphic','Image','Button','StandaloneInputModule','EventSystem','TextMeshProUGUI','PostProcessLayer','NavMeshSurface') { continue }
            foreach ($mid in $type.GetMethods()) {
                $m = $md.GetMethodDefinition($mid); $n = $md.GetString($m.Name)
                if (!$m.RelativeVirtualAddress -or $n -notin 'OnPopulateMesh','Rebuild','UpdateGeometry','Process','Update','Press','OnPointerClick','GenerateTextMesh','OnRenderImage','OnPreCull','AddData') { continue }
                $bytes = [Reflection.Metadata.PEReaderExtensions]::GetMethodBody($pe,$m.RelativeVirtualAddress).GetILBytes()
                "${t}.${n}: $($bytes.Length) bytes$(if ($bytes.Length -eq 1 -and $bytes[0] -eq 42) {' (ret only)'})"
            }
        }
        Write-Output "::notice title=Startup runtime $name::$($rows -join '; ')"
    } finally { $pe.Dispose(); $stream.Dispose() }
}
