# 文化 IP 设计与文创展板

一个中文 Codex Skill，适合做城市吉祥物、非遗角色、文创产品和设计比赛展板。可以从选题开始，也可以只用它校正一张三视图、重排一页展板，或核对交稿文件。

假如要表现一组修伞伙伴，可以让第一位角色的披肩沿伞骨方向展开，第二位的袖口用交叉线迹接合。把这两种动作带到折页和书套上，角色的分工就能从产品结构里读出来。

## 安装

把仓库根目录整体放到 Codex 的技能目录中，文件夹命名为 `cultural-ip-design`。可直接运行下面的命令。已有同名技能请先核对版本，保留自己的修改。

```sh
git clone https://github.com/laobannb666-rgb/cultural-ip-design.git ~/.codex/skills/cultural-ip-design
```

使用自定义目录时，目标路径换成 `$CODEX_HOME/skills/cultural-ip-design`。也可以下载仓库 ZIP，解压并去掉文件夹名中的 `-main`。确认 `SKILL.md` 位于技能文件夹第一层，随后在新的 Codex 对话中调用。

## 直接试用

> 用 $cultural-ip-design 做一组老街手艺人角色。先帮我选一个能找到实物依据的细节，说明怎样把它用到服装和文创上。

> 用 $cultural-ip-design 检查这张三视图。以第一张正面图为准，核对左右、遮挡和尾巴弯向，保留原有服装和配色。

> 用 $cultural-ip-design 评审这套展板。先说你第一眼记住了什么，再给出一版突出主产品的版面调整建议。

## 设计方法

| 要解决的事 | 参考文件 |
| --- | --- |
| 从实物提取特征，解释角色为何同行 | [原型、故事与角色卡](references/origin-and-cast.md) |
| 纠正三视图、配饰和场景透视 | [三视图与局部修订](references/consistency.md) |
| 选择主产品，安排产品结构、包装和阅读顺序 | [主打产品与展板](references/boards-and-product.md) |
| 核对实际交件要求，保留能复排的工程 | [出图、核对与归档](references/delivery.md) |

## 可选的展板检查脚本

阅读方法和使用提示词无需安装 Python 依赖。若要运行 [check_boards.py](scripts/check_boards.py)，请使用 Python 3.10 或更高版本。在仓库根目录执行以下命令，将图片目录替换为自己的路径。

```sh
python -m pip install Pillow
python scripts/check_boards.py "./boards" --review "./review.html" --report "./report.json"
```

脚本按文件名自然排序读取目录中的图片，检查损坏、完全重复、朝向和部分元数据，并按指定参数核对规格。看稿页使用本地相对路径，和原图一起移动。输出名需尚未被占用。

如需检查二维码，另装 `zxing-cpp`。下面的例子要求三张 JPEG，只有第三张含一个二维码，同时测试缩到 750 像素宽后的可读性。请按实际要求修改参数。

```sh
python -m pip install zxing-cpp
python scripts/check_boards.py "./boards" --glob "*.jpg" --format JPEG --count 3 --qr-on 3 --qr-width 750
python scripts/check_boards.py --help
```

脚本在本地处理图片，不上传文件，也不访问二维码中的网址。识别结果只说明能否解码。图中署名、文化依据、授权范围和真实网络可用性仍需人工核对。
