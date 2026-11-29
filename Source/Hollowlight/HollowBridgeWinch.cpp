// Hollowlight - bridge-winch puzzle (see header)

#include "HollowBridgeWinch.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/AudioComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/WidgetComponent.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Engine/StaticMesh.h"
#include "Sound/SoundBase.h"
#include "UObject/ConstructorHelpers.h"
#include "HollowPrompt.h"
#include "HollowStealth.h"
#include "Variant_SideScrolling/SideScrollingCharacter.h"

AHollowBridgeWinch::AHollowBridgeWinch()
{
	PrimaryActorTick.bCanEverTick = true;

	USceneComponent* Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);
	Root->SetMobility(EComponentMobility::Movable);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> WinchFinder(TEXT("/Game/Forest/Meshes/SM_LP_Winch.SM_LP_Winch"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CrankFinder(TEXT("/Game/Forest/Meshes/SM_LP_WinchCrank.SM_LP_WinchCrank"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> BridgeFinder(TEXT("/Game/Forest/Meshes/SM_LP_LogBridge.SM_LP_LogBridge"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> RopeFinder(TEXT("/Game/Forest/Meshes/SM_LP_Rope.SM_LP_Rope"));
	static ConstructorHelpers::FObjectFinder<USoundBase> CreakFinder(TEXT("/Game/Audio/S_Scrape.S_Scrape"));
	static ConstructorHelpers::FObjectFinder<USoundBase> LandFinder(TEXT("/Game/Audio/S_LandThud.S_LandThud"));
	static ConstructorHelpers::FObjectFinder<USoundBase> SplashFinder(TEXT("/Game/Audio/S_WaterLand.S_WaterLand"));
	CreakSound = CreakFinder.Object;
	LandSound = LandFinder.Object;
	SplashSound = SplashFinder.Object;

	auto MakeMesh = [this, Root](const TCHAR* Name, UStaticMesh* M)
	{
		UStaticMeshComponent* C = CreateDefaultSubobject<UStaticMeshComponent>(Name);
		C->SetupAttachment(Root);
		C->SetStaticMesh(M);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetCanEverAffectNavigation(false);
		C->SetMobility(EComponentMobility::Movable);
		return C;
	};
	WinchMesh = MakeMesh(TEXT("WinchMesh"), WinchFinder.Object);
	WinchMesh->SetRelativeRotation(FRotator(0.0f, 180.0f, 0.0f));   // axle stub (mesh -Y) toward the camera (+Y)
	CrankMesh = MakeMesh(TEXT("CrankMesh"), CrankFinder.Object);
	CrankMesh->SetRelativeLocation(FVector(0.0f, 50.0f, 62.0f));   // on the axle stub, toward the camera
	BridgeMesh = MakeMesh(TEXT("BridgeMesh"), BridgeFinder.Object);
	RopeA = MakeMesh(TEXT("RopeA"), RopeFinder.Object);
	RopeB = MakeMesh(TEXT("RopeB"), RopeFinder.Object);
	for (UStaticMeshComponent* C : { BridgeMesh.Get(), RopeA.Get(), RopeB.Get() })
	{
		C->SetUsingAbsoluteLocation(true);
		C->SetUsingAbsoluteRotation(true);
		C->SetUsingAbsoluteScale(true);
	}

	BridgeBlock = CreateDefaultSubobject<UBoxComponent>(TEXT("BridgeBlock"));
	BridgeBlock->SetupAttachment(Root);
	BridgeBlock->SetUsingAbsoluteLocation(true);
	BridgeBlock->SetUsingAbsoluteRotation(true);
	BridgeBlock->SetCollisionProfileName(TEXT("BlockAll"));
	BridgeBlock->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	BridgeBlock->SetCanEverAffectNavigation(false);

	// what the child's Interact sweep finds (it looks for Pawn / WorldDynamic objects)
	UseZone = CreateDefaultSubobject<UBoxComponent>(TEXT("UseZone"));
	UseZone->SetupAttachment(Root);
	UseZone->SetBoxExtent(FVector(60.0f, 60.0f, 60.0f));
	UseZone->SetRelativeLocation(FVector(0.0f, 0.0f, 60.0f));
	UseZone->SetCollisionObjectType(ECC_WorldDynamic);
	UseZone->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	UseZone->SetCollisionResponseToAllChannels(ECR_Overlap);
	UseZone->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	UseZone->SetGenerateOverlapEvents(false);
	UseZone->SetCanEverAffectNavigation(false);

	Creak = CreateDefaultSubobject<UAudioComponent>(TEXT("Creak"));
	Creak->SetupAttachment(Root);
	Creak->bAutoActivate = false;

	Prompt = CreateDefaultSubobject<UWidgetComponent>(TEXT("Prompt"));
	Prompt->SetupAttachment(Root);
	Prompt->SetWidgetSpace(EWidgetSpace::Screen);
	Prompt->SetWidgetClass(UHollowPromptWidget::StaticClass());
	Prompt->SetDrawAtDesiredSize(true);
	Prompt->SetPivot(FVector2D(0.5f, 1.0f));
	Prompt->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Prompt->SetRelativeLocation(FVector(0.0f, 0.0f, 150.0f));
	Prompt->SetHiddenInGame(true);
}

void AHollowBridgeWinch::BeginPlay()
{
	Super::BeginPlay();
	Prompt->InitWidget();
	if (UHollowPromptWidget* W = Cast<UHollowPromptWidget>(Prompt->GetUserWidgetObject()))
	{
		W->Label = FText::FromString(TEXT("HOLD - LOWER BRIDGE"));
	}
	if (CreakSound)
	{
		Creak->SetSound(CreakSound);
	}
	BridgeBlock->SetBoxExtent(FVector(BridgeLength * 0.5f, BridgeWidth * 0.5f + 70.0f, 12.0f));
	BridgeBlock->SetWorldLocationAndRotation(BridgeDown - FVector(0.0f, 0.0f, 12.0f), FRotator::ZeroRotator);
	Alpha = 0.0f;
	ApplyPose(0.0f, 0.0f);
}

void AHollowBridgeWinch::ApplyPose(float A, float Time)
{
	const float E = A * A * (3.0f - 2.0f * A);                         // ease in / out
	// while it hangs it sways a little; once down a short bounce from the landing
	const float Sway = (1.0f - E) * (1.2f * FMath::Sin(Time * 1.3f));
	const float Bounce = LandShake > 0.0f ? -4.0f * FMath::Sin((0.35f - LandShake) / 0.35f * PI) : 0.0f;
	const FVector C = BridgeDown + FVector(0.0f, 0.0f, RaiseHeight * (1.0f - E) + Bounce);
	const FRotator R(RaisedTilt * (1.0f - E) + Sway, 0.0f, 0.6f * (1.0f - E) * FMath::Sin(Time * 0.9f));
	BridgeMesh->SetWorldLocationAndRotation(C, R);

	const FVector X = R.RotateVector(FVector(1.0f, 0.0f, 0.0f));
	const float Half = BridgeLength * 0.5f - 30.0f;
	int32 i = 0;
	for (UStaticMeshComponent* Rope : { RopeA.Get(), RopeB.Get() })
	{
		const FVector P = C + X * (i == 0 ? -Half : Half) - FVector(0.0f, 0.0f, 8.0f);
		Rope->SetWorldLocationAndRotation(P, FRotator::ZeroRotator);
		Rope->SetWorldScale3D(FVector(1.0f, 1.0f, FMath::Max(0.1f, (RopeTopZ - P.Z) / 100.0f)));
		++i;
	}
	// the crank: set by SetCrankAngle (his hands while he cranks, the slip-back when he lets go)
	SetCrankAngle(CrankAngle);
}

void AHollowBridgeWinch::SetCrankAngle(float Deg)
{
	// mesh: arm along local +X, handle along local -Y (toward the camera once local Y = world -Y)
	const float R = FMath::DegreesToRadians(Deg);
	const FVector D(FMath::Cos(R), 0.0f, FMath::Sin(R));
	CrankMesh->SetWorldRotation(FRotationMatrix::MakeFromXY(D, FVector(0.0f, -1.0f, 0.0f)).Rotator());
}

void AHollowBridgeWinch::HoldCrank(ACharacter* Child, float DeltaSeconds)
{
	USkeletalMeshComponent* Body = Child->GetMesh();
	if (!Body || Body->GetBoneIndex(TEXT("hand_r")) == INDEX_NONE)
	{
		return;
	}
	const float Dt = FMath::Min(DeltaSeconds, 0.05f);
	const FVector Axis = CrankMesh->GetComponentLocation();
	const FVector Hands = (Body->GetBoneLocation(TEXT("hand_r")) + Body->GetBoneLocation(TEXT("hand_l"))) * 0.5f;
	const float Dx = Hands.X - Axis.X, Dz = Hands.Z - Axis.Z;
	const float Dist = FMath::Sqrt(Dx * Dx + Dz * Dz);
	// the crank arm swings to his hands
	if (Dist > 4.0f)
	{
		const float Want = FMath::RadiansToDegrees(FMath::Atan2(Dz, Dx));
		CrankAngle += FMath::FindDeltaAngleDegrees(CrankAngle, Want) * FMath::Min(1.0f, Dt * 18.0f);
	}
	// and he settles where his hands reach the handle: facing the winch, on the side he came from
	FVector Him = Child->GetActorLocation();
	float NewX = Him.X;
	if (Dist > 1.0f)
	{
		NewX -= (Dist - CrankArm) * (Dx / Dist) * FMath::Min(1.0f, Dt * 4.0f);
	}
	const float Near = Axis.X - CrankSide * 25.0f, Far = Axis.X - CrankSide * 110.0f;
	NewX = FMath::Clamp(NewX, FMath::Min(Near, Far), FMath::Max(Near, Far));
	const float WantY = Axis.Y + 12.0f;
	Him.X = NewX;
	Him.Y = FMath::FInterpTo(Him.Y, WantY, Dt, 6.0f);
	Child->SetActorLocation(Him, false, nullptr, ETeleportType::None);
	Child->SetActorRotation(FMath::RInterpTo(Child->GetActorRotation(), FRotator(0.0f, CrankSide > 0.0f ? 0.0f : 180.0f, 0.0f), Dt, 12.0f));
}

bool AHollowBridgeWinch::CanUse(const ACharacter* Child) const
{
	if (!Child || Alpha >= 1.0f || !Child->IsPlayerControlled() || !Child->GetCharacterMovement()->IsMovingOnGround())
	{
		return false;
	}
	const FVector Me = GetActorLocation();
	const FVector Him = Child->GetActorLocation();
	const float Feet = Him.Z - Child->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	return FMath::Abs(Him.X - Me.X) < UseRange && FMath::Abs(Feet - Me.Z) < 60.0f && FMath::Abs(Him.Y - Me.Y) < 250.0f;
}

void AHollowBridgeWinch::Interaction(AActor* Interactor)
{
	// nothing to do on the press itself: Tick cranks while he holds the button beside the winch
}

void AHollowBridgeWinch::SetCranking(ACharacter* Child, bool bOn)
{
	if (bOn == bMoving)
	{
		return;
	}
	bMoving = bOn;
	ASideScrollingCharacter* Kid = Cast<ASideScrollingCharacter>(Child);
	if (bOn)
	{
		if (CreakSound)
		{
			Creak->SetVolumeMultiplier(1.25f);
			Creak->Play();
		}
		if (Kid && Kid->PushAnim)
		{
			Kid->SetCrateAnim(Kid->PushAnim, 1.4f);     // leaning into the crank
		}
	}
	else
	{
		Creak->FadeOut(0.2f, 0.0f);
		if (Kid)
		{
			Kid->SetCrateAnim(nullptr, 1.0f);
		}
	}
}

void AHollowBridgeWinch::UpdatePrompt(ACharacter* Child, float DeltaSeconds)
{
	const bool bWant = CanUse(Child);
	PromptAlpha = FMath::FInterpConstantTo(PromptAlpha, bWant ? 1.0f : 0.0f, DeltaSeconds, 5.0f);
	Prompt->SetHiddenInGame(PromptAlpha <= 0.0f);
	if (PromptAlpha <= 0.0f)
	{
		return;
	}
	PromptTime += DeltaSeconds;
	Prompt->SetRelativeLocation(FVector(0.0f, 0.0f, 150.0f + 6.0f * FMath::Sin(PromptTime * 3.0f)));
	if (UUserWidget* W = Prompt->GetUserWidgetObject())
	{
		W->SetRenderOpacity(PromptAlpha);
		W->SetRenderScale(FVector2D(0.85f + 0.15f * PromptAlpha));
	}
}

void AHollowBridgeWinch::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	SwingTime += DeltaSeconds;
	ACharacter* Child = UGameplayStatics::GetPlayerCharacter(this, 0);

	ASideScrollingCharacter* Kid = Cast<ASideScrollingCharacter>(Child);
	const bool bCrank = Kid && Kid->IsGrabHeld() && CanUse(Child);
	if (bCrank && !bMoving)
	{
		CrankSide = Child->GetActorLocation().X < CrankMesh->GetComponentLocation().X ? 1.0f : -1.0f;
	}
	SetCranking(Child, bCrank);
	if (bCrank)
	{
		Child->GetCharacterMovement()->StopMovementImmediately();   // he stands at the crank while he turns it
		HoldCrank(Child, DeltaSeconds);
		Alpha = FMath::Min(1.0f, Alpha + DeltaSeconds / FMath::Max(0.1f, LowerTime));
		// the creak strains and rises as the drum turns
		Creak->SetPitchMultiplier(0.5f + 0.12f * FMath::Sin(Alpha * PI) + 0.04f * FMath::Sin(SwingTime * 9.0f));
		if (Alpha >= 1.0f)
		{
			SetCranking(Child, false);
			BridgeBlock->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
			LandShake = 0.35f;
			if (LandSound)
			{
				UGameplayStatics::PlaySoundAtLocation(this, LandSound, BridgeDown, 1.0f, 0.7f);
			}
		}
	}
	else if (Alpha > 0.0f && Alpha < 1.0f && SlipBack > 0.0f)
	{
		// let go: the weight of the bridge winds it slowly back up
		const float Before = Alpha;
		Alpha = FMath::Max(0.0f, Alpha - SlipBack * DeltaSeconds / FMath::Max(0.1f, LowerTime));
		CrankAngle += (Before - Alpha) * 360.0f * 5.0f;   // the drum unwinds and spins the free crank back
	}
	if (LandShake > 0.0f)
	{
		LandShake = FMath::Max(0.0f, LandShake - DeltaSeconds);
	}
	ApplyPose(Alpha, SwingTime);
	UpdatePrompt(Child, DeltaSeconds);

	// the deep water in the gap: a splash, then back to the last checkpoint
	if (Child)
	{
		const FVector Him = Child->GetActorLocation();
		const float Feet = Him.Z - Child->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
		if (FallTimer < 0.0f && Him.X > GapMinX && Him.X < GapMaxX && Feet < DeepZ)
		{
			FallTimer = 0.45f;
			if (SplashSound)
			{
				UGameplayStatics::PlaySoundAtLocation(this, SplashSound, FVector(Him.X, Him.Y, 0.0f));
			}
		}
		if (FallTimer >= 0.0f)
		{
			FallTimer -= DeltaSeconds;
			if (FallTimer < 0.0f)
			{
				FallTimer = -1.0f;
				AHollowCheckpoint::RespawnChild(Child, FVector(GapMinX - 400.0f, 0.0f, BridgeDown.Z + 120.0f));
			}
		}
	}
}
