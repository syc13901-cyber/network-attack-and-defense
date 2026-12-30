$gw = '192.168.31.1'
$ips = @(
  # 13 台根服务器
  '198.41.0.4','199.9.14.201','192.33.4.12','199.7.91.13','192.203.230.10',
  '192.5.5.241','192.112.36.4','198.97.190.53','192.36.148.17','192.58.128.30',
  '193.0.14.129','199.7.83.42','202.12.27.33',
  # 13 台 .com / .net 顶级域服务器
  '192.5.6.30','192.33.14.30','192.26.92.30','192.31.80.30','192.12.94.30',
  '192.35.51.30','192.42.93.30','192.54.112.30','192.43.172.30','192.48.79.30',
  '192.52.178.30','192.41.162.30','192.55.83.30',
  # example.com 的两台权威服务器
  '199.43.133.53','199.43.135.53'
)
$log = 'D:\forcollege\wlgfjs\实验13-DNS欺骗实验\_ops\routes_out.txt'
"=== 添加开始 $(Get-Date -Format o)" | Out-File $log -Encoding UTF8
$ok = 0
foreach ($ip in $ips) {
  route delete $ip *> $null
  $r = route add $ip mask 255.255.255.255 $gw 2>&1
  if ($LASTEXITCODE -eq 0) { $ok++ } else { "FAIL $ip : $r" | Out-File $log -Append -Encoding UTF8 }
}
"成功 $ok / $($ips.Count) 条" | Out-File $log -Append -Encoding UTF8
"=== 校验（应该有 199.43.133.53 / 199.43.135.53 指向 192.168.31.1）" | Out-File $log -Append -Encoding UTF8
route print | Select-String '199\.43\.13[35]\.53|198\.41\.0\.4' | Out-File $log -Append -Encoding UTF8
"=== 结束" | Out-File $log -Append -Encoding UTF8
