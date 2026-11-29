#include "HollowSkyChime.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"

AHollowSkyChime::AHollowSkyChime()
{
	PrimaryActorTick.bCanEverTick = true;
	SetHidden(true);
}

void AHollowSkyChime::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!Sound || Period <= 0.0f)
	{
		return;
	}
	const double T = GetWorld()->GetTimeSeconds();
	const double K = FMath::FloorToDouble(T / Period);
	const double F = T - K * Period;
	const int64 Cycle = static_cast<int64>(K);
	if (Cycle == LastCycle || F < Delay)
	{
		return;
	}
	LastCycle = Cycle;
	if (F > Delay + 0.5)                                       // joined mid-cycle (level start): wait for the next one
	{
		return;
	}
	const double H3 = FMath::Frac(K * 0.754878 + 0.2);
	if (H3 >= Skip)
	{
		UGameplayStatics::PlaySound2D(this, Sound, Volume, FMath::FRandRange(0.97f, 1.04f));
	}
}
