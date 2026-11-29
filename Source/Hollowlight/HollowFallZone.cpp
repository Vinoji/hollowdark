// Hollowlight - fall zone (see header)

#include "HollowFallZone.h"
#include "HollowStealth.h"
#include "Components/BoxComponent.h"
#include "GameFramework/Character.h"
#include "GameFramework/PlayerController.h"
#include "Camera/PlayerCameraManager.h"
#include "Kismet/GameplayStatics.h"

AHollowFallZone::AHollowFallZone()
{
	PrimaryActorTick.bCanEverTick = true;
	Box = CreateDefaultSubobject<UBoxComponent>(TEXT("Box"));
	Box->SetBoxExtent(FVector(200.0f, 600.0f, 100.0f));
	Box->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Box->SetHiddenInGame(true);
	SetRootComponent(Box);
}

void AHollowFallZone::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	ACharacter* Child = UGameplayStatics::GetPlayerCharacter(this, 0);
	APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
	if (!Child || !PC)
	{
		return;
	}
	if (FallTime >= 0.0f)
	{
		FallTime += DeltaSeconds;
		if (FallTime >= FadeOutTime)
		{
			FallTime = -1.0f;
			AHollowCheckpoint::RespawnChild(Child, Fallback);
		}
		return;
	}
	const FVector Feet = Child->GetActorLocation();
	const FVector Local = Box->GetComponentTransform().InverseTransformPosition(Feet);
	if (FMath::Abs(Local.X) <= Box->GetUnscaledBoxExtent().X && FMath::Abs(Local.Y) <= Box->GetUnscaledBoxExtent().Y
		&& FMath::Abs(Local.Z) <= Box->GetUnscaledBoxExtent().Z && Child->InputEnabled())
	{
		FallTime = 0.0f;
		Child->DisableInput(PC);
		if (PC->PlayerCameraManager)
		{
			PC->PlayerCameraManager->StartCameraFade(0.0f, 1.0f, FadeOutTime, FLinearColor::Black, false, true);
		}
	}
}
