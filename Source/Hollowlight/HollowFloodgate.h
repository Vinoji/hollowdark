// Hollowlight - the floodgate puzzle (chapter 2): a wheel on the ledge above a dry basin. The child HOLDS Interact at
// the wheel; when it has turned all the way, the drowned door in the far wall lifts and the river pours in - the water
// rises (slowly at first, then fast) until it is level with the top of the far wall. A floating crate in the basin
// rides up on the water, so: push the crate to the far wall first, open the gate, run down and get on the crate before
// the water is deep, and ride it up to the wall top. Turning the wheel again closes the gate and the basin drains.
// Deep water (feet more than DrownDepth under the surface) sends him back to the checkpoint and drains the basin.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "HollowFloodgate.generated.h"

class UStaticMeshComponent;
class UWidgetComponent;
class UAudioComponent;
class USoundBase;
class ACharacter;
class AHollowPushBox;

UCLASS()
class AHollowFloodgate : public AActor
{
	GENERATED_BODY()

public:

	AHollowFloodgate();

	virtual void Tick(float DeltaSeconds) override;

	/** 0 = dry, 1 = full (for tests) */
	UFUNCTION(BlueprintPure, Category="Floodgate")
	float GetFill() const { return Fill; }

	UFUNCTION(BlueprintPure, Category="Floodgate")
	float GetWaterLevel() const { return Level; }

protected:

	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, Category="Floodgate")
	TObjectPtr<USceneComponent> Root;

	/** The wheel: spins about the Y axis while he turns it */
	UPROPERTY(VisibleAnywhere, Category="Floodgate")
	TObjectPtr<UStaticMeshComponent> Wheel;

	UPROPERTY(VisibleAnywhere, Category="Floodgate")
	TObjectPtr<UWidgetComponent> Prompt;

	UPROPERTY(VisibleAnywhere, Category="Floodgate")
	TObjectPtr<UAudioComponent> Creak;

	/** The water surface of the basin (a plane actor): moved up and down */
	UPROPERTY(EditAnywhere, Category="Floodgate")
	TObjectPtr<AActor> Water;

	/** The floating crate: floats on the water (its own push / pull still works when it sits on the bottom) */
	UPROPERTY(EditAnywhere, Category="Floodgate")
	TObjectPtr<AHollowPushBox> Crate;

	/** The drowned door in the far wall: lifts by DoorLift when the gate opens */
	UPROPERTY(EditAnywhere, Category="Floodgate")
	TObjectPtr<AActor> Door;

	UPROPERTY(EditAnywhere, Category="Floodgate", meta = (Units = "cm"))
	float DoorLift = 200.0f;

	/** Optional: the river pouring through the opened sluice (grows in when the door is up, gone when it closes) */
	UPROPERTY(EditAnywhere, Category="Floodgate")
	TObjectPtr<AActor> Pour;

	/** Optional: the churn where the pour hits the water (rides on the water surface) */
	UPROPERTY(EditAnywhere, Category="Floodgate")
	TObjectPtr<AActor> Foam;

	/** Optional: more water (the flooded street in front of the basin, floating planks) that rises with the level,
	 *  keeping its height above the water */
	UPROPERTY(EditAnywhere, Category="Floodgate")
	TArray<TObjectPtr<AActor>> FollowWater;

	UPROPERTY(EditAnywhere, Category="Floodgate", meta = (Units = "cm"))
	float LowLevel = -230.0f;

	UPROPERTY(EditAnywhere, Category="Floodgate", meta = (Units = "cm"))
	float HighLevel = 60.0f;

	/** Seconds from dry to full (and back) */
	UPROPERTY(EditAnywhere, Category="Floodgate", meta = (Units = "s"))
	float FillTime = 16.0f;

	/** Seconds of holding Interact for one full turn of the wheel */
	UPROPERTY(EditAnywhere, Category="Floodgate", meta = (Units = "s"))
	float CrankTime = 2.0f;

	UPROPERTY(EditAnywhere, Category="Floodgate", meta = (Units = "cm"))
	float UseRange = 150.0f;

	/** The basin along the path: deep water here drowns */
	UPROPERTY(EditAnywhere, Category="Floodgate", meta = (Units = "cm"))
	float BasinMinX = 23500.0f;

	UPROPERTY(EditAnywhere, Category="Floodgate", meta = (Units = "cm"))
	float BasinMaxX = 25700.0f;

	UPROPERTY(EditAnywhere, Category="Floodgate", meta = (Units = "cm"))
	float DrownDepth = 130.0f;

	/** How deep the floating crate sits in the water, and its half size (cm) */
	UPROPERTY(EditAnywhere, Category="Floodgate", meta = (Units = "cm"))
	float CrateDraft = 25.0f;

	UPROPERTY(EditAnywhere, Category="Floodgate", meta = (Units = "cm"))
	float CrateHalfSize = 45.0f;

	UPROPERTY(EditAnywhere, Category="Floodgate")
	TObjectPtr<USoundBase> CreakSound;

	/** The river pouring in / draining out (looped while the level moves) */
	UPROPERTY(EditAnywhere, Category="Floodgate")
	TObjectPtr<USoundBase> RushSound;

	UPROPERTY(EditAnywhere, Category="Floodgate")
	TObjectPtr<USoundBase> SplashSound;

	/** Where he restarts if no checkpoint is behind him */
	UPROPERTY(EditAnywhere, Category="Floodgate")
	FVector Fallback = FVector(22200.0f, 0.0f, 240.0f);

private:

	bool CanUse(const ACharacter* Child) const;
	void SetCranking(ACharacter* Child, bool bOn);
	void ApplyLevel();

	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> Rush;

	float Crank = 0.0f;
	bool bOpen = false;
	bool bCranking = false;
	bool bNeedRelease = false;
	float Fill = 0.0f;
	float Level = -230.0f;
	float DoorAlpha = 0.0f;
	float DoorBaseZ = 0.0f;
	float CrateRestZ = 0.0f;
	float WheelAngle = 0.0f;
	float DrownTimer = -1.0f;
	float PromptAlpha = 0.0f;
	float PourAlpha = 0.0f;
	TArray<float> FollowOffset;
	FVector PourScale = FVector::OneVector;
	FVector FoamScale = FVector::OneVector;
	float PourTopZ = 0.0f;
	float PourFullH = 1.0f;
};
