#include "HollowKidGlow.h"
#include "Kismet/GameplayStatics.h"
#include "Variant_SideScrolling/SideScrollingCharacter.h"

AHollowKidGlow::AHollowKidGlow()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickInterval = 0.25f;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void AHollowKidGlow::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	APawn* P = UGameplayStatics::GetPlayerPawn(this, 0);
	if (P && P != Applied.Get())                           // the pawn can be respawned or swapped
	{
		if (ASideScrollingCharacter* Kid = Cast<ASideScrollingCharacter>(P))
		{
			Kid->SetKidGlow(EyeMul, LightIntensity, LightRadius, LightColor);
			Applied = P;
		}
	}
}
