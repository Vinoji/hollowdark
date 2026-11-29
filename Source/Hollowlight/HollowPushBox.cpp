// Hollowlight - pushable crate (see header)

#include "HollowPushBox.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/AudioComponent.h"
#include "Components/CapsuleComponent.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Variant_SideScrolling/SideScrollingCharacter.h"
#include "Components/WidgetComponent.h"
#include "HollowPrompt.h"

AHollowPushBox::AHollowPushBox()
{
	PrimaryActorTick.bCanEverTick = true;
	// after the character has moved this frame, so the push uses this frame's input
	PrimaryActorTick.TickGroup = TG_PostPhysics;

	Box = CreateDefaultSubobject<UBoxComponent>(TEXT("Box"));
	SetRootComponent(Box);
	Box->SetBoxExtent(FVector(HalfSize));
	Box->SetCollisionProfileName(TEXT("BlockAll"));
	Box->SetMobility(EComponentMobility::Movable);
	Box->SetCanEverAffectNavigation(false);

	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	Mesh->SetupAttachment(Box);
	Mesh->SetRelativeLocation(FVector(0.0f, 0.0f, -HalfSize));
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);

	Scrape = CreateDefaultSubobject<UAudioComponent>(TEXT("Scrape"));
	Scrape->SetupAttachment(Box);
	Scrape->bAutoActivate = false;

	// the "F  PUSH / PULL" key prompt, drawn on screen over the crate
	Prompt = CreateDefaultSubobject<UWidgetComponent>(TEXT("Prompt"));
	Prompt->SetupAttachment(Box);
	Prompt->SetWidgetSpace(EWidgetSpace::Screen);
	Prompt->SetWidgetClass(UHollowPromptWidget::StaticClass());
	Prompt->SetDrawAtDesiredSize(true);
	Prompt->SetPivot(FVector2D(0.5f, 1.0f));
	Prompt->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Prompt->SetRelativeLocation(FVector(0.0f, 0.0f, HalfSize + 35.0f));
	Prompt->SetHiddenInGame(true);
}

void AHollowPushBox::BeginPlay()
{
	Super::BeginPlay();
	Box->SetBoxExtent(FVector(HalfSize));
	Mesh->SetRelativeLocation(FVector(0.0f, 0.0f, -HalfSize));
}

void AHollowPushBox::EndPlay(const EEndPlayReason::Type Reason)
{
	Super::EndPlay(Reason);
}

void AHollowPushBox::UpdatePrompt(ACharacter* Child, float DeltaSeconds)
{
	bool bWant = false;
	if (bShowPrompt && Child && Child->IsPlayerControlled() && !bGrabbed && Child->GetCharacterMovement()->IsMovingOnGround())
	{
		const FVector Me = GetActorLocation();
		const FVector Him = Child->GetActorLocation();
		const float Feet = Him.Z - Child->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
		const float Gap = FMath::Abs(Me.X - Him.X) - HalfSize - Child->GetCapsuleComponent()->GetScaledCapsuleRadius();
		bWant = Gap < PromptRange && Feet < Me.Z + HalfSize - 20.0f && Feet > Me.Z - HalfSize - 60.0f
			&& FMath::Abs(Him.Y - Me.Y) < HalfSize + 120.0f;
	}
	PromptAlpha = FMath::FInterpConstantTo(PromptAlpha, bWant ? 1.0f : 0.0f, DeltaSeconds, 5.0f);

	Prompt->SetHiddenInGame(PromptAlpha <= 0.0f);
	if (PromptAlpha <= 0.0f)
	{
		return;
	}
	PromptTime += DeltaSeconds;
	Prompt->SetRelativeLocation(FVector(0.0f, 0.0f, HalfSize + 35.0f + 6.0f * FMath::Sin(PromptTime * 3.0f)));
	if (UUserWidget* W = Prompt->GetUserWidgetObject())
	{
		W->SetRenderOpacity(PromptAlpha);
		W->SetRenderScale(FVector2D(0.85f + 0.15f * PromptAlpha));
	}
}

bool AHollowPushBox::IsBeside(const ACharacter* Child, float& Dir) const
{
	const UCharacterMovementComponent* Move = Child->GetCharacterMovement();
	if (!Move || !Move->IsMovingOnGround())
	{
		return false;
	}
	const FVector Me = GetActorLocation();
	const FVector Him = Child->GetActorLocation();
	const float Feet = Him.Z - Child->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();

	// standing beside it (not on top of it), roughly level with its base
	if (Feet > Me.Z + HalfSize - 20.0f || Feet < Me.Z - HalfSize - 40.0f || FMath::Abs(Him.Y - Me.Y) > HalfSize + 40.0f)
	{
		return false;
	}
	const float Dx = Me.X - Him.X;
	const float Gap = FMath::Abs(Dx) - HalfSize - Child->GetCapsuleComponent()->GetScaledCapsuleRadius();
	Dir = Dx > 0.0f ? 1.0f : -1.0f;
	return Gap < 22.0f + LeanGap;     // a little slack: after a push he often stops a hand-width short
}

bool AHollowPushBox::IsPushing(const ACharacter* Child, float& Dir) const
{
	return IsBeside(Child, Dir) && Child->GetLastMovementInputVector().X * Dir > 0.3f;
}

void AHollowPushBox::Grab(ACharacter* Child, float Dir)
{
	bGrabbed = true;
	bPushThrough = false;
	GrabDir = Dir;
	// step right up to it so the hands touch the crate
	GrabOffset = Dir * (HalfSize + Child->GetCapsuleComponent()->GetScaledCapsuleRadius() + 2.0f + LeanGap);
	FVector Him = Child->GetActorLocation();
	Him.X = GetActorLocation().X - GrabOffset;
	Child->SetActorLocation(Him, true);
	// he moves the crate himself while holding it, so he must not be blocked by it
	Child->MoveIgnoreActorAdd(this);
	UCharacterMovementComponent* Move = Child->GetCharacterMovement();
	bSavedOrient = Move->bOrientRotationToMovement;
	Move->bOrientRotationToMovement = false;
	Child->SetActorRotation(FRotator(0.0f, Dir > 0.0f ? 0.0f : 180.0f, 0.0f));
}

void AHollowPushBox::Release(ACharacter* Child)
{
	bGrabbed = false;
	Child->MoveIgnoreActorRemove(this);
	Child->GetCharacterMovement()->bOrientRotationToMovement = bSavedOrient;
}

void AHollowPushBox::SetChildSpeed(ACharacter* Child, bool bPushing)
{
	UCharacterMovementComponent* Move = Child->GetCharacterMovement();
	if (bPushing && SavedWalkSpeed < 0.0f)
	{
		SavedWalkSpeed = Move->MaxWalkSpeed;
		Move->MaxWalkSpeed = PushSpeed;
	}
	else if (!bPushing && SavedWalkSpeed >= 0.0f)
	{
		Move->MaxWalkSpeed = SavedWalkSpeed;
		SavedWalkSpeed = -1.0f;
	}
}

void AHollowPushBox::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	ACharacter* Child = UGameplayStatics::GetPlayerCharacter(this, 0);
	ASideScrollingCharacter* Kid = Cast<ASideScrollingCharacter>(Child);
	const float OldX = GetActorLocation().X;
	UAnimSequence* Anim = nullptr;
	float Dir = 0.0f;

	if (Child)
	{
		const bool bHeld = Kid && Kid->IsGrabHeld();
		if (bGrabbed)
		{
			const bool bOnGround = Child->GetCharacterMovement()->IsMovingOnGround();
			const bool bTooFar = FMath::Abs(Child->GetActorLocation().X + GrabOffset - OldX) > 40.0f;
			if (!bHeld || !bOnGround || bTooFar)
			{
				Release(Child);
			}
		}
		else if (bHeld && IsBeside(Child, Dir))
		{
			Grab(Child, Dir);
		}

		if (bGrabbed)
		{
			// the crate follows his hands; at the end of its track he is held back instead
			FVector Him = Child->GetActorLocation();
			const float Want = Him.X + GrabOffset;
			const float NewX = FMath::Clamp(Want, MinX, MaxX);
			if (!FMath::IsNearlyEqual(NewX, Want, 0.01f))
			{
				Him.X = NewX - GrabOffset;
				Child->SetActorLocation(Him);
			}
			FVector L = GetActorLocation();
			L.X = NewX;
			SetActorLocation(L);
			Child->SetActorRotation(FRotator(0.0f, GrabDir > 0.0f ? 0.0f : 180.0f, 0.0f));
			PushGrace = 0.15f;
			const float Moved = NewX - OldX;
			if (FMath::Abs(Moved) < 0.2f && Kid->HoldAnim)
			{
				Anim = Kid->HoldAnim.Get();      // holding still: idle legs, hands on the crate
			}
			else
			{
				Anim = (Moved * GrabDir >= 0.0f) ? Kid->PushAnim.Get() : Kid->PullAnim.Get();
			}
		}
		else if (IsPushing(Child, Dir))
		{
			// the crate stays just in front of his hands: he walks (slowly) through its collision and it moves with him,
			// so he never bumps it to a stop or ends up a gap away from it
			if (!bPushThrough)
			{
				Child->MoveIgnoreActorAdd(this);
				bPushThrough = true;
			}
			FVector L = GetActorLocation();
			FVector Him = Child->GetActorLocation();
			const float Contact = Dir * (HalfSize + Child->GetCapsuleComponent()->GetScaledCapsuleRadius() + 2.0f + LeanGap);
			const float Want = Dir > 0.0f ? FMath::Max(L.X, Him.X + Contact) : FMath::Min(L.X, Him.X + Contact);
			L.X = FMath::Clamp(Want, MinX, MaxX);
			if (!FMath::IsNearlyEqual(L.X, Want, 0.01f) || (L.X - Him.X) * Dir < FMath::Abs(Contact))
			{
				Him.X = L.X - Contact;       // end of its track: he is held back by it
				Child->SetActorLocation(Him);
			}
			SetActorLocation(L);
			PushGrace = 0.15f;
			Anim = Kid ? Kid->PushAnim.Get() : nullptr;
		}
		else
		{
			PushGrace -= DeltaSeconds;
			if (bPushThrough && !bGrabbed)
			{
				Child->MoveIgnoreActorRemove(this);
				bPushThrough = false;
			}
		}
		// keep the slow walk for a moment so a one-frame contact loss doesn't make him jerk
		SetChildSpeed(Child, PushGrace > 0.0f);
	}

	const float Speed = FMath::Abs(GetActorLocation().X - OldX) / FMath::Max(DeltaSeconds, 0.001f);
	if (Kid && (Anim || bWasAnimating))
	{
		const bool bHold = Kid->HoldAnim && Anim == Kid->HoldAnim.Get();
		// each cycle has its own speed (cm/s at the child's size) so the feet keep up with the crate
		const float AnimSpeed = (Anim && Anim == Kid->PullAnim.Get()) ? Kid->PullAnimSpeed : Kid->PushAnimSpeed;
		Kid->SetCrateAnim(Anim, bHold ? 1.0f : FMath::Clamp(Speed / FMath::Max(AnimSpeed, 1.0f), 0.0f, 2.6f));
	}
	bWasAnimating = Anim != nullptr;

	UpdatePrompt(Child, DeltaSeconds);

	// scrape sound fades with movement
	const float Target = Speed > 5.0f ? 1.0f : 0.0f;
	ScrapeVolume = FMath::FInterpTo(ScrapeVolume, Target, DeltaSeconds, 10.0f);
	if (Scrape->Sound)
	{
		if (ScrapeVolume > 0.02f && !Scrape->IsPlaying())
		{
			Scrape->Play();
		}
		else if (ScrapeVolume <= 0.02f && Scrape->IsPlaying())
		{
			Scrape->Stop();
		}
		Scrape->SetVolumeMultiplier(FMath::Max(ScrapeVolume, 0.001f));
	}
}
