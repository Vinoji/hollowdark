// Copyright Epic Games, Inc. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "Camera/PlayerCameraManager.h"
#include "SideScrollingCameraManager.generated.h"

/**
 *  Simple side scrolling camera with smooth scrolling and horizontal bounds
 */
UCLASS()
class ASideScrollingCameraManager : public APlayerCameraManager
{
	GENERATED_BODY()
	
public:

	/** Overrides the default camera view target calculation */
	virtual void UpdateViewTarget(FTViewTarget& OutVT, float DeltaTime) override;

	/** Hollowlight: push the camera in on a moment (a catch), centred on Where (Where.Y = the lane the camera keeps to);
	    call every frame while it lasts.
	    bOn = false lets it ease back out to the normal view. */
	static void SetFocus(const UObject* WorldContext, bool bOn, const FVector& Where = FVector::ZeroVector);

	/** How much of the normal view is left during a focus moment (0.5 = twice as close, by narrowing the lens) */
	UPROPERTY(EditAnywhere, Category="Side Scrolling Camera", meta=(ClampMin=0.1, ClampMax=1))
	float FocusZoom = 0.5f;

public:

	/** How close we want to stay to the view target */
	UPROPERTY(EditAnywhere, Category="Side Scrolling Camera", meta=(ClampMin=0, ClampMax=10000, Units="cm"))
	float CurrentZoom = 1000.0f;

	/** How far above the target do we want the camera to focus */
	UPROPERTY(EditAnywhere, Category="Side Scrolling Camera", meta=(ClampMin=0, ClampMax=10000, Units="cm"))
	float CameraZOffset = 100.0f;

	/** Hollowlight: the camera tilt in degrees (negative looks down a little onto the path; 0 = flat side view) */
	UPROPERTY(EditAnywhere, Category="Side Scrolling Camera", meta=(ClampMin=-45, ClampMax=45, Units="deg"))
	float CameraPitch = 0.0f;

	/** Minimum camera scrolling bounds in world space */
	UPROPERTY(EditAnywhere, Category="Side Scrolling Camera", meta=(ClampMin=-100000, ClampMax=100000, Units="cm"))
	float CameraXMinBounds = -400.0f;

	/** Maximum camera scrolling bounds in world space */
	UPROPERTY(EditAnywhere, Category="Side Scrolling Camera", meta=(ClampMin=-100000, ClampMax=100000, Units="cm"))
	float CameraXMaxBounds = 10000.0f;

protected:

	/** Last cached camera vertical location. The camera only adjusts its height if necessary. */
	float CurrentZ = 0.0f;

	/** First-time update camera setup flag */
	bool bSetup = true;

	bool bFocus = false;
	FVector FocusPoint = FVector::ZeroVector;
	float FocusAlpha = 0.0f;
};
