#include "HollowWalker.h"

#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/AudioComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "GameFramework/Pawn.h"

namespace
{
	constexpr int32 NumLegs = 6;
	constexpr float HipRadius = 420.0f;   // body-local, matches Tools/blender_desert_machines.py walker_parts()
	constexpr float HipZ = 1000.0f;
}

static void QuietMesh(UStaticMeshComponent* C)
{
	C->SetCollisionProfileName(TEXT("NoCollision"));
	C->SetCastShadow(false);
	C->SetMobility(EComponentMobility::Movable);
}

AHollowWalker::AHollowWalker()
{
	PrimaryActorTick.bCanEverTick = true;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Root->SetMobility(EComponentMobility::Movable);
	RootComponent = Root;
	Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Body"));
	Body->SetupAttachment(Root);
	QuietMesh(Body);
	for (int32 K = 0; K < NumLegs; ++K)
	{
		UStaticMeshComponent* L = CreateDefaultSubobject<UStaticMeshComponent>(*FString::Printf(TEXT("Leg%d"), K));
		L->SetupAttachment(Body);
		QuietMesh(L);
		const float A = UE_TWO_PI * (K + 0.5f) / NumLegs;
		L->SetRelativeLocation(FVector(FMath::Cos(A) * HipRadius, FMath::Sin(A) * HipRadius, HipZ));
		L->SetRelativeRotation(FRotator(0.0f, FMath::RadiansToDegrees(A), 0.0f));
		Legs.Add(L);
	}
}

void AHollowWalker::BeginPlay()
{
	Super::BeginPlay();
	HomeRot = GetActorRotation();
	Time = FMath::FRand() * StepPeriod;     // walkers out of step with each other
	PrevPhase.Init(0.0f, Legs.Num());
	// one dynamic copy of the glow material shared by the body and all legs, so they pulse together
	if (Body->GetNumMaterials() > 1)
	{
		GlowMID = Body->CreateDynamicMaterialInstance(1);
		for (UStaticMeshComponent* L : Legs)
		{
			if (L->GetNumMaterials() > 1)
			{
				L->SetMaterial(1, GlowMID);
			}
		}
	}
	if (HumSound)
	{
		Hum = UGameplayStatics::SpawnSound2D(this, HumSound, 0.001f, FMath::FRandRange(0.9f, 1.1f), FMath::FRand() * 5.0f, nullptr, false, false);
	}
}

float AHollowWalker::Nearness() const
{
	const APawn* P = UGameplayStatics::GetPlayerPawn(this, 0);
	if (!P)
	{
		return 0.0f;
	}
	const float Dx = FMath::Abs(P->GetActorLocation().X - GetActorLocation().X);
	return FMath::Clamp(1.0f - Dx / FMath::Max(HearRange, 1.0f), 0.0f, 1.0f);
}

void AHollowWalker::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	Time += DeltaSeconds;
	const float Turn = FMath::Sin(Time * UE_TWO_PI / FMath::Max(TurnPeriod, 1.0f)) * TurnDeg;
	SetActorRotation(HomeRot + FRotator(0.0f, Turn, 0.0f));
	Body->SetRelativeLocation(FVector(0.0f, 0.0f, FMath::Sin(Time * 1.1f) * BobHeight));
	const float Cycle = Time / FMath::Max(StepPeriod, 1.0f);
	for (int32 K = 0; K < Legs.Num(); ++K)
	{
		// the order 0,3,1,4,2,5 alternates sides; each leg is up for the first 22% of its slot
		static const int32 Order[NumLegs] = {0, 2, 4, 1, 3, 5};
		const float Phase = FMath::Frac(Cycle - Order[K] / float(NumLegs)) * NumLegs;
		const float Lift = Phase < 1.3f ? FMath::Sin(Phase / 1.3f * UE_PI) * LiftDeg : 0.0f;
		const float A = 360.0f * (K + 0.5f) / NumLegs;
		Legs[K]->SetRelativeRotation(FRotator(Lift, A, 0.0f));
		if (PrevPhase.IsValidIndex(K))
		{
			if (Phase < PrevPhase[K] && CreakSounds.Num() > 0)   // wrapped round: this leg starts to lift
			{
				const float Near = Nearness();
				if (Near > 0.05f)
				{
					if (USoundBase* S = CreakSounds[FMath::RandRange(0, CreakSounds.Num() - 1)])
					{
						UGameplayStatics::PlaySound2D(this, S, CreakVolume * Near * Near, FMath::FRandRange(0.8f, 1.05f));
					}
				}
			}
			PrevPhase[K] = Phase;
		}
	}
	if (Hum)
	{
		const float Near = Nearness();
		Hum->SetVolumeMultiplier(FMath::Max(HumVolume * Near * Near, 0.001f));
	}
	if (GlowMID)
	{
		const float G = 0.5f + 0.5f * FMath::Sin(Time * UE_TWO_PI / FMath::Max(GlowPeriod, 0.1f));
		GlowMID->SetScalarParameterValue(TEXT("Strength"), FMath::Lerp(GlowMin, GlowMax, G * G));
	}
}
