// Hollowlight - a camera zone: while the child is between MinX and MaxX the side camera eases out to Zoom / ZOffset
// (to show drones in the sky, a deep basin, a big set piece) and eases back to the level's normal framing after.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "HollowCameraZone.generated.h"

UCLASS()
class AHollowCameraZone : public AActor
{
	GENERATED_BODY()

public:

	AHollowCameraZone();

	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(EditAnywhere, Category="Camera Zone", meta = (Units = "cm"))
	float MinX = 0.0f;

	UPROPERTY(EditAnywhere, Category="Camera Zone", meta = (Units = "cm"))
	float MaxX = 1000.0f;

	/** Camera distance and height inside the zone */
	UPROPERTY(EditAnywhere, Category="Camera Zone", meta = (Units = "cm"))
	float Zoom = 1150.0f;

	UPROPERTY(EditAnywhere, Category="Camera Zone", meta = (Units = "cm"))
	float ZOffset = 250.0f;

	/** The camera tilt in the zone, degrees (negative looks down onto the path) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Camera Zone")
	float Pitch = 0.0f;

	/** Seconds to ease in / out */
	UPROPERTY(EditAnywhere, Category="Camera Zone", meta = (Units = "s"))
	float BlendTime = 1.5f;

private:

	/** The level's normal framing, read from the camera the first time */
	float BaseZoom = -1.0f;
	float BaseZOffset = 0.0f;
	float BasePitch = 0.0f;
	float Alpha = 0.0f;
};
