#include "HollowFloater.h"

#include "Components/StaticMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"

AHollowFloater::AHollowFloater()
{
	PrimaryActorTick.bCanEverTick = true;
	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	Mesh->SetCollisionProfileName(TEXT("NoCollision"));
	Mesh->SetCastShadow(false);
	Mesh->SetMobility(EComponentMobility::Movable);
	RootComponent = Mesh;
}

void AHollowFloater::BeginPlay()
{
	Super::BeginPlay();
	Home = GetActorLocation();
	HomeRot = GetActorRotation();
	HomeScale = GetActorScale3D();
	Time = FMath::FRand() * 10.0f;           // floaters out of step with each other
	if (GlowMax > 0.0f && Mesh->GetNumMaterials() > 1)
	{
		GlowMID = Mesh->CreateDynamicMaterialInstance(1);
	}
}

void AHollowFloater::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	Time += DeltaSeconds;
	const float Bob = FMath::Sin(Time * UE_TWO_PI / FMath::Max(BobPeriod, 0.1f)) * BobHeight;
	const float Drift = FMath::Sin(Time * UE_TWO_PI / FMath::Max(DriftPeriod, 0.1f)) * DriftX;
	SetActorLocation(Home + FVector(Drift, 0.0f, Bob));
	if (Swell > 0.0f)
	{
		const float W = FMath::Sin(Time * UE_TWO_PI / FMath::Max(SwellPeriod, 0.1f));
		SetActorScale3D(HomeScale * FVector(1.0f + Swell * W, 1.0f + Swell * 0.6f * W, 1.0f + Swell * 1.3f * W));
	}
	if (GlowMID)
	{
		const float G = 0.5f + 0.5f * FMath::Sin(Time * UE_TWO_PI / FMath::Max(GlowPeriod, 0.1f));
		GlowMID->SetScalarParameterValue(TEXT("Strength"), FMath::Lerp(GlowMin, GlowMax, G * G));
	}
	SetActorRotation(HomeRot + FRotator(0.0f, FMath::Sin(Time * 0.37f) * Sway, FMath::Sin(Time * 0.6f) * 2.0f));
}
