#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "HollowWalker.generated.h"

class USceneComponent;
class UStaticMeshComponent;
class UAudioComponent;
class USoundBase;
class UMaterialInstanceDynamic;

/** Chapter 3's giant background walker machine, alive: the sphere body breathes up and down and slowly turns,
 *  and its six legs lift one after another as if it shifts its weight (Tools/ch3_desert.py places them;
 *  meshes SM_DS_WalkerBody / SM_DS_WalkerLeg from Tools/blender_desert_machines.py). Scenery only, no collision. */
UCLASS()
class AHollowWalker : public AActor
{
	GENERATED_BODY()

public:
	AHollowWalker();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Hollowlight")
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Hollowlight")
	TObjectPtr<UStaticMeshComponent> Body;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Hollowlight")
	TArray<TObjectPtr<UStaticMeshComponent>> Legs;

	/** seconds for all six legs to take their turn */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Hollowlight", meta=(Units="s"))
	float StepPeriod = 14.0f;

	/** how far a leg lifts, degrees at the hip */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Hollowlight")
	float LiftDeg = 14.0f;

	/** body turn either way, degrees */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Hollowlight")
	float TurnDeg = 12.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Hollowlight", meta=(Units="s"))
	float TurnPeriod = 40.0f;

	/** body breathing, cm in mesh units (scaled with the actor) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Hollowlight", meta=(Units="cm"))
	float BobHeight = 35.0f;

	/** looping deep drone; louder the nearer the player walks past (along X) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Hollowlight|Sound")
	TObjectPtr<USoundBase> HumSound;

	/** played (one of them) when a leg lifts, if the player is near enough */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Hollowlight|Sound")
	TArray<TObjectPtr<USoundBase>> CreakSounds;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Hollowlight|Sound")
	float HumVolume = 0.35f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Hollowlight|Sound")
	float CreakVolume = 0.45f;

	/** beyond this distance along X from the player the walker is silent */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Hollowlight|Sound", meta=(Units="cm"))
	float HearRange = 16000.0f;

	/** the cyan lights (material slot 1, scalar "Strength") pulse between Min and Max */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Hollowlight|Glow")
	float GlowMin = 0.5f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Hollowlight|Glow")
	float GlowMax = 2.2f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Hollowlight|Glow", meta=(Units="s"))
	float GlowPeriod = 3.5f;

private:
	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> Hum;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> GlowMID;

	float Time = 0.0f;
	TArray<float> PrevPhase;
	float Nearness() const;
	FRotator HomeRot = FRotator::ZeroRotator;
};
