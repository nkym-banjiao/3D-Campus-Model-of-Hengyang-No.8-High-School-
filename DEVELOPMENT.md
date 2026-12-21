# V8.2 工程说明

## 还原与校验

下载或克隆项目后，在根目录运行下列命令。Windows 可把 `python3` 换成 `py -3`。

```sh
python3 restore.py
```

仅需 Blender 工程时运行 `python3 restore.py model`，仅需网页时运行 `python3 restore.py web`。使用 `python3 restore.py --check` 可以校验分块和还原结果，不写入最终文件。脚本只使用 Python 标准库。建议使用 Python 3.10 或更新版本。

`dist/model` 是 Blender 工程的有序分块，`dist/web` 是经 gzip 压缩的网页分块。各自的 `manifest.json` 记录分块顺序、长度与 SHA-256。不要单独打开某个分块。为同时存放工程、分块及解压过程的临时文件，建议至少预留 1.5 GB 空间。

## 修改模型

打开根目录的 `HY8_Campus_V8_2.blend`，先另存一份。建筑与地形按米组织。集合 46、48 包含林下植物和苏铁，47 用于校外远景。同一类植物常共用网格，单独调整一株前可以将网格设为单用户。

公开版保留了 V8.2 的 5,666 个场景对象与 95 张内嵌图像，清理了历史交接文本和本机路径。版本从 V8.2 起步，重建网页直接使用这个模型。无需安装 Blender MCP，也无需取得早期底稿。

## 只改网页

在 `V8_2_建模工作稿/04_网站` 中修改 `index.html`、`style.css`、`ui.js`、`walk.js` 或 `render.js`。已还原 HTML 后，可复用网页中内嵌的模型和纹理。

```sh
python3 V8_2_建模工作稿/02_源工程/repack.py
```

结果另存为 `衡阳八中_V8_2_校园漫游_自改.html`。未改动源码时，加 `--check` 可以核对原始网页。离线漫游保留地点搜索与跑饭路线，公开版移除了旧版渲染对比。

## 修改几何后重新导出

下列示例从项目根目录执行。需要 Blender 4.5 LTS、Python 3、NumPy 和 FFmpeg，确保命令能在终端中使用。完整导出会重写同名漫游网页，建议在工作副本中进行。首次运行下载脚本时需要访问 Poly Haven，脚本会验证 41 个构建素材的 SHA-256。只浏览模型和成品网页无需下载。

```sh
python3 V8_2_建模工作稿/02_源工程/fetch_assets.py
blender --factory-startup --disable-autoexec -b HY8_Campus_V8_2.blend --python-exit-code 3 -P V8_2_建模工作稿/02_源工程/export82.py
python3 V8_2_建模工作稿/02_源工程/pack82.py
python3 V8_2_建模工作稿/02_源工程/bundle82.py
```

导出器将场景打包为实时浏览所用的网格、材质和实例。建模时如果改变了建筑轮廓、台阶、入口或树种，还要核对 `walk.js`、路线采样、地图底图与远景树贴图。路径脚本之间存在调用关系，文件名中的数字沿用原函数名。

## 测试

在已还原网页的项目根目录用 Node.js 24 执行第一条命令。第二条需要完成几何导出和 pack82.py 打包。第三条在 Blender 中检查路线和模型内嵌文件。

```sh
node --max-old-space-size=4096 V8_2_建模工作稿/02_源工程/testbundle.cjs
node --max-old-space-size=4096 V8_2_建模工作稿/02_源工程/motion.cjs
blender --factory-startup --disable-autoexec -b HY8_Campus_V8_2.blend --python-exit-code 3 -P V8_2_建模工作稿/02_源工程/verify8.py -- full
```

V8.2 发布副本已通过 58 条路线和 80,844 个采样点的检查。Node 测试覆盖场景组装、地点、搜索、行走、飞行、自动路线和接管，使用模拟的页面与渲染设备。最终画面与帧率仍需在真实浏览器和显卡上检查。部分家具与植被允许穿行。
