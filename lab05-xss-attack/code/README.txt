实验5 XSS攻击实验（Elgg）代码包
姓名：陈思妍   学号：2023141420127

一、文件清单与用法
task1_alert.html                 任务1 弹窗payload，粘贴到 samy 的 Brief description 字段
task2_show_cookie.html           任务2 弹出cookie，粘贴到 Brief description（替换任务1内容）
task3_steal_cookie.html          任务3 盗取cookie，粘贴到 Brief description；攻击机(VM)先执行 nc -lknv 5555
task4_add_friend.html            任务4 自动加好友，粘贴到 samy 的 About me（Edit HTML/Text 模式）
task5_modify_profile.html        任务5 篡改受害者资料，粘贴到 About me
task5_q3_remove_guard.html       Question3 实验：删除 if(elgg.session.user.guid!=samyGuid) 判断后的版本，
                                 用于观察 samy 自我感染现象
task6_self_propagating_worm.html 任务6 自传播蠕虫（DOM 方式），粘贴到 About me
task7/apache_csp.conf            任务7.3 修改后的 Apache 配置。对应容器内
                                 /etc/apache2/sites-available/apache_csp.conf，修改后执行
                                 service apache2 restart 生效
task7/phpindex.php               任务7.4 修改后的 PHP。对应容器内 /var/www/csp/phpindex.php，
                                 PHP 每次请求实时生成响应头，修改后无需重启

二、使用要点
1. samy 的 guid 为 59（取自 Labsetup/image_mysql/elgg.sql），账号 samy/seedsamy；
   其他账号：admin/seedelgg、alice/seedalice、boby/seedboby、charlie/seedcharlie。
2. 粘贴到 About me 时必须先点右上角 "Edit HTML" 切到 Text 模式，粘贴后直接 Save，
   中途不要切回编辑器视图；保存后可用 Ctrl+U 查看资料页源码确认 <script> 未被转义。
3. 任务3 中 10.9.0.1 是攻击机（VM）在 Docker 网络 net-10.9.0.0 中的地址，
   Cookie 通过 GET 请求参数 c 送出，nc 收到后可用 URL 解码还原。
4. 注意：任务3 的 <img> 载荷在 nc 关闭后会一直阻塞页面 load 事件，导致后续任务中
   window.onload 永远不触发（本实验实际踩过的坑）。做任务4之前应清空 Brief description。
5. 任务6 传播链验证：alice 访问 samy 页面后被感染（其资料页源码出现 id="worm"），
   boby 再访问 alice 的页面后被感染，第二跳感染源不是 samy，即证明自传播；
   蠕虫同时会把 samy 加进受害者好友列表。
6. 任务7 两份配置的修改点已在文件内注释标明：32b 的 script-src 增加 *.example60.com
   （任务7.3，救活 area5、6）；32c 增加 'nonce-222-222-222' 与 *.example60.com
   （任务7.4，救活 area1、2、4、5、6）。area3 无 nonce，只能靠 'unsafe-inline' 救活，
   但那会使 CSP 形同虚设，故保持 Failed 是正确结果。
