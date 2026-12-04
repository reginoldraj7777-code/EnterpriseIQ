# Metadata-only Microsoft TOM parsing. Does not start or control Desktop.
param([string]$PowerBIBin = 'C:\Program Files\Microsoft Power BI Desktop\bin')
$ErrorActionPreference = 'Stop'
$e3Root = Split-Path -Parent $PSScriptRoot
Add-Type -Path (Join-Path $PowerBIBin 'Microsoft.PowerBI.Tabular.dll')
$e3ModelPath = Join-Path $e3Root 'powerbi\EnterpriseIQ.SemanticModel\definition'
try {
    $e3Database = [Microsoft.AnalysisServices.Tabular.TmdlSerializer]::DeserializeDatabaseFromFolder($e3ModelPath)
    $e3Model = $e3Database.Model
    $e3Reserved = @('measures','aux','clock$','con','nul','prn') + @(1..9 | ForEach-Object { "com$_"; "lpt$_" })
    foreach ($e3Table in $e3Model.Tables) {
        if ($e3Table.Name.ToLowerInvariant() -in $e3Reserved) {
            throw "Reserved semantic model table name: $($e3Table.Name); use _Measures for the measure table."
        }
    }
    $e3Measures = @($e3Model.Tables | ForEach-Object { $_.Measures } | ForEach-Object { $_.Name })
    $e3Definitions = [ordered]@{}
    foreach ($e3Table in $e3Model.Tables) {
        foreach ($e3Measure in $e3Table.Measures) {
            $e3Definitions[$e3Measure.Name] = [ordered]@{
                dax = $e3Measure.Expression
                format = [string]$e3Measure.FormatString
                folder = [string]$e3Measure.DisplayFolder
            }
        }
    }
    $e3Result = [ordered]@{
        status = 'PASS'
        check = 'Microsoft TOM TMDL deserialization and model metadata; DAX engine execution not performed'
        reserved_table_name_check = 'PASS (case-insensitive)'
        assembly = [Microsoft.AnalysisServices.Tabular.TmdlSerializer].Assembly.FullName
        compatibility_level = $e3Database.CompatibilityLevel
        tables = @($e3Model.Tables | ForEach-Object { $_.Name })
        measures = $e3Measures
        measure_definitions = $e3Definitions
        model_file_sha256 = [ordered]@{}
        relationships = @($e3Model.Relationships | ForEach-Object {
            [ordered]@{ name=$_.Name; from=$_.FromTable.Name+'.'+$_.FromColumn.Name; to=$_.ToTable.Name+'.'+$_.ToColumn.Name; from_cardinality=$_.FromCardinality.ToString(); to_cardinality=$_.ToCardinality.ToString(); filter=$_.CrossFilteringBehavior.ToString(); active=$_.IsActive }
        })
    }
    Get-ChildItem -LiteralPath $e3ModelPath -Filter '*.tmdl' -File -Recurse | ForEach-Object {
        $relative = $_.FullName.Substring($e3ModelPath.Length+1).Replace('\','/')
        $e3Result.model_file_sha256[$relative] = (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
    }
    $e3Output = Join-Path $e3Root 'reports\e3'
    New-Item -ItemType Directory -Path $e3Output -Force | Out-Null
    $e3Result | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath (Join-Path $e3Output 'tmdl_validation.json') -Encoding utf8
    Write-Output "Microsoft TOM parse PASS: $($e3Model.Tables.Count) tables, $($e3Measures.Count) measures, $($e3Model.Relationships.Count) relationships."
} catch {
    Write-Error $_.Exception.ToString()
    exit 1
}
