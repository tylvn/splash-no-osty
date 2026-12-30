# Splash No Osty (Prediction-Compatible)

简体中文: [README.zh-CN.md](README.zh-CN.md)

A standalone mod for **Slay the Spire 2** that removes the 12 Osty-dependent attack cards from [Splash](https://slay-the-spire-2.fandom.com/) generation — **while keeping [RandomForeseer](https://steamcommunity.com/sharedfiles/filedetails/?id=3747531952)'s Splash RNG prediction 100% accurate**.

> **Key guarantee — RandomForeseer prediction parity**
>
> This mod does **not** break, desynchronise, or distort RandomForeseer's prediction of Splash. On the contrary, it fixes the drift that existed between the original *Splash No Osty Cards* workshop mod and RandomForeseer:
>
> - RandomForeseer's `SplashOnPlay` mirror and real `Splash.OnPlay` now exclude the **exact same 12 cards** from the **exact same ordered candidate list**.
> - Both call `CardFactory.FilterForCombat` with the same generation context, so `TakeRandom(3, Rng.CombatCardGeneration)` performs the identical `UnstableShuffle` (Fisher–Yates) over an identical pool, consuming the identical `1 + (N - 1)` random draws.
> - The 3 offered attacks shown by RandomForeseer match the 3 attacks actually offered in game, and every subsequent prediction sharing `CombatCardGeneration` stays in sync.
>
> Splash remains a "choose 1 of 3" effect, so RandomForeseer still legitimately reports its standard `UnresolvedPlayerChoice` risk; that is unrelated to RNG accuracy.

## What changes

**Vanilla Splash**: "Choose 1 of 3 random Attacks from another character's card pool to add to your Hand. It's free to play this turn." Some of those attacks require Osty (Bone Shards, Fetch, etc.) and are useless without him.

**With this mod**: those 12 attack cards are excluded from Splash's random attack pool; all other Splash behaviour is untouched.

Excluded cards: `BoneShards`, `Fetch`, `Flatten`, `HighFive`, `Poke`, `Protector`, `Rattle`, `RightHandHand`, `SicEm`, `Snap`, `Squeeze`, `Unleash`.

## How prediction parity works

| Path | Candidate filter | RNG consumption |
| --- | --- | --- |
| Real `Splash.OnPlay` | `CardFactory.GetDistinctForCombat` → `FilterForCombat` → `CanBeGeneratedInCombat` excluded for 12 cards | `CombatCardGeneration`: `1 + (N-1)` draws |
| RandomForeseer `CardOnPlayMirrors.SplashOnPlay` | Same `FilterForCombat`, with the same exclusion context toggled around the mirror | Identical `1 + (N-1)` draws |

Implementation details:

- A Harmony `Prefix`/`Finalizer` wraps `RandomForeseer`'s `CardGenerationCardMirrors.SplashOnPlay` mirror and opens the same generation context used by real `Splash.OnPlay`. The mirror is found by reflection at runtime, so there is **no hard dependency** on RandomForeseer; if it is absent the patch is simply skipped.
- If the original *Splash No Osty Cards* (`SplashNoOstyCards`) workshop mod is also installed, this mod reuses its `SplashGenerationContext.Active` flag (saving and restoring the previous value) instead of installing a duplicate `CanBeGeneratedInCombat` filter.
- Otherwise this mod installs the complete standalone filter itself: `Splash.OnPlay` (`Prefix` + `Finalizer`, never skipping the original method) plus a `Postfix` on `CardModel.get_CanBeGeneratedInCombat`.
- No framework dependency: only `sts2.dll`, `0Harmony.dll`, and `GodotSharp.dll` shipped with the game.

## Installation

1. Build (`python build.py`) or download the release files `SplashNoOsty.dll` and `SplashNoOsty.json`.
2. Place them in `<Slay the Spire 2>/mods/SplashNoOsty/`.
3. Enable **Splash No Osty (Prediction-Compatible)** in the in-game Mod menu and restart.

Alternatively subscribe to the [Steam Workshop release](https://steamcommunity.com/sharedfiles/filedetails/?id=3866717582).

## Build from source

Requirements: Slay the Spire 2 v0.115.0, .NET 10 Roslyn compiler + reference assemblies (cached toolchain path can be overridden in `build.py`), Python 3.10+.

```bash
python build.py            # compile and install into the game's mods folder
python build.py --no-install
python build.py --out ./dist
```

## Compatibility

- Verified against game **v0.115.0** and **RandomForeseer v0.21.3**.
- Does not skip `Splash.OnPlay` via a returning-false prefix, so other mods' wrappers on that method remain intact.
- Works with or without RandomForeseer and with or without the original `SplashNoOstyCards` mod.

## License

Personal / source-available. Unofficial fan mod; not affiliated with MegaCrit Games.
