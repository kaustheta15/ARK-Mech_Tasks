param(
    [string]$Gmsh = 'C:\Users\Kaustabh\Downloads\gmsh-stable-Windows64\gmsh-5.0.0-Windows64\gmsh.exe',
    [string]$CalculiX = 'C:\Program Files\FreeCAD 26.3\bin\ccx.exe',
    [string]$Python = 'C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1130-87-0_26.1130.87.0_x64__3k8sg7r9htsxt\dependencies\python\python.exe',
    [ValidateSet('All','Convergence','Variants','Refine')][string]$Mode = 'All',
    [double]$VariantSize = 2,
    [string]$VariantName = ''
)
$ErrorActionPreference='Stop'
$root = $PSScriptRoot
$sim = Join-Path $root 'Simulations'
$volume = 13800.071164495346
$cases = @()
if ($Mode -in @('All','Convergence')) {
    $cases += @{Name='baseline_3mm';Geometry='baseline_partitioned.step';Size=3.0;Volume=$volume}
    $cases += @{Name='baseline_1p5mm';Geometry='baseline_partitioned.step';Size=1.5;Volume=$volume}
}
if ($Mode -eq 'Refine') {
    $cases += @{Name='baseline_1p2mm';Geometry='baseline_partitioned.step';Size=1.2;Volume=$volume}
}
if ($Mode -in @('All','Variants')) {
    $variants=Get-Content -LiteralPath (Join-Path $root 'variant_geometry.json') -Raw | ConvertFrom-Json
    foreach($v in $variants) {
        if ($VariantName -and $v.name -ne $VariantName) { continue }
        $sizeLabel=$VariantSize.ToString([System.Globalization.CultureInfo]::InvariantCulture).Replace('.','p')
        $cases += @{Name="$($v.name)_${sizeLabel}mm";Geometry="$($v.name).step";Size=$VariantSize;Volume=$v.volume_mm3}
    }
}
$env:OMP_NUM_THREADS='4'
Push-Location -LiteralPath $sim
try {
    foreach($case in $cases) {
        $n=$case.Name
        if (Test-Path -LiteralPath "$n.frd") {
            Write-Output "SKIP $n (existing output; inspect status separately)"
            continue
        }
        Write-Output "START $n"
        if (-not (Test-Path -LiteralPath "$n.msh")) {
            $size=$case.Size.ToString([System.Globalization.CultureInfo]::InvariantCulture)
            $p=Start-Process -FilePath $Gmsh -ArgumentList @($case.Geometry,'-3','-order','2','-clmax',$size,'-format','msh2','-o',"$n.msh",'-v','3') -WorkingDirectory $sim -WindowStyle Hidden -Wait -PassThru -RedirectStandardOutput "$sim\${n}_gmsh.log" -RedirectStandardError "$sim\${n}_gmsh.err"
            if ($p.ExitCode -ne 0 -or -not (Test-Path -LiteralPath "$n.msh")) { Write-Output "FAIL $n Gmsh exit $($p.ExitCode)"; continue }
        }
        if (-not (Test-Path -LiteralPath "$n.inp")) {
            $vol=$case.Volume.ToString([System.Globalization.CultureInfo]::InvariantCulture)
            & $Python (Join-Path $root 'prepare_baseline_fea.py') --case $n --volume $vol
            if ($LASTEXITCODE -ne 0) { Write-Output "FAIL $n input preparation"; continue }
        }
        if (Test-Path -LiteralPath "${n}_ccx.log") { Write-Output "SKIP $n existing log; review before retry"; continue }
        & $CalculiX -i $n > "${n}_ccx.log" 2>&1
        $code=$LASTEXITCODE
        $finished=Select-String -LiteralPath "${n}_ccx.log" -Pattern 'Job finished' -Quiet
        Write-Output "END $n exit=$code finished=$finished"
    }
} finally { Pop-Location }
