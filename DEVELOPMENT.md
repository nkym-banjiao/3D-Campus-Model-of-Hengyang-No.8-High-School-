# V10 工程说明

## 还原与校验

下载或克隆项目后，在根目录运行下列命令。Windows 可把 `python3` 换成 `py -3`，或直接双击 `Restore.cmd`。

```sh
python3 restore.py
```

仅需 Blender 工程时运行 `python3 restore.py model`，仅需网页时运行 `python3 restore.py web`。使用 `python3 restore.py --check` 可以校验分块和还原结果，不写入最终文件。脚本只使用 Python 标准库，建议使用 Python 3.10 或更新版本。

`dist/model` 是 `HY8_Campus_V10.blend`（305.0 MB）的 27 个有序分块，`dist/web` 是经 gzip 压缩的 `衡阳八中_V10_校园漫游.html`（压缩后约 140 MB，解压后 179.0 MB）的 12 个分块。各自的 `manifest.json` 记录分块顺序、字节数与 SHA-256。请勿单独打开某个分块。建议预留至少 2 GB 磁盘空间用于临时还原。

## 修改模型

打开根目录还原后的 `HY8_Campus_V10.blend`，建议另存副本后再编辑。建筑与地形按米组织。集合 46、48 包含林下植物与苏铁，集合 47 为校外远景。

公开版完整保留 V10（V9 终版基线 + 操场看台与学生餐厅/服务楼专项精修）的全部建筑、细部、高清 PBR 内嵌贴图与漫游相机机位，已清理内部交接文本与本机路径。

## V10 源码结构（`V10_建模工作稿/02_源工程`）

| 脚本 | 职责 |
| --- | --- |
| `build10.py` | V10 总入口（在只读 V9 底稿上仅执行操场看台与食堂/服务楼专项升级，其余区域保持 V9 原样） |
| `v10_stadium.py` | 操场看台护栏、主席台桌椅讲台音响、地面三旗杆台、标语牌钢架与看台下训练室敞门照明 |
| `v10_fix_corridors.py` | 操场 126 m 看台前高架走廊与直入式主席台楼梯；食堂三号口小楼梯归位、小楼梯长廊、37.9 m 小卖部前走廊与小卖部侧折返梯 |
| `v10_fix_dorms_canteen_gym.py` | 服务楼立面重叠窗框清理与燃气管避让（仅调用 `fix_canteen_and_shop`） |
| `v10_wave17_douyin_alignment.py` | 三层食堂壁挂「明厨亮灶」屏幕（仅调用 `build_canteen_authentic_details`） |
| `v10_wave19_final_polish_and_audit.py` | 食堂大楼梯顶面纯白提亮补光与三号口挡牌落水管移位 |
| `export10.py` / `pack10.py` / `bundle10.py` | 几何导出、量化压缩封包与单文件离线 HTML 漫游打包 |

## 校验命令

```sh
python3 restore.py --check
```
