// Hollowlight - the timed gate lever (chapter 2, the overlook): an iron portcullis is down across the path. The lever
// stands some way back ("F  OPEN THE GATE"); pulling it hauls the portcullis up, it stays up for OpenTime seconds and
// then sinks slowly back down - so the child has to pull it and run (and jump the rubble on the way) before it shuts.
// It never comes down on him: while he stands under it, it waits. Once it is shut again the lever can be pulled again.
// The actor sits at the lever (bottom centre); the portcullis is placed in world space from GateAt.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SideScrollingInteractable.h"
#include "HollowGateLever.generated.h"

class UBoxComponent;
class UStaticMeshComponent;
class UWidgetComponent;
class USoundBase;
class ACharacter;

UCLASS()
class AHollowGateLever : public AActor, public ISideScrollingInteractable
{
	GENERATED_BODY()

public:

	AHollowGateLever();

	virtual void Tick(float DeltaSeconds) override;

	virtual void Interaction(AActor* Interactor) override;

	/** 0 = shut, 1 = all the way up */
	UFUNCTION(BlueprintPure, Category="Gate")
	float GetOpen() const { return Open; }

protected:

	virtual void BeginPlay() override;
	virtual void OnConstruction(const FTransform& Transform) override;
	void PlaceGate();

	UPROPERTY(VisibleAnywhere, Category="Gate")
	TObjectPtr<UStaticMeshComponent> BaseMesh;

	/** Tips over when pulled and creeps back as the gate sinks */
	UPROPERTY(VisibleAnywhere, Category="Gate")
	TObjectPtr<UStaticMeshComponent> HandleMesh;

	UPROPERTY(VisibleAnywhere, Category="Gate")
	TObjectPtr<UBoxComponent> UseZone;

	UPROPERTY(VisibleAnywhere, Category="Gate")
	TObjectPtr<UWidgetComponent> Prompt;

	/** The portcullis (world placed at GateAt) */
	UPROPERTY(VisibleAnywhere, Category="Gate")
	TObjectPtr<UStaticMeshComponent> GateMesh;

	UPROPERTY(VisibleAnywhere, Category="Gate")
	TObjectPtr<UBoxComponent> GateBlock;

	/** Bottom centre of the shut portcullis (world) */
	UPROPERTY(EditAnywhere, Category="Gate")
	FVector GateAt = FVector(39700.0f, -100.0f, 140.0f);

	/** Half size of the blocking box (cm): thin along X, the walkway's depth along Y, its height along Z */
	UPROPERTY(EditAnywhere, Category="Gate")
	FVector GateHalf = FVector(25.0f, 360.0f, 200.0f);

	/** The portcullis mesh's yaw and scale (the kit grate faces +Y, so yaw 90 lays it across the path) */
	UPROPERTY(EditAnywhere, Category="Gate")
	float GateMeshYaw = 90.0f;

	UPROPERTY(EditAnywhere, Category="Gate")
	FVector GateMeshScale = FVector(2.95f, 1.0f, 1.45f);

	UPROPERTY(EditAnywhere, Category="Gate", meta = (Units = "cm"))
	float RaiseHeight = 380.0f;

	UPROPERTY(EditAnywhere, Category="Gate", meta = (Units = "s"))
	float RaiseTime = 1.0f;

	/** How long it stays all the way up */
	UPROPERTY(EditAnywhere, Category="Gate", meta = (Units = "s"))
	float OpenTime = 4.0f;

	/** How long it takes to sink back down */
	UPROPERTY(EditAnywhere, Category="Gate", meta = (Units = "s"))
	float LowerTime = 3.0f;

	UPROPERTY(EditAnywhere, Category="Gate", meta = (Units = "cm"))
	float UseRange = 150.0f;

	UPROPERTY(EditAnywhere, Category="Gate")
	TObjectPtr<USoundBase> PullSound;

	UPROPERTY(EditAnywhere, Category="Gate")
	TObjectPtr<USoundBase> ChainSound;

	UPROPERTY(EditAnywhere, Category="Gate")
	TObjectPtr<USoundBase> SlamSound;

	bool CanUse(const ACharacter* Child) const;
	bool IsUnder(const ACharacter* Child) const;

	enum class EPhase : uint8 { Shut, Rising, Up, Sinking };
	EPhase Phase = EPhase::Shut;
	float Open = 0.0f;
	float UpLeft = 0.0f;
	float PromptA = 0.0f;
	float PromptTime = 0.0f;
};
