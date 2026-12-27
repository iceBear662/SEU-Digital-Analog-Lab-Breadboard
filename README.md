# Breadboard Guide · 面包板逐孔搭建

Codex Skill + Python 生成器。输入电路要求，由 Codex 设计布局并编写方案，生成器检查占孔和铜条连接，输出一份可离线打开的 HTML。可逐根定位、切换方向、放大、按步骤查看和记录进度。左右键切换接线。

![内置板的孔位及铜条分组](assets/hole-map.png)

## 安装与使用

将仓库放入 Codex 的 skills 目录。私有仓库需要当前 Git 账号有读取权限。已有同名目录时先确认路径。

```sh
git clone https://github.com/iceBear662/breadboard-guide.git ~/.codex/skills/breadboard-guide
cd ~/.codex/skills/breadboard-guide
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/guide.py examples/voltage.json -o divider.html
.venv/bin/python scripts/guide.py examples/lab7.json -o lab7.html
```

在新对话中输入以下任一请求。

- `$breadboard-guide 用默认板做 74HC74 二分频，W1 输入 1 kHz，画出 Scopy 示波器探头接法，生成逐孔 HTML。`
- `$breadboard-guide 用附件的新板做分压器，先校准孔位，再输出接线 HTML 和可复用的板型配置。`

默认板的 [照片](assets/default.jpg) 已转为读数方向。[孔位表](assets/default.json) 包含 2,760 个孔和 496 条独立铜条。比如 2D7 表示 2 号板 D 排第 7 列。孔位图上同一条连续短线表示一组，颜色重复不表示相通。侧边每六列有一个缺孔，真正断在第 18 和 42 列。各板电源需通过跳线连接。原图方向可在网页里顺时针旋转恢复。

## 写电路方案

从 [两电阻示例](examples/voltage.json) 开始。多个方案可以写在同一 JSON 数组里，共用一张照片。使用 UTF-8，文本标签避免尖括号。CLI 不带 -o 时只检查。

- title、stages、notes、check 分别为名称、接线阶段列表、定位说明、通电检查。hints 可逐阶段补充提示。定位和通电页面由程序添加。
- parts 每项为 `["U1","74HC04","反相器",["1E7","1E8","1E9","1E10","1E11","1E12","1E13","1F13","1F12","1F11","1F10","1F9","1F8","1F7"]]`。按实际引脚号排列，双列器件缺口朝左，1 脚左下。SM4205 采用 10 脚显示外形，其他非标准外形可加第五项 true 显示脚位示意。实物脚距和本体尺寸须另核对。
- taps 用端口名映射到 [孔号,类别]，占用实际孔。rails 用铜条名映射到 VCC 或 GND，仅着色，不产生跨接。类别有 VCC、GND、CLK、RST、BCD、LOG、SEG、RES、OUT。
- wires 每项为 [从 1 开始的阶段号,起点孔,终点孔,类别,说明或阻值,可选折点列表]。RES 表示电阻，直线放置。跳线省略折点时默认直角，可写 [] 走直线或用 [[x,y],…] 指定照片原始像素坐标。仅两端插孔。长度按 2.54 mm 孔距估算，另留插脚。
- nets 把每个网络名映射到应互通的芯片脚名、端口名或孔号列表。独立网络间禁止短接。未声明的连接不会自动被判为漏接。separate 可以列出必须隔离的孔或脚对。声明一个孔不会占用它。
- auto 用网络名映射到 [阶段号,类别]，在端子所属铜条的空孔间补短跳线。它会优先绕开器件，仍需检查交叉和走线空间。若出现压线，在 wires 中手工写出该连接和折点，重新生成。完整方案可参考 [实验七](examples/lab7.json)。
- 默认显示整板。bounds 可选 [左,上,宽,高]，使用按孔距归一到 34.5 px 的坐标。页面保存勾选依赖浏览器允许本地存储。供电电压在 check 中明确说明。

## 校准其他板

先将照片校正为俯视、长排水平，按 EXIF 转正后的像素读坐标。新建板型 JSON 与照片放在同目录。以下为格式示意，坐标要按新照片实测。

```json
{
  "photo":"board.jpg", "pitch":32,
  "caption":"单板，列号向右增加", "notes":"上下两组独立",
  "runs":[
    ["A",1,20,[100,400],[708,400],[],"bottom{i}"],
    ["B",1,20,[100,368],[708,368],[],"bottom{i}"],
    ["P",1,11,[100,490],[420,490],[6],"power1"],
    ["P",13,17,[484,490],[612,490],[],"power2"]
  ],
  "labels":{"A":[60,400],"B":[60,368],"P":[60,490],"1":[100,320]},
  "corrections":{"B2":[132,369]}
}
```

pitch 是平均像素孔距。runs 的顺序为孔名前缀、首末编号、首末中心像素、跳过的编号、铜条名模板。{i} 替换成编号，因此 A1 和 B1 共用 bottom1。独立轨道使用不同名字。根据图片补齐所有排和编号。可用分段拟合或 corrections 修正偏移。也可像内置板一样直接给 holes 和 groups，分别为孔号到坐标、铜条名到孔号数组。每孔只归属一条铜条。

```sh
.venv/bin/python scripts/guide.py --board board.json --preview calibration.png
.venv/bin/python scripts/guide.py --board board.json plan.json -o guide.html
```

检查四角、中心和断点标记，确认铜条分组后再排线。照片本身无法证明内部铜片的连接方式。HTML 内嵌照片，分享前请确认画面内容。网络验证覆盖声明的节点，实际工作电压、电流、时序和硬件结果需单独验证。
