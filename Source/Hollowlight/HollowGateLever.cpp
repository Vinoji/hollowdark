// Hollowlight - the timed gate lever (see header)

#include "HollowGateLever.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/WidgetComponent.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Engine/StaticMesh.h"
#include "Sound/SoundBase.h"
#include "UObject/ConstructorHelpers.h"
#include "HollowPrompt.h"

AHollowGateLever::AHollowGateLever()
{
	PrimaryActorTick.bCanEverTick = true;

	USceneComponent* Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> BaseFinder(TEXT("/Game/Ruins/Kit/SM_RU_MossyBlock.SM_RU_MossyBlock"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> HandleFinder(TEXT("/Game/LostForest/Env/SM_LF_Lever.SM_LF_Lever"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> GateFinder(TEXT("/Game/Ruins/Kit/SM_RU_Grate.SM_RU_Grate"));
	static ConstructorHelpers::FObjectFinder<USoundBase> PullFinder(TEXT("/Game/Audio/S_LandThud.S_LandThud"));
	static ConstructorHelpers::FObjectFinder<USoundBase> ChainFinder(TEXT("/Game/Audio/S_Scrape.S_Scrape"));
	PullSound = PullFinder.Object;
	ChainSound = ChainFinder.Object;
	SlamSound = PullFinder.Object;

	auto MakeMesh = [this, Root](const TCHAR* Name, UStaticMesh* M)
	{
		UStaticMeshComponent* C = CreateDefaultSubobject<UStaticMeshComponent>(Name);
		C->SetupAttachment(Root);
		C->SetStaticMesh(M);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetCanEverAffectNavigation(false);
		return C;
	};
	BaseMesh = MakeMesh(TEXT("BaseMesh"), BaseFinder.Object);
	HandleMesh = MakeMesh(TEXT("HandleMesh"), HandleFinder.Object);
	HandleMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 55.0f));
	HandleMesh->SetRelativeRotation(FRotator(35.0f, 0.0f, 0.0f));
	GateMesh = MakeMesh(TEXT("GateMesh"), GateFinder.Object);
	GateMesh->SetUsingAbsoluteLocation(true);
	GateMesh->SetUsingAbsoluteRotation(true);
	GateMesh->SetUsingAbsoluteScale(true);

	GateBlock = CreateDefaultSubobject<UBoxComponent>(TEXT("GateBlock"));
	GateBlock->SetupAttachment(Root);
	GateBlock->SetUsingAbsoluteLocation(true);
	GateBlock->SetUsingAbsoluteRotation(true);
	GateBlock->SetCollisionProfileName(TEXT("BlockAll"));
	GateBlock->SetCanEverAffectNavigation(false);

	UseZone = CreateDefaultSubobject<UBoxComponent>(TEXT("UseZone"));
	UseZone->SetupAttachment(Root);
	UseZone->SetBoxExtent(FVector(80.0f, 60.0f, 70.0f));
	UseZone->SetRelativeLocation(FVector(0.0f, 0.0f, 70.0f));
	UseZone->SetCollisionObjectType(ECC_WorldDynamic);
	UseZone->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	UseZone->SetCollisionResponseToAllChannels(ECR_Overlap);
	UseZone->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	UseZone->SetGenerateOverlapEvents(false);
	UseZone->SetCanEverAffectNavigation(false);

	Prompt = CreateDefaultSubobject<UWidgetComponent>(TEXT("Prompt"));
	Prompt->SetupAttachment(Root);
	Prompt->SetWidgetSpace(EWidgetSpace::Screen);
	Prompt->SetWidgetClass(UHollowPromptWidget::StaticClass());
	Prompt->SetDrawAtDesiredSize(true);
	Prompt->SetPivot(FVector2D(0.5f, 1.0f));
	Prompt->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Prompt->SetHiddenInGame(true);
	Prompt->SetRelativeLocation(FVector(0.0f, 0.0f, 190.0f));
}

void AHollowGateLever::BeginPlay()
{
	Super::BeginPlay();
	Prompt->InitWidget();
	if (UHollowPromptWidget* W = Cast<UHollowPromptWidget>(Prompt->GetUserWidgetObject()))
	{
		W->Label = FText::FromString(TEXT("OPEN THE GATE"));
	}
	PlaceGate();
}

void AHollowGateLever::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	PlaceGate();
}

void AHollowGateLever::PlaceGate()
{
	const FVector Lift(0.0f, 0.0f, RaiseHeight * Open);
	GateMesh->SetWorldRotation(FRotator(0.0f, GateMeshYaw, 0.0f));
	GateMesh->SetWorldScale3D(GateMeshScale);
	GateMesh->SetWorldLocation(GateAt + Lift);
	GateBlock->SetBoxExtent(GateHalf);
	GateBlock->SetWorldLocation(GateAt + Lift + FVector(0.0f, 0.0f, GateHalf.Z));
}

bool AHollowGateLever::CanUse(const ACharacter* Child) const
{
	if (!Child || !Child->IsPlayerControlled() || !Child->GetCharacterMovement()->IsMovingOnGround()
		|| Phase == EPhase::Rising || Phase == EPhase::Up)
	{
		return false;
	}
	const FVector Me = GetActorLocation();
	const FVector Him = Child->GetActorLocation();
	const float Feet = Him.Z - Child->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	return FMath::Abs(Him.X - Me.X) < UseRange && FMath::Abs(Feet - Me.Z) < 80.0f;
}

bool AHollowGateLever::IsUnder(const ACharacter* Child) const
{
	if (!Child)
	{
		return false;
	}
	const FVector Him = Child->GetActorLocation();
	const float R = Child->GetCapsuleComponent()->GetScaledCapsuleRadius();
	const float Feet = Him.Z - Child->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	return FMath::Abs(Him.X - GateAt.X) < GateHalf.X + R + 4.0f && Feet < GateAt.Z + RaiseHeight * Open + 5.0f
		&& Feet > GateAt.Z - 150.0f;
}

void AHollowGateLever::Interaction(AActor* Interactor)
{
	ACharacter* Child = Cast<ACharacter>(Interactor);
	if (!CanUse(Child))
	{
		return;
	}
	Phase = EPhase::Rising;
	if (PullSound)
	{
		UGameplayStatics::PlaySoundAtLocation(this, PullSound, GetActorLocation(), 0.8f, 1.5f);
	}
	if (ChainSound)
	{
		UGameplayStatics::PlaySoundAtLocation(this, ChainSound, GateAt + FVector(0.0f, 0.0f, 200.0f), 1.0f, 0.7f);
	}
}

void AHollowGateLever::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	ACharacter* Child = UGameplayStatics::GetPlayerCharacter(this, 0);
	PromptTime += DeltaSeconds;

	// the prompt fades in beside the lever
	PromptA = FMath::FInterpConstantTo(PromptA, CanUse(Child) ? 1.0f : 0.0f, DeltaSeconds, 5.0f);
	Prompt->SetHiddenInGame(PromptA <= 0.0f);
	if (PromptA > 0.0f)
	{
		if (UUserWidget* U = Prompt->GetUserWidgetObject())
		{
			U->SetRenderOpacity(PromptA);
			U->SetRenderScale(FVector2D(0.85f + 0.15f * PromptA));
		}
		Prompt->SetRelativeLocation(FVector(0.0f, 0.0f, 190.0f + 6.0f * FMath::Sin(PromptTime * 3.0f)));
	}

	const float Was = Open;
	switch (Phase)
	{
	case EPhase::Rising:
		Open = FMath::Min(1.0f, Open + DeltaSeconds / FMath::Max(RaiseTime, 0.05f));
		if (Open >= 1.0f)
		{
			Phase = EPhase::Up;
			UpLeft = OpenTime;
		}
		break;
	case EPhase::Up:
		UpLeft -= DeltaSeconds;
		if (UpLeft <= 0.0f)
		{
			Phase = EPhase::Sinking;
			if (ChainSound)
			{
				UGameplayStatics::PlaySoundAtLocation(this, ChainSound, GateAt + FVector(0.0f, 0.0f, 200.0f), 0.8f, 0.5f);
			}
		}
		break;
	case EPhase::Sinking:
		if (!IsUnder(Child))            // it never comes down on him
		{
			Open = FMath::Max(0.0f, Open - DeltaSeconds / FMath::Max(LowerTime, 0.05f));
		}
		if (Open <= 0.0f)
		{
			Phase = EPhase::Shut;
			if (SlamSound)
			{
				UGameplayStatics::PlaySoundAtLocation(this, SlamSound, GateAt, 1.0f, 0.8f);
			}
		}
		break;
	default:
		break;
	}
	if (Open != Was)
	{
		PlaceGate();
	}
	// the handle: over when pulled, creeping back up as the gate sinks
	const float Tilt = (Phase == EPhase::Shut) ? 0.0f : (Phase == EPhase::Sinking ? Open : 1.0f);
	HandleMesh->SetRelativeRotation(FRotator(FMath::Lerp(35.0f, -40.0f, Tilt), 0.0f, 0.0f));
}
