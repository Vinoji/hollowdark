// Hollowlight - stealth (see header)

#include "HollowStealth.h"
#include "HollowPushBox.h"
#include "HollowBridgeWinch.h"
#include "Variant_SideScrolling/SideScrollingCharacter.h"
#include "Variant_SideScrolling/SideScrollingCameraManager.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/TextBlock.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Blueprint/WidgetTree.h"
#include "Components/Overlay.h"
#include "Components/OverlaySlot.h"
#include "HollowUI.h"
#include "Blueprint/WidgetBlueprintLibrary.h"
#include "Components/Image.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Camera/PlayerCameraManager.h"
#include "Animation/AnimSequence.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"
#include "Engine/World.h"
#include "EngineUtils.h"

// ================================================================ hide spots

AHollowHideSpot::AHollowHideSpot()
{
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
}

bool AHollowHideSpot::IsInside(const ACharacter* Child)
{
	if (!Child || !Child->GetWorld())
	{
		return false;
	}
	const FVector Him = Child->GetActorLocation();
	for (TActorIterator<AHollowHideSpot> It(Child->GetWorld()); It; ++It)
	{
		const FVector Me = It->GetActorLocation();
		if (FMath::Abs(Him.X - Me.X) < It->HalfWidth && FMath::Abs(Him.Z - Me.Z) < 250.0f)
		{
			return true;
		}
	}
	return false;
}

bool AHollowHideSpot::IsHidden(const ACharacter* Child)
{
	if (!Child || !Child->GetCharacterMovement()->IsMovingOnGround())
	{
		return false;
	}
	const ASideScrollingCharacter* Kid = Cast<ASideScrollingCharacter>(Child);
	const bool bLow = (Kid && Kid->IsSneaking()) || Child->GetVelocity().Size2D() < 30.0f;
	return bLow && IsInside(Child);
}

// ================================================================ checkpoints

AHollowCheckpoint::AHollowCheckpoint()
{
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickInterval = 0.1f;
}

void AHollowCheckpoint::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (NoteState == 2 || !bShowNote)
	{
		return;
	}
	ACharacter* Child = UGameplayStatics::GetPlayerCharacter(this, 0);
	APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
	if (!Child || !PC)
	{
		return;
	}
	const bool bPast = Child->GetActorLocation().X > GetActorLocation().X;
	if (NoteState == 0)
	{
		NoteState = bPast ? 2 : 1;      // ones already behind him at the start say nothing
		return;
	}
	if (bPast && Child->InputEnabled())
	{
		NoteState = 2;
		if (UHollowHintWidget* W = CreateWidget<UHollowHintWidget>(PC, UHollowHintWidget::StaticClass()))
		{
			W->Message = NSLOCTEXT("Hollowlight", "Checkpoint", "Checkpoint");
			W->ShowTime = 2.6f;
			W->Anchor = FVector2D(0.5f, 0.13f);
			W->FontSize = 22;
			W->bBold = true;
			W->Spacing = 260;
			W->AddToViewport(49);
		}
	}
}

void AHollowCheckpoint::RespawnChild(ACharacter* Child, const FVector& Fallback, float FadeInTime)
{
	UWorld* World = Child->GetWorld();
	const float X = Child->GetActorLocation().X;
	FVector Where = Fallback;
	float Best = -1e9f;
	for (TActorIterator<AHollowCheckpoint> It(World); It; ++It)
	{
		const float CX = It->GetActorLocation().X;
		if (CX <= X + 50.0f && CX > Best)
		{
			Best = CX;
			Where = It->GetActorLocation();
		}
	}
	UGameplayStatics::SetGlobalTimeDilation(Child, 1.0f);
	if (ASideScrollingCharacter* Kid = Cast<ASideScrollingCharacter>(Child))
	{
		Kid->SetCaught(false, false);
	}
	Child->TeleportTo(Where, FRotator::ZeroRotator);
	Child->GetCharacterMovement()->StopMovementImmediately();
	for (TActorIterator<AHollowHunter> It(World); It; ++It)
	{
		It->ResetHunter();
	}
	if (APlayerController* PC = Cast<APlayerController>(Child->GetController()))
	{
		Child->EnableInput(PC);
		if (PC->PlayerCameraManager)
		{
			PC->PlayerCameraManager->StartCameraFade(1.0f, 0.0f, FadeInTime, FLinearColor::Black, false, false);
		}
	}
}

// ================================================================ the hunter

AHollowHunter::AHollowHunter()
{
	PrimaryActorTick.bCanEverTick = true;

	UCapsuleComponent* Capsule = GetCapsuleComponent();
	Capsule->InitCapsuleSize(38.0f, 104.0f);
	// the child slips past him (they are on slightly different lanes of the path); catching is done by distance
	Capsule->SetCollisionResponseToChannel(ECC_Pawn, ECR_Overlap);

	GetMesh()->SetRelativeLocation(FVector(0.0f, 0.0f, -104.0f));
	GetMesh()->SetRelativeRotation(FRotator(0.0f, -90.0f, 0.0f));
	GetMesh()->SetRelativeScale3D(FVector(1.08f));
	GetMesh()->SetCollisionEnabled(ECollisionEnabled::NoCollision);

	UCharacterMovementComponent* Move = GetCharacterMovement();
	Move->bOrientRotationToMovement = false;
	Move->MaxWalkSpeed = PatrolSpeed;
	Move->BrakingDecelerationWalking = 1400.0f;
	Move->bConstrainToPlane = true;
	Move->SetPlaneConstraintNormal(FVector(0.0f, 1.0f, 0.0f));
	bUseControllerRotationYaw = false;

	Lamp = CreateDefaultSubobject<USpotLightComponent>(TEXT("Lamp"));
	Lamp->SetupAttachment(GetCapsuleComponent());
	Lamp->SetRelativeLocation(FVector(22.0f, 0.0f, 78.0f));
	Lamp->SetRelativeRotation(FRotator(-11.0f, 0.0f, 0.0f));
	Lamp->SetIntensity(9000.0f);
	Lamp->SetAttenuationRadius(1500.0f);
	Lamp->SetOuterConeAngle(17.0f);
	Lamp->SetInnerConeAngle(6.0f);
	Lamp->SetVolumetricScatteringIntensity(9.0f);
	Lamp->SetCastShadows(true);
	Lamp->SetLightColor(CalmColor);

	Glow = CreateDefaultSubobject<UPointLightComponent>(TEXT("Glow"));
	Glow->SetupAttachment(GetCapsuleComponent());
	Glow->SetRelativeLocation(FVector(30.0f, 0.0f, 80.0f));
	Glow->SetIntensity(6.0f);
	Glow->SetAttenuationRadius(160.0f);
	Glow->SetCastShadows(false);
	Glow->SetLightColor(CalmColor);

	Eyes = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Eyes"));
	Eyes->SetupAttachment(GetMesh(), TEXT("head"));
	Eyes->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Eyes->SetCastShadow(false);
}

bool AHollowHunter::AnyChasing(const UObject* WorldContext)
{
	UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	if (!World)
	{
		return false;
	}
	for (TActorIterator<AHollowHunter> It(World); It; ++It)
	{
		if (It->State == EHunterState::Chase)
		{
			return true;
		}
	}
	return false;
}

void AHollowHunter::BeginPlay()
{
	Super::BeginPlay();
	EyeMIDs.Reset();
	const TArray<FName> Slots = GetMesh()->GetMaterialSlotNames();
	for (int32 i = 0; i < GetMesh()->GetNumMaterials(); ++i)
	{
		const bool bEye = Slots.IsValidIndex(i) && Slots[i].ToString().Contains(TEXT("Glow"));
		if (bEye && EyeMaterial)
		{
			UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(EyeMaterial, this);
			MID->SetScalarParameterValue(TEXT("Strength"), EyeStrength);
			MID->SetVectorParameterValue(TEXT("Color"), CalmColor);
			GetMesh()->SetMaterial(i, MID);
			EyeMIDs.Add(MID);
		}
		else if (BodyMaterial)
		{
			GetMesh()->SetMaterial(i, BodyMaterial);
		}
	}
	if (Eyes && Eyes->GetStaticMesh())
	{
		const TArray<FName> EyeSlots = Eyes->GetMaterialSlotNames();
		for (int32 i = 0; i < Eyes->GetNumMaterials(); ++i)
		{
			if (EyeMaterial && EyeSlots.IsValidIndex(i) && EyeSlots[i].ToString().Contains(TEXT("Glow")))
			{
				UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(EyeMaterial, this);
				MID->SetScalarParameterValue(TEXT("Strength"), EyeStrength);
				MID->SetVectorParameterValue(TEXT("Color"), CalmColor);
				Eyes->SetMaterial(i, MID);
				EyeMIDs.Add(MID);
			}
			else if (BodyMaterial)
			{
				Eyes->SetMaterial(i, BodyMaterial);
			}
		}
	}
	OutfitComps.Reset();
	for (const FKidPart& P : OutfitParts)
	{
		if (!P.Mesh)
		{
			continue;
		}
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
		C->SetStaticMesh(P.Mesh);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetupAttachment(GetMesh(), P.Socket);
		C->SetRelativeTransform(P.Offset);
		C->RegisterComponent();
		const TArray<FName> PartSlots = C->GetMaterialSlotNames();
		for (int32 i = 0; i < C->GetNumMaterials(); ++i)
		{
			if (EyeMaterial && PartSlots.IsValidIndex(i) && PartSlots[i].ToString().Contains(TEXT("Glow")))
			{
				UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(EyeMaterial, this);
				MID->SetScalarParameterValue(TEXT("Strength"), EyeStrength);
				MID->SetVectorParameterValue(TEXT("Color"), CalmColor);
				C->SetMaterial(i, MID);
				EyeMIDs.Add(MID);
			}
			else if (BodyMaterial)
			{
				C->SetMaterial(i, BodyMaterial);
			}
		}
		OutfitComps.Add(C);
	}
	// the catch: find the grab anim's twins by name (A_X_Grab -> A_X_Carry, A_X_Bite -> A_X_Pounce)
	auto Twin = [this](const TCHAR* From, const TCHAR* To) -> UAnimSequence*
	{
		if (!GrabAnim)
		{
			return nullptr;
		}
		const FString Path = GrabAnim->GetPathName();
		if (!Path.Contains(From))
		{
			return nullptr;
		}
		return LoadObject<UAnimSequence>(nullptr, *Path.Replace(From, To), nullptr, LOAD_NoWarn | LOAD_Quiet);
	};
	if (!CarryAnim)
	{
		CarryAnim = Twin(TEXT("_Grab"), TEXT("_Carry"));
	}
	if (!PounceAnim)
	{
		PounceAnim = Twin(TEXT("_Bite"), TEXT("_Pounce"));
	}
	StartLocation = GetActorLocation();
	ResetHunter();
}

void AHollowHunter::ResetHunter()
{
	if (!StartLocation.IsZero())
	{
		SetActorLocation(StartLocation, false, nullptr, ETeleportType::TeleportPhysics);
	}
	GetCharacterMovement()->StopMovementImmediately();
	State = EHunterState::Patrol;
	Suspicion = 0.0f;
	LostTimer = 0.0f;
	Timer = 0.0f;
	bFadedOut = false;
	// face along the route, toward the far end from where he starts
	PatrolDir = (GetActorLocation().X - PatrolMinX > PatrolMaxX - GetActorLocation().X) ? -1.0f : 1.0f;
	SetFacing(PatrolDir);
	if (PatrolMinX >= PatrolMaxX - 1.0f)
	{
		SetFacing(GetActorRotation().Yaw > 90.0f || GetActorRotation().Yaw < -90.0f ? -1.0f : 1.0f);
		PatrolDir = Facing;
	}
	SetActorRotation(FRotator(0.0f, Facing > 0.0f ? 0.0f : 180.0f, 0.0f));
	bAmbushWaiting = AmbushX > 0.0f;
	WakeTimer = 0.0f;
	if (bAmbushWaiting)
	{
		CurrentAnim = nullptr;   // back to sleep on the next tick
	}
	Lamp->SetVisibility(!bAmbushWaiting && !bDormant);
	Glow->SetVisibility(!bAmbushWaiting && !bDormant);
}

void AHollowHunter::Wake(float ViewScale, float BootTime)
{
	if (!bDormant)
	{
		return;
	}
	bDormant = false;
	ViewDistance *= ViewScale;
	Lamp->SetVisibility(true);
	Glow->SetVisibility(true);
	WakeTimer = BootTime;      // stands still while he boots up
}

bool AHollowHunter::CanSee(const ACharacter* Child) const
{
	const FVector Me = GetActorLocation();
	const FVector Him = Child->GetActorLocation();
	const float Dx = Him.X - Me.X;
	const float Dist = FMath::Abs(Dx);
	if (Dist > ViewDistance || FMath::Abs(Him.Z - Me.Z) > 260.0f)
	{
		return false;
	}
	// right next to him he notices the child even behind his back - unless the child is sneaking
	const ASideScrollingCharacter* Kid = Cast<ASideScrollingCharacter>(Child);
	if (bHound && Kid && Kid->IsWading())
	{
		return false;                       // a hound loses the scent in the water
	}
	const float BehindRange = bHound ? ScentRange : 70.0f;
	if (Dx * Facing < -40.0f && (Dist > BehindRange || (Kid && Kid->IsSneaking())))
	{
		return false;
	}
	if (!bHound && AHollowHideSpot::IsHidden(Child) && !(State == EHunterState::Chase && Dist < CloseSight))
	{
		return false;
	}
	FCollisionQueryParams Params(SCENE_QUERY_STAT(HollowHunter), true, this);
	Params.AddIgnoredActor(Child);
	FHitResult Hit;
	const FVector Eye = Lamp->GetComponentLocation();
	return !GetWorld()->LineTraceSingleByChannel(Hit, Eye, Him + FVector(0.0f, 0.0f, 20.0f), ECC_Visibility, Params);
}

bool AHollowHunter::CanHear(const ACharacter* Child, float& OutX) const
{
	const FVector Me = GetActorLocation();
	const ASideScrollingCharacter* Kid = Cast<ASideScrollingCharacter>(Child);
	const float Speed = Child->GetVelocity().Size2D();
	const bool bSneak = Kid && Kid->IsSneaking();
	const float Dist = FVector::Dist(Me, Child->GetActorLocation());
	const bool bWading = bHound && Kid && Kid->IsWading();
	if (!bSneak && !bWading && Speed > 60.0f)
	{
		const float Radius = (Speed > 300.0f || !Child->GetCharacterMovement()->IsMovingOnGround()) ? HearRun : HearWalk;
		if (Dist < Radius)
		{
			OutX = Child->GetActorLocation().X;
			return true;
		}
	}
	for (TActorIterator<AHollowPushBox> It(GetWorld()); It; ++It)
	{
		if (It->IsScraping() && FVector::Dist(Me, It->GetActorLocation()) < HearCrate)
		{
			OutX = It->GetActorLocation().X;
			return true;
		}
	}
	for (TActorIterator<AHollowBridgeWinch> It(GetWorld()); It; ++It)
	{
		if (It->IsCreaking() && FVector::Dist(Me, It->GetActorLocation()) < It->GetHearRange())
		{
			OutX = It->GetActorLocation().X;
			return true;
		}
	}
	return false;
}

void AHollowHunter::MoveToward(float X, float Speed)
{
	GetCharacterMovement()->MaxWalkSpeed = Speed;
	const float Dx = X - GetActorLocation().X;
	if (FMath::Abs(Dx) > 8.0f)
	{
		SetFacing(Dx);
		AddMovementInput(FVector(Facing, 0.0f, 0.0f), 1.0f);
	}
}

void AHollowHunter::Spotted()
{
	if (State != EHunterState::Chase && SpotSound)
	{
		UGameplayStatics::PlaySoundAtLocation(this, SpotSound, GetActorLocation());
	}
	State = EHunterState::Chase;
	Suspicion = 1.0f;
	LostTimer = 0.0f;
}

void AHollowHunter::Fade(const ACharacter* Child, float From, float To, float Time) const
{
	if (const APlayerController* PC = Cast<APlayerController>(Child->GetController()))
	{
		if (PC->PlayerCameraManager)
		{
			PC->PlayerCameraManager->StartCameraFade(From, To, Time, FLinearColor::Black, false, To > 0.5f);
		}
	}
}

void AHollowHunter::Respawn(ACharacter* Child)
{
	if (ASideScrollingCharacter* Kid = Cast<ASideScrollingCharacter>(Child))
	{
		Kid->SetCaught(false, false);
	}
	AHollowCheckpoint::RespawnChild(Child, RespawnLocation);   // also resets every hunter, this one included
}

void AHollowHunter::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	ACharacter* Child = UGameplayStatics::GetPlayerCharacter(this, 0);
	if (!Child)
	{
		return;
	}
	const float MyX = GetActorLocation().X;
	const float HisX = Child->GetActorLocation().X;

	if (bDormant)
	{
		GetCharacterMovement()->StopMovementImmediately();
		for (UMaterialInstanceDynamic* MID : EyeMIDs)
		{
			if (MID)
			{
				MID->SetScalarParameterValue(TEXT("Strength"), 0.0f);
			}
		}
		UpdateAnim(DeltaSeconds);
		return;
	}

	if (bAmbushWaiting)
	{
		if (HisX > AmbushX)
		{
			bAmbushWaiting = false;
			Lamp->SetVisibility(true);
			Glow->SetVisibility(true);
			LastSeenX = HisX;
			Spotted();
			if (WakeAnim || SleepAnim)
			{
				// get up first (the child's head start), then the chase
				WakeTimer = WakeTime;
				GetCharacterMovement()->StopMovementImmediately();
				if (WakeAnim)
				{
					CurrentAnim = WakeAnim;
					GetMesh()->PlayAnimation(WakeAnim, false);
					GetMesh()->SetPlayRate(WakeAnim->GetPlayLength() / FMath::Max(WakeTime, 0.1f));
				}
			}
		}
		else
		{
			if (SleepAnim && CurrentAnim != SleepAnim)
			{
				CurrentAnim = SleepAnim;
				GetMesh()->PlayAnimation(SleepAnim, true);
				GetMesh()->SetPlayRate(1.0f);
			}
			if (!SleepAnim)
			{
				UpdateAnim(DeltaSeconds);
			}
			return;
		}
	}
	if (WakeTimer > 0.0f)
	{
		WakeTimer -= DeltaSeconds;
		GetCharacterMovement()->StopMovementImmediately();
		return;
	}

	const bool bSees = State != EHunterState::Caught && CanSee(Child);
	float NoiseX = 0.0f;
	const bool bHears = State != EHunterState::Caught && State != EHunterState::Chase && CanHear(Child, NoiseX);

	// suspicion: faster the closer he is, and while he is already searching
	if (State != EHunterState::Chase && State != EHunterState::Caught)
	{
		if (bSees)
		{
			const float Close = 1.0f - FMath::Clamp(FMath::Abs(HisX - MyX) / ViewDistance, 0.0f, 1.0f);
			const float Boost = (State == EHunterState::Search || State == EHunterState::Alert) ? 1.6f : 1.0f;
			Suspicion += SuspicionRise * (1.0f + 2.0f * Close) * Boost * DeltaSeconds;
			if (Suspicion >= 1.0f)
			{
				LastSeenX = HisX;
				Spotted();
			}
		}
		else
		{
			Suspicion = FMath::Max(0.0f, Suspicion - SuspicionFall * DeltaSeconds);
		}
	}

	switch (State)
	{
	case EHunterState::Patrol:
		if (bHears)
		{
			State = EHunterState::Alert;
			SetFacing(NoiseX - MyX);
			LastSeenX = NoiseX;
			Timer = 2.5f;
			break;
		}
		if (PatrolMinX >= PatrolMaxX - 1.0f)
		{
			// a guard: stands at his post, turns around now and then
			MoveToward(PatrolMinX, PatrolSpeed);
			Timer += DeltaSeconds;
			if (Timer > PauseTime)
			{
				Timer = 0.0f;
				SetFacing(-Facing);
			}
			break;
		}
		{
			const float Goal = PatrolDir > 0.0f ? PatrolMaxX : PatrolMinX;
			MoveToward(Goal, PatrolSpeed);
			if (FMath::Abs(Goal - MyX) < 15.0f)
			{
				State = EHunterState::Pause;
				Timer = PauseTime;
			}
		}
		break;

	case EHunterState::Pause:
		Timer -= DeltaSeconds;
		// looks back over his shoulder halfway through
		if (Timer < PauseTime * 0.5f && Timer + DeltaSeconds >= PauseTime * 0.5f)
		{
			SetFacing(-Facing);
		}
		if (bHears)
		{
			State = EHunterState::Alert;
			SetFacing(NoiseX - MyX);
			LastSeenX = NoiseX;
			Timer = 2.5f;
		}
		else if (Timer <= 0.0f)
		{
			PatrolDir = -PatrolDir;
			State = EHunterState::Patrol;
		}
		break;

	case EHunterState::Alert:
		// heard something: turns and steps toward it
		Timer -= DeltaSeconds;
		if (bHears)
		{
			LastSeenX = NoiseX;
			Timer = FMath::Max(Timer, 1.5f);
		}
		if (FMath::Abs(LastSeenX - MyX) > 150.0f)
		{
			MoveToward(FMath::Clamp(LastSeenX, ChaseMinX, ChaseMaxX), SearchSpeed * 0.7f);
		}
		else
		{
			SetFacing(LastSeenX - MyX);
		}
		if (Timer <= 0.0f)
		{
			State = EHunterState::Search;
			Timer = 3.0f;
			SearchTurns = 0.0f;
		}
		break;

	case EHunterState::Chase:
		if (bSees)
		{
			LastSeenX = HisX;
			LostTimer = 0.0f;
		}
		else
		{
			LostTimer += DeltaSeconds;
		}
		MoveToward(FMath::Clamp(LastSeenX, ChaseMinX, ChaseMaxX), ChaseSpeed);
		if (bSees && FMath::Abs(HisX - MyX) < CatchDistance && FMath::Abs(Child->GetActorLocation().Z - GetActorLocation().Z) < 160.0f)
		{
			State = EHunterState::Caught;
			Timer = CatchTime;
			CaughtTime = 0.0f;
			bFadedOut = false;
			CatchStart = Child->GetActorLocation();
			CatchFacing = Facing;
			GrabPhase = FMath::Clamp((PounceAnim ? PounceAnim->GetPlayLength() * 0.75f : 0.0f)
				+ (GrabAnim && GrabPoseTime < 0.0f ? GrabAnim->GetPlayLength() : 0.6f), 0.5f, 1.6f);
			if (CatchSlowMo > 0.0f && CatchSlowMo < 1.0f)
			{
				UGameplayStatics::SetGlobalTimeDilation(this, CatchSlowMo);
				SlowMoEnd = GetWorld()->GetRealTimeSeconds() + 0.4;
			}
			UHollowHintWidget::ShowCaught(this);
			GetCharacterMovement()->StopMovementImmediately();
			if (ASideScrollingCharacter* Kid = Cast<ASideScrollingCharacter>(Child))
			{
				Kid->SetCaught(true, bGrabKnocksDown);
			}
			if (CatchSound)
			{
				UGameplayStatics::PlaySound2D(this, CatchSound);
			}
			Child->GetCharacterMovement()->StopMovementImmediately();
			if (APlayerController* PC = Cast<APlayerController>(Child->GetController()))
			{
				Child->DisableInput(PC);
			}
		}
		else if (LostTimer > LoseTime || HisX > ChaseMaxX + 150.0f || HisX < ChaseMinX - 150.0f)
		{
			State = EHunterState::Search;
			Timer = 3.5f;
			SearchTurns = 0.0f;
		}
		break;

	case EHunterState::Search:
		// goes to where he last saw / heard the child and looks both ways, then back to his round
		if (FMath::Abs(FMath::Clamp(LastSeenX, ChaseMinX, ChaseMaxX) - MyX) > 20.0f && Timer > 3.0f - SMALL_NUMBER)
		{
			MoveToward(FMath::Clamp(LastSeenX, ChaseMinX, ChaseMaxX), SearchSpeed);
			// stuck against something: look around from here
			LostTimer = GetVelocity().Size2D() < 5.0f ? LostTimer + DeltaSeconds : 0.0f;
			if (LostTimer > 1.0f)
			{
				Timer = 2.99f;
			}
			if (FMath::Abs(FMath::Clamp(LastSeenX, ChaseMinX, ChaseMaxX) - MyX) <= 20.0f)
			{
				Timer = 2.99f;
			}
		}
		else
		{
			Timer -= DeltaSeconds;
			SearchTurns += DeltaSeconds;
			if (SearchTurns > 1.1f)
			{
				SearchTurns = 0.0f;
				SetFacing(-Facing);
			}
			if (bHears)
			{
				LastSeenX = NoiseX;
				Timer = 3.5f;
			}
			if (Timer <= 0.0f)
			{
				State = EHunterState::Patrol;
				PatrolDir = (MyX - PatrolMinX > PatrolMaxX - MyX) ? -1.0f : 1.0f;
			}
		}
		break;

	case EHunterState::Caught:
		Timer -= DeltaSeconds;
		CaughtTime += DeltaSeconds;
		UpdateCatch(Child, DeltaSeconds);
		if (!bFadedOut && Timer < 0.4f)
		{
			bFadedOut = true;
			Fade(Child, 0.0f, 1.0f, 0.4f);
		}
		if (Timer <= 0.0f)
		{
			Respawn(Child);
			return;
		}
		break;
	}

	// turn smoothly to the facing side
	const float WantYaw = Facing > 0.0f ? 0.0f : 180.0f;
	SetActorRotation(FMath::RInterpTo(GetActorRotation(), FRotator(0.0f, WantYaw, 0.0f), DeltaSeconds, 9.0f));

	// lamp: warm when calm, red as he grows suspicious
	const float Red = (State == EHunterState::Chase || State == EHunterState::Caught) ? 1.0f : Suspicion * 0.8f;
	Lamp->SetLightColor(FLinearColor::LerpUsingHSV(CalmColor, AlarmColor, Red));
	Glow->SetLightColor(FLinearColor::LerpUsingHSV(CalmColor, AlarmColor, Red));
	for (UMaterialInstanceDynamic* MID : EyeMIDs)
	{
		if (MID)
		{
			MID->SetVectorParameterValue(TEXT("Color"), FLinearColor::LerpUsingHSV(CalmColor, AlarmColor, Red));
			MID->SetScalarParameterValue(TEXT("Strength"), bAmbushWaiting ? 0.0f : EyeStrength);
		}
	}
	// sweeps the beam a little while searching
	const float Sweep = (State == EHunterState::Search || State == EHunterState::Alert) ? 6.0f * FMath::Sin(GetWorld()->GetTimeSeconds() * 2.2f) : 0.0f;
	LampPitch = -11.0f + Sweep;
	Lamp->SetRelativeRotation(FRotator(LampPitch, 0.0f, 0.0f));

	// a hound is long: on a slope the body tilts with the ground (applied in UpdateAnim with the lean) so the front / back legs stand on it instead of
	// hanging in the air (the upright hunter stays upright)
	if (bHound)
	{
		float Want = 0.0f;
		const FVector Fw = FVector(GetActorForwardVector().X, GetActorForwardVector().Y, 0.0f).GetSafeNormal();
		const FVector C = GetActorLocation();
		FCollisionQueryParams SQ(SCENE_QUERY_STAT(HoundSlope), false, this);
		SQ.AddIgnoredActor(Child);
		FHitResult Hf, Hb;
		const float Reach = 55.0f;                                    // about half his body length
		const bool bF = GetWorld()->LineTraceSingleByChannel(Hf, C + Fw * Reach, C + Fw * Reach - FVector(0, 0, 400), ECC_Visibility, SQ);
		const bool bB = GetWorld()->LineTraceSingleByChannel(Hb, C - Fw * Reach, C - Fw * Reach - FVector(0, 0, 400), ECC_Visibility, SQ);
		if (bF && bB)
		{
			Want = FMath::RadiansToDegrees(FMath::Atan2(Hf.ImpactPoint.Z - Hb.ImpactPoint.Z, 2.0f * Reach));
			Want = FMath::Clamp(Want, -35.0f, 35.0f);
		}
		SlopePitch = FMath::FInterpTo(SlopePitch, Want, DeltaSeconds, 8.0f);
	}

	UpdateAnim(DeltaSeconds);
}

void AHollowHunter::UpdateVoice(float DeltaSeconds)
{
	VoiceTimer -= DeltaSeconds;
	if (VoiceTimer > 0.0f)
	{
		return;
	}
	VoiceTimer = 0.3f;
	const bool bChase = State == EHunterState::Chase;
	const bool bCalm = (State == EHunterState::Patrol || State == EHunterState::Pause) && !bAmbushWaiting;
	const TArray<TObjectPtr<USoundBase>>& Set = bChase ? ChaseSounds : IdleSounds;
	if ((!bChase && !bCalm) || Set.Num() == 0)
	{
		return;
	}
	VoiceTimer = (bChase ? ChaseSoundInterval : IdleSoundInterval) * FMath::FRandRange(0.7f, 1.4f);
	float Near = 1.0f;
	if (const APawn* Child = UGameplayStatics::GetPlayerPawn(this, 0))
	{
		const float Dist = FVector::Dist(Child->GetActorLocation(), GetActorLocation());
		const float Far = StepHearFar * (bChase ? 1.5f : 0.8f);
		Near = FMath::Clamp(1.0f - (Dist - StepHearNear) / FMath::Max(Far - StepHearNear, 1.0f), 0.0f, 1.0f);
	}
	USoundBase* S = Set[FMath::RandRange(0, Set.Num() - 1)];
	if (S && Near > 0.02f)
	{
		UGameplayStatics::PlaySoundAtLocation(this, S, GetActorLocation(), (bChase ? 1.0f : 0.55f) * Near * Near,
			FMath::FRandRange(0.92f, 1.08f));
	}
}

FVector AHollowHunter::GripPoint() const
{
	const USkeletalMeshComponent* M = GetMesh();
	auto Has = [M](const TCHAR* B) { return M->GetBoneIndex(FName(B)) != INDEX_NONE; };
	auto At = [M](const TCHAR* B) { return M->GetBoneLocation(FName(B)); };
	const FVector Fwd(CatchFacing, 0.0f, 0.0f);
	if (bGrabKnocksDown && Has(TEXT("head")))
	{
		return At(TEXT("head")) + Fwd * 30.0f - FVector(0.0f, 0.0f, 6.0f);     // the jaws
	}
	if (Has(TEXT("hand_r")))
	{
		return At(TEXT("hand_r"));
	}
	if (Has(TEXT("lowerarm_r")) && Has(TEXT("upperarm_r")))
	{
		// robots have no hand bones: the hand is about one forearm-length past the elbow
		const FVector E = At(TEXT("lowerarm_r"));
		return E + (E - At(TEXT("upperarm_r")));
	}
	return GetActorLocation() + Fwd * GrabReach + FVector(0.0f, 0.0f, GrabLift);
}

void AHollowHunter::UpdateCatch(ACharacter* Child, float DeltaSeconds)
{
	UWorld* World = GetWorld();
	if (SlowMoEnd > 0.0 && World->GetRealTimeSeconds() > SlowMoEnd)
	{
		UGameplayStatics::SetGlobalTimeDilation(this, 1.0f);
		SlowMoEnd = 0.0;
	}
	const float Half = Child->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const float Ground = GetActorLocation().Z - GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FVector Grip = GripPoint();
	// the child faces him (also when he turns round to carry him off)
	const float Toward = GetActorLocation().X - Child->GetActorLocation().X;
	if (FMath::Abs(Toward) > 5.0f)
	{
		Child->SetActorRotation(FMath::RInterpTo(Child->GetActorRotation(), FRotator(0.0f, Toward > 0.0f ? 0.0f : 180.0f, 0.0f), DeltaSeconds, 10.0f));
	}
	// where the child's grabbed hand(s) are, relative to his capsule (his own animation puts them there)
	const USkeletalMeshComponent* Body = Child->GetMesh();
	const FVector HandR = Body->GetBoneLocation(TEXT("hand_r")), HandL = Body->GetBoneLocation(TEXT("hand_l"));
	const FVector Held = (bGrabKnocksDown ? HandR : (HandR + HandL) * 0.5f) - Child->GetActorLocation();
	FVector Want;
	float A;
	if (bGrabKnocksDown)
	{
		// the dog knocks him flat on his back (feet toward it) and stands over him, biting at his arm and dragging him
		A = FMath::SmoothStep(0.05f, 0.4f, CaughtTime);
		// the real ground under him (not where he was: he may have been in the air)
		const FVector Here = Child->GetActorLocation();
		float Floor = CatchStart.Z - Half;
		FHitResult Hit;
		FCollisionQueryParams Q(SCENE_QUERY_STAT(DogCatchFloor), false, this);
		Q.AddIgnoredActor(Child);
		if (World->LineTraceSingleByChannel(Hit, FVector(Here.X, Here.Y, Here.Z + 40.0f), FVector(Here.X, Here.Y, Here.Z - 600.0f), ECC_Visibility, Q))
		{
			Floor = Hit.ImpactPoint.Z;
		}
		float LieZ = Floor + 13.0f;                                             // his back on the ground
		if (const ASideScrollingCharacter* Kid = Cast<ASideScrollingCharacter>(Child))
		{
			LieZ = FMath::Max(LieZ, Kid->GetWaterSurfaceZ() + 10.0f);           // in the water: lying in the shallows, his back under
		}
		FRotator Down = Child->GetActorRotation();
		Down.Pitch = 86.0f * A;                                                 // knocked flat on his back
		Child->SetActorRotation(Down);
		Want = FVector(Grip.X - Held.X, FMath::Lerp(CatchStart.Y, Grip.Y, 0.4f), LieZ);
		if (CaughtTime > GrabPhase)
		{
			// tugging backwards, in jerks
			const float Tug = 0.6f + 0.4f * FMath::Sin(CaughtTime * 9.0f);
			AddActorWorldOffset(FVector(-CatchFacing * 55.0f * Tug * DeltaSeconds, 0.0f, 0.0f));
		}
	}
	else
	{
		// lifted by the collar: his neck in the hunter's hand, held out at arm's length, feet dangling and kicking (the
		// kicks are in the child's animation). Just in front of the hand (toward the camera) so the hand reads on him.
		A = FMath::SmoothStep(0.1f, FMath::Max(0.35f, GrabPhase * 0.7f), CaughtTime);
		const FName NeckBone = Body->GetBoneIndex(TEXT("neck_01")) != INDEX_NONE ? FName(TEXT("neck_01")) : FName(TEXT("spine_05"));
		const FVector Collar = Body->GetBoneIndex(NeckBone) != INDEX_NONE ? Body->GetBoneLocation(NeckBone) - Child->GetActorLocation() : Held;
		Want = FVector(Grip.X - Collar.X + CatchFacing * 6.0f, FMath::Max(Grip.Y + 14.0f, GetActorLocation().Y + 42.0f), FMath::Max(Grip.Z - Collar.Z - 4.0f, Ground + Half + 12.0f));
		// then he carries him away, back the way he came
		if (CaughtTime >= GrabPhase && CarryAwaySpeed > 0.0f && CarryAnim)
		{
			MoveToward(GetActorLocation().X - CatchFacing * 1000.0f, CarryAwaySpeed);
		}
	}
	const FVector Now = FMath::Lerp(CatchStart, Want, A);
	Child->SetActorLocation(Now, false, nullptr, ETeleportType::TeleportPhysics);
	const FVector Mid = (Now + GetActorLocation()) * 0.5f;
	ASideScrollingCameraManager::SetFocus(this, true, FVector(Mid.X, CatchStart.Y, Mid.Z));
}

void AHollowHunter::UpdateAnim(float DeltaSeconds)
{
	UpdateVoice(DeltaSeconds);
	UpdateBody(DeltaSeconds);
	if (State == EHunterState::Caught && GrabAnim)
	{
		// dogs: pounce, then the bite (looped); others: the grab once, then the carry (looped) or the held grab pose
		const float PounceLen = PounceAnim ? PounceAnim->GetPlayLength() * 0.75f : 0.0f;
		UAnimSequence* Want = GrabAnim;
		bool bLoop = bGrabKnocksDown;
		if (PounceAnim && CaughtTime < PounceLen)
		{
			Want = PounceAnim;
			bLoop = false;
		}
		else if (!bGrabKnocksDown && CarryAnim && CaughtTime >= GrabPhase)
		{
			Want = CarryAnim;
			bLoop = true;
		}
		if (CurrentAnim != Want)
		{
			CurrentAnim = Want;
			GetMesh()->PlayAnimation(Want, bLoop);
			if (Want == GrabAnim && GrabPoseTime >= 0.0f)
			{
				GetMesh()->SetPosition(GrabPoseTime, false);
				GetMesh()->SetPlayRate(0.0f);
			}
			else
			{
				GetMesh()->SetPlayRate(1.0f);
			}
		}
		if (Want == CarryAnim)
		{
			const float Scale = GetMesh()->GetRelativeScale3D().X;
			GetMesh()->SetPlayRate(FMath::Clamp(GetVelocity().Size2D() / (WalkAnimSpeed * Scale), 0.5f, 1.4f));
		}
		return;
	}
	const float Speed = GetVelocity().Size2D();
	const float Scale = GetMesh()->GetRelativeScale3D().X;
	UAnimSequence* Want = IdleAnim;
	float Rate = 1.0f;
	if (Speed > 260.0f && RunAnim)
	{
		Want = RunAnim;
		Rate = Speed / (RunAnimSpeed * Scale);
	}
	else if (Speed > 15.0f && WalkAnim)
	{
		Want = WalkAnim;
		Rate = Speed / (WalkAnimSpeed * Scale);
	}
	if (Want && Want != CurrentAnim)
	{
		CurrentAnim = Want;
		GetMesh()->PlayAnimation(Want, true);
	}
	if (CurrentAnim)
	{
		GetMesh()->SetPlayRate(FMath::Clamp(Rate, 0.4f, 1.8f));
	}

	// heavy footsteps
	if (Speed > 40.0f && StepSounds.Num() > 0 && GetCharacterMovement()->IsMovingOnGround())
	{
		StepTimer -= DeltaSeconds;
		if (StepTimer <= 0.0f)
		{
			StepTimer = Speed > 260.0f ? 0.34f : 0.62f;
			// his steps fade with distance from the child: near = loud, past ~20 m = silent
			// (the step sounds have no attenuation of their own, so far hunters used to splash at full volume)
			float Near = 1.0f;
			if (const APawn* Child = UGameplayStatics::GetPlayerPawn(this, 0))
			{
				const float Dist = FVector::Dist(Child->GetActorLocation(), GetActorLocation());
				Near = FMath::Clamp(1.0f - (Dist - StepHearNear) / FMath::Max(StepHearFar - StepHearNear, 1.0f), 0.0f, 1.0f);
			}
			USoundBase* Step = StepSounds[StepIndex++ % StepSounds.Num()];
			if (Step && Near > 0.02f)
			{
				UGameplayStatics::PlaySoundAtLocation(this, Step, GetActorLocation() - FVector(0, 0, 100),
					(Speed > 260.0f ? 1.0f : 0.75f) * Near * Near, StepPitch * FMath::FRandRange(0.94f, 1.06f));
			}
		}
	}
	else
	{
		StepTimer = 0.1f;
	}
}

// ================================================================ hints

TSharedRef<SWidget> UHollowHintWidget::RebuildWidget()
{
	if (WidgetTree && !WidgetTree->RootWidget)
	{
		UCanvasPanel* Root = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass());
		WidgetTree->RootWidget = Root;
		// a soft red glow behind the serif text (same look as the title menu)
		UOverlay* Over = WidgetTree->ConstructWidget<UOverlay>(UOverlay::StaticClass());
		UOverlaySlot* GlowSlot = Over->AddChildToOverlay(HollowUI::NewImage(WidgetTree, TEXT("/Game/UI/T_HintGlow.T_HintGlow"), FVector2D(512.0f, 128.0f)));
		GlowSlot->SetHorizontalAlignment(HAlign_Fill);
		GlowSlot->SetVerticalAlignment(VAlign_Fill);
		Text = WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass());
		Text->SetText(Message);
		Text->SetJustification(ETextJustify::Center);
		Text->SetColorAndOpacity(FSlateColor(Color));
		Text->SetFont(HollowUI::Serif(FontSize, bBold, Spacing));
		HollowUI::RedEdge(Text);
		UOverlaySlot* TextSlot = Over->AddChildToOverlay(Text);
		TextSlot->SetHorizontalAlignment(HAlign_Center);
		TextSlot->SetVerticalAlignment(VAlign_Center);
		TextSlot->SetPadding(FMargin(90.0f, 26.0f));
		Over->SetRenderOpacity(0.0f);
		UCanvasPanelSlot* S = Root->AddChildToCanvas(Over);
		S->SetAnchors(FAnchors(Anchor.X, Anchor.Y));
		S->SetAlignment(FVector2D(0.5f, 0.5f));
		S->SetAutoSize(true);
	}
	return Super::RebuildWidget();
}

void UHollowHintWidget::ShowCaught(UObject* WorldContext)
{
	APlayerController* PC = UGameplayStatics::GetPlayerController(WorldContext, 0);
	if (!PC)
	{
		return;
	}
	TArray<UUserWidget*> Old;
	UWidgetBlueprintLibrary::GetAllWidgetsOfClass(WorldContext, Old, UHollowHintWidget::StaticClass(), true);
	for (UUserWidget* O : Old)
	{
		O->RemoveFromParent();          // nothing else on screen while he is caught
	}
	if (UHollowHintWidget* W = CreateWidget<UHollowHintWidget>(PC, UHollowHintWidget::StaticClass()))
	{
		W->Message = NSLOCTEXT("Hollowlight", "Caught", "Caught");
		W->ShowTime = 2.2f;
		W->Anchor = FVector2D(0.5f, 0.42f);
		W->FontSize = 46;
		W->bBold = true;
		W->Spacing = 320;
		W->Color = FLinearColor(1.0f, 0.2f, 0.16f);
		W->FadeIn = 0.12f;
		W->ShowTime = 2.6f;
		W->AddToViewport(60);
	}
}

void UHollowHintWidget::NativeTick(const FGeometry& MyGeometry, float InDeltaTime)
{
	Super::NativeTick(MyGeometry, InDeltaTime);
	Age += InDeltaTime;
	const float In = FMath::Clamp(Age / FMath::Max(FadeIn, 0.01f), 0.0f, 1.0f);
	const float Out = FMath::Clamp((ShowTime - Age) / 1.0f, 0.0f, 1.0f);
	if (Text && Text->GetParent())
	{
		Text->GetParent()->SetRenderOpacity(In * Out);
	}
	if (Age > ShowTime)
	{
		RemoveFromParent();
	}
}

AHollowHint::AHollowHint()
{
	PrimaryActorTick.bCanEverTick = true;
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
}

void AHollowHint::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (bShown)
	{
		return;
	}
	ACharacter* Child = UGameplayStatics::GetPlayerCharacter(this, 0);
	APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
	if (Child && PC && Child->GetActorLocation().X > TriggerX && Child->InputEnabled())
	{
		bShown = true;
		if (UHollowHintWidget* W = CreateWidget<UHollowHintWidget>(PC, UHollowHintWidget::StaticClass()))
		{
			// a new hint replaces one still on screen (they sit in the same place)
			TArray<UUserWidget*> Old;
			UWidgetBlueprintLibrary::GetAllWidgetsOfClass(this, Old, UHollowHintWidget::StaticClass(), true);
			for (UUserWidget* O : Old)
			{
				if (Cast<UHollowHintWidget>(O)->Anchor.Y > 0.5f)
				{
					O->RemoveFromParent();
				}
			}
			W->Message = Message;
			W->ShowTime = ShowTime;
			W->AddToViewport(50);
		}
	}
}

void AHollowHunter::UpdateBody(float DeltaSeconds)
{
	USkeletalMeshComponent* M = GetMesh();
	if (!M)
	{
		return;
	}
	const float Dt = FMath::Clamp(DeltaSeconds, 0.001f, 0.05f);
	const float T = GetWorld()->GetTimeSeconds();
	const float Fwd = FVector::DotProduct(GetVelocity(), GetActorForwardVector());
	BodyAccel = FMath::FInterpTo(BodyAccel, (Fwd - BodyLastFwd) / Dt, Dt, 8.0f);
	BodyLastFwd = Fwd;
	const bool bFree = State != EHunterState::Caught && !bDormant && GetCharacterMovement()->IsMovingOnGround();
	float Target = 0.0f, WantRoll = 0.0f, WantLook = 0.0f;
	if (bFree)
	{
		// lean into the walk / chase, more while speeding up, back while braking
		Target = LeanAtRun * FMath::Clamp(Fwd / FMath::Max(RunAnimSpeed, 1.0f), -0.3f, 1.0f)
			+ LeanFromAccel * FMath::Clamp(BodyAccel / 1200.0f, -0.6f, 1.0f);
		// breathing sway while standing
		const float Still = 1.0f - FMath::Clamp(FMath::Abs(Fwd) / 60.0f, 0.0f, 1.0f);
		Target += Still * 1.2f * FMath::Sin(T * 1.6f);
		// bank into a turn (the yaw is still swinging round to the new side)
		const float WantYaw = Facing > 0.0f ? 0.0f : 180.0f;
		const float YawLeft = FMath::FindDeltaAngleDegrees(GetActorRotation().Yaw, WantYaw);
		WantRoll = FMath::Clamp(YawLeft * 0.08f, -8.0f, 8.0f);
		// searching: the body turns to look around
		if (State == EHunterState::Search || State == EHunterState::Alert)
		{
			WantLook = SearchLook * FMath::Sin(T * 1.1f) * FMath::Sin(T * 0.43f + 0.8f);
		}
	}
	BodyLeanVel += (Target - BodyLean) * 70.0f * Dt;
	BodyLeanVel *= FMath::Exp(-9.0f * Dt);
	BodyLean += BodyLeanVel * Dt;
	BodyRoll = FMath::FInterpTo(BodyRoll, WantRoll, Dt, 6.0f);
	BodyLook = FMath::FInterpTo(BodyLook, WantLook, Dt, 2.5f);
	// in the actor frame about the feet (the mesh origin): negative pitch tips the top forward
	if (!bBodyInit)
	{
		bBodyInit = true;
		LampRest = Lamp->GetRelativeLocation();
		GlowRest = Glow->GetRelativeLocation();
		MeshPivot = M->GetRelativeLocation();
		MeshRest = M->GetRelativeRotation().Quaternion();
	}
	// walking past the child (hiding, standing still): the body steps round him on the far side of the street instead
	// of walking through him - only the look moves, the capsule and the route stay where they are
	float WantSide = 0.0f;
	if (bHound && bFree && State != EHunterState::Chase)
	{
		if (const ACharacter* Child = UGameplayStatics::GetPlayerCharacter(this, 0))
		{
			const FVector D = Child->GetActorLocation() - GetActorLocation();
			if (FMath::Abs(D.Y) < 220.0f)
			{
				const float K = FMath::Clamp((FMath::Abs(D.X) - 220.0f) / 200.0f, 0.0f, 1.0f);
				WantSide = 160.0f * (1.0f - K * K * (3.0f - 2.0f * K));
			}
		}
	}
	BodySide = FMath::FInterpTo(BodySide, WantSide, Dt, 4.0f);
	const FVector Side = GetActorTransform().InverseTransformVectorNoScale(FVector(0.0f, -BodySide, 0.0f));
	const FQuat Q(FRotator(SlopePitch - BodyLean, BodyLook, BodyRoll));       // + the ground's slope (hounds)
	M->SetRelativeRotation((Q * MeshRest).Rotator());
	M->SetRelativeLocation(MeshPivot + Side);
	// the lamp and glow sit on his head: move them with the body so the light stays on his eyes
	Lamp->SetRelativeLocation(MeshPivot + Side + Q.RotateVector(LampRest - MeshPivot));
	Lamp->SetRelativeRotation((Q * FQuat(FRotator(LampPitch, 0.0f, 0.0f))).Rotator());
	Glow->SetRelativeLocation(MeshPivot + Side + Q.RotateVector(GlowRest - MeshPivot));
}
