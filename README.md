# 东南大学数电模电实验面包板

把实验要求、原理图或引脚表发给 Codex，调用 `$breadboard-guide`，就能得到一份在面包板实拍图上标出器件和接线的**离线 HTML**。内置四联面包板，换板时可以上传新照片校准。

## 实际效果

下面三张图截自浏览器打开的[实验七示例](examples/lab7.json)。图中显示的是接线方案，供上机搭建时对照。

**2.5 分频器总图**　先按黄色的 1 脚放置四片芯片，再对照右侧清单接线。图中包含 47 项接线和电阻。

![2.5 分频器完整布局，含接线、示波器端口和器件定位表](docs/divider.png)

**逐根接线**　点击右侧第 39 项，画面会放大到 `3A7 → 2I11`。两个黄圈标出插孔，右上角小地图显示它们在整板上的位置。

![分频器第 39 根线的插孔、路径和进度勾选](docs/wire.png)

**12 小时计时器**　四块板分别布置显示、译码、计数和控制电路。左上角可以切换逐段限流和公共端限流两种方案。

![四联面包板上的 12 小时计时器，逐段限流版共 201 项](docs/timer.png)

## 安装 Skill

先安装 [Git](https://git-scm.com/downloads) 和 [Python 3.10 或更新版本](https://www.python.org/downloads/)。在运行 Codex 的电脑上选择下列一组命令执行。仓库会安装到名为 `breadboard-guide` 的目录，Python 依赖保存在该目录的虚拟环境里。

### macOS / Linux

```sh
git clone https://github.com/iceBear662/SEU-Digital-Analog-Lab-Breadboard.git "$HOME/.codex/skills/breadboard-guide"
cd "$HOME/.codex/skills/breadboard-guide"
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/guide.py --check-board
```

### Windows PowerShell

```powershell
git clone https://github.com/iceBear662/SEU-Digital-Analog-Lab-Breadboard.git "$HOME/.codex/skills/breadboard-guide"
Set-Location "$HOME/.codex/skills/breadboard-guide"
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts\guide.py --check-board
```

最后一条命令只检查内置板。看到「板型检查通过，2760 个孔，496 组铜条」即表示安装验证完成。新建 Codex 对话，输入 `$breadboard-guide` 并描述你要搭的电路。如果列表还没有刷新，重启 Codex，并检查 `breadboard-guide/SKILL.md` 是否直接位于技能目录内。

已通过 Git 安装的用户可以在技能目录执行 `git pull --ff-only` 更新，然后重新运行对应系统的依赖安装命令。已设置自定义 `CODEX_HOME` 的用户请把安装目录改为该目录下的 `skills/breadboard-guide`。

## 在 Codex 里使用

直接告诉 Codex 你要实现的功能，也可以附上实验讲义、原理图或引脚表。**每次只生成你指定的电路。** 如果附件有多道题，写明要做哪几项。

> $breadboard-guide 用【默认板或上传的板子】搭建【目标电路】，可用器件有【型号和数量】，供电【电压】，请标出【信号源和测量点】，生成逐孔接线 HTML。

下面是两种电路和一个换板请求的写法。Codex 会根据你的要求编写方案并调用生成器，无须自己编辑 JSON。

**数电实验 · 用内置板**

> $breadboard-guide 用默认四联板，使用一片 74HC74 实现二分频。芯片供电 3.3 V，ADALM2000 的 W1 输入 1 kHz 方波，请标出复位、示波器输入和输出探头，尽量贴板走线，生成可逐根勾选的 HTML。

**模电实验 · 给定器材**

> $breadboard-guide 用默认板搭两只 1 kΩ 电阻串联的分压电路，电源 3.3 V，标出输入、地和电压表测量点，生成接线 HTML，并写出空载预期读数。

**换板 · 同时上传俯拍照片和电路图**

> $breadboard-guide 用我上传的面包板。先标出孔位并确认电源轨断点，再按附件原理图生成逐孔 HTML。把新板配置和照片一起保存，方便下次复用。

换板时尽量拍全边缘、槽口和孔号。已知电源轨断点时一起说明。下次附上板型 JSON 和对应照片即可复用。

### 照图搭建

1. 在左上角选方案，点 **放器件** 核对缺口和 1 脚。按需要切换方向。
2. 在右侧选阶段，点击接线条目定位两端。只有圆点要插孔，折角表示弯线，交叉处保持绝缘。
3. 每接好一根就勾选一项。用左右方向键切换，滚轮缩放，拖动平移。**本步** 只看当前阶段，**累积** 显示到当前阶段为止的接线。
4. 查看最后的 **仪器与通电检查**，核对电源、地、芯片型号和探头。程序会检查声明的网络，实物仍要核实内部连通和测量结果。

## 内置板孔位图

![四联面包板孔位和铜条分段](assets/hole-map.png)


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
