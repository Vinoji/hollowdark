// Hollowlight - sweeping searchlight (see header)

#include "HollowSearchlight.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Engine/World.h"
#include "Engine/Light.h"
#include "Components/LightComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "EngineUtils.h"
#include "HollowStealth.h"
#include "Variant_SideScrolling/SideScrollingCharacter.h"
#include "Variant_SideScrolling/SideScrollingCameraManager.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Engine/StaticMesh.h"
#include "UObject/ConstructorHelpers.h"

AHollowSearchlight::AHollowSearchlight()
{
	PrimaryActorTick.bCanEverTick = true;

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);

	Lamp = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Lamp"));
	Lamp->SetupAttachment(Root);
	Lamp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Lamp->SetMobility(EComponentMobility::Movable);

	Beam = CreateDefaultSubobject<USpotLightComponent>(TEXT("Beam"));
	Beam->SetupAttachment(Root);
	Beam->SetMobility(EComponentMobility::Movable);
	Beam->SetRelativeLocation(FVector(40.0f, 0.0f, 0.0f));
	Beam->SetIntensity(60000.0f);
	Beam->SetAttenuationRadius(9000.0f);
	Beam->SetOuterConeAngle(7.0f);
	Beam->SetInnerConeAngle(2.0f);
	Beam->SetSourceRadius(20.0f);
	Beam->SetVolumetricScatteringIntensity(14.0f);
	Beam->SetCastShadows(true);
	Beam->SetLightColor(CalmColor);

	BeamCone = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BeamCone"));
	BeamCone->SetupAttachment(Root);
	BeamCone->SetMobility(EComponentMobility::Movable);
	BeamCone->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	BeamCone->SetCastShadow(false);
	BeamCone->SetUsingAbsoluteRotation(true);
	BeamCone->SetUsingAbsoluteScale(true);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> ConeMesh(TEXT("/Engine/BasicShapes/Cone.Cone"));
	if (ConeMesh.Succeeded())
	{
		BeamCone->SetStaticMesh(ConeMesh.Object);
	}
}

void AHollowSearchlight::BeginPlay()
{
	Super::BeginPlay();
	CurrentAim = FVector(FMath::Lerp(SweepMinX, SweepMaxX, 0.5f), AimY, AimZ);

	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		if (!It->ActorHasTag(AlarmLampTag))
		{
			continue;
		}
		TInlineComponentArray<ULightComponent*> Lights(*It);
		for (ULightComponent* Light : Lights)
		{
			AlarmLamps.Add({Light, Light->Intensity});
		}
	}

	if (BeamConeMaterial)
	{
		BeamConeMID = UMaterialInstanceDynamic::Create(BeamConeMaterial, this);
		BeamCone->SetMaterial(0, BeamConeMID);
	}
	else
	{
		BeamCone->SetVisibility(false);
	}
}

void AHollowSearchlight::UpdateBeamCone(const FLinearColor& Color)
{
	if (!BeamConeMID)
	{
		return;
	}
	// engine cone: 100 tall along Z, tip at +50, base (radius 50) at -50: +Z back toward the lens puts the tip there.
	const FVector Origin = Beam->GetComponentLocation();
	const FVector ToAim = CurrentAim - Origin;
	const float Length = FMath::Max(ToAim.Size(), 10.0f);
	const FVector Dir = ToAim / Length;
	const float Radius = Length * FMath::Tan(FMath::DegreesToRadians(DetectAngle + 0.5f));
	BeamCone->SetWorldLocation(Origin + Dir * (Length * 0.5f));
	BeamCone->SetWorldRotation(FRotationMatrix::MakeFromZ(-Dir).Rotator());
	BeamCone->SetWorldScale3D(FVector(Radius / 50.0f, Radius / 50.0f, Length / 100.0f));
	BeamConeMID->SetVectorParameterValue(TEXT("Color"), Color * BeamConeStrength);
	BeamConeMID->SetVectorParameterValue(TEXT("Axis"), FLinearColor(Dir.X, Dir.Y, Dir.Z, 0.0f));
	BeamConeMID->SetVectorParameterValue(TEXT("Origin"), FLinearColor(Origin.X, Origin.Y, Origin.Z, 0.0f));
	BeamConeMID->SetScalarParameterValue(TEXT("Length"), Length);
}

void AHollowSearchlight::Fade(const ACharacter* Child, float From, float To, float Time) const
{
	if (const APlayerController* PC = Cast<APlayerController>(Child->GetController()))
	{
		if (PC->PlayerCameraManager)
		{
			PC->PlayerCameraManager->StartCameraFade(From, To, Time, FLinearColor::Black, false, To > 0.5f);
		}
	}
}

void AHollowSearchlight::UpdateAlarmLamps(float DeltaSeconds)
{
	if (AlarmTimer < 0.0f)
	{
		return;
	}
	AlarmTimer -= DeltaSeconds;
	const bool bDone = AlarmTimer < 0.0f;
	// fast on/off blink (about 3 per second) that dies down over the last second
	const float Elapsed = AlarmDuration - AlarmTimer;
	const float Blink = FMath::Pow(0.5f + 0.5f * FMath::Cos(Elapsed * 2.0f * PI * 3.0f), 2.0f);
	const float Tail = FMath::Clamp(AlarmTimer, 0.0f, 1.0f);
	for (const FAlarmLamp& Entry : AlarmLamps)
	{
		if (ULightComponent* Light = Entry.Light.Get())
		{
			Light->SetIntensity(bDone ? Entry.BaseIntensity : Entry.BaseIntensity * (1.0f + (AlarmLampBoost - 1.0f) * Blink * Tail));
		}
	}
}

bool AHollowSearchlight::CanSee(const ACharacter* Child, const FVector& BeamDirection) const
{
	if (AHollowHideSpot::IsHidden(Child) || GetWorld()->GetTimeSeconds() < GraceUntil)
	{
		return false;
	}
	const FVector Origin = Beam->GetComponentLocation();
	const FVector Target = Child->GetActorLocation();
	const FVector ToChild = (Target - Origin).GetSafeNormal();
	const float CosAngle = FVector::DotProduct(ToChild, BeamDirection);
	if (CosAngle < FMath::Cos(FMath::DegreesToRadians(DetectAngle)))
	{
		return false;
	}

	// anything that blocks visibility (logs, rocks, cover reeds) hides him; complex trace so mesh shapes count
	FCollisionQueryParams Params(SCENE_QUERY_STAT(HollowSearchlight), true, this);
	Params.AddIgnoredActor(Child);
	FHitResult Hit;
	return !GetWorld()->LineTraceSingleByChannel(Hit, Origin, Target, ECC_Visibility, Params);
}

void AHollowSearchlight::Respawn(ACharacter* Child)
{
	AHollowCheckpoint::RespawnChild(Child, RespawnLocation, FadeInTime);
	// every light looks away for a moment: the fade in plus a breath to get to cover
	const double Grace = GetWorld()->GetTimeSeconds() + FadeInTime + 2.5;
	for (TActorIterator<AHollowSearchlight> It(GetWorld()); It; ++It)
	{
		It->GraceUntil = Grace;
		It->Suspicion = 0.0f;
	}
	Suspicion = 0.0f;
	bFadedOut = false;
	// start the next sweep from the far end so the restart isn't instantly in the light
	SweepTime = SweepPeriod * (0.25f - SweepPhase);
}

void AHollowSearchlight::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	ACharacter* Child = UGameplayStatics::GetPlayerCharacter(this, 0);
	SweepTime += DeltaSeconds;

	FVector Goal;
	if (CaughtTimer >= 0.0f)
	{
		// caught: lock onto the child, red
		Goal = Child ? Child->GetActorLocation() : CurrentAim;
		CurrentAim = FMath::VInterpTo(CurrentAim, Goal, DeltaSeconds, 8.0f);
		CaughtTimer -= DeltaSeconds;
		if (Child)
		{
			// pinned in the light: the camera closes in on him, cowering
			ASideScrollingCameraManager::SetFocus(this, true, Child->GetActorLocation());
			if (SlowMoEnd > 0.0 && GetWorld()->GetRealTimeSeconds() > SlowMoEnd)
			{
				UGameplayStatics::SetGlobalTimeDilation(this, 1.0f);
				SlowMoEnd = 0.0;
			}
		}
		if (!bFadedOut && CaughtTimer < FadeOutTime && Child)
		{
			bFadedOut = true;
			Fade(Child, 0.0f, 1.0f, FadeOutTime);
		}
		if (CaughtTimer < 0.0f && Child)
		{
			Respawn(Child);
		}
	}
	else
	{
		const float A = 0.5f + 0.5f * FMath::Sin(2.0f * PI * (SweepTime / FMath::Max(SweepPeriod, 0.1f) + SweepPhase));
		Goal = FVector(FMath::Lerp(SweepMinX, SweepMaxX, A), AimY, AimZ);
		CurrentAim = FMath::VInterpTo(CurrentAim, Goal, DeltaSeconds, 6.0f);

		const FVector Direction = (CurrentAim - Beam->GetComponentLocation()).GetSafeNormal();
		const bool bSeen = Child && CanSee(Child, Direction);
		Suspicion = FMath::Clamp(Suspicion + (bSeen ? SuspicionRise : -SuspicionFall) * DeltaSeconds, 0.0f, 1.0f);
		if (Suspicion >= 1.0f && Child)
		{
			CaughtTimer = CaughtHoldTime;
			AlarmTimer = AlarmDuration;
			UHollowHintWidget::ShowCaught(this);
			if (AlarmSound)
			{
				UGameplayStatics::PlaySound2D(this, AlarmSound);
			}
			Child->GetCharacterMovement()->StopMovementImmediately();
			if (APlayerController* PC = Cast<APlayerController>(Child->GetController()))
			{
				Child->DisableInput(PC);
			}
			if (ASideScrollingCharacter* Kid = Cast<ASideScrollingCharacter>(Child))
			{
				Kid->SetCaughtInLight();
			}
			UGameplayStatics::SetGlobalTimeDilation(this, 0.35f);
			SlowMoEnd = GetWorld()->GetRealTimeSeconds() + 0.35;
		}
	}

	UpdateAlarmLamps(DeltaSeconds);

	const FRotator Facing = (CurrentAim - Beam->GetComponentLocation()).Rotation();
	Lamp->SetWorldRotation(Facing);
	Beam->SetWorldRotation(Facing);
	const float Red = CaughtTimer >= 0.0f ? 1.0f : Suspicion * 0.7f;
	const FLinearColor Now = FLinearColor::LerpUsingHSV(CalmColor, AlarmColor, Red);
	Beam->SetLightColor(Now);
	UpdateBeamCone(Now);
}
