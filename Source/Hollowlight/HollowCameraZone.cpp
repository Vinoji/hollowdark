// Hollowlight - camera zone (see header)

#include "HollowCameraZone.h"
#include "HollowDemoEnd.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Variant_SideScrolling/SideScrollingCameraManager.h"

AHollowCameraZone::AHollowCameraZone()
{
	PrimaryActorTick.bCanEverTick = true;
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
}

void AHollowCameraZone::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	ACharacter* Child = UGameplayStatics::GetPlayerCharacter(this, 0);
	APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
	ASideScrollingCameraManager* Cam = PC ? Cast<ASideScrollingCameraManager>(PC->PlayerCameraManager) : nullptr;
	if (!Child || !Cam)
	{
		return;
	}
	if (BaseZoom < 0.0f)
	{
		BaseZoom = Cam->CurrentZoom;
		BaseZOffset = Cam->CameraZOffset;
		BasePitch = Cam->CameraPitch;
	}
	const float X = Child->GetActorLocation().X;
	const bool bInside = X >= MinX && X <= MaxX;
	const float Old = Alpha;
	Alpha = FMath::Clamp(Alpha + (bInside ? 1.0f : -1.0f) * DeltaSeconds / FMath::Max(BlendTime, 0.05f), 0.0f, 1.0f);
	// only the zone that is easing writes the camera (so two zones and the ending's pull-back don't fight)
	if (Alpha != Old || (bInside && Alpha > 0.0f))
	{
		const float A = FMath::SmoothStep(0.0f, 1.0f, Alpha);
		Cam->CurrentZoom = FMath::Lerp(BaseZoom, Zoom, A);
		Cam->CameraZOffset = FMath::Lerp(BaseZOffset, ZOffset, A);
		Cam->CameraPitch = FMath::Lerp(BasePitch, Pitch, A);
	}
}
