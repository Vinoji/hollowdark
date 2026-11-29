// Hollowlight - search drone (see header)

#include "HollowDrone.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Animation/AnimSequence.h"

AHollowDrone::AHollowDrone()
{
	Body = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("Body"));
	Body->SetupAttachment(Root);
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Body->SetCastShadow(false);
	// the lamp housing is the drone's own eye: no separate searchlight mesh
	Lamp->SetVisibility(false);
	Lamp->SetHiddenInGame(true);
	Beam->SetRelativeLocation(LampOffset);
	Beam->SetOuterConeAngle(11.0f);
	Beam->SetInnerConeAngle(6.0f);
	Beam->SetIntensity(40000.0f);
	Beam->SetAttenuationRadius(2400.0f);
	DetectAngle = 9.0f;
	SuspicionRise = 2.2f;
	SweepPeriod = 3.2f;
}

void AHollowDrone::BeginPlay()
{
	FlyTime = FlyPeriod * FlyPhase;
	Beam->SetRelativeLocation(LampOffset);
	if (FlyAnim)
	{
		Body->PlayAnimation(FlyAnim, true);
	}
	LastX = GetActorLocation().X;
	Super::BeginPlay();
}

void AHollowDrone::Tick(float DeltaSeconds)
{
	// holds still over a caught child; otherwise flies on
	if (CaughtTimer < 0.0f)
	{
		FlyTime += DeltaSeconds;
	}
	const float A = 0.5f - 0.5f * FMath::Cos(2.0f * PI * FlyTime / FMath::Max(FlyPeriod, 0.1f));
	const float X = FMath::Lerp(FlyMinX, FlyMaxX, A);
	const float Z = FlyZ + BobHeight * FMath::Sin(2.0f * PI * FlyTime / 2.3f);
	const FVector Here = GetActorLocation();
	SetActorLocation(FVector(X, Here.Y, Z));

	// faces where it flies (turns smoothly at each end) and tips forward with speed
	const float Vx = (X - LastX) / FMath::Max(DeltaSeconds, 1e-4f);
	LastX = X;
	if (FMath::Abs(Vx) > 5.0f)
	{
		BodyYaw = FMath::FInterpTo(BodyYaw, Vx > 0.0f ? 0.0f : 180.0f, DeltaSeconds, 2.5f);
	}
	const float Tilt = FMath::Clamp(FMath::Abs(Vx) / 40.0f, 0.0f, 10.0f);
	Body->SetRelativeRotation(FRotator(-Tilt, BodyYaw, 0.0f));

	// the searchlight sweep follows the drone: the beam swings ahead of it and behind it
	SweepMinX = X - BeamSwing;
	SweepMaxX = X + BeamSwing;
	Super::Tick(DeltaSeconds);
}
