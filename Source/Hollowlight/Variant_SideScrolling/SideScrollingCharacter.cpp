// Copyright Epic Games, Inc. All Rights Reserved.


#include "SideScrollingCharacter.h"
#include "Engine/SkeletalMesh.h"
#include "Animation/Skeleton.h"
#include "AnimationRuntime.h"
#include "Components/PoseableMeshComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Components/CapsuleComponent.h"
#include "Camera/CameraComponent.h"
#include "Components/InputComponent.h"
#include "InputActionValue.h"
#include "EnhancedInputComponent.h"
#include "InputAction.h"
#include "Engine/World.h"
#include "SideScrollingInteractable.h"
#include "Kismet/KismetMathLibrary.h"
#include "TimerManager.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"
#include "Animation/AnimSequence.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"
#include "HollowStealth.h"
#include "HollowPushBox.h"
#include "Kismet/KismetMaterialLibrary.h"
#include "Materials/MaterialParameterCollection.h"
#include "EngineUtils.h"
#include "Components/PointLightComponent.h"

ASideScrollingCharacter::ASideScrollingCharacter()
{
	PrimaryActorTick.bCanEverTick = true;

	// create the camera component
	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	Camera->SetupAttachment(RootComponent);

	Camera->SetRelativeLocationAndRotation(FVector(0.0f, 300.0f, 0.0f), FRotator(0.0f, -90.0f, 0.0f));

	// configure the collision capsule
	GetCapsuleComponent()->SetCapsuleSize(35.0f, 90.0f);

	// configure the Pawn properties
	bUseControllerRotationYaw = false;

	// configure the character movement component
	GetCharacterMovement()->GravityScale = 1.75f;
	GetCharacterMovement()->MaxAcceleration = 1500.0f;
	GetCharacterMovement()->BrakingFrictionFactor = 1.0f;
	GetCharacterMovement()->bUseSeparateBrakingFriction = true;
	GetCharacterMovement()->Mass = 500.0f;

	GetCharacterMovement()->SetWalkableFloorAngle(75.0f);
	GetCharacterMovement()->MaxWalkSpeed = 500.0f;
	GetCharacterMovement()->MinAnalogWalkSpeed = 20.0f;
	GetCharacterMovement()->BrakingDecelerationWalking = 2000.0f;
	GetCharacterMovement()->bIgnoreBaseRotation = true;

	GetCharacterMovement()->PerchRadiusThreshold = 15.0f;
	GetCharacterMovement()->LedgeCheckThreshold = 6.0f;

	GetCharacterMovement()->JumpZVelocity = 750.0f;
	GetCharacterMovement()->AirControl = 1.0f;

	GetCharacterMovement()->RotationRate = FRotator(0.0f, 750.0f, 0.0f);
	GetCharacterMovement()->bOrientRotationToMovement = true;

	GetCharacterMovement()->SetPlaneConstraintNormal(FVector(0.0f, 1.0f, 0.0f));
	GetCharacterMovement()->bConstrainToPlane = true;

	// enable double jump and coyote time
	JumpMaxCount = 3;
}

void ASideScrollingCharacter::BeginPlay()
{
	Super::BeginPlay();
	if (!WorldParams)
	{
		WorldParams = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/Forest/Materials/MPC_Hollow.MPC_Hollow"));
	}

	ApplyKidLook();
}

void ASideScrollingCharacter::ApplyKidLook()
{
	USkeletalMeshComponent* Body = GetMesh();
	if (!Body || (!HeadMesh && !BodyMaterial))
	{
		return;
	}

	// smaller capsule; keep the feet where they were so the child doesn't pop into the air or the floor
	const float OldHalfHeight = GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight();
	const FVector MeshLocation = Body->GetRelativeLocation();
	GetCapsuleComponent()->SetCapsuleSize(KidCapsuleRadius, KidCapsuleHalfHeight);
	AddActorWorldOffset(FVector(0.0f, 0.0f, KidCapsuleHalfHeight - OldHalfHeight));

	// body: shrunk mannequin, feet on the bottom of the new capsule, all black
	Body->SetRelativeScale3D(FVector(KidScale));
	Body->SetRelativeLocation(FVector(MeshLocation.X, MeshLocation.Y, MeshLocation.Z + OldHalfHeight - KidCapsuleHalfHeight));
	if (OutfitMesh)
	{
		// the boy's own child-proportioned mesh (same skeleton): it keeps its own materials
		UseKidRetargeting(OutfitMesh->GetSkeleton());
		Body->SetSkeletalMeshAsset(OutfitMesh);
	}
	else if (BodyMaterial)
	{
		for (int32 Slot = 0; Slot < Body->GetNumMaterials(); ++Slot)
		{
			Body->SetMaterial(Slot, BodyMaterial);
		}
	}

	auto MakePart = [this, Body](UStaticMesh* PartMesh, FName Socket, const FTransform& Offset, const TCHAR* Name) -> UStaticMeshComponent*
	{
		if (!PartMesh)
		{
			return nullptr;
		}
		UStaticMeshComponent* Part = NewObject<UStaticMeshComponent>(this, Name);
		Part->SetStaticMesh(PartMesh);
		Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Part->SetGenerateOverlapEvents(false);
		Part->SetupAttachment(Body, Socket);
		Part->RegisterComponent();
		Part->SetRelativeTransform(Offset);
		return Part;
	};
	HeadComp = MakePart(HeadMesh, HeadSocket, HeadOffset, TEXT("KidHead"));
	if (HeadComp && EyesNormal)
	{
		EyesComp = NewObject<UStaticMeshComponent>(this, TEXT("KidEyes"));
		EyesComp->SetStaticMesh(EyesNormal);
		EyesComp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		EyesComp->SetGenerateOverlapEvents(false);
		EyesComp->SetCastShadow(false);
		EyesComp->SetupAttachment(HeadComp);
		EyesComp->RegisterComponent();
		EyesComp->SetRelativeTransform(FTransform::Identity);
		if (EyesMaterial)
		{
			EyesComp->SetMaterial(0, EyesMaterial);
		}
		EyesMID = EyesComp->CreateDynamicMaterialInstance(0);
		if (EyesMID)
		{
			float S = 0.0f;
			EyeStrength0 = EyesMID->GetScalarParameterValue(FHashedMaterialParameterInfo(TEXT("Strength")), S) ? S : -1.0f;
		}
		BlinkWait = FMath::FRandRange(2.0f, 4.5f);
	}
	BaseMeshRotation = Body->GetRelativeRotation();
	ScarfChains.Reset();
	bScarfInit = false;
	if (ScarfRigMesh)
	{
		ScarfRig = NewObject<UPoseableMeshComponent>(this, TEXT("KidScarfRig"));
		ScarfRig->SetSkinnedAssetAndUpdate(ScarfRigMesh);
		ScarfRig->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		ScarfRig->SetGenerateOverlapEvents(false);
		ScarfRig->SetupAttachment(Body, ScarfSocket);
		ScarfRig->RegisterComponent();
		ScarfRig->SetRelativeTransform(ScarfOffset);
		ScarfRig->SetCastShadow(true);
		const FReferenceSkeleton& RefSkel = ScarfRigMesh->GetRefSkeleton();
		for (const TCHAR Tail : {TEXT('a'), TEXT('b')})
		{
			FScarfChain Chain;
			for (int32 i = 0; i < 32; ++i)
			{
				const FName Bone(*FString::Printf(TEXT("tail_%c_%d"), Tail, i));
				const int32 Index = RefSkel.FindBoneIndex(Bone);
				if (Index == INDEX_NONE)
				{
					break;
				}
				Chain.Bones.Add(Bone);
				Chain.Ref.Add(FAnimationRuntime::GetComponentSpaceTransformRefPose(RefSkel, Index));
			}
			if (Chain.Bones.Num() >= 2)
			{
				Chain.Pos.SetNum(Chain.Bones.Num());
				Chain.Prev.SetNum(Chain.Bones.Num());
				Chain.Len.SetNum(Chain.Bones.Num());
				ScarfChains.Add(MoveTemp(Chain));
			}
		}
	}
	else
	{
		ScarfComp = MakePart(ScarfMesh, ScarfSocket, ScarfOffset, TEXT("KidScarf"));
	}
	ExtraComps.Reset();
	for (int32 i = 0; i < ExtraParts.Num(); ++i)
	{
		const FKidPart& P = ExtraParts[i];
		if (UStaticMeshComponent* C = MakePart(P.Mesh, P.Socket, P.Offset, *FString::Printf(TEXT("KidPart%d"), i)))
		{
			C->SetCastShadow(true);
			ExtraComps.Add(C);
		}
	}
}

void ASideScrollingCharacter::UseKidRetargeting(USkeleton* Skeleton)
{
	if (!Skeleton)
	{
		return;
	}
	const FReferenceSkeleton& Ref = Skeleton->GetReferenceSkeleton();
	const int32 Pelvis = Ref.FindBoneIndex(TEXT("pelvis"));
	if (Pelvis == INDEX_NONE)
	{
		return;
	}
	if (Skeleton->GetBoneTranslationRetargetingMode(Pelvis) == EBoneTranslationRetargetingMode::AnimationScaled)
	{
		return;   // already set up
	}
	Skeleton->SetBoneTranslationRetargetingMode(Pelvis, EBoneTranslationRetargetingMode::Skeleton, true);
	Skeleton->SetBoneTranslationRetargetingMode(Pelvis, EBoneTranslationRetargetingMode::AnimationScaled, false);
}

void ASideScrollingCharacter::EndPlay(EEndPlayReason::Type EndPlayReason)
{
	Super::EndPlay(EndPlayReason);

	// clear the wall jump timer
	GetWorld()->GetTimerManager().ClearTimer(WallJumpTimer);
}

void ASideScrollingCharacter::SetupPlayerInputComponent(class UInputComponent* PlayerInputComponent)
{
	Super::SetupPlayerInputComponent(PlayerInputComponent);

	// Set up action bindings
	if (UEnhancedInputComponent* EnhancedInputComponent = Cast<UEnhancedInputComponent>(PlayerInputComponent))
	{
		// Jumping
		EnhancedInputComponent->BindAction(JumpAction, ETriggerEvent::Started, this, &ASideScrollingCharacter::DoJumpStart);
		EnhancedInputComponent->BindAction(JumpAction, ETriggerEvent::Completed, this, &ASideScrollingCharacter::DoJumpEnd);

		// Interacting
		EnhancedInputComponent->BindAction(InteractAction, ETriggerEvent::Triggered, this, &ASideScrollingCharacter::DoInteract);
		EnhancedInputComponent->BindAction(InteractAction, ETriggerEvent::Started, this, &ASideScrollingCharacter::GrabPressed);
		EnhancedInputComponent->BindAction(InteractAction, ETriggerEvent::Completed, this, &ASideScrollingCharacter::GrabReleased);
		EnhancedInputComponent->BindAction(InteractAction, ETriggerEvent::Canceled, this, &ASideScrollingCharacter::GrabReleased);

		// Moving
		EnhancedInputComponent->BindAction(MoveAction, ETriggerEvent::Triggered, this, &ASideScrollingCharacter::Move);

		// Dropping from platform
		EnhancedInputComponent->BindAction(DropAction, ETriggerEvent::Triggered, this, &ASideScrollingCharacter::Drop);
		EnhancedInputComponent->BindAction(DropAction, ETriggerEvent::Completed, this, &ASideScrollingCharacter::DropReleased);

	}
}

void ASideScrollingCharacter::NotifyHit(class UPrimitiveComponent* MyComp, AActor* Other, class UPrimitiveComponent* OtherComp, bool bSelfMoved, FVector HitLocation, FVector HitNormal, FVector NormalImpulse, const FHitResult& Hit)
{
	Super::NotifyHit(MyComp, Other, OtherComp, bSelfMoved, HitLocation, HitNormal, NormalImpulse, Hit);

	// only apply push impulse if we're falling
	if (!GetCharacterMovement()->IsFalling())
	{
		return;
	}

	// ensure the colliding component is valid
	if (OtherComp)
	{
		// ensure the component is movable and simulating physics
		if (OtherComp->Mobility == EComponentMobility::Movable && OtherComp->IsSimulatingPhysics())
		{
			const FVector PushDir = FVector(ActionValueY > 0.0f ? 1.0f : -1.0f, 0.0f, 0.0f);

			// push the component away
			OtherComp->AddImpulse(PushDir * JumpPushImpulse, NAME_None, true);
		}
	}
}

void ASideScrollingCharacter::Landed(const FHitResult& Hit)
{
	// reset the double jump
	bHasDoubleJumped = false;

	// landing in the water: a big splash and a double ring
	if (bWaterEffects && IsInWater())
	{
		const FVector At(GetActorLocation().X, GetActorLocation().Y, WaterSurfaceZ + 0.5f);
		SpawnWaterFx(true, At, 1.6f);
		SpawnWaterFx(false, At, 1.4f);
		SpawnWaterFx(false, At, 0.8f);
		RippleTimer = RippleIntervalMoving;
		if (WadeStepSounds.Num() > 0)
		{
			// a heavier version of the real splash, both feet at once
			PlayStep(WadeStepSounds[0], 1.0f, WaterLandPitch);
			PlayStep(WadeStepSounds.Last(), 0.8f, WaterLandPitch * 0.9f);
		}
		else
		{
			PlayStep(WaterLandSound, 1.0f);
		}
	}
	else
	{
		PlayStep(LandThudSound, 0.9f);
	}
	LandStepTimer = LandStepInterval;
}

void ASideScrollingCharacter::PlayStep(USoundBase* Sound, float Volume, float Pitch) const
{
	if (Sound)
	{
		const FVector Feet = GetActorLocation() - FVector(0.0f, 0.0f, GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
		UGameplayStatics::PlaySoundAtLocation(this, Sound, Feet, Volume * (bSneaking ? 0.35f : 1.0f) * FMath::FRandRange(0.8f, 1.0f),
			Pitch * FMath::FRandRange(0.92f, 1.08f));
	}
}

USoundBase* ASideScrollingCharacter::NextWadeSound()
{
	if (WadeStepSounds.Num() > 0)
	{
		WadeStepIndex = (WadeStepIndex + 1) % WadeStepSounds.Num();
		return WadeStepSounds[WadeStepIndex];
	}
	return WadeStepSound;
}

void ASideScrollingCharacter::UpdateEyes(float DeltaTime)
{
	if (!EyesComp)
	{
		return;
	}
	// is any hunter onto him? (checked a few times a second, not every frame)
	EyeScanWait -= DeltaTime;
	if (EyeScanWait <= 0.0f)
	{
		EyeScanWait = 0.2f;
		bEyesAlert = false;
		for (TActorIterator<AHollowHunter> It(GetWorld()); It; ++It)
		{
			const EHunterState S = It->GetHunterState();
			if (S == EHunterState::Alert || S == EHunterState::Chase || S == EHunterState::Search || S == EHunterState::Caught)
			{
				bEyesAlert = true;
				break;
			}
		}
	}
	// blink: every 2-4.5 s for a tenth of a second, now and then a double blink; slower and rarer when scared
	if (BlinkLeft > 0.0f)
	{
		BlinkLeft -= DeltaTime;
	}
	else
	{
		BlinkWait -= DeltaTime;
		if (BlinkWait <= 0.0f)
		{
			BlinkLeft = 0.11f;
			BlinkWait = FMath::FRand() < 0.2f ? 0.18f : FMath::FRandRange(2.0f, 4.5f) * (bEyesAlert ? 1.6f : 1.0f);
		}
	}
	UStaticMesh* Want = EyesNormal;
	if (bCaught)
	{
		Want = EyesTired ? EyesTired.Get() : EyesNormal.Get();
		if (BlinkLeft > 0.0f && EyesClosed)
		{
			Want = EyesClosed;
		}
	}
	else if (BlinkLeft > 0.0f && EyesClosed)
	{
		Want = EyesClosed;
	}
	else if (bEyesAlert && EyesAngled)
	{
		Want = EyesAngled;
	}
	// hidden: the glow dims (eased), so the player can tell he is in cover
	const float GlowWant = IsHiddenFromEnemies() ? HiddenEyeGlow : 1.0f;
	EyeGlowK = FMath::FInterpTo(EyeGlowK, GlowWant, DeltaTime, 5.0f);
	if (EyesMID && EyeStrength0 > 0.0f)
	{
		EyesMID->SetScalarParameterValue(TEXT("Strength"), EyeStrength0 * EyeGlowK * EyeBoost);
	}
	if (EyesComp->GetStaticMesh() != Want)
	{
		EyesComp->SetStaticMesh(Want);
	}
}

void ASideScrollingCharacter::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	UpdateWaterSurface();
	UpdateWorldParams(DeltaTime);
	UpdateLean(DeltaTime);
	UpdateScarf(DeltaTime);
	UpdateEyes(DeltaTime);
	if (bCaught)
	{
		// held by a hunter: hanging from his wrist and kicking; dragged by a dog; frozen in a searchlight
		CaughtAge += DeltaTime;
		if (!StruggleAnim)
		{
			StruggleAnim = LoadObject<UAnimSequence>(nullptr, TEXT("/Game/Kid/Anims/A_Kid_Hung.A_Kid_Hung"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		}
		if (!DraggedAnim)
		{
			DraggedAnim = LoadObject<UAnimSequence>(nullptr, TEXT("/Game/Kid/Anims/A_Kid_Down.A_Kid_Down"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		}
		UAnimSequence* Anim = bCaughtInLight ? HideAnim.Get() : (bCaughtDown ? DraggedAnim.Get() : StruggleAnim.Get());
		if (!Anim)
		{
			Anim = bCaughtDown ? HideAnim.Get() : IdleAnim.Get();
		}
		if (Anim)
		{
			ApplyOverrideAnim(Anim, bCaughtInLight ? 1.6f : 1.0f, !bCaughtInLight);
		}
		return;
	}
	if (bClimbing)
	{
		UpdateClimb(DeltaTime);
	}
	else if (!TryStartClimb(DeltaTime))
	{
		UpdateSneak();
	}
	UpdateWaterFx(DeltaTime);

	// steps on dry ground
	const bool bWalkingOnLand = !IsInWater() && GetCharacterMovement()->IsMovingOnGround()
		&& FVector(GetVelocity().X, GetVelocity().Y, 0.0f).Size() > 40.0f;
	if (bWalkingOnLand)
	{
		LandStepTimer -= DeltaTime;
		if (LandStepTimer <= 0.0f)
		{
			LandStepTimer = LandStepInterval;
			PlayStep(LandStepSound, 0.7f);
		}
	}
	else
	{
		LandStepTimer = FMath::Min(LandStepTimer, 0.08f);
	}
}

void ASideScrollingCharacter::UpdateLean(float DeltaTime)
{
	USkeletalMeshComponent* Body = GetMesh();
	if (!Body || !OutfitMesh)
	{
		return;
	}
	const float Dt = FMath::Clamp(DeltaTime, 0.001f, 0.05f);
	const float Forward = FVector::DotProduct(GetVelocity(), GetActorForwardVector());
	const float MaxSpeed = FMath::Max(GetCharacterMovement()->MaxWalkSpeed, 1.0f);
	AccelSmoothed = FMath::FInterpTo(AccelSmoothed, (Forward - LastForwardSpeed) / Dt, Dt, 8.0f);
	LastForwardSpeed = Forward;
	float Target = 0.0f;
	if (GetCharacterMovement()->IsMovingOnGround() && !bCaught && !bClimbing)
	{
		// lean into the run, a little more while speeding up (anticipation), back while braking (settle)
		Target = LeanAtRun * FMath::Clamp(Forward / MaxSpeed, -0.3f, 1.0f)
			+ LeanFromAccel * FMath::Clamp(AccelSmoothed / 1500.0f, -0.35f, 1.0f);
	}
	LeanVel += (Target - Lean) * LeanSpring * Dt;
	LeanVel *= FMath::Exp(-LeanSpringDamping * Dt);
	Lean += LeanVel * Dt;
	// pitch about the feet (the mesh origin), in the actor's frame: negative pitch tips the top forward
	Body->SetRelativeRotation((FQuat(FRotator(-Lean, 0.0f, 0.0f)) * FQuat(BaseMeshRotation)).Rotator());
}

void ASideScrollingCharacter::UpdateScarf(float DeltaTime)
{
	if (!ScarfRig || ScarfChains.Num() == 0)
	{
		return;
	}
	const float Dt = FMath::Clamp(DeltaTime, 0.001f, 0.1f);
	ScarfTime += Dt;
	const FTransform CT = ScarfRig->GetComponentTransform();
	const FVector Facing = GetActorForwardVector();
	const float SpeedK = 0.08f + 0.92f * FMath::Clamp(GetVelocity().Size() / 380.0f, 0.0f, 1.0f);
	// breeze: a slow gust (two out-of-step waves) pushing the tails back from where he faces and a little up, with a
	// ripple running down the cloth; fades out as he runs (then the run flutter takes over)
	float Gust = 0.55f + 0.45f * FMath::Sin(ScarfTime * 0.9f) * FMath::Sin(ScarfTime * 0.37f + 1.1f);
	float Calm = 1.0f - 0.7f * FMath::Clamp(GetVelocity().Size() / 380.0f, 0.0f, 1.0f);
	// a level wind (chapter 3 gusts): the tails stream along the wind, harder in a gust, even while he runs
	const float Wind = FMath::Clamp(ExternalWind, 0.0f, 1.0f);
	const bool bLevelWind = ExternalWind >= 0.0f;
	FVector BlowDir = -Facing;
	if (bLevelWind)
	{
		// the tails always stream out BEHIND him (read best from the side camera, like the picture; pushed forward
		// they hid behind his body), a little stronger when the wind is at his back
		const float Tail = FVector::DotProduct(WindDir.GetSafeNormal2D(), -Facing);   // +1 wind from his front
		Gust = (0.7f + 2.9f * Wind) * (1.0f + 0.15f * Tail);
		Calm = FMath::Max(Calm, 0.4f + 0.45f * Wind);
		BlowDir = (-Facing + FVector(0.0f, 0.0f, 0.25f * Wind)).GetSafeNormal();
	}
	const float RippleRate = 4.2f + 3.0f * Wind;
	auto Breeze = [&](int32 i, int32 c) -> FVector
	{
		const float Ripple = FMath::Sin(ScarfTime * RippleRate - i * 0.8f + c * 1.7f);
		return (BlowDir * (0.8f + 0.2f * Ripple) + FVector(0.0f, 0.0f, 0.35f + 0.45f * Ripple)) * ScarfBreeze * Gust * Calm;
	};
	const float WindFlutter = 1.0f + 1.4f * Wind;     // hard gusts snap the cloth
	// head as a sphere the tails may not enter (skull centre is 15 cm above the head mesh origin)
	FVector HeadC = FVector::ZeroVector;
	float HeadR = 0.0f;
	if (HeadComp)
	{
		HeadC = HeadComp->GetComponentTransform().TransformPosition(FVector(0.0f, 0.0f, 15.0f));
		HeadR = 17.0f * HeadComp->GetComponentScale().X;
	}
	// body (the neck anchor minus a little forward lean) and the floor under him
	const bool bInWater = IsInWater();
	const float FeetZ = GetActorLocation().Z - GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const float BodyR = ScarfBodyRadius;
	const FVector SpineA = GetMesh()->GetSocketLocation(TEXT("pelvis"));
	const FVector SpineB = GetMesh()->GetSocketLocation(TEXT("spine_04"));
	for (int32 c = 0; c < ScarfChains.Num(); ++c)
	{
		FScarfChain& Ch = ScarfChains[c];
		const int32 N = Ch.Bones.Num();
		TArray<FVector, TInlineAllocator<16>> W;
		W.SetNum(N);
		for (int32 i = 0; i < N; ++i)
		{
			W[i] = CT.TransformPosition(Ch.Ref[i].GetLocation());
			Ch.Len[i] = i > 0 ? (W[i] - W[i - 1]).Size() : 0.0f;
		}
		const bool bReset = !bScarfInit || Ch.LastW.Num() != N || FVector::Dist(Ch.Pos[0], W[0]) > 150.0f;
		if (bReset)
		{
			for (int32 i = 0; i < N; ++i)
			{
				Ch.Pos[i] = Ch.Prev[i] = W[i];
			}
			Ch.LastW = TArray<FVector>(W.GetData(), N);
			ScarfLastSpineA = SpineA;
			ScarfLastSpineB = SpineB;
			ScarfLastHeadC = HeadC;
		}
		// cloth chain: gravity and air drag move it freely; only the part near the knot keeps some of its sewn shape,
		// so it hangs down when he stands or sneaks and trails / flutters when he runs. small fixed-size substeps keep it stable at low frame rates.
		const int32 Sub = FMath::Clamp(FMath::CeilToInt(Dt * 120.0f), 1, 12);   // ~120 Hz steps at any frame rate
		const float H = Dt / Sub;
		const float SubDamp = FMath::Pow(ScarfDamping, H * 60.0f);
		for (int32 s = 0; s < Sub; ++s)
		{
			// the neck, spine and head move smoothly through the substeps; jumping them a whole frame in the first
			// substep turned that motion into a huge velocity and flung the tails up (worst at low frame rates)
			const float Alpha = float(s + 1) / float(Sub);
			TArray<FVector, TInlineAllocator<16>> Ws;
			Ws.SetNum(N);
			for (int32 i = 0; i < N; ++i)
			{
				Ws[i] = FMath::Lerp(Ch.LastW[i], W[i], Alpha);
			}
			Ch.Pos[0] = Ch.Prev[0] = Ws[0];
			const FVector SA = FMath::Lerp(ScarfLastSpineA, SpineA, Alpha);
			const FVector SB = FMath::Lerp(ScarfLastSpineB, SpineB, Alpha);
			const FVector HC = FMath::Lerp(ScarfLastHeadC, HeadC, Alpha);
			for (int32 i = 1; i < N; ++i)
			{
				const float Along = float(i) / float(N - 1);
				const FVector Flutter = FVector(0.0f, FMath::Sin(ScarfTime * 13.0f + i * 0.9f + c * 2.1f),
					0.7f * FMath::Cos(ScarfTime * 9.0f + i * 1.3f + c)) * ScarfFlutter * FMath::Max(SpeedK, 0.45f * Wind) * WindFlutter * Along
					+ Breeze(i, c) * Along;
				// speed cap: nothing (a hitch, a teleport, a hard push) can fling the cloth
				const FVector Vel = ((Ch.Pos[i] - Ch.Prev[i]) * SubDamp).GetClampedToMaxSize(900.0f * H);
				Ch.Prev[i] = Ch.Pos[i];
				Ch.Pos[i] += Vel + (FVector(0.0f, 0.0f, -ScarfGravity) + Flutter) * H * H;
				// no shape pull at all: even holding only the first segment made a stiff stub sticking out of the
				// neck before the cloth bent down. The tails hang from the knot; the body / neck limits shape them.
				// side view: keep the cloth near his body line in depth (only that axis, so gravity still rules up/down);
				// free sideways swinging reads as the tails pointing up or sticking out from the gameplay camera
				const FVector Side = FVector::CrossProduct(FVector::UpVector, Facing).GetSafeNormal();
				const float Off = FVector::DotProduct(Ch.Pos[i] - Ws[i], Side);
				Ch.Pos[i] -= Side * Off * FMath::Min(1.0f, 8.0f * H);
				Ch.Prev[i] -= Side * FVector::DotProduct(Ch.Pos[i] - Ch.Prev[i], Side) * FMath::Min(1.0f, 6.0f * H);
			}
			for (int32 Iter = 0; Iter < 3; ++Iter)
			{
				for (int32 i = 1; i < N; ++i)
				{
					Ch.Pos[i] = Ch.Pos[i - 1] + (Ch.Pos[i] - Ch.Pos[i - 1]).GetSafeNormal() * Ch.Len[i];
					// near his face the tails stay behind the neck (never swing over his face when he stops or turns).
					// Only at head height - lower down the cloth may swing forward past his legs - and one-way:
					// so a tail that hits it falls instead of sliding up it.
					const float Ahead = FVector::DotProduct(Ch.Pos[i] - Ws[0], Facing) - 3.0f;
					if (Ahead > 0.0f && Ch.Pos[i].Z > Ws[0].Z - 8.0f)
					{
						Ch.Pos[i] -= Facing * Ahead;
						Ch.Prev[i].Z = FMath::Max(Ch.Prev[i].Z, Ch.Pos[i].Z);   // may fall down along it, never climb it
					}
					// ceiling: the tails never rise more than a little above the neck (a sudden stop otherwise whips
					// them over the top of his head); at the ceiling they can only fall
					const float Ceil = Ws[0].Z + 4.0f;
					if (Ch.Pos[i].Z > Ceil)
					{
						Ch.Pos[i].Z = Ceil;
						Ch.Prev[i].Z = FMath::Max(Ch.Prev[i].Z, Ch.Pos[i].Z);
					}
					if (HeadR > 0.0f)
					{
						const FVector D = Ch.Pos[i] - HC;
						if (D.SizeSquared() < HeadR * HeadR)
						{
							Ch.Pos[i] = HC + D.GetSafeNormal() * HeadR;
						}
					}
					// his back: a capsule along his real spine (pelvis -> upper chest), so the cloth lies on his back
					// whether he stands, runs or crouches (an upright cylinder fought the neck limit when he crouched)
					if (BodyR > 0.0f)
					{
						const FVector Q = FMath::ClosestPointOnSegment(Ch.Pos[i], SA, SB);
						FVector D = Ch.Pos[i] - Q;
						const float Dist = D.Size();
						if (Dist < BodyR)
						{
							D = Dist > 0.1f ? D / Dist : -Facing;
							const FVector Push = Q + D * BodyR - Ch.Pos[i];
							Ch.Pos[i] += Push;
							Ch.Prev[i] += Push * 0.5f;   // a soft contact: half the push becomes speed, not all of it
						}
					}
					if (bInWater)
					{
						// water: no hard wall (his neck can dip under it when wading) - the cloth floats up gently
						// and the water drags it, so the ends spread out on the surface behind him
						const float Surf = WaterSurfaceZ + 0.5f;
						if (Ch.Pos[i].Z < Surf)
						{
							const float Up = (Surf - Ch.Pos[i].Z) * 0.2f;
							Ch.Pos[i].Z += Up;
							Ch.Prev[i].Z += Up;
							Ch.Prev[i] = FMath::Lerp(Ch.Prev[i], Ch.Pos[i], 0.3f);
						}
					}
					else if (Ch.Pos[i].Z < FeetZ + 1.0f)
					{
						// the ground: lies on it, with friction
						Ch.Pos[i].Z = FeetZ + 1.0f;
						Ch.Prev[i].Z = Ch.Pos[i].Z;
						Ch.Prev[i].X = FMath::Lerp(Ch.Prev[i].X, Ch.Pos[i].X, 0.2f);
						Ch.Prev[i].Y = FMath::Lerp(Ch.Prev[i].Y, Ch.Pos[i].Y, 0.2f);
					}
				}
			}
		}
		Ch.LastW = W;
		// bones: each one sits on its point and turns from its rest direction to the direction of the next point
		for (int32 i = 0; i < N - 1; ++i)
		{
			const FVector RefDir = (W[i + 1] - W[i]).GetSafeNormal();
			const FVector NewDir = (Ch.Pos[i + 1] - Ch.Pos[i]).GetSafeNormal();
			const FQuat Rot = FQuat::FindBetweenNormals(RefDir, NewDir) * (CT.GetRotation() * Ch.Ref[i].GetRotation());
			ScarfRig->SetBoneTransformByName(Ch.Bones[i], FTransform(Rot, Ch.Pos[i], CT.GetScale3D()), EBoneSpaces::WorldSpace);
		}
	}
	ScarfLastSpineA = SpineA;
	ScarfLastSpineB = SpineB;
	ScarfLastHeadC = HeadC;
	bScarfInit = true;
}

bool ASideScrollingCharacter::IsInWater() const
{
	// standing on something tagged Dry (the rope bridge deck hangs below the swamp surface height): no wading
	const FFindFloorResult& Floor = GetCharacterMovement()->CurrentFloor;
	if (Floor.bBlockingHit && Floor.HitResult.GetActor() && Floor.HitResult.GetActor()->ActorHasTag(TEXT("Dry")))
	{
		return false;
	}
	const float FeetZ = GetActorLocation().Z - GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	return FeetZ < WaterSurfaceZ - 4.0f && FeetZ > WaterSurfaceZ - 250.0f;
}

void ASideScrollingCharacter::SpawnWaterFx(bool bSplash, const FVector& Where, float Size)
{
	UStaticMesh* FxMesh = bSplash ? SplashMesh.Get() : RippleMesh.Get();
	UMaterialInterface* FxMaterial = bSplash ? SplashMaterial.Get() : RippleMaterial.Get();
	if (!FxMesh || !FxMaterial)
	{
		return;
	}

	// reuse a finished effect of the same kind, else grow the pool (capped)
	FWaterFx* Fx = WaterFx.FindByPredicate([bSplash](const FWaterFx& F) { return !F.bActive && F.bSplash == bSplash; });
	if (!Fx)
	{
		if (WaterFx.Num() >= 32)
		{
			return;
		}
		FWaterFx& New = WaterFx.AddDefaulted_GetRef();
		New.bSplash = bSplash;
		New.Comp = NewObject<UStaticMeshComponent>(this);
		New.Comp->SetStaticMesh(FxMesh);
		New.Comp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		New.Comp->SetGenerateOverlapEvents(false);
		New.Comp->SetCastShadow(false);
		New.Comp->SetUsingAbsoluteLocation(true);
		New.Comp->SetUsingAbsoluteRotation(true);
		New.Comp->SetUsingAbsoluteScale(true);
		New.Comp->SetupAttachment(GetRootComponent());
		New.Comp->RegisterComponent();
		New.Mid = UMaterialInstanceDynamic::Create(FxMaterial, this);
		New.Comp->SetMaterial(0, New.Mid);
		Fx = &New;
	}
	Fx->bActive = true;
	Fx->Age = 0.0f;
	Fx->Size = Size;
	Fx->Life = bSplash ? 0.45f : 1.7f;
	Fx->Comp->SetWorldLocationAndRotation(Where, FRotator(0.0f, FMath::FRandRange(0.0f, 360.0f), 0.0f));
	Fx->Comp->SetVisibility(true);
}

void ASideScrollingCharacter::UpdateWaterFx(float DeltaTime)
{
	if (bWaterEffects && IsInWater() && GetCharacterMovement()->IsMovingOnGround())
	{
		RippleTimer -= DeltaTime;
		if (RippleTimer <= 0.0f)
		{
			const FVector Velocity2D(GetVelocity().X, GetVelocity().Y, 0.0f);
			const bool bMoving = Velocity2D.Size() > 40.0f;
			RippleTimer = bMoving ? RippleIntervalMoving : RippleIntervalIdle;
			const FVector At(GetActorLocation().X, GetActorLocation().Y, WaterSurfaceZ + 0.5f);
			const FVector Ahead = Velocity2D.GetSafeNormal() * 14.0f;
			SpawnWaterFx(false, At + Ahead, bMoving ? 1.0f : 0.7f);
			if (bMoving)
			{
				SpawnWaterFx(true, At + Ahead * 1.4f, FMath::FRandRange(0.7f, 1.0f));
				PlayStep(NextWadeSound(), 0.8f);
			}
		}
	}

	for (FWaterFx& Fx : WaterFx)
	{
		if (!Fx.bActive)
		{
			continue;
		}
		Fx.Age += DeltaTime;
		const float T = FMath::Clamp(Fx.Age / Fx.Life, 0.0f, 1.0f);
		if (T >= 1.0f)
		{
			Fx.bActive = false;
			Fx.Comp->SetVisibility(false);
			continue;
		}
		if (Fx.bSplash)
		{
			// pops up and falls back, spreading a little
			const float Up = FMath::Sin(T * PI);
			const float Wide = FMath::Lerp(0.6f, 1.25f, T) * Fx.Size;
			Fx.Comp->SetWorldScale3D(FVector(Wide, Wide, FMath::Max(0.05f, Up * Fx.Size)));
			Fx.Mid->SetScalarParameterValue(TEXT("Fade"), (1.0f - T));
		}
		else
		{
			// ring grows fast then slows, fading out (engine plane = 1 m)
			const float Ease = 1.0f - FMath::Square(1.0f - T);
			const float Scale = FMath::Lerp(0.25f, 1.9f, Ease) * Fx.Size;
			Fx.Comp->SetWorldScale3D(FVector(Scale, Scale, 1.0f));
			Fx.Mid->SetScalarParameterValue(TEXT("Fade"), FMath::Pow(1.0f - T, 1.6f));
		}
	}
}

void ASideScrollingCharacter::OnMovementModeChanged(EMovementMode PrevMovementMode, uint8 PreviousCustomMode /*= 0*/)
{
	Super::OnMovementModeChanged(PrevMovementMode, PreviousCustomMode);

	// are we falling?
	if (GetCharacterMovement()->MovementMode == EMovementMode::MOVE_Falling)
	{
		// save the game time when we started falling, so we can check it later for coyote time jumps
		LastFallTime = GetWorld()->GetTimeSeconds();
	}
}

void ASideScrollingCharacter::Move(const FInputActionValue& Value)
{
	FVector2D MoveVector = Value.Get<FVector2D>();

	// route the input
	DoMove(MoveVector.Y);
}

void ASideScrollingCharacter::Drop(const FInputActionValue& Value)
{
	// route the input
	DoDrop(Value.Get<float>());
}

void ASideScrollingCharacter::DropReleased(const FInputActionValue& Value)
{
	// reset the input
	DoDrop(0.0f);
}

void ASideScrollingCharacter::DoMove(float Forward)
{
	// is movement temporarily disabled after wall jumping, or climbing?
	if (!bHasWallJumped && !bClimbing)
	{
		// save the movement values
		ActionValueY = Forward;

		// figure out the movement direction
		const FVector MoveDir = FVector(1.0f, Forward > 0.0f ? 0.1f : -0.1f, 0.0f);

		// apply the movement input
		AddMovementInput(MoveDir, bSneaking ? Forward * SneakSpeedScale : Forward);
	}
}

void ASideScrollingCharacter::DoDrop(float Value)
{
	// save the movement value
	DropValue = Value;
}

void ASideScrollingCharacter::DoJumpStart()
{
	if (bClimbing)
	{
		return;
	}
	// handle advanced jump behaviors
	MultiJump();
}

void ASideScrollingCharacter::DoJumpEnd()
{
	StopJumping();
}

void ASideScrollingCharacter::DoInteract()
{
	// do a sphere trace to look for interactive objects
	FHitResult OutHit;

	const FVector Start = GetActorLocation();
	const FVector End = Start + FVector(100.0f, 0.0f, 0.0f);

	FCollisionShape ColSphere;
	ColSphere.SetSphere(InteractionRadius);

	FCollisionObjectQueryParams ObjectParams;
	ObjectParams.AddObjectTypesToQuery(ECC_Pawn);
	ObjectParams.AddObjectTypesToQuery(ECC_WorldDynamic);

	FCollisionQueryParams QueryParams;
	QueryParams.AddIgnoredActor(this);

	if (GetWorld()->SweepSingleByObjectType(OutHit, Start, End, FQuat::Identity, ObjectParams, ColSphere, QueryParams))
	{
		// have we hit an interactable?
		if (ISideScrollingInteractable* Interactable = Cast<ISideScrollingInteractable>(OutHit.GetActor()))
		{
			// interact
			Interactable->Interaction(this);
		}
	}
}

void ASideScrollingCharacter::MultiJump()
{
	// does the user want to drop to a lower platform?
	if (DropValue > 0.0f)
	{
		CheckForSoftCollision();
		return;
	}

	// reset the drop value
	DropValue = 0.0f;

	// if we're grounded, disregard advanced jump logic
	if (!GetCharacterMovement()->IsFalling())
	{
		Jump();
		return;
	}

	// Hollowlight: a small child - one jump only (a short grace after stepping off an edge), no double/wall jumps
	if (!bAllowAdvancedJumps)
	{
		if (GetWorld()->GetTimeSeconds() - LastFallTime < MaxCoyoteTime)
		{
			Jump();
		}
		return;
	}

	// if we have a horizontal input, try for wall jump first
	if (!bHasWallJumped && !FMath::IsNearlyZero(ActionValueY))
	{
		// trace ahead of the character for walls
		FHitResult OutHit;

		const FVector Start = GetActorLocation();
		const FVector End = Start + (FVector(ActionValueY > 0.0f ? 1.0f : -1.0f, 0.0f, 0.0f) * WallJumpTraceDistance);

		FCollisionQueryParams QueryParams;
		QueryParams.AddIgnoredActor(this);

		GetWorld()->LineTraceSingleByChannel(OutHit, Start, End, ECC_Visibility, QueryParams);

		if (OutHit.bBlockingHit)
		{
			// rotate to the bounce direction
			const FRotator BounceRot = UKismetMathLibrary::MakeRotFromX(OutHit.ImpactNormal);
			SetActorRotation(FRotator(0.0f, BounceRot.Yaw, 0.0f));

			// calculate the impulse vector
			FVector WallJumpImpulse = OutHit.ImpactNormal * WallJumpHorizontalImpulse;
			WallJumpImpulse.Z = GetCharacterMovement()->JumpZVelocity * WallJumpVerticalMultiplier;

			// launch the character away from the wall
			LaunchCharacter(WallJumpImpulse, true, true);

			// enable wall jump lockout for a bit
			bHasWallJumped = true;

			// schedule wall jump lockout reset
			GetWorld()->GetTimerManager().SetTimer(WallJumpTimer, this, &ASideScrollingCharacter::ResetWallJump, DelayBetweenWallJumps, false);

			return;
		}
	}



	// test for double jump only if we haven't already tested for wall jump
	if (!bHasWallJumped)
	{
		// are we still within coyote time frames?
		if (GetWorld()->GetTimeSeconds() - LastFallTime < MaxCoyoteTime)
		{
			UE_LOG(LogTemp, Warning, TEXT("Coyote Jump"));

			// use the built-in CMC functionality to do the jump
			Jump();

		// no coyote time jump
		} else {
		
			// The movement component handles double jump but we still need to manage the flag for animation
			if (!bHasDoubleJumped)
			{
				// raise the double jump flag
				bHasDoubleJumped = true;

				// let the CMC handle jump
				Jump();
			}
		}
	}
}

void ASideScrollingCharacter::CheckForSoftCollision()
{
	// reset the drop value
	DropValue = 0.0f;

	// trace down 
	FHitResult OutHit;

	const FVector Start = GetActorLocation();
	const FVector End = Start + (FVector::DownVector * SoftCollisionTraceDistance);

	FCollisionObjectQueryParams ObjectParams;
	ObjectParams.AddObjectTypesToQuery(SoftCollisionObjectType);

	FCollisionQueryParams QueryParams;
	QueryParams.AddIgnoredActor(this);

	GetWorld()->LineTraceSingleByObjectType(OutHit, Start, End, ObjectParams, QueryParams);

	// did we hit a soft floor?
	if (OutHit.GetActor())
	{
		// drop through the floor
		SetSoftCollision(true);
	}
}

void ASideScrollingCharacter::ResetWallJump()
{
	// reset the wall jump flag
	bHasWallJumped = false;
}

void ASideScrollingCharacter::SetSoftCollision(bool bEnabled)
{
	// enable or disable collision response to the soft collision channel
	GetCapsuleComponent()->SetCollisionResponseToChannel(SoftCollisionObjectType, bEnabled ? ECR_Ignore : ECR_Block);
}

bool ASideScrollingCharacter::HasDoubleJumped() const
{
	return bHasDoubleJumped;
}

bool ASideScrollingCharacter::HasWallJumped() const
{
	return bHasWallJumped;
}

void ASideScrollingCharacter::SetCrateAnim(UAnimSequence* Anim, float PlayRate)
{
	bCrateOverride = Anim != nullptr;
	ApplyOverrideAnim(Anim, PlayRate);
}

bool ASideScrollingCharacter::IsHiddenFromEnemies() const
{
	return AHollowHideSpot::IsHidden(this);
}

void ASideScrollingCharacter::UpdateSneak()
{
	bool bHeld = bSneakForced;
	if (const APlayerController* PC = Cast<APlayerController>(GetController()))
	{
		bHeld |= PC->IsInputKeyDown(EKeys::LeftControl) || PC->IsInputKeyDown(EKeys::RightControl)
			|| PC->IsInputKeyDown(EKeys::C) || PC->IsInputKeyDown(EKeys::LeftShift)
			|| PC->IsInputKeyDown(EKeys::Gamepad_LeftTrigger) || PC->IsInputKeyDown(EKeys::Gamepad_LeftShoulder);
	}
	const bool bGround = GetCharacterMovement()->IsMovingOnGround();
	bSneaking = bHeld && !bCrateOverride && bGround && InputEnabled();
	if (bCrateOverride)
	{
		StillTime = 0.0f;
		return;
	}
	const float Speed = FVector(GetVelocity().X, GetVelocity().Y, 0.0f).Size();
	StillTime = (bGround && Speed < 12.0f) ? StillTime + GetWorld()->GetDeltaSeconds() : 0.0f;

	// kneeling low in a hiding place: plays once and stays down
	if (HideAnim && StillTime > 0.15f && IsHiddenFromEnemies())
	{
		ApplyOverrideAnim(HideAnim, HideAnimRate, false);
	}
	else if (bSneaking && SneakWalkAnim && SneakIdleAnim)
	{
		if (Speed > 12.0f)
		{
			ApplyOverrideAnim(SneakWalkAnim, FMath::Clamp(Speed / SneakAnimSpeed, 0.5f, 1.6f));
		}
		else
		{
			ApplyOverrideAnim(SneakIdleAnim, 1.0f);
		}
	}
	else if (IdleAnim && StillTime > IdleAnimDelay)
	{
		ApplyOverrideAnim(IdleAnim, 1.0f);
	}
	else
	{
		ApplyOverrideAnim(nullptr, 1.0f);
	}
}

void ASideScrollingCharacter::SetCaught(bool bNowCaught, bool bKnockedDown)
{
	if (bCaught == bNowCaught)
	{
		return;
	}
	bCaught = bNowCaught;
	bCaughtDown = bNowCaught && bKnockedDown;
	CaughtAge = 0.0f;
	bCaughtInLight = false;
	UCharacterMovementComponent* Move = GetCharacterMovement();
	Move->StopMovementImmediately();
	// in his grip gravity must not pull the child out of the hunter's hands
	Move->SetMovementMode(bNowCaught ? MOVE_Flying : MOVE_Falling);
	if (!bNowCaught)
	{
		ApplyOverrideAnim(nullptr, 1.0f);
		// stand up again (a dog catch lays him on his back)
		SetActorRotation(FRotator(0.0f, GetActorRotation().Yaw, 0.0f));
	}
}

void ASideScrollingCharacter::UpdateWorldParams(float DeltaTime)
{
	if (!WorldParams)
	{
		return;
	}
	const FVector Feet = GetActorLocation() - FVector(0.0f, 0.0f, GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
	UKismetMaterialLibrary::SetVectorParameterValue(this, WorldParams, TEXT("KidPos"), FLinearColor(Feet));

	FVector Enemy(0.0f, 0.0f, -100000.0f);
	float Best = FMath::Square(3000.0f);
	for (TActorIterator<AHollowHunter> It(GetWorld()); It; ++It)
	{
		const float D = FVector::DistSquared(It->GetActorLocation(), GetActorLocation());
		if (D < Best)
		{
			Best = D;
			Enemy = It->GetActorLocation() - FVector(0.0f, 0.0f, It->GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
		}
	}
	UKismetMaterialLibrary::SetVectorParameterValue(this, WorldParams, TEXT("EnemyPos"), FLinearColor(Enemy));

	// hair: two damped springs chasing "a little behind where his head is going" (head motion includes the walk bob,
	// the lean and jumps) -> the clumps trail when he runs, lift when he falls, bounce when he stops or lands. Each
	// clump mixes the quick spring (HairOffset) and the slow, looser one (HairOffset2) by its own amount (vertex colour
	// G in M_Kid_Hair), so they swing out of step like real hair instead of moving as one block.
	const float Dt = FMath::Min(DeltaTime, 0.033f);
	const FVector HeadP = HeadComp ? HeadComp->GetComponentLocation() : GetActorLocation();
	FVector HeadVel = FVector::ZeroVector;
	if (bHairInit && DeltaTime > KINDA_SMALL_NUMBER)
	{
		HeadVel = ((HeadP - LastHeadPos) / DeltaTime).GetClampedToMaxSize(1500.0f);   // teleports don't fling it
	}
	LastHeadPos = HeadP;
	bHairInit = true;
	HeadVelSmooth = FMath::Lerp(HeadVelSmooth, HeadVel, FMath::Min(1.0f, Dt * 25.0f));
	const float T = GetWorld()->GetTimeSeconds();
	const FVector Breeze = FVector(FMath::Sin(T * 1.3f) * 0.8f - 0.6f, 0.0f, FMath::Sin(T * 2.1f + 0.7f) * 0.6f) * HairBreeze
		* FVector(GetActorForwardVector().X, 1.0f, 1.0f);
	const FVector Target = (-HeadVelSmooth * HairLag + Breeze).GetClampedToMaxSize(HairMaxOffset);
	// inertia: the tips are a weight on the spring - the head's acceleration pushes them the other way
	if (DeltaTime > KINDA_SMALL_NUMBER)
	{
		const FVector A = ((HeadVelSmooth - LastHeadVelSmooth) / FMath::Max(DeltaTime, 0.004f)).GetClampedToMaxSize(5000.0f);
		HeadAccelSmooth = FMath::Lerp(HeadAccelSmooth, A, FMath::Min(1.0f, Dt * 20.0f));
	}
	LastHeadVelSmooth = HeadVelSmooth;
	const FVector Push = -HeadAccelSmooth * HairInertia;
	HairVel += ((Target - HairPos) * HairStiffness - HairVel * HairDamping + Push) * Dt;
	HairPos += HairVel * Dt;
	HairPos = HairPos.GetClampedToMaxSize(HairMaxOffset * 1.2f);
	HairVel2 += ((Target * 1.1f - HairPos2) * (HairStiffness * 0.5f) - HairVel2 * (HairDamping * 0.75f) + Push * 0.8f) * Dt;
	HairPos2 += HairVel2 * Dt;
	HairPos2 = HairPos2.GetClampedToMaxSize(HairMaxOffset * 1.3f);
	UKismetMaterialLibrary::SetVectorParameterValue(this, WorldParams, TEXT("HairOffset"), FLinearColor(HairPos));
	UKismetMaterialLibrary::SetVectorParameterValue(this, WorldParams, TEXT("HairOffset2"), FLinearColor(HairPos2));
}

void ASideScrollingCharacter::ApplyOverrideAnim(UAnimSequence* Anim, float PlayRate, bool bLoop)
{
	USkeletalMeshComponent* Body = GetMesh();
	if (Anim != CurrentCrateAnim)
	{
		CurrentCrateAnim = Anim;
		if (Anim)
		{
			Body->PlayAnimation(Anim, bLoop);
		}
		else
		{
			// back to the locomotion anim blueprint
			Body->SetAnimationMode(EAnimationMode::AnimationBlueprint);
		}
	}
	if (Anim)
	{
		Body->SetPlayRate(PlayRate);
	}
}

bool ASideScrollingCharacter::TryStartClimb(float DeltaTime)
{
	UCharacterMovementComponent* Move = GetCharacterMovement();
	const float Dir = FMath::Sign(ActionValueY);
	// no slow climb while being chased: he has to jump the logs and the ledge to get away
	if (!bAllowClimb || !ClimbAnim || bCrateOverride || bGrabHeld || !Move->IsMovingOnGround()
		|| FMath::Abs(ActionValueY) < 0.5f || !InputEnabled() || AHollowHunter::AnyChasing(this))
	{
		ClimbPress = 0.0f;
		return false;
	}
	const float Radius = GetCapsuleComponent()->GetScaledCapsuleRadius();
	const float Half = GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FVector Here = GetActorLocation();
	const float FeetZ = Here.Z - Half;
	const FVector Fwd(Dir, 0.0f, 0.0f);

	FCollisionQueryParams Params(SCENE_QUERY_STAT(KidClimb), false, this);
	FCollisionObjectQueryParams Objects;
	Objects.AddObjectTypesToQuery(ECC_WorldStatic);
	Objects.AddObjectTypesToQuery(ECC_WorldDynamic);
	Objects.AddObjectTypesToQuery(ECC_PhysicsBody);

	// 1. a wall just in front, at knee height
	FHitResult Wall;
	const FVector Knee(Here.X, Here.Y, FeetZ + ClimbMinHeight * 0.6f);
	if (!GetWorld()->SweepSingleByObjectType(Wall, Knee, Knee + Fwd * (Radius + 14.0f), FQuat::Identity, Objects,
		FCollisionShape::MakeSphere(6.0f), Params) || FMath::Abs(Wall.ImpactNormal.Z) > 0.5f
		|| Cast<AHollowPushBox>(Wall.GetActor()) || Cast<APawn>(Wall.GetActor()))   // crates are pushed, not climbed
	{
		ClimbPress = 0.0f;
		return false;
	}
	// 2. its top, found from above
	const float WallX = Wall.ImpactPoint.X;
	const FVector Probe(WallX + Dir * (Radius + 4.0f), Here.Y, FeetZ + ClimbMaxHeight + 2.0f);
	FHitResult Top;
	if (!GetWorld()->LineTraceSingleByObjectType(Top, Probe, Probe - FVector(0, 0, ClimbMaxHeight), Objects, Params)
		|| Top.bStartPenetrating || Top.ImpactNormal.Z < 0.7f)
	{
		ClimbPress = 0.0f;
		return false;
	}
	const float H = Top.ImpactPoint.Z - FeetZ;
	if (H < ClimbMinHeight || H > ClimbMaxHeight)
	{
		ClimbPress = 0.0f;
		return false;
	}
	// 3. room to stand up there
	const FVector End(WallX + Dir * (Radius + 6.0f), Here.Y, Top.ImpactPoint.Z + Half + 2.0f);
	FCollisionQueryParams Room(SCENE_QUERY_STAT(KidClimbRoom), false, this);
	if (GetWorld()->OverlapAnyTestByChannel(End, FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(Radius, Half), Room))
	{
		ClimbPress = 0.0f;
		return false;
	}
	ClimbPress += DeltaTime;
	if (ClimbPress < ClimbPressTime)
	{
		return false;
	}

	// go: the clip lifts the body, the capsule glides the difference, and takes the clip's travel at the end
	ClimbPress = 0.0f;
	bClimbing = true;
	ClimbTime = 0.0f;
	ClimbDuration = ClimbAnim->GetPlayLength() / FMath::Max(0.1f, ClimbAnimRate);
	ClimbStart = Here;
	const float S = GetMesh()->GetComponentScale().Z;
	ClimbClipTravel = FVector(Dir * ClimbAnimTravel.X * S, 0.0f, ClimbAnimTravel.Y * S);
	ClimbCarry = (End - Here) - ClimbClipTravel;
	SetActorRotation(FRotator(0.0f, Dir > 0.0f ? 0.0f : 180.0f, 0.0f));
	Move->StopMovementImmediately();
	Move->SetMovementMode(MOVE_Flying);
	bCrateOverride = true;
	ApplyOverrideAnim(ClimbAnim, ClimbAnimRate, false);
	UE_LOG(LogTemp, Log, TEXT("KidClimb start h=%.0f"), H);
	return true;
}

void ASideScrollingCharacter::UpdateClimb(float DeltaTime)
{
	ClimbTime += DeltaTime;
	const float A = FMath::Clamp(ClimbTime / ClimbDuration, 0.0f, 1.0f);
	GetCharacterMovement()->Velocity = FVector::ZeroVector;
	SetActorLocation(ClimbStart + ClimbCarry * FMath::SmoothStep(0.0f, 1.0f, A), false, nullptr, ETeleportType::TeleportPhysics);
	if (A >= 1.0f)
	{
		// the body is now up on the ledge: bring the capsule to it and hand back to the locomotion blueprint
		SetActorLocation(ClimbStart + ClimbCarry + ClimbClipTravel, false, nullptr, ETeleportType::TeleportPhysics);
		bClimbing = false;
		bCrateOverride = false;
		ApplyOverrideAnim(nullptr, 1.0f);
		GetCharacterMovement()->SetMovementMode(MOVE_Walking);
	}
}

void ASideScrollingCharacter::SetKidGlow(float EyeMul, float LightIntensity, float LightRadius, FLinearColor LightColor)
{
	EyeBoost = FMath::Max(EyeMul, 0.0f);
	if (LightIntensity <= 0.0f)
	{
		if (KidFill)
		{
			KidFill->DestroyComponent();
			KidFill = nullptr;
		}
		return;
	}
	if (!KidFill)
	{
		KidFill = NewObject<UPointLightComponent>(this, TEXT("KidFill"));
		KidFill->SetupAttachment(GetRootComponent());
		KidFill->SetUsingAbsoluteRotation(true);          // stays on the camera side when he turns
		KidFill->RegisterComponent();
		KidFill->SetRelativeLocation(FVector(0.0f, 70.0f, 25.0f));     // in front of him (toward the camera), chest height
		KidFill->SetCastShadows(false);
		KidFill->SetVolumetricScatteringIntensity(0.0f);
		KidFill->bUseInverseSquaredFalloff = false;
		KidFill->SetLightFalloffExponent(3.0f);
	}
	KidFill->SetIntensity(LightIntensity);
	KidFill->SetAttenuationRadius(LightRadius);
	KidFill->SetLightColor(LightColor);
}

void ASideScrollingCharacter::UpdateWaterSurface()
{
	if (!bWaterScanned)
	{
		bWaterScanned = true;
		WaterSurfaceZ0 = WaterSurfaceZ;
		for (TActorIterator<AActor> It(GetWorld()); It; ++It)
		{
			if (It->ActorHasTag(TEXT("HollowWater")))
			{
				WaterActors.Add(*It);
			}
		}
	}
	if (WaterActors.Num() == 0)
	{
		return;                                          // levels without tagged water keep their one surface height
	}
	const FVector P = GetActorLocation();
	float Best = -1.0e6f;
	for (const TWeakObjectPtr<AActor>& W : WaterActors)
	{
		const AActor* A = W.Get();
		if (!A)
		{
			continue;
		}
		FVector O, E;
		A->GetActorBounds(false, O, E);
		const float Z = A->GetActorLocation().Z;
		if (FMath::Abs(P.X - O.X) <= E.X && FMath::Abs(P.Y - O.Y) <= E.Y + 30.0f && Z > Best)
		{
			Best = Z;
		}
	}
	WaterSurfaceZ = Best;                                // -1e6: no water here, so no ripples or wading
}
