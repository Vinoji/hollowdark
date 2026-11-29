// Hollowlight - floodgate puzzle (see header)

#include "HollowFloodgate.h"
#include "HollowPushBox.h"
#include "HollowPrompt.h"
#include "HollowStealth.h"
#include "Variant_SideScrolling/SideScrollingCharacter.h"
#include "Components/AudioComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/WidgetComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"

AHollowFloodgate::AHollowFloodgate()
{
	PrimaryActorTick.bCanEverTick = true;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);

	Wheel = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Wheel"));
	Wheel->SetupAttachment(Root);
	Wheel->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Wheel->SetRelativeLocation(FVector(0.0f, -110.0f, 110.0f));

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
	Prompt->SetRelativeLocation(FVector(0.0f, 0.0f, 230.0f));
	Prompt->SetHiddenInGame(true);
}

void AHollowFloodgate::BeginPlay()
{
	Super::BeginPlay();
	Prompt->InitWidget();
	if (UHollowPromptWidget* W = Cast<UHollowPromptWidget>(Prompt->GetUserWidgetObject()))
	{
		W->Label = FText::FromString(TEXT("HOLD - TURN THE WHEEL"));
	}
	if (CreakSound)
	{
		Creak->SetSound(CreakSound);
	}
	if (Door)
	{
		DoorBaseZ = Door->GetActorLocation().Z;
	}
	if (Crate)
	{
		CrateRestZ = Crate->GetActorLocation().Z;
	}
	if (Pour)
	{
		PourScale = Pour->GetActorScale3D();
		FVector O, E;
		Pour->GetActorBounds(false, O, E);
		PourTopZ = O.Z + E.Z;
		PourFullH = FMath::Max(2.0f * E.Z, 1.0f);
		Pour->SetActorHiddenInGame(true);
	}
	if (Foam)
	{
		FoamScale = Foam->GetActorScale3D();
		Foam->SetActorHiddenInGame(true);
		TArray<AActor*> OnFoam;
		Foam->GetAttachedActors(OnFoam);
		for (AActor* R : OnFoam)
		{
			R->SetActorHiddenInGame(true);
		}
	}
	FollowOffset.Reset();
	for (AActor* A : FollowWater)
	{
		FollowOffset.Add(A ? A->GetActorLocation().Z - LowLevel : 0.0f);
	}
	Level = LowLevel;
	ApplyLevel();
}

bool AHollowFloodgate::CanUse(const ACharacter* Child) const
{
	if (!Child || !Child->IsPlayerControlled() || !Child->GetCharacterMovement()->IsMovingOnGround() || !Child->InputEnabled())
	{
		return false;
	}
	// not while the water is still moving from the last turn
	if (Fill > 0.0f && Fill < 1.0f)
	{
		return false;
	}
	const FVector Me = GetActorLocation();
	const FVector Him = Child->GetActorLocation();
	const float Feet = Him.Z - Child->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	return FMath::Abs(Him.X - Me.X) < UseRange && FMath::Abs(Feet - Me.Z) < 60.0f;
}

void AHollowFloodgate::SetCranking(ACharacter* Child, bool bOn)
{
	if (bOn == bCranking)
	{
		return;
	}
	bCranking = bOn;
	ASideScrollingCharacter* Kid = Cast<ASideScrollingCharacter>(Child);
	if (bOn)
	{
		if (CreakSound)
		{
			Creak->Play();
		}
		if (Kid && Kid->PushAnim)
		{
			Kid->SetCrateAnim(Kid->PushAnim, 1.4f);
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

void AHollowFloodgate::ApplyLevel()
{
	// slow trickle first, then the river: he has time to run down to the crate
	const float A = Fill * Fill;
	Level = FMath::Lerp(LowLevel, HighLevel, A);
	if (Water)
	{
		const FVector L = Water->GetActorLocation();
		Water->SetActorLocation(FVector(L.X, L.Y, Level));
	}
	for (int32 i = 0; i < FollowWater.Num() && i < FollowOffset.Num(); ++i)
	{
		if (AActor* FW = FollowWater[i])
		{
			const FVector L = FW->GetActorLocation();
			FW->SetActorLocation(FVector(L.X, L.Y, Level + FollowOffset[i]));
		}
	}
	if (Door)
	{
		const FVector L = Door->GetActorLocation();
		Door->SetActorLocation(FVector(L.X, L.Y, DoorBaseZ + DoorLift * FMath::SmoothStep(0.0f, 1.0f, DoorAlpha)));
	}
	// the pour: grows down out of the sluice while the gate is open, the churn rides on the surface under it
	const float PourK = FMath::SmoothStep(0.0f, 1.0f, PourAlpha);
	if (Pour)
	{
		// it only falls as far as the water: the deeper the flood, the shorter the drop (and the splash stays at its foot)
		// once the drop is short (the flood nearly at the sill) the squashed pour read as a curl of water hanging in
		// the air over the surface: it goes, and the sluice just spills level into the full basin
		const float Room = FMath::Clamp((PourTopZ - Level) / PourFullH, 0.05f, 1.0f);
		Pour->SetActorHiddenInGame(PourK < 0.02f || PourTopZ - Level < 70.0f);
		Pour->SetActorScale3D(FVector(PourScale.X * (0.6f + 0.4f * PourK), PourScale.Y, PourScale.Z * FMath::Max(PourK * Room, 0.02f)));
	}
	if (Foam)
	{
		const FVector L = Foam->GetActorLocation();
		const bool bFoamHidden = PourK < 0.3f || Fill >= 0.98f || PourTopZ - Level < 70.0f;   // with the pour
		Foam->SetActorHiddenInGame(bFoamHidden);
		TArray<AActor*> OnFoam;                  // the ripple ring riding on it (Tools/ch2_flood_follow.py)
		Foam->GetAttachedActors(OnFoam);
		for (AActor* R : OnFoam)
		{
			R->SetActorHiddenInGame(bFoamHidden);
		}
		Foam->SetActorLocation(FVector(L.X, L.Y, Level));
		Foam->SetActorScale3D(FoamScale * FMath::Max(PourK, 0.05f) * (1.0f + 0.06f * FMath::Sin(GetWorld()->GetTimeSeconds() * 6.0f)));
	}
	if (Crate)
	{
		// sits on the bottom until the water reaches it, then floats (bobbing a little)
		const float Float = Level - CrateDraft + CrateHalfSize + (Fill > 0.0f ? 2.0f * FMath::Sin(GetWorld()->GetTimeSeconds() * 1.7f) : 0.0f);
		const FVector L = Crate->GetActorLocation();
		Crate->SetActorLocation(FVector(L.X, L.Y, FMath::Max(CrateRestZ, Float)));
	}
}

void AHollowFloodgate::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	ACharacter* Child = UGameplayStatics::GetPlayerCharacter(this, 0);
	ASideScrollingCharacter* Kid = Cast<ASideScrollingCharacter>(Child);

	// the wheel: hold Interact for one full turn; let go to start the next one
	const bool bHeld = Kid && Kid->IsGrabHeld();
	if (!bHeld)
	{
		bNeedRelease = false;
	}
	const bool bTurn = bHeld && !bNeedRelease && CanUse(Child);
	SetCranking(Child, bTurn);
	if (bTurn)
	{
		Child->GetCharacterMovement()->StopMovementImmediately();
		Crank += DeltaSeconds / FMath::Max(CrankTime, 0.1f);
		WheelAngle += DeltaSeconds * 220.0f * (bOpen ? -1.0f : 1.0f);
		Creak->SetPitchMultiplier(0.55f + 0.1f * FMath::Sin(Crank * PI));
		if (Crank >= 1.0f)
		{
			Crank = 0.0f;
			bOpen = !bOpen;
			bNeedRelease = true;
			SetCranking(Child, false);
			if (!Rush && RushSound)
			{
				Rush = UGameplayStatics::SpawnSoundAttached(RushSound, Door ? Door->GetRootComponent() : Root.Get(), NAME_None,
					FVector::ZeroVector, EAttachLocation::KeepRelativeOffset, false, 1.0f, 1.0f, 0.0f, nullptr, nullptr, false);
			}
			if (Rush)
			{
				Rush->FadeIn(0.6f, 1.0f);
			}
		}
	}
	else if (Crank > 0.0f)
	{
		Crank = FMath::Max(0.0f, Crank - DeltaSeconds);      // half a turn and let go: it slips back
	}
	Wheel->SetRelativeRotation(FRotator(WheelAngle, 0.0f, 0.0f));

	// the door lifts first, then the water follows it
	DoorAlpha = FMath::FInterpConstantTo(DoorAlpha, bOpen ? 1.0f : 0.0f, DeltaSeconds, 0.8f);
	const float Before = Fill;
	if (bOpen ? DoorAlpha > 0.5f : true)
	{
		Fill = FMath::FInterpConstantTo(Fill, bOpen ? 1.0f : 0.0f, DeltaSeconds, 1.0f / FMath::Max(FillTime, 0.1f));
	}
	if (Rush && Before != Fill && (Fill <= 0.0f || Fill >= 1.0f))
	{
		Rush->FadeOut(1.5f, 0.0f);
	}
	PourAlpha = FMath::FInterpConstantTo(PourAlpha, (bOpen && DoorAlpha > 0.45f) ? 1.0f : 0.0f, DeltaSeconds, 1.6f);
	ApplyLevel();

	// prompt over the wheel
	const bool bWant = CanUse(Child) && !bNeedRelease;
	PromptAlpha = FMath::FInterpConstantTo(PromptAlpha, bWant ? 1.0f : 0.0f, DeltaSeconds, 5.0f);
	Prompt->SetHiddenInGame(PromptAlpha <= 0.0f);
	if (UUserWidget* W = Prompt->GetUserWidgetObject())
	{
		W->SetRenderOpacity(PromptAlpha);
	}

	// deep water drowns: a splash, black, back to the checkpoint and the basin drains
	if (!Child)
	{
		return;
	}
	const FVector Him = Child->GetActorLocation();
	const float Feet = Him.Z - Child->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	if (DrownTimer < 0.0f && Him.X > BasinMinX && Him.X < BasinMaxX && Feet < Level - DrownDepth && Child->InputEnabled())
	{
		DrownTimer = 0.5f;
		if (SplashSound)
		{
			UGameplayStatics::PlaySoundAtLocation(this, SplashSound, FVector(Him.X, Him.Y, Level));
		}
		if (APlayerController* PC = Cast<APlayerController>(Child->GetController()))
		{
			Child->DisableInput(PC);
			if (PC->PlayerCameraManager)
			{
				PC->PlayerCameraManager->StartCameraFade(0.0f, 1.0f, 0.4f, FLinearColor::Black, false, true);
			}
		}
	}
	if (DrownTimer >= 0.0f)
	{
		DrownTimer -= DeltaSeconds;
		if (DrownTimer < 0.0f)
		{
			bOpen = false;
			Fill = 0.0f;
			DoorAlpha = 0.0f;
			PourAlpha = 0.0f;
			Crank = 0.0f;
			if (Rush)
			{
				Rush->Stop();
			}
			ApplyLevel();
			AHollowCheckpoint::RespawnChild(Child, Fallback);
		}
	}
}
