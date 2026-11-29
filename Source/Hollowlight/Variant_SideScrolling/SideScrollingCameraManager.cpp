// Copyright Epic Games, Inc. All Rights Reserved.


#include "SideScrollingCameraManager.h"
#include "Kismet/GameplayStatics.h"
#include "GameFramework/PlayerController.h"
#include "Misc/App.h"
#include "GameFramework/Pawn.h"
#include "Engine/HitResult.h"
#include "CollisionQueryParams.h"
#include "Engine/World.h"

void ASideScrollingCameraManager::UpdateViewTarget(FTViewTarget& OutVT, float DeltaTime)
{
	// ensure the view target is a pawn
	APawn* TargetPawn = Cast<APawn>(OutVT.Target);

	// is our target valid?
	if (IsValid(TargetPawn))
	{
		// set the view target FOV and rotation
		OutVT.POV.Rotation = FRotator(CameraPitch, -90.0f, 0.0f);
		OutVT.POV.FOV = 65.0f;

		// cache the current location
		FVector CurrentActorLocation = OutVT.Target->GetActorLocation();

		// copy the current camera location
		FVector CurrentCameraLocation = GetCameraLocation();

		// calculate the "zoom distance" - in reality the distance we want to keep to the target
		float CurrentY = CurrentZoom + CurrentActorLocation.Y;

		// do first-time setup
		if (bSetup)
		{
			// lower the setup flag
			bSetup = false;

			// initialize the camera viewpoint and return
			OutVT.POV.Location.X = CurrentActorLocation.X;
			OutVT.POV.Location.Y = CurrentY;
			OutVT.POV.Location.Z = CurrentActorLocation.Z + CameraZOffset;

			// save the current height goal (the target's height; the offset is added on output)
			CurrentZ = CurrentActorLocation.Z;

			// skip the rest of the calculations
			return;
		}

		// check if the camera needs to update its height
		bool bZUpdate = false;

		// is the character moving vertically?
		if (FMath::IsNearlyZero(TargetPawn->GetVelocity().Z))
		{
			// determine if we need to do a height update
			bZUpdate = FMath::IsNearlyEqual(CurrentZ, CurrentCameraLocation.Z - CameraZOffset, 25.0f);

		} else {

			// run a trace below the character to determine if we need to do a height update
			FHitResult OutHit;

			const FVector End = CurrentActorLocation + FVector(0.0f, 0.0f, -1000.0f);

			FCollisionQueryParams QueryParams;
			QueryParams.AddIgnoredActor(TargetPawn);

			// only update height if we're not about to hit ground
			bZUpdate = !GetWorld()->LineTraceSingleByChannel(OutHit, CurrentActorLocation, End, ECC_Visibility, QueryParams);

		}

		// do we need to do a height update?
		if (bZUpdate)
		{

			// set the height goal from the actor location
			CurrentZ = CurrentActorLocation.Z;

		} else {

			// are we close enough to the target height?
			if (FMath::IsNearlyEqual(CurrentZ, CurrentActorLocation.Z, 100.0f))
			{
				// set the height goal from the actor location
				CurrentZ = CurrentActorLocation.Z;

			} else {

				// blend the height towards the actor location
				CurrentZ = FMath::FInterpTo(CurrentZ, CurrentActorLocation.Z, DeltaTime, 2.0f);
				
			}

		}

		// clamp the X axis to the min and max camera bounds
		float CurrentX = FMath::Clamp(CurrentActorLocation.X, CameraXMinBounds, CameraXMaxBounds);

		// blend towards the new camera location and update the output
		// Hollowlight: keep the height offset applied every frame (the template only used it on the first frame)
		FVector TargetCameraLocation(CurrentX, CurrentY, CurrentZ + CameraZOffset);

		// Hollowlight: a focus moment (a catch) pushes the camera in close and faster
		const float Real = FMath::Min(FApp::GetDeltaTime(), 0.1f);     // undilated, so a slow-motion hit still zooms in
		FocusAlpha = FMath::FInterpTo(FocusAlpha, bFocus ? 1.0f : 0.0f, Real, bFocus ? 3.5f : 2.0f);
		if (FocusAlpha > 0.001f)
		{
			// stays on the path's side (FocusPoint.Y = the child's lane) so nothing new comes between; zooms with the lens
			const FVector Close(FocusPoint.X, FocusPoint.Y + CurrentZoom, FocusPoint.Z + CameraZOffset * 0.3f);
			TargetCameraLocation = FMath::Lerp(TargetCameraLocation, Close, FocusAlpha);
			const float CloseFOV = 2.0f * FMath::RadiansToDegrees(FMath::Atan(FMath::Tan(FMath::DegreesToRadians(65.0f * 0.5f)) * FocusZoom));
			OutVT.POV.FOV = FMath::Lerp(65.0f, CloseFOV, FocusAlpha);
		}
		OutVT.POV.Location = FMath::VInterpTo(CurrentCameraLocation, TargetCameraLocation, bFocus ? Real : DeltaTime, FMath::Lerp(2.0f, 5.0f, FocusAlpha));
		bFocus = false;      // the focus has to be renewed every frame
	}
}

void ASideScrollingCameraManager::SetFocus(const UObject* WorldContext, bool bOn, const FVector& Where)
{
	APlayerController* PC = UGameplayStatics::GetPlayerController(WorldContext, 0);
	if (ASideScrollingCameraManager* Cam = PC ? Cast<ASideScrollingCameraManager>(PC->PlayerCameraManager) : nullptr)
	{
		Cam->bFocus = bOn;
		if (bOn)
		{
			Cam->FocusPoint = Where;
		}
	}
}