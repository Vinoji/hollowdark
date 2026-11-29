// Copyright Epic Games, Inc. All Rights Reserved.

using UnrealBuildTool;

public class Hollowlight : ModuleRules
{
	public Hollowlight(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

		PublicDependencyModuleNames.AddRange(new string[] {
			"Core",
			"CoreUObject",
			"Engine",
			"InputCore",
			"EngineSettings",
			"EnhancedInput",
			"AIModule",
			"StateTreeModule",
			"GameplayStateTreeModule",
			"UMG",
			"Slate",
			"SlateCore",
			"RHI"
		});

		PrivateDependencyModuleNames.AddRange(new string[] { });

		PublicIncludePaths.AddRange(new string[] {
			"Hollowlight",
			"Hollowlight/Variant_Platforming",
			"Hollowlight/Variant_Platforming/Animation",
			"Hollowlight/Variant_Combat",
			"Hollowlight/Variant_Combat/AI",
			"Hollowlight/Variant_Combat/Animation",
			"Hollowlight/Variant_Combat/Gameplay",
			"Hollowlight/Variant_Combat/Interfaces",
			"Hollowlight/Variant_Combat/UI",
			"Hollowlight/Variant_SideScrolling",
			"Hollowlight/Variant_SideScrolling/AI",
			"Hollowlight/Variant_SideScrolling/Gameplay",
			"Hollowlight/Variant_SideScrolling/Interfaces",
			"Hollowlight/Variant_SideScrolling/UI"
		});

		// Uncomment if you are using Slate UI
		// PrivateDependencyModuleNames.AddRange(new string[] { "Slate", "SlateCore" });

		// Uncomment if you are using online features
		// PrivateDependencyModuleNames.Add("OnlineSubsystem");

		// To include OnlineSubsystemSteam, add it to the plugins section in your uproject file with the Enabled attribute set to true
	}
}
