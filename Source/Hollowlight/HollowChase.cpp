// Hollowlight - rooftop chase and breaking bridge (see header)

#include "HollowChase.h"
#include "HollowStealth.h"
#include "Animation/AnimSequence.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"

AHollowChase::AHollowChase()
{
	PrimaryActorTick.bCanEverTick = true;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);
	for (int32 i = 0; i < 2; ++i)
	{
		USkeletalMeshComponent* H = CreateDefaultSubobject<USkeletalMeshComponent>(i == 0 ? TEXT("HoundA") : TEXT("HoundB"));
		H->SetupAttachment(Root);
		H->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		H->SetGenerateOverlapEvents(false);
		H->SetAnimationMode(EAnimationMode::AnimationSingleNode);
		H->SetRelativeScale3D(FVector(0.95f));
		H->SetHiddenInGame(true);
		(i == 0 ? HoundA : HoundB) = H;
	}
}

int32 AHollowChase::GetBrokenPlanks() const
{
	int32 N = 0;
	for (const FPlank& P : Planks)
	{
		N += P.Timer >= 0.0f ? 1 : 0;
	}
	return N;
}

void AHollowChase::BeginPlay()
{
	Super::BeginPlay();
	BuildProfile();

	// the bridge: a row of planks with a hand's width between them
	const float Len = (BridgeMaxX - BridgeMinX) / FMath::Max(PlankCount, 1);
	for (int32 i = 0; i < PlankCount; ++i)
	{
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
		C->SetStaticMesh(PlankMesh);
		if (PlankMaterial)
		{
			C->SetMaterial(0, PlankMaterial);
		}
		C->SetCollisionProfileName(TEXT("BlockAll"));
		C->SetMobility(EComponentMobility::Movable);
		C->RegisterComponent();
		C->SetWorldScale3D(FVector((Len - 6.0f) / 100.0f, PlankDepth / 100.0f, PlankThickness / 100.0f));
		FPlank P;
		P.X = BridgeMinX + Len * (i + 0.5f);
		Planks.Add(P);
		PlankComps.Add(C);
	}
	ResetChase();
}

void AHollowChase::BuildProfile()
{
	// the ground along the path, traced once; gaps become a leap arc, steps a short hop
	Profile.Reset();
	const int32 N = FMath::Max(2, FMath::CeilToInt((BridgeMinX - PathMinX) / ProfileStep) + 1);
	TArray<float> Raw;
	TArray<bool> Solid;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(HollowChase), false, this);
	if (ACharacter* Child = UGameplayStatics::GetPlayerCharacter(this, 0))
	{
		Q.AddIgnoredActor(Child);
	}
	FCollisionObjectQueryParams O(ECC_WorldStatic);
	for (int32 i = 0; i < N; ++i)
	{
		const float X = PathMinX + i * ProfileStep;
		FHitResult Hit;
		const bool bHit = GetWorld()->LineTraceSingleByObjectType(Hit, FVector(X, 0.0f, BridgeTopZ + 900.0f),
			FVector(X, 0.0f, BridgeTopZ - 1200.0f), O, Q);
		const bool bGround = bHit && Hit.ImpactPoint.Z > BridgeTopZ - 250.0f;
		Raw.Add(bGround ? Hit.ImpactPoint.Z : BridgeTopZ);
		Solid.Add(bGround);
	}
	// soften steps over +-60 cm
	Profile.SetNum(N);
	for (int32 i = 0; i < N; ++i)
	{
		float Sum = 0.0f;
		int32 Cnt = 0;
		for (int32 k = -3; k <= 3; ++k)
		{
			const int32 j = FMath::Clamp(i + k, 0, N - 1);
			if (Solid[j])
			{
				Sum += Raw[j];
				++Cnt;
			}
		}
		Profile[i] = Cnt > 0 ? Sum / Cnt : Raw[i];
	}
	// leap the gaps
	int32 i = 0;
	while (i < N)
	{
		if (Solid[i])
		{
			++i;
			continue;
		}
		const int32 A = i;
		while (i < N && !Solid[i])
		{
			++i;
		}
		const int32 B = i;   // first solid after the gap (or N)
		const int32 L = FMath::Max(A - 6, 0);
		const int32 R = FMath::Min(B + 6, N - 1);
		const float ZL = Profile[L];
		const float ZR = Profile[R];
		const float H = 90.0f + 0.25f * (R - L) * ProfileStep * 0.5f;
		for (int32 j = L; j <= R; ++j)
		{
			const float T = float(j - L) / FMath::Max(R - L, 1);
			Profile[j] = FMath::Lerp(ZL, ZR, T) + H * 4.0f * T * (1.0f - T);
		}
		i = R + 1;
	}
}

float AHollowChase::GroundAt(float X) const
{
	if (Profile.Num() == 0)
	{
		return BridgeTopZ;
	}
	const float F = FMath::Clamp((X - PathMinX) / ProfileStep, 0.0f, float(Profile.Num() - 1));
	const int32 I = FMath::FloorToInt(F);
	const int32 J = FMath::Min(I + 1, Profile.Num() - 1);
	return FMath::Lerp(Profile[I], Profile[J], F - I);
}

void AHollowChase::ResetChase()
{
	if (State == EChaseState::Done)
	{
		return;
	}
	State = EChaseState::Waiting;
	StateTime = 0.0f;
	RunTime = 0.0f;
	Front = -1.0f;
	HoundA->SetHiddenInGame(true);
	HoundB->SetHiddenInGame(true);
	PlayingA = PlayingB = nullptr;
	for (int32 i = 0; i < Planks.Num(); ++i)
	{
		Planks[i].Timer = -1.0f;
		Planks[i].Vel = FVector::ZeroVector;
		Planks[i].Spin = FRotator::ZeroRotator;
		UStaticMeshComponent* C = PlankComps[i];
		C->SetWorldLocationAndRotation(FVector(Planks[i].X, 0.0f, BridgeTopZ - PlankThickness * 0.5f), FRotator::ZeroRotator);
		C->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
		C->SetHiddenInGame(false);
	}
}

void AHollowChase::PlayLoop(USkeletalMeshComponent* H, UAnimSequence* A, float Rate)
{
	UAnimSequence*& Cur = H == HoundA ? PlayingA : PlayingB;
	if (A && Cur != A)
	{
		H->PlayAnimation(A, A != BiteAnim);
		Cur = A;
	}
	H->SetPlayRate(Rate);
}

void AHollowChase::PlaceHound(USkeletalMeshComponent* H, float X, float Y, float Speed, float Time)
{
	H->SetWorldLocationAndRotation(FVector(X, Y, GroundAt(X)), FRotator::ZeroRotator);
	if (Speed > 5.0f)
	{
		PlayLoop(H, RunAnim, FMath::Clamp(Speed / FMath::Max(RunAnimSpeed, 1.0f), 0.6f, 2.2f));
	}
	else
	{
		PlayLoop(H, SnarlAnim ? SnarlAnim.Get() : RunAnim.Get(), SnarlAnim ? 1.0f : 0.0f);
	}
}

void AHollowChase::Bark(float X)
{
	if (BarkSounds.Num() > 0)
	{
		if (USoundBase* S = BarkSounds[FMath::RandHelper(BarkSounds.Num())])
		{
			UGameplayStatics::PlaySoundAtLocation(this, S, FVector(X, 0.0f, GroundAt(X) + 60.0f), 1.0f, FMath::FRandRange(0.9f, 1.1f));
		}
	}
}

void AHollowChase::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const float Dt = FMath::Clamp(DeltaSeconds, 0.0001f, 0.25f);
	ACharacter* Child = UGameplayStatics::GetPlayerCharacter(this, 0);
	if (!Child)
	{
		return;
	}
	const FVector Him = Child->GetActorLocation();
	StateTime += Dt;
	const float EdgeX = BridgeMinX - 70.0f;

	switch (State)
	{
	case EChaseState::Waiting:
		if (Him.X > TriggerX && Him.X < BridgeMinX && Child->InputEnabled())
		{
			State = EChaseState::Running;
			StateTime = 0.0f;
			RunTime = 0.0f;
			HoundX = Him.X - StartGap;
			HoundBX = HoundX - 180.0f;
			HoundA->SetHiddenInGame(false);
			HoundB->SetHiddenInGame(false);
			BarkTimer = 0.0f;
			Bark(HoundX);
		}
		break;

	case EChaseState::Running:
	{
		if (Him.X < TriggerX - 50.0f)      // he fell and restarted at the checkpoint
		{
			ResetChase();
			break;
		}
		RunTime += Dt;
		const float Gap = Him.X - HoundX;
		float Speed = FMath::Clamp(BaseSpeed + (Gap - EaseGap) * SpeedUpPerCm, BaseSpeed, MaxSpeed);
		Speed *= FMath::SmoothStep(0.0f, 1.0f, RunTime / FMath::Max(LaunchTime, 0.01f)) * 0.7f + 0.3f;
		const float OldA = HoundX;
		HoundX = FMath::Min(HoundX + Speed * Dt, EdgeX);
		const float SpeedA = (HoundX - OldA) / Dt;
		const float OldB = HoundBX;
		HoundBX = FMath::Min(FMath::Max(HoundBX + Speed * 0.97f * Dt, HoundX - 260.0f), EdgeX - 150.0f);
		HoundBX = FMath::Min(HoundBX, HoundX - 120.0f);
		PlaceHound(HoundA, HoundX, 0.0f, SpeedA, RunTime);
		PlaceHound(HoundB, HoundBX, 60.0f, (HoundBX - OldB) / Dt, RunTime);

		BarkTimer -= Dt;
		if (BarkTimer <= 0.0f)
		{
			BarkTimer = HoundX >= EdgeX - 1.0f ? 0.45f : FMath::FRandRange(0.6f, 1.1f);
			Bark(HoundX);
		}

		// caught: the lead hound reaches him
		const float Feet = Him.Z - Child->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
		if (Him.X - HoundX < CatchDistance && FMath::Abs(Feet - GroundAt(HoundX)) < 150.0f && Child->InputEnabled())
		{
			State = EChaseState::Catching;
			StateTime = 0.0f;
			PlayLoop(HoundA, BiteAnim ? BiteAnim.Get() : RunAnim.Get(), 1.0f);
			if (BiteSound)
			{
				UGameplayStatics::PlaySoundAtLocation(this, BiteSound, Him);
			}
			if (APlayerController* PC = Cast<APlayerController>(Child->GetController()))
			{
				Child->DisableInput(PC);
				Child->GetCharacterMovement()->StopMovementImmediately();
				if (PC->PlayerCameraManager)
				{
					PC->PlayerCameraManager->StartCameraFade(0.0f, 1.0f, 0.6f, FLinearColor::Black, false, true);
				}
			}
		}
		else if (Him.X > BridgeMaxX + 40.0f)
		{
			State = EChaseState::Done;
			StateTime = 0.0f;
		}
		break;
	}

	case EChaseState::Catching:
		if (StateTime > 0.75f)
		{
			State = EChaseState::Waiting;
			AHollowCheckpoint::RespawnChild(Child, Fallback);
			ResetChase();
		}
		break;

	case EChaseState::Done:
		// at the edge, barking across the gap
		PlaceHound(HoundA, HoundX, 0.0f, 0.0f, 0.0f);
		PlaceHound(HoundB, HoundBX, 60.0f, 0.0f, 0.0f);
		BarkTimer -= Dt;
		if (BarkTimer <= 0.0f && StateTime < 8.0f)
		{
			BarkTimer = FMath::FRandRange(0.7f, 1.4f);
			Bark(HoundX);
		}
		break;
	}

	// the bridge breaks behind him once he is on it
	if (Front < 0.0f && Him.X > BridgeMinX + 60.0f && Him.X < BridgeMaxX && State != EChaseState::Catching)
	{
		Front = BridgeMinX;
		if (CrackSound)
		{
			UGameplayStatics::PlaySoundAtLocation(this, CrackSound, FVector(BridgeMinX, 0.0f, BridgeTopZ), 1.0f, 0.6f);
		}
	}
	if (Front >= 0.0f)
	{
		Front += CollapseSpeed * Dt;
	}
	for (int32 i = 0; i < Planks.Num(); ++i)
	{
		FPlank& P = Planks[i];
		UStaticMeshComponent* C = PlankComps[i];
		if (P.Timer < 0.0f)
		{
			if (Front >= 0.0f && P.X < Front + 120.0f)
			{
				P.Timer = 0.0f;
				if (CrackSound && i % 2 == 0)
				{
					UGameplayStatics::PlaySoundAtLocation(this, CrackSound, FVector(P.X, 0.0f, BridgeTopZ), 0.7f, FMath::FRandRange(0.5f, 0.8f));
				}
			}
			continue;
		}
		const float Before = P.Timer;
		P.Timer += Dt;
		const FVector Rest(P.X, 0.0f, BridgeTopZ - PlankThickness * 0.5f);
		if (P.Timer < ShakeTime)
		{
			const float K = P.Timer / ShakeTime;
			C->SetWorldLocationAndRotation(Rest + FVector(FMath::FRandRange(-2.0f, 2.0f), 0.0f, -6.0f * K + FMath::FRandRange(-1.5f, 1.5f)),
				FRotator(FMath::FRandRange(-2.0f, 2.0f) * K, 0.0f, FMath::FRandRange(-3.0f, 3.0f) * K));
			continue;
		}
		if (Before < ShakeTime)
		{
			C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			P.Vel = FVector(FMath::FRandRange(-40.0f, 40.0f), FMath::FRandRange(-30.0f, 30.0f), FMath::FRandRange(-80.0f, 0.0f));
			P.Spin = FRotator(FMath::FRandRange(-90.0f, 90.0f), FMath::FRandRange(-30.0f, 30.0f), FMath::FRandRange(-120.0f, 120.0f));
			if (FallSound && i % 3 == 0)
			{
				UGameplayStatics::PlaySoundAtLocation(this, FallSound, Rest, 0.8f, FMath::FRandRange(0.7f, 0.9f));
			}
		}
		if (C->GetComponentLocation().Z > BridgeTopZ - 1400.0f)
		{
			P.Vel.Z -= 980.0f * Dt;
			C->SetWorldLocationAndRotation(C->GetComponentLocation() + P.Vel * Dt, C->GetComponentRotation() + P.Spin * Dt);
		}
		else
		{
			C->SetHiddenInGame(true);
		}
	}
}
