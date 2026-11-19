# Baixa (ou atualiza) os três repositórios oficiais analisados, na mesma versão da análise.
# Uso, a partir da raiz do repositório:  .\fontes\baixar-fontes.ps1
$repos = @{
  "calculadora-rtc-regime-regular"   = "150cccb"
  "calculadora-rtc-simples-nacional" = "c5b0f01"
  "calculadora-rtc-gerador-danfse"   = "8d79e6b"
}
New-Item -ItemType Directory -Force "fontes\github" | Out-Null
foreach ($r in $repos.Keys) {
  $dest = "fontes\github\$r"
  if (-not (Test-Path $dest)) { git clone "https://github.com/ReceitaFederal/$r.git" $dest }
  Write-Host "$r -> commit analisado: $($repos[$r]) | atual: $(git -C $dest rev-parse --short HEAD)"
}
