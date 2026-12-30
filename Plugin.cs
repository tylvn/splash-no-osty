using System;
using System.Linq;
using System.Reflection;
using HarmonyLib;
using MegaCrit.Sts2.Core.Logging;
using MegaCrit.Sts2.Core.Modding;
using MegaCrit.Sts2.Core.Models;
using MegaCrit.Sts2.Core.Models.Cards;

namespace SplashNoOsty;

/// <summary>
/// A standalone "Splash no Osty cards" mod with full RandomForeseer prediction parity.
///
/// Why predictions used to drift:
///   Real gameplay: Splash.OnPlay -> CardFactory.GetDistinctForCombat(..., Rng.CombatCardGeneration)
///                  -> FilterForCombat -> CardModel.CanBeGeneratedInCombat (12 Osty attacks = false)
///                  -> TakeRandom -> UnstableShuffle (Fisher-Yates over the filtered pool).
///   RandomForeseer: CardOnPlayMirrors.SplashOnPlay mirrors this via its own GetDistinctForCombat,
///                   which also calls CardFactory.FilterForCombat -> CanBeGeneratedInCombat,
///                   but without Splash.OnPlay's generation context. The 12 cards stayed in the
///                   shuffle pool, so the predicted options and the RNG state both diverged.
///
/// This mod opens the exact same generation context around RandomForeseer's SplashOnPlay mirror.
/// Both paths therefore filter the same 12 cards from the same ordered candidate list and consume
/// the exact same number of CombatCardGeneration random draws:
///   1 + (N - 1) draws for an N-card filtered pool.
/// Predictions of Splash's 3 offered attacks (and every subsequent prediction sharing that RNG
/// stream) match actual gameplay. If the original workshop SplashNoOstyCards is also installed,
/// its SplashGenerationContext.Active flag is reused instead of duplicating the filter.
/// </summary>
[ModInitializer(nameof(Initialize))]
public static class ModEntry
{
	public const string ModId = "SplashNoOsty";
	public const string HarmonyId = "com.tylvn.splash-no-osty";

	[ThreadStatic] private static int _ownSplashDepth;
	[ThreadStatic] private static int _predictionDepth;
	[ThreadStatic] private static bool _savedUpstreamActive;

	private static FieldInfo? _upstreamActiveField;

	/// <summary>The 12 Necrobinder attack cards that require Osty to function.</summary>
	private static readonly Type[] ExcludedCards =
	{
		typeof(BoneShards),
		typeof(Fetch),
		typeof(Flatten),
		typeof(HighFive),
		typeof(Poke),
		typeof(Protector),
		typeof(Rattle),
		typeof(RightHandHand),
		typeof(SicEm),
		typeof(Snap),
		typeof(Squeeze),
		typeof(Unleash),
	};

	public static void Initialize()
	{
		Harmony harmony = new Harmony(HarmonyId);
		_upstreamActiveField = FindUpstreamActiveField();
		bool upstream = _upstreamActiveField != null;

		if (!upstream)
		{
			InstallStandaloneFilter(harmony);
		}

		bool predictionSync = TryPatchPredictionMirror(harmony);
		Log.Info($"[SplashNoOsty] Active: upstreamFilter={upstream}, standaloneFilter={!upstream}, randomForeseerParity={predictionSync}. " +
		         "Splash and RandomForeseer use the identical filtered card pool.", 2);
	}

	private static void InstallStandaloneFilter(Harmony harmony)
	{
		MethodInfo? onPlay = typeof(Splash).GetMethod("OnPlay", BindingFlags.Instance | BindingFlags.NonPublic);
		MethodInfo? canGenerate = typeof(CardModel)
			.GetProperty("CanBeGeneratedInCombat", BindingFlags.Instance | BindingFlags.Public)?
			.GetGetMethod(nonPublic: true);

		if (onPlay == null || canGenerate == null)
		{
			throw new MissingMethodException("Splash.OnPlay or CardModel.get_CanBeGeneratedInCombat was not found");
		}

		// Prefix/Finalizer (not a returning-false prefix) keeps other mods' wrappers intact.
		harmony.Patch(onPlay,
			new HarmonyMethod(typeof(ModEntry), nameof(SplashOnPlayPrefix)),
			null,
			null,
			new HarmonyMethod(typeof(ModEntry), nameof(SplashOnPlayFinalizer)));
		harmony.Patch(canGenerate,
			null,
			new HarmonyMethod(typeof(ModEntry), nameof(CanBeGeneratedInCombatPostfix)));
		Log.Info("[SplashNoOsty] Standalone filter installed: 12 Osty attack cards excluded from Splash.", 2);
	}

	private static FieldInfo? FindUpstreamActiveField()
	{
		foreach (Assembly assembly in AppDomain.CurrentDomain.GetAssemblies())
		{
			try
			{
				Type? type = assembly.GetType("SplashNoOstyCards.SplashGenerationContext", throwOnError: false);
				FieldInfo? field = type?.GetField("Active", BindingFlags.Public | BindingFlags.Static);
				if (field != null && field.FieldType == typeof(bool))
				{
					return field;
				}
			}
			catch
			{
				// Ignore unloadable assemblies.
			}
		}
		return null;
	}

	/// <summary>
	/// Wraps RandomForeseer's SplashOnPlay mirror so its CardFactory.FilterForCombat call sees
	/// exactly the same exclusion context as a real Splash.OnPlay. No compile-time dependency:
	/// the mirror is located by name at runtime and the patch is skipped if absent.
	/// </summary>
	private static bool TryPatchPredictionMirror(Harmony harmony)
	{
		try
		{
			foreach (Assembly assembly in AppDomain.CurrentDomain.GetAssemblies())
			{
				Type[] types;
				try
				{
					types = assembly.GetTypes();
				}
				catch (ReflectionTypeLoadException ex)
				{
					types = ex.Types.Where(t => t != null).ToArray()!;
				}
				catch
				{
					continue;
				}

				MethodInfo? mirror = types
					.Where(t => t.Name == "CardGenerationCardMirrors")
					.SelectMany(t => t.GetMethods(BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic))
					.FirstOrDefault(m => m.Name == "SplashOnPlay" && m.GetParameters().Length == 2);
				if (mirror == null)
				{
					continue;
				}

				harmony.Patch(mirror,
					new HarmonyMethod(typeof(ModEntry), nameof(PredictionEnter)),
					null,
					null,
					new HarmonyMethod(typeof(ModEntry), nameof(PredictionExit)));
				Log.Info($"[SplashNoOsty] Prediction parity installed on {mirror.DeclaringType?.FullName}.{mirror.Name}.", 2);
				return true;
			}
		}
		catch (Exception ex)
		{
			Log.Warn($"[SplashNoOsty] Prediction parity patch failed: {ex.GetType().Name}: {ex.Message}", 2);
		}
		return false;
	}

	private static void SplashOnPlayPrefix() => _ownSplashDepth++;

	private static void SplashOnPlayFinalizer()
	{
		if (_ownSplashDepth > 0)
		{
			_ownSplashDepth--;
		}
	}

	private static void CanBeGeneratedInCombatPostfix(CardModel __instance, ref bool __result)
	{
		if (_ownSplashDepth == 0 && _predictionDepth == 0)
		{
			return;
		}

		if (IsExcluded(__instance))
		{
			__result = false;
		}
	}

	private static void PredictionEnter()
	{
		_predictionDepth++;
		if (_predictionDepth == 1 && _upstreamActiveField != null)
		{
			_savedUpstreamActive = (bool)_upstreamActiveField.GetValue(null)!;
			_upstreamActiveField.SetValue(null, true);
		}
	}

	private static void PredictionExit()
	{
		if (_predictionDepth <= 0)
		{
			return;
		}
		_predictionDepth--;
		if (_predictionDepth == 0 && _upstreamActiveField != null)
		{
			_upstreamActiveField.SetValue(null, _savedUpstreamActive);
		}
	}

	private static bool IsExcluded(CardModel card)
	{
		foreach (Type type in ExcludedCards)
		{
			if (type.IsInstanceOfType(card))
			{
				return true;
			}
		}
		return false;
	}
}
