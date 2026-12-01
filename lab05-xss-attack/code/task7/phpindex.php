<?php
  // Task 7.4: script-src 增加 'nonce-222-222-222' 与 *.example60.com，
  // 使 Areas 1、2、4、5、6 都显示 OK（area3 无 nonce，保持 Failed）
  $cspheader = "Content-Security-Policy:".
               "default-src 'self';".
               "script-src 'self' 'nonce-111-111-111' 'nonce-222-222-222' ".
               "*.example70.com *.example60.com".
               "";
  header($cspheader);
?>

<?php include 'index.html';?>
