# V9 工程说明

## 还原与校验

下载或克隆项目后，在根目录运行下列命令。Windows 可把 `python3` 换成 `py -3`，或直接双击 `Restore.cmd`。

```sh
python3 restore.py
```

仅需 Blender 工程时运行 `python3 restore.py model`，仅需网页时运行 `python3 restore.py web`。使用 `python3 restore.py --check` 可以校验分块和还原结果，不写入最终文件。脚本只使用 Python 标准库，建议使用 Python 3.10 或更新版本。

`dist/model` 是 `HY8_Campus_V9.blend`（305.6 MB）的 27 个有序分块，`dist/web` 是经 gzip 压缩的 `衡阳八中_V9_校园漫游.html`（压缩后约 143 MB，解压后 183.4 MB）的 12 个分块。各自的 `manifest.json` 记录分块顺序、字节数与 SHA-256。请勿单独打开某个分块。建议预留至少 2 GB 磁盘空间用于临时还原。

## 修改模型

打开根目录还原后的 `HY8_Campus_V9.blend`，建议另存副本后再编辑。建筑与地形按米组织。集合 46、48 包含林下植物与苏铁，集合 47 为校外远景。

公开版完整保留 V9 精修后的全部建筑、细部、高清 PBR 内嵌贴图与漫游相机机位，已清理内部交接文本与本机路径。

## V9 源码结构（`V9_建模工作稿/02_源工程`）

| 脚本 | 职责 |
| --- | --- |
| `build9.py` | V9 总入口（在只读 V8.2 底稿上按顺序执行全部建模与材质升级） |
| `v9_roads.py` | 全校路面平滑与明德/第一多媒体/睿学/体育馆下沉地坪重构 |
| `v9_campus_fixes.py` | 操场右侧拆楼、第一多媒体北移改阶梯教室、四号门移位 |
| `v9_dorms.py` | 男生宿舍二栋重构及三栋宿舍门前刷脸闸机与雨棚 |
| `v9_canteen.py` | 食堂四方厅堂与双侧三层两折楼梯 |
| `v9_gym.py` | 体育馆单墙礼堂敞廊、二楼 5 间琴房、满铺看台、A/B 梯上三楼 |
| `v9_buildings.py` | 全校楼层校核（明德/笃行/睿学 4F、三鹰 6F）与明德北端 32 段半圆台重做 |
| `v9_cleanup.py` | 移除中间扶手、整理挡路绿植与道路标线 |
| `v9_detail.py` / `v9_materials.py` | 全校高精度倒角、市政微细节与 18 套 Poly Haven 2K PBR 材质 |
| `verify9.py` | 结构、楼层、路面平顺度及 16 条关键步行/楼梯路线自动验收 |
| `export9.py` / `pack9.py` / `bundle9.py` | 几何导出、压缩封包与单文件离线 HTML 漫游打包 |

## 校验命令

```sh
python3 restore.py --check
blender --background HY8_Campus_V9.blend --python V9_建模工作稿/02_源工程/verify9.py
```

V9 终版已通过全部 11 栋楼层核查、明德北端半圆台重建验收以及全部 16 条关键步行与楼梯路线（`route_fails=0`）。
