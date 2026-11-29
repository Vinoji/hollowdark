// Hollowlight - lights-out lever puzzle (see header)

#include "HollowPowerLever.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/LightComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/WidgetComponent.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Engine/StaticMesh.h"
#include "Sound/SoundBase.h"
#include "EngineUtils.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "UObject/ConstructorHelpers.h"
#include "HollowPrompt.h"
#include "HollowStealth.h"

AHollowPowerLever::AHollowPowerLever()
{
	PrimaryActorTick.bCanEverTick = true;

	USceneComponent* Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> PanelFinder(TEXT("/Game/LostForest/Env/SM_LF_ControlPanel.SM_LF_ControlPanel"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> LeverFinder(TEXT("/Game/LostForest/Env/SM_LF_Lever.SM_LF_Lever"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> ShutterFinder(TEXT("/Game/LostForest/Env/SM_LF_RollerDoor.SM_LF_RollerDoor"));
	static ConstructorHelpers::FObjectFinder<USoundBase> PullFinder(TEXT("/Game/Audio/S_LandThud.S_LandThud"));
	static ConstructorHelpers::FObjectFinder<USoundBase> HumFinder(TEXT("/Game/Audio/S_Hum.S_Hum"));
	static ConstructorHelpers::FObjectFinder<USoundBase> ScrapeFinder(TEXT("/Game/Audio/S_Scrape.S_Scrape"));
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> GlassOnFinder(TEXT("/Game/LostForest/Lab/M_LabGlass.M_LabGlass"));
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> GlassOffFinder(TEXT("/Game/LostForest/Lab/M_LabGlass_Off.M_LabGlass_Off"));
	GlassOn = GlassOnFinder.Object;
	GlassOff = GlassOffFinder.Object;
	PullSound = PullFinder.Object;
	PowerDownSound = HumFinder.Object;
	ShutterSound = ScrapeFinder.Object;

	auto MakeMesh = [this, Root](const TCHAR* Name, UStaticMesh* M)
	{
		UStaticMeshComponent* C = CreateDefaultSubobject<UStaticMeshComponent>(Name);
		C->SetupAttachment(Root);
		C->SetStaticMesh(M);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetCanEverAffectNavigation(false);
		return C;
	};
	PanelMesh = MakeMesh(TEXT("PanelMesh"), PanelFinder.Object);
	LeverMesh = MakeMesh(TEXT("LeverMesh"), LeverFinder.Object);
	LeverMesh->SetRelativeLocation(FVector(70.0f, 0.0f, 40.0f));    // on the wall beside the fuse box
	ShutterMesh = MakeMesh(TEXT("ShutterMesh"), ShutterFinder.Object);
	ShutterMesh->SetUsingAbsoluteLocation(true);
	ShutterMesh->SetUsingAbsoluteRotation(true);
	ShutterMesh->SetUsingAbsoluteScale(true);

	ShutterBlock = CreateDefaultSubobject<UBoxComponent>(TEXT("ShutterBlock"));
	ShutterBlock->SetupAttachment(Root);
	ShutterBlock->SetUsingAbsoluteLocation(true);
	ShutterBlock->SetUsingAbsoluteRotation(true);
	ShutterBlock->SetCollisionProfileName(TEXT("BlockAll"));
	ShutterBlock->SetCanEverAffectNavigation(false);

	ShutterLamp = CreateDefaultSubobject<UPointLightComponent>(TEXT("ShutterLamp"));
	ShutterLamp->SetupAttachment(Root);
	ShutterLamp->SetUsingAbsoluteLocation(true);
	ShutterLamp->SetIntensity(1800.0f);
	ShutterLamp->SetAttenuationRadius(420.0f);
	ShutterLamp->SetLightColor(FLinearColor(1.0f, 0.1f, 0.06f));
	ShutterLamp->SetCastShadows(false);

	UseZone = CreateDefaultSubobject<UBoxComponent>(TEXT("UseZone"));
	UseZone->SetupAttachment(Root);
	UseZone->SetBoxExtent(FVector(80.0f, 60.0f, 70.0f));
	UseZone->SetRelativeLocation(FVector(30.0f, 0.0f, 70.0f));
	UseZone->SetCollisionObjectType(ECC_WorldDynamic);
	UseZone->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	UseZone->SetCollisionResponseToAllChannels(ECR_Overlap);
	UseZone->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	UseZone->SetGenerateOverlapEvents(false);
	UseZone->SetCanEverAffectNavigation(false);

	auto MakeNote = [this, Root](const TCHAR* Name)
	{
		UWidgetComponent* W = CreateDefaultSubobject<UWidgetComponent>(Name);
		W->SetupAttachment(Root);
		W->SetWidgetSpace(EWidgetSpace::Screen);
		W->SetWidgetClass(UHollowPromptWidget::StaticClass());
		W->SetDrawAtDesiredSize(true);
		W->SetPivot(FVector2D(0.5f, 1.0f));
		W->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		W->SetHiddenInGame(true);
		return W;
	};
	Prompt = MakeNote(TEXT("Prompt"));
	Prompt->SetRelativeLocation(FVector(30.0f, 0.0f, 190.0f));
	LockedNote = MakeNote(TEXT("LockedNote"));
	LockedNote->SetUsingAbsoluteLocation(true);
}

void AHollowPowerLever::BeginPlay()
{
	Super::BeginPlay();
	Prompt->InitWidget();
	if (UHollowPromptWidget* W = Cast<UHollowPromptWidget>(Prompt->GetUserWidgetObject()))
	{
		W->Label = FText::FromString(TEXT("CUT POWER"));
	}
	LockedNote->InitWidget();
	if (UHollowPromptWidget* W = Cast<UHollowPromptWidget>(LockedNote->GetUserWidgetObject()))
	{
		W->Key = FText::FromString(TEXT("!"));
		W->Label = FText::FromString(TEXT("LOCKED - THE POWER IS ON"));
	}

	PlaceShutter();

	Lights.Reset();
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		if (It->ActorHasTag(PowerTag) && !Cast<AHollowHunter>(*It))
		{
			TArray<ULightComponent*> Ls;
			It->GetComponents<ULightComponent>(Ls);
			for (ULightComponent* L : Ls)
			{
				Lights.Add({ L, L->Intensity });
			}
			TArray<UStaticMeshComponent*> Ms;
			It->GetComponents<UStaticMeshComponent>(Ms);
			for (UStaticMeshComponent* M : Ms)
			{
				if (It->ActorHasTag(TEXT("PowerHide")))
				{
					HideWhenOff.Add(M);
					continue;
				}
				for (int32 i = 0; i < M->GetNumMaterials(); ++i)
				{
					UMaterialInterface* Mat = M->GetMaterial(i);
					if (!Mat)
					{
						continue;
					}
					if (GlassOn && Mat == GlassOn)
					{
						GlassSlots.Add({ M, i });
						continue;
					}
					for (const FName P : { FName(TEXT("Strength")), FName(TEXT("RimStrength")) })
					{
						float V = 0.0f;
						if (Mat->GetScalarParameterValue(FMaterialParameterInfo(P), V) && V > 0.0f)
						{
							UMaterialInstanceDynamic* MID = M->CreateAndSetMaterialInstanceDynamic(i);
							FPowerGlow G{ MID, P, V };
							FLinearColor C;
							if (Mat->GetVectorParameterValue(FMaterialParameterInfo(TEXT("Color")), C))
							{
								G.bColor = true;
								G.BaseColor = C;
							}
							Glows.Add(G);
							break;
						}
					}
				}
			}
		}
	}
}

void AHollowPowerLever::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	PlaceShutter();
}

void AHollowPowerLever::PlaceShutter()
{
	// the shutter: a thick roller door turned across the path
	ShutterMesh->SetWorldRotation(FRotator(0.0f, 90.0f, 0.0f));
	ShutterMesh->SetWorldScale3D(FVector(1.15f, 2.6f, 1.15f));
	ShutterMesh->SetWorldLocation(ShutterAt);
	ShutterBlock->SetBoxExtent(FVector(55.0f, 260.0f, 240.0f));
	ShutterBlock->SetWorldLocation(ShutterAt + FVector(0.0f, 0.0f, 240.0f));
	ShutterLamp->SetWorldLocation(ShutterAt + FVector(-90.0f, 0.0f, 480.0f));
	LockedNote->SetWorldLocation(ShutterAt + FVector(-140.0f, 0.0f, 230.0f));
}

bool AHollowPowerLever::CanUse(const ACharacter* Child) const
{
	if (!Child || bPulled || !Child->IsPlayerControlled() || !Child->GetCharacterMovement()->IsMovingOnGround())
	{
		return false;
	}
	const FVector Me = GetActorLocation() + FVector(30.0f, 0.0f, 0.0f);
	const FVector Him = Child->GetActorLocation();
	const float Feet = Him.Z - Child->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	return FMath::Abs(Him.X - Me.X) < UseRange && FMath::Abs(Feet - GetActorLocation().Z) < 60.0f;
}

void AHollowPowerLever::Interaction(AActor* Interactor)
{
	ACharacter* Child = Cast<ACharacter>(Interactor);
	if (!CanUse(Child))
	{
		return;
	}
	bPulled = true;
	SincePull = 0.0f;
	LeverMesh->SetRelativeRotation(FRotator(-55.0f, 0.0f, 0.0f));
	if (PullSound)
	{
		UGameplayStatics::PlaySoundAtLocation(this, PullSound, GetActorLocation(), 0.8f, 1.6f);
	}
	if (PowerDownSound)
	{
		UGameplayStatics::PlaySound2D(this, PowerDownSound, 0.9f, 0.45f);
	}
}

void AHollowPowerLever::ShowNote(UWidgetComponent* W, bool bWant, float& A, float DeltaSeconds, float Height)
{
	A = FMath::FInterpConstantTo(A, bWant ? 1.0f : 0.0f, DeltaSeconds, 5.0f);
	W->SetHiddenInGame(A <= 0.0f);
	if (A <= 0.0f)
	{
		return;
	}
	if (UUserWidget* U = W->GetUserWidgetObject())
	{
		U->SetRenderOpacity(A);
		U->SetRenderScale(FVector2D(0.85f + 0.15f * A));
	}
}

void AHollowPowerLever::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	PromptTime += DeltaSeconds;
	ACharacter* Child = UGameplayStatics::GetPlayerCharacter(this, 0);

	ShowNote(Prompt, CanUse(Child), PromptA, DeltaSeconds, 190.0f);
	Prompt->SetRelativeLocation(FVector(30.0f, 0.0f, 190.0f + 6.0f * FMath::Sin(PromptTime * 3.0f)));
	const bool bAtDoor = Child && !bPulled && FMath::Abs(Child->GetActorLocation().X - ShutterAt.X) < 260.0f
		&& FMath::Abs(Child->GetActorLocation().Z - ShutterAt.Z) < 200.0f;
	ShowNote(LockedNote, bAtDoor, NoteA, DeltaSeconds, 230.0f);
	if (bAtDoor && !bHintDone)
	{
		bHintDone = true;
		for (TActorIterator<AHollowHint> It(GetWorld()); It; ++It)
		{
			if (It->ActorHasTag(PowerTag))
			{
				It->TriggerX = -1.0e9f;      // shows on its next tick
			}
		}
	}

	if (!bPulled)
	{
		// the lock lamp pulses slowly
		ShutterLamp->SetIntensity(1400.0f + 600.0f * FMath::Sin(PromptTime * 2.0f));
		return;
	}
	SincePull += DeltaSeconds;

	// lights: flicker for a second, then die down to almost nothing
	float F = DarkFactor;
	if (SincePull < 1.1f)
	{
		F = (FMath::FRand() < 0.45f ? 1.0f : 0.15f) * (1.0f - SincePull / 1.1f) + DarkFactor;
	}
	for (FPowerLight& L : Lights)
	{
		if (L.Light.IsValid())
		{
			L.Light->SetIntensity(L.Base * F);
		}
	}
	const bool bOff = F < 0.5f;
	if (bOff != bGlassOff && GlassOff)
	{
		bGlassOff = bOff;
		for (auto& H : HideWhenOff)
		{
			if (H.IsValid())
			{
				H->SetVisibility(!bOff);
			}
		}
		for (auto& G : GlassSlots)
		{
			if (G.Key.IsValid())
			{
				G.Key->SetMaterial(G.Value, bOff ? GlassOff.Get() : GlassOn.Get());
			}
		}
	}
	for (FPowerGlow& G : Glows)
	{
		if (G.MID.IsValid())
		{
			G.MID->SetScalarParameterValue(G.Param, G.Base * FMath::Max(F, 0.04f));
			if (G.bColor)
			{
				G.MID->SetVectorParameterValue(TEXT("Color"), G.BaseColor * FMath::Max(F, 0.1f));
			}
		}
	}

	if (!bBotsWoken && SincePull > 0.9f)
	{
		bBotsWoken = true;
		for (TActorIterator<AHollowHunter> It(GetWorld()); It; ++It)
		{
			if (It->ActorHasTag(PowerTag))
			{
				It->Wake(ViewScale, BootTime);
			}
		}
	}

	// the shutter's lock fails and it rolls up
	const float Open = FMath::Clamp((SincePull - 1.3f) / 2.2f, 0.0f, 1.0f);
	if (Open > 0.0f && !bShutterSound && ShutterSound)
	{
		bShutterSound = true;
		UGameplayStatics::PlaySoundAtLocation(this, ShutterSound, ShutterAt + FVector(0, 0, 200), 1.0f, 0.7f);
	}
	const float E = Open * Open * (3.0f - 2.0f * Open);
	ShutterMesh->SetWorldLocation(ShutterAt + FVector(0.0f, 0.0f, ShutterOpenHeight * E));
	ShutterBlock->SetWorldLocation(ShutterAt + FVector(0.0f, 0.0f, 240.0f + ShutterOpenHeight * E));
	if (Open >= 1.0f && ShutterBlock->GetCollisionEnabled() != ECollisionEnabled::NoCollision)
	{
		ShutterBlock->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	}
	ShutterLamp->SetLightColor(Open >= 1.0f ? FLinearColor(0.2f, 1.0f, 0.35f) : FLinearColor(1.0f, 0.1f, 0.06f));
	ShutterLamp->SetIntensity(Open >= 1.0f ? 900.0f : (FMath::Fmod(SincePull, 0.4f) < 0.2f ? 2400.0f : 300.0f));
}
