// Hollowlight - the bridge-winch puzzle: a log bridge hangs high on ropes over a gap of deep water. The child walks to
// the winch and HOLDS Interact ("F  HOLD - LOWER BRIDGE"); while he cranks, the ropes pay out and the bridge comes
// down across the gap. Let go (or step away) and the weight slowly pulls it back up. The winch creaks loudly while he
// cranks - a hunter within HearRange hears it and comes to look, so he may have to let go, hide and come back.
// Falling into the deep water (the gap, below DeepZ) sends him back to the last checkpoint.
// The actor sits at the winch (bottom centre); the bridge, ropes and the deep-water zone are placed from its properties.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SideScrollingInteractable.h"
#include "HollowBridgeWinch.generated.h"

class UBoxComponent;
class UStaticMeshComponent;
class UAudioComponent;
class UWidgetComponent;
class USoundBase;
class ACharacter;

UCLASS()
class AHollowBridgeWinch : public AActor, public ISideScrollingInteractable
{
	GENERATED_BODY()

public:

	AHollowBridgeWinch();

	virtual void Tick(float DeltaSeconds) override;

	virtual void Interaction(AActor* Interactor) override;

	/** True while he cranks (a hunter within HearRange hears it) */
	bool IsCreaking() const { return bMoving; }

	float GetHearRange() const { return HearRange; }

	bool IsLowered() const { return Alpha >= 1.0f; }

protected:

	virtual void BeginPlay() override;

	/** Find the Interact sweep (WorldDynamic, query only) */
	UPROPERTY(VisibleAnywhere, Category="Bridge")
	TObjectPtr<UBoxComponent> UseZone;

	UPROPERTY(VisibleAnywhere, Category="Bridge")
	TObjectPtr<UStaticMeshComponent> WinchMesh;

	/** Turns about Y while the bridge comes down; origin at the drum axis */
	UPROPERTY(VisibleAnywhere, Category="Bridge")
	TObjectPtr<UStaticMeshComponent> CrankMesh;

	/** The bridge (origin at its walk surface, centre) */
	UPROPERTY(VisibleAnywhere, Category="Bridge")
	TObjectPtr<UStaticMeshComponent> BridgeMesh;

	/** Solid only once the bridge is down */
	UPROPERTY(VisibleAnywhere, Category="Bridge")
	TObjectPtr<UBoxComponent> BridgeBlock;

	/** The two hanging ropes (1 m mesh along +Z, stretched up from the bridge ends) */
	UPROPERTY(VisibleAnywhere, Category="Bridge")
	TObjectPtr<UStaticMeshComponent> RopeA;

	UPROPERTY(VisibleAnywhere, Category="Bridge")
	TObjectPtr<UStaticMeshComponent> RopeB;

	UPROPERTY(VisibleAnywhere, Category="Bridge")
	TObjectPtr<UAudioComponent> Creak;

	UPROPERTY(VisibleAnywhere, Category="Bridge")
	TObjectPtr<UWidgetComponent> Prompt;

	/** Bridge centre when lowered, world space (Z = its walk surface) */
	UPROPERTY(EditAnywhere, Category="Bridge")
	FVector BridgeDown = FVector(37000.0f, 0.0f, 133.0f);

	/** Bridge length / width (cm); the collision is made from these */
	UPROPERTY(EditAnywhere, Category="Bridge", meta = (Units = "cm"))
	float BridgeLength = 780.0f;

	UPROPERTY(EditAnywhere, Category="Bridge", meta = (Units = "cm"))
	float BridgeWidth = 100.0f;

	/** How high above BridgeDown it hangs before it is lowered */
	UPROPERTY(EditAnywhere, Category="Bridge", meta = (Units = "cm"))
	float RaiseHeight = 520.0f;

	/** It hangs tilted (one rope shorter) while up: degrees */
	UPROPERTY(EditAnywhere, Category="Bridge")
	float RaisedTilt = 9.0f;

	/** The ropes go up to this world height (into the canopy) */
	UPROPERTY(EditAnywhere, Category="Bridge", meta = (Units = "cm"))
	float RopeTopZ = 1500.0f;

	/** Seconds of cranking it takes to bring the bridge all the way down */
	UPROPERTY(EditAnywhere, Category="Bridge", meta = (Units = "s"))
	float LowerTime = 7.0f;

	/** Once he lets go it slides back up this many times slower than it came down (0 = it stays) */
	UPROPERTY(EditAnywhere, Category="Bridge")
	float SlipBack = 0.3f;

	/** How far (cm) a hunter hears the cranking (a crate scrape is heard at 1300) */
	UPROPERTY(EditAnywhere, Category="Bridge", meta = (Units = "cm"))
	float HearRange = 2200.0f;

	/** The gap with no floor: X range and the height below which he is in the deep water */
	UPROPERTY(EditAnywhere, Category="Bridge", meta = (Units = "cm"))
	float GapMinX = 36632.0f;

	UPROPERTY(EditAnywhere, Category="Bridge", meta = (Units = "cm"))
	float GapMaxX = 37380.0f;

	UPROPERTY(EditAnywhere, Category="Bridge", meta = (Units = "cm"))
	float DeepZ = 40.0f;

	/** How near (cm, along X) the child must be to use the winch */
	UPROPERTY(EditAnywhere, Category="Bridge", meta = (Units = "cm"))
	float UseRange = 170.0f;

	/** Length of the crank arm (axle to handle) */
	UPROPERTY(EditAnywhere, Category="Bridge", meta = (Units = "cm"))
	float CrankArm = 34.0f;

	UPROPERTY(EditAnywhere, Category="Bridge")
	TObjectPtr<USoundBase> CreakSound;

	/** The thump when the bridge lands */
	UPROPERTY(EditAnywhere, Category="Bridge")
	TObjectPtr<USoundBase> LandSound;

	/** The splash when he falls into the deep water */
	UPROPERTY(EditAnywhere, Category="Bridge")
	TObjectPtr<USoundBase> SplashSound;

private:

	void ApplyPose(float A, float Time);
	void UpdatePrompt(ACharacter* Child, float DeltaSeconds);
	bool CanUse(const ACharacter* Child) const;
	void SetCranking(ACharacter* Child, bool bOn);
	/** While he cranks: stand him at the handle and turn the crank to where his hands are (so it only moves in his grip) */
	void HoldCrank(ACharacter* Child, float DeltaSeconds);
	void SetCrankAngle(float Deg);

	float Alpha = 0.0f;
	bool bMoving = false;
	float LandShake = 0.0f;
	float SwingTime = 0.0f;
	float PromptAlpha = 0.0f;
	float PromptTime = 0.0f;
	float FallTimer = -1.0f;
	/** Crank arm direction in the X/Z plane (deg, 180 = pointing to -X); follows his hands while he cranks */
	float CrankAngle = 180.0f;
	float CrankSide = 1.0f;
};
