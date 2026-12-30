# 飞溅去除奥提斯卡（预测兼容） · Splash No Osty

English: [README.md](README.md)

《杀戮尖塔 2》独立模组：让「飞溅（Splash）」不再生成依赖奥提斯（Osty）的 12 张攻击牌，**同时确保「随机数预测（RandomForeseer）」对飞溅的随机数预测结果与游戏实际完全一致**。

> **核心保证：不影响「随机数预测」对飞溅的预测结果**
>
> 本模组不仅不会破坏或干扰 RandomForeseer 的飞溅预测，反而修复了原版 *Splash No Osty Cards* 工坊模组与 RandomForeseer 之间的预测漂移：
>
> - RandomForeseer 的 `SplashOnPlay` 镜像与真实 `Splash.OnPlay` 现在从**完全相同的有序候选列表**中排除**完全相同的 12 张牌**。
> - 两条路径都在相同的生成上下文下调用 `CardFactory.FilterForCombat`，因此 `TakeRandom(3, Rng.CombatCardGeneration)` 对相同规模的牌池执行完全相同的 `UnstableShuffle`（Fisher–Yates）洗牌，消耗完全相同的 `1 + (N - 1)` 次随机数。
> - RandomForeseer 显示的 3 个飞溅候选攻击牌与实际游戏中出现的 3 张一致；同一场战斗中后续共用 `CombatCardGeneration` 随机流的预测也不会再漂移。
>
> 飞溅本身仍是「三选一」效果，因此 RandomForeseer 仍会正常提示 `UnresolvedPlayerChoice`（玩家选择未定）风险，这与随机数预测精度无关。

## 效果变化

**原版飞溅**：「从另一角色的牌池中随机选择 3 张攻击牌，选 1 张加入手牌，本回合免费打出。」其中部分攻击牌需要奥提斯才能发挥作用。

**安装本模组后**：这 12 张奥提斯攻击牌不再进入飞溅的攻击牌池，飞溅的其余机制保持不变。

排除的 12 张牌：`BoneShards`、`Fetch`、`Flatten`、`HighFive`、`Poke`、`Protector`、`Rattle`、`RightHandHand`、`SicEm`、`Snap`、`Squeeze`、`Unleash`。

## 预测兼容原理

| 路径 | 候选过滤 | 随机数消耗 |
| --- | --- | --- |
| 真实 `Splash.OnPlay` | `CardFactory.GetDistinctForCombat` → `FilterForCombat` → `CanBeGeneratedInCombat` 排除 12 张牌 | `CombatCardGeneration`：`1 + (N-1)` 次 |
| RandomForeseer `CardOnPlayMirrors.SplashOnPlay` | 相同的 `FilterForCombat` 与相同的排除上下文 | 完全相同的 `1 + (N-1)` 次 |

实现要点：

- 用 Harmony `Prefix` / `Finalizer` 包裹 RandomForeseer 的 `CardGenerationCardMirrors.SplashOnPlay` 镜像，在其运行期间打开与真实 `Splash.OnPlay` 相同的生成上下文。镜像在运行时通过反射查找，**对 RandomForeseer 无硬依赖**；未安装时自动跳过。
- 若同时安装了原工坊模组 `SplashNoOstyCards`，则复用其 `SplashGenerationContext.Active` 开关（并保存/恢复原值），不重复安装 `CanBeGeneratedInCombat` 过滤。
- 否则自行安装完整的独立过滤：`Splash.OnPlay`（`Prefix` + `Finalizer`，绝不跳过原方法）+ `CardModel.get_CanBeGeneratedInCombat` 的 `Postfix`。
- 无框架依赖，仅引用游戏自带的 `sts2.dll`、`0Harmony.dll` 与 `GodotSharp.dll`。

## 安装

1. 运行 `python build.py` 构建，或获取发布文件 `SplashNoOsty.dll` 与 `SplashNoOsty.json`。
2. 放入 `<Slay the Spire 2>/mods/SplashNoOsty/` 目录。
3. 在游戏内 Mod 菜单启用 **Splash No Osty (Prediction-Compatible)** 并重启。

也可订阅 [Steam 创意工坊版本](https://steamcommunity.com/sharedfiles/filedetails/?id=3866717582)。

## 从源码构建

环境要求：《杀戮尖塔 2》v0.115.0、.NET 10 Roslyn 编译器与参考程序集（可在 `build.py` 中指定缓存路径）、Python 3.10+。

```bash
python build.py            # 编译并安装到游戏 mods 目录
python build.py --no-install
python build.py --out ./dist
```

## 兼容性

- 已在游戏 **v0.115.0** 与 **RandomForeseer v0.21.3** 下验证。
- 不使用「返回 false 的 Prefix」跳过 `Splash.OnPlay`，因此其他模组挂在该方法上的补丁不受影响。
- 无论是否安装 RandomForeseer、是否安装原版 `SplashNoOstyCards`，都能正常工作。

## 许可

源码公开，个人使用。非官方粉丝模组，与 MegaCrit Games 无关。
