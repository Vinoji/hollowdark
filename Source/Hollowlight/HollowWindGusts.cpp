#include "HollowWindGusts.h"

#include "Components/AudioComponent.h"
#include "GameFramework/Pawn.h"
#include "Kismet/GameplayStatics.h"
#include "Variant_SideScrolling/SideScrollingCharacter.h"

AHollowWindGusts::AHollowWindGusts()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void AHollowWindGusts::BeginPlay()
{
	Super::BeginPlay();
	SetActorTickEnabled(true);
	if (Sound)
	{
		Audio = UGameplayStatics::SpawnSound2D(this, Sound, MinVolume, 1.0f, 0.0f, nullptr, false, false);
	}
}

void AHollowWindGusts::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	APawn* P = UGameplayStatics::GetPlayerPawn(this, 0);
	const float X = P ? P->GetActorLocation().X : GetActorLocation().X;
	const float T = GetWorld()->GetTimeSeconds();
	const float Gust = 0.575f + 0.425f * FMath::Sin(UE_TWO_PI * (GustRate * T + X / FMath::Max(GustScaleX, 1.0f)));
	Smoothed = FMath::FInterpTo(Smoothed, Gust, DeltaSeconds, 3.0f);   // the ear hears a soft swell, not a sine
	const float G = FMath::Clamp((Smoothed - 0.15f) / 0.85f, 0.0f, 1.0f);
	if (ASideScrollingCharacter* Kid = Cast<ASideScrollingCharacter>(P))   // his scarf feels the same gusts
	{
		Kid->ExternalWind = G;
		Kid->WindDir = FVector(1.0f, 0.0f, 0.0f);       // the sand streams run +X
	}
	if (!Audio)
	{
		return;
	}
	Audio->SetVolumeMultiplier(FMath::Lerp(MinVolume, MaxVolume, G * G));
	Audio->SetPitchMultiplier(FMath::Lerp(PitchMin, PitchMax, G));
}
