// Hollowlight - a search drone (chapter 2): a searchlight that flies. It glides back and forth between FlyMinX and
// FlyMaxX at FlyZ, bobbing a little, its beam swinging ahead of it and behind it (the searchlight sweep, centred on the
// drone). Everything else - catching the child in the open, cover blocking the beam, the alarm, the restart at the
// last checkpoint - is the searchlight's. Roofs (anything that blocks Visibility) between the drone and the child hide
// him. While it holds a caught child it hovers in place.

#pragma once

#include "CoreMinimal.h"
#include "HollowSearchlight.h"
#include "HollowDrone.generated.h"

class USkeletalMeshComponent;
class UAnimSequence;

UCLASS()
class AHollowDrone : public AHollowSearchlight
{
	GENERATED_BODY()

public:

	AHollowDrone();

	virtual void Tick(float DeltaSeconds) override;

protected:

	virtual void BeginPlay() override;

	/** The drone's body (SK_LF_SearchDrone); faces +X, turns to face where it flies */
	UPROPERTY(VisibleAnywhere, Category="Drone")
	TObjectPtr<USkeletalMeshComponent> Body;

	/** Looped while flying */
	UPROPERTY(EditAnywhere, Category="Drone")
	TObjectPtr<UAnimSequence> FlyAnim;

	/** Its flight path along the path (X) and height */
	UPROPERTY(EditAnywhere, Category="Drone|Flight", meta = (Units = "cm"))
	float FlyMinX = 14600.0f;

	UPROPERTY(EditAnywhere, Category="Drone|Flight", meta = (Units = "cm"))
	float FlyMaxX = 17800.0f;

	UPROPERTY(EditAnywhere, Category="Drone|Flight", meta = (Units = "cm"))
	float FlyZ = 800.0f;

	/** Seconds for one flight there and back (it slows down and turns at each end) */
	UPROPERTY(EditAnywhere, Category="Drone|Flight", meta = (Units = "s"))
	float FlyPeriod = 22.0f;

	/** 0..1 start offset along the flight */
	UPROPERTY(EditAnywhere, Category="Drone|Flight")
	float FlyPhase = 0.0f;

	UPROPERTY(EditAnywhere, Category="Drone|Flight", meta = (Units = "cm"))
	float BobHeight = 25.0f;

	/** How far ahead of / behind itself the beam swings (cm along the path) */
	UPROPERTY(EditAnywhere, Category="Drone|Flight", meta = (Units = "cm"))
	float BeamSwing = 260.0f;

	/** Where its beam hangs from, relative to the drone */
	UPROPERTY(EditAnywhere, Category="Drone|Flight")
	FVector LampOffset = FVector(0.0f, 0.0f, -40.0f);

private:

	float FlyTime = 0.0f;
	float BodyYaw = 0.0f;
	float LastX = 0.0f;
};
