# MTR 3 车包制作、保留旧格式与 NTE 动画

## 判断渲染路径

目标仍是 3.x 时，保留 `assets/mtr/mtr_custom_resources.json` 下以车型 ID 为键的 `custom_trains`。先解出旧包的基础车型、车长级别、编组筛选、部件、贴图、门、声音和扩展依赖。查目标实例实际装载的 MTR、加载器与扩展 JAR，排除同名旧包抢占。以实际加载日志区分以下路径。

- **原生旧车**　从该版已加载的同类车核实 `base_type`、模型或换皮入口、车号和车门筛选。保留原来继承的资源。先用单车和首尾车分别验证基础车型尺寸、乘车位置、开门侧与贴图。没有脚本依赖的修改保持原依赖集合。
- **NTE 脚本车**　逐个解析 `script_files`，追到脚本加载的 OBJ、贴图、分组和渲染层。看首次脚本异常及堆栈。注册成功但全车不可见时，检查依赖版本、脚本是否执行、分组名是否命中、原点和裁剪。
- **双版本新车**　共用有语义分组的源模型和图集。分别生成 3.x 注册与渲染逻辑、4.x 注册与位置属性。滤掉仅用于另一版本的锚点或辅助几何。基础车型决定的间距和交互仍需单测。

以下取自 Minecraft 1.20.1 Fabric + Fabric API、MTR 3.2.2-hotfix-1、NTE 0.5.2 的 SS8 0001。换版本先复核方法签名、单位和渲染阶段。

## 最小注册和模型分组

```json
{
  "custom_trains": {
    "ss8_0001": {
      "name": "SS8 0001 | 普通版",
      "color": "195595",
      "base_type": "train_19_2",
      "has_gangway_connection": false,
      "bogie_position": 4.7,
      "script_files": ["ss8_0001_nte:train/ss8.js"]
    }
  }
}
```

1. 上例脚本在 `assets/ss8_0001_nte/train/ss8.js`。同目录放车体、走行部、仪表 OBJ 及其 MTL 和图集。使用有目录的资源路径，核对 `mtllib`、`usemtl`、`map_Kd`。从另一导出器转入时用不对称文字校验 V 轴，只翻转一次。
2. 先把固定车体、转向架框、各轮对、各侧各端门、头尾灯、升降弓、玻璃、仪表分开。按轴心和拓扑确认轮对分组，检查遗漏、重复和空组。合并多个文件的同名组会覆盖时加前缀。
3. 脚本加载时用 `ModelManager.loadPartedRawModel` 按组读取，指定贴图与渲染层后用 `uploadVertArrays` 缓存。样车用 `exterior`、`exteriortranslucent`、`light` 分离实体、玻璃和发光部件。每帧只选择组和变换，透明件最后绘制。`create` 初始化列车独有状态，`dispose` 按所有权释放专用资源。
4. 样车源模型前端为 −Z，脚本坐标前端为 +Z，绘制每车前统一 `rotateY(Math.PI)`、`translate(0,-1,0)` 以校正朝向和 1 m 的高差。用非对称标记验证，再定左右和头尾。整车已转向时避免又交换站台许可。每车、每轴和每扇门分别配对 `pushPose/popPose`。

## 车轮、速度与仪表

下列片段放在每列车的 `render(ctx,state,train)` 开头，`create` 先令 `state.angle=0`。该 API 的速度单位为方块每 tick，按 1 方块 1 m、每秒 20 tick、帧差为秒计算。

```js
var speed = Math.abs(train.speed());
var kmh = Math.min(999, Math.round(speed * 72));
var radius = 0.625; // 本例踏面半径，米
var sign = train.isReversed() ? 1 : -1;
state.angle = (state.angle + sign * speed * 20 * Timing.delta() / radius) % (2 * Math.PI);
if (!train.shouldRender()) return;
```

- 角度每帧每列只累计一次。同半径各轴共享角度，半径不同则累计距离后按半径换算。先移至转向架中心（本例 Z 为 ±4.7 m），再对轮对执行 `T(轴心) Rx(angle) T(-轴心)`。本例轴心局部 Y 为 0.625、Z 为 ±1.45 m。框架不跟轮滚转。用有标记的轮辐做低速连续帧检查，停车不漂移，换向不倒滑。另查曲线转向架偏航。
- 从底图删除烘焙指针和固定速度数字，留下刻度、单位和背景。用 0 到 9 的图集面片绘制百十个位，旋转指针对齐表盘零点、量程与倾角。样车角度为 `130° − 1.30° × min(200, speed × 72)`。另一端按实际仪表台变换，法线朝司机。
- 近景或玩家乘车时绘制细节。对照同一时刻真实速度抽检静止、加速、减速、换向。样车曾抽到 000、047、024。分列报告速度、压力、电流和其他屏幕实际联动范围，缺数据的显示注明静态。

## 内开门和灯弓

`create` 中初始化 `state.left=[]` 和 `state.right=[]`。先量门轴、门厚、把手和可用内侧空间。实车方向未确认时标记为推定。以下仅示意本例每车每侧的计算，`side` 为左 −1 或右 +1，`end` 为两端的 +1 或 −1。

```js
var d = Math.max(0, Math.min(1, train.doorValue()));
var allowed = side === -1 ? train.doorLeftOpen[car] : train.doorRightOpen[car];
var latch = side === -1 ? state.left : state.right;
if (allowed) latch[car] = true;
if (!allowed && d < 0.001) latch[car] = false;
var a = latch[car] ? side * end * 1.43117 * d*d*(3-2*d) : 0;
```

- 对门扇连同把手施加 `T(铰点) Ry(a) T(-铰点)`。本例机房侧铰点约为 `(side×1.554, 0, −end×6.267)`，内开约 82°。用门自由端距车中心线的变化验证朝内。关门时许可先消失，锁存到门值归零，防止突然跳闭。若车组复用或站台直接换侧，再检验状态清理。
- 用 `train.isOnRoute()`、速度、`train.isReversed()` 及首末车号共同控制头尾灯与受电弓。按实际行进方向核对白前红后、重联中部灭灯、后弓升起和回库落弓。停车停站与在库分开。
- 录下同一车门的闭合、半开、全开、半闭、闭合和背侧画面，检查穿墙、撞座椅和开错侧。另用普通乘客测试站台上下车。渲染脚本改变可见几何后仍需核实基础车型门口及碰撞。
