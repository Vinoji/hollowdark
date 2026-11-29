// Hollowlight - the lights-out lever puzzle (end of chapter 1, the lab). The way out is shut by a security shutter that
// stays locked while the lab has power ("LOCKED" when he walks up to it). The fuse box with the lever is back at the
// lab entrance: pulling it ("F  CUT POWER") kills every light tagged PowerTag (they flicker and die), the shutter's
// lock fails and it rolls up - but the dead power also boots the security bot (hunters tagged PowerTag, placed with
// bDormant). In the dark he only sees as far as his own lamp reaches (ViewScale), so the child slips past from one
// hiding place to the next to reach the open shutter.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SideScrollingInteractable.h"
#include "HollowPowerLever.generated.h"

class UBoxComponent;
class UStaticMeshComponent;
class UPointLightComponent;
class UWidgetComponent;
class ULightComponent;
class USoundBase;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class ACharacter;

UCLASS()
class AHollowPowerLever : public AActor, public ISideScrollingInteractable
{
	GENERATED_BODY()

public:

	AHollowPowerLever();

	virtual void Tick(float DeltaSeconds) override;

	virtual void Interaction(AActor* Interactor) override;

	bool IsPowerOff() const { return bPulled; }

protected:

	virtual void BeginPlay() override;

	/** Places the shutter in the editor too (so the level shows where it is) */
	virtual void OnConstruction(const FTransform& Transform) override;
	void PlaceShutter();

	UPROPERTY(VisibleAnywhere, Category="Power")
	TObjectPtr<UStaticMeshComponent> PanelMesh;

	/** Tilts down when pulled */
	UPROPERTY(VisibleAnywhere, Category="Power")
	TObjectPtr<UStaticMeshComponent> LeverMesh;

	UPROPERTY(VisibleAnywhere, Category="Power")
	TObjectPtr<UBoxComponent> UseZone;

	UPROPERTY(VisibleAnywhere, Category="Power")
	TObjectPtr<UWidgetComponent> Prompt;

	/** The shutter across the path (world placed at ShutterAt) */
	UPROPERTY(VisibleAnywhere, Category="Power")
	TObjectPtr<UStaticMeshComponent> ShutterMesh;

	UPROPERTY(VisibleAnywhere, Category="Power")
	TObjectPtr<UBoxComponent> ShutterBlock;

	/** Red while locked, green once open */
	UPROPERTY(VisibleAnywhere, Category="Power")
	TObjectPtr<UPointLightComponent> ShutterLamp;

	UPROPERTY(VisibleAnywhere, Category="Power")
	TObjectPtr<UWidgetComponent> LockedNote;

	/** Lights in actors with this tag go out; hunters with it are woken */
	UPROPERTY(EditAnywhere, Category="Power")
	FName PowerTag = TEXT("LabPower");

	/** Bottom centre of the shutter (it spans the path across Y) */
	UPROPERTY(EditAnywhere, Category="Power")
	FVector ShutterAt = FVector(45500.0f, 0.0f, 140.0f);

	UPROPERTY(EditAnywhere, Category="Power", meta = (Units = "cm"))
	float ShutterOpenHeight = 440.0f;

	/** What is left of the lights once the power is off */
	UPROPERTY(EditAnywhere, Category="Power")
	float DarkFactor = 0.05f;

	/** In the dark the bot sees this much of his normal view distance */
	UPROPERTY(EditAnywhere, Category="Power")
	float ViewScale = 0.7f;

	/** Seconds the bot stands booting up after the power dies */
	UPROPERTY(EditAnywhere, Category="Power", meta = (Units = "s"))
	float BootTime = 2.0f;

	UPROPERTY(EditAnywhere, Category="Power", meta = (Units = "cm"))
	float UseRange = 150.0f;

	UPROPERTY(EditAnywhere, Category="Power")
	TObjectPtr<USoundBase> PullSound;

	/** The hum of the lab dying */
	UPROPERTY(EditAnywhere, Category="Power")
	TObjectPtr<USoundBase> PowerDownSound;

	/** Tank glass with its glow on / off (the glass glow has no parameter, so the material is swapped) */
	UPROPERTY(EditAnywhere, Category="Power")
	TObjectPtr<UMaterialInterface> GlassOn;

	UPROPERTY(EditAnywhere, Category="Power")
	TObjectPtr<UMaterialInterface> GlassOff;

	/** The shutter rolling up */
	UPROPERTY(EditAnywhere, Category="Power")
	TObjectPtr<USoundBase> ShutterSound;

private:

	struct FPowerLight
	{
		TWeakObjectPtr<ULightComponent> Light;
		float Base = 0.0f;
	};
	TArray<FPowerLight> Lights;

	/** Glowing materials (tank liquid, screens, lamps) on meshes in PowerTag actors: dimmed with the lights */
	struct FPowerGlow
	{
		TWeakObjectPtr<UMaterialInstanceDynamic> MID;
		FName Param;
		float Base = 0.0f;
		/** Also dim its "Color" (the tank liquid's fresnel glow ignores Strength) */
		bool bColor = false;
		FLinearColor BaseColor = FLinearColor::Black;
	};
	TArray<FPowerGlow> Glows;

	TArray<TPair<TWeakObjectPtr<UStaticMeshComponent>, int32>> GlassSlots;
	bool bGlassOff = false;

	/** Glowing meshes with nothing to dim (bubbles): hidden while the power is off */
	TArray<TWeakObjectPtr<UStaticMeshComponent>> HideWhenOff;

	bool CanUse(const ACharacter* Child) const;
	void ShowNote(UWidgetComponent* W, bool bWant, float& A, float DeltaSeconds, float Height);

	bool bPulled = false;
	bool bBotsWoken = false;
	bool bShutterSound = false;
	/** The hint (an AHollowHint tagged PowerTag) is shown the first time he reaches the locked shutter */
	bool bHintDone = false;
	float SincePull = 0.0f;
	float PromptA = 0.0f;
	float NoteA = 0.0f;
	float PromptTime = 0.0f;
};
