# 衡阳市第八中学校园建模 · V8.2

**[进入校园 · 在线漫游 ↗](https://nkym-banjiao.github.io/3D-Campus-Model-of-Hengyang-No.8-High-School-/)**　·　[离线下载与打开](#下载与打开)　·　[操作指南](#校园漫游)

点「进入校园」自由探索，也可以直接选「跑饭路线」。首次进入约需加载 97 MB，无需登录或安装 Blender。建议用开启图形加速的桌面浏览器。触屏设备可用左侧摇杆移动、右侧滑动环视。

根据公开的音视频资料整理的衡阳八中三维校园。可以从图书馆前走进校园，沿跑饭路线穿过办公楼与图书馆之间的通道，也可以在 Blender 中继续修改建筑、植被和材质。

[![图书馆校道，点击进入在线漫游](V8_2_建模工作稿/05_交付/图书馆校道_V8_2.png)](https://nkym-banjiao.github.io/3D-Campus-Model-of-Hengyang-No.8-High-School-/)

## 下载与打开

1. [下载完整项目 ZIP](https://github.com/nkym-banjiao/3D-Campus-Model-of-Hengyang-No.8-High-School-/archive/refs/heads/main.zip)，先完整解压。也可以直接克隆仓库。
2. **Windows** 双击根目录的 `Restore.cmd`。macOS、Linux 或装有 Python 的 Windows 电脑可在仓库根目录运行 `python3 restore.py`。还原过程在本机完成，无需联网。
3. 还原完成后，根目录会出现下面两个文件。只想看校园可以直接打开网页。

| 文件 | 打开方式 |
| --- | --- |
| `衡阳八中_V8_2_校园漫游.html` | 用桌面版 Edge 或 Chrome 打开。首次加载要解压模型，建议开启硬件加速。 |
| `HY8_Campus_V8_2.blend` | 用 Blender 4.5 LTS 打开。模型已内嵌 95 张材质及环境图像，建议另存副本后编辑。 |

两个大文件以分块形式保存在 [dist](dist) 中，脚本会校验每块及成品的 SHA-256。文件缺失时请重新下载完整仓库。已编辑的同名文件不会被自动覆盖。

## 校园漫游

| 操作 | 控制 |
| --- | --- |
| 步行、跑步、跳跃 | WASD、Shift、空格 |
| 环视与视野 | 拖动鼠标，双击锁定，Esc 释放，滚轮调整 |
| 飞行 | F 切换，E 上升，Q 下降 |
| 地点搜索与返回校门 | M 打开地图，R 回校门 |
| 截图与隐藏界面 | P、H |
| 跑饭路线 | 选择底栏的跑饭路线，空格暂停或继续 |

地图中可以选择 34 个地点。网页按距离简化植被和部分室内细节，光影与下方离线渲染有所差异。

![办公楼，Blender Cycles 渲染](V8_2_建模工作稿/05_交付/办公楼_V8_2.png)

## 继续开发

- [在线版发布分支](https://github.com/nkym-banjiao/3D-Campus-Model-of-Hengyang-No.8-High-School-/tree/gh-pages)包含首页、加载器及场景分块。GitHub Pages 从该分支的根目录发布。
- [工程说明](DEVELOPMENT.md)涵盖修改模型、还原校验、重新导出网页和本地测试。
- [模型导出与场景检查脚本](V8_2_建模工作稿/02_源工程)包含几何导出、路线采样、材质打包和校验工具。
- [Three.js 网页源码](V8_2_建模工作稿/04_网站)包含地图、交互、渲染与行走逻辑。
- [贴图清单](V8_2_建模工作稿/01_素材/web-assets.json)保存重新构建所需的下载地址与校验值。

## 范围与素材

本仓库从 V8.2 开始。校园空间、建筑细部与绿化为非官方近似复原，校外背景用于补充远景。未发布早期工程、原始资料目录、录屏或视频。教室前墙使用了拍摄者同意内嵌的图片。

植物、PBR 贴图与环境光使用 [Poly Haven](https://polyhaven.com/) 的 [CC0 素材](https://polyhaven.com/license)。网页使用 Three.js r160 及 RGBELoader，附有 [MIT 许可](V8_2_建模工作稿/04_网站/lib/LICENSE)。第三方素材的许可范围仅适用于对应素材。
