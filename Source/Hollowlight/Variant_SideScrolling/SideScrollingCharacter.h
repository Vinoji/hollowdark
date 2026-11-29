// Copyright Epic Games, Inc. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "SideScrollingCharacter.generated.h"

/** An extra low-poly piece of the hero's outfit (backpack, glove, boot, pocket) fixed to a bone */
USTRUCT(BlueprintType)
struct FKidPart
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Hollowlight|Look")
	TObjectPtr<UStaticMesh> Mesh;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Hollowlight|Look")
	FName Socket;

	/** Socket-space transform */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Hollowlight|Look")
	FTransform Offset;
};

class UCameraComponent;
class UInputAction;
class UStaticMesh;
class UStaticMeshComponent;
class UMaterialInterface;
class UMaterialInstanceDynamic;
class USoundBase;
class UAnimSequence;
struct FInputActionValue;

/**
 *  A player-controllable character side scrolling game
 */
UCLASS(abstract)
class ASideScrollingCharacter : public ACharacter
{
	GENERATED_BODY()

	/** Player camera */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category ="Camera", meta = (AllowPrivateAccess = "true"))
	UCameraComponent* Camera;

protected:

	/** Move Input Action */
	UPROPERTY(EditAnywhere, Category="Input")
	UInputAction* MoveAction;

	/** Jump Input Action */
	UPROPERTY(EditAnywhere, Category="Input")
	UInputAction* JumpAction;

	/** Drop from Platform Action */
	UPROPERTY(EditAnywhere, Category="Input")
	UInputAction* DropAction;

	/** Interact Input Action */
	UPROPERTY(EditAnywhere, Category="Input")
	UInputAction* InteractAction;

	/** Impulse to manually push physics objects while we're in midair */
	UPROPERTY(EditAnywhere, Category="Side Scrolling|Jump")
	float JumpPushImpulse = 600.0f;

	/** Template double jump and wall jump; off for the child so walls and crates are real obstacles */
	UPROPERTY(EditAnywhere, Category="Side Scrolling|Jump")
	bool bAllowAdvancedJumps = false;

	/** Max distance that interactive objects can be triggered */
	UPROPERTY(EditAnywhere, Category="Side Scrolling|Interaction")
	float InteractionRadius = 200.0f;

	/** Time to disable input after a wall jump to preserve momentum */
	UPROPERTY(EditAnywhere, Category="Side Scrolling|Wall Jump")
	float DelayBetweenWallJumps = 0.3f;

	/** Distance to trace ahead of the character for wall jumps */
	UPROPERTY(EditAnywhere, Category="Side Scrolling|Wall Jump")
	float WallJumpTraceDistance = 50.0f;

	/** Horizontal impulse to apply to the character during wall jumps */
	UPROPERTY(EditAnywhere, Category="Side Scrolling|Wall Jump")
	float WallJumpHorizontalImpulse = 500.0f;

	/** Multiplies the jump Z velocity for wall jumps. */
	UPROPERTY(EditAnywhere, Category="Side Scrolling|Wall Jump")
	float WallJumpVerticalMultiplier = 1.4f;

	/** Collision object type to use for soft collision traces (dropping down floors) */
	UPROPERTY(EditAnywhere, Category="Side Scrolling|Soft Platforms")
	TEnumAsByte<ECollisionChannel> SoftCollisionObjectType;

	/** Distance to trace down during soft collision checks */
	UPROPERTY(EditAnywhere, Category="Side Scrolling|Soft Platforms")
	float SoftCollisionTraceDistance = 1000.0f;

	/** Last recorded time when this character started falling */
	float LastFallTime = 0.0f;

	/** Max amount of time that can pass since we started falling when we allow a regular jump */
	UPROPERTY(EditAnywhere, Category="Side Scrolling|Coyote Time", meta = (ClampMin = 0, ClampMax = 5, Units = "s"))
	float MaxCoyoteTime = 0.16f;

	/** Wall jump lockout timer */
	FTimerHandle WallJumpTimer;

	/** Last captured horizontal movement input value */
	float ActionValueY = 0.0f;

	/** Last captured platform drop axis value */
	float DropValue = 0.0f;

	/** If true, this character has already wall jumped */
	bool bHasWallJumped = false;

	/** If true, this character has already double jumped */
	bool bHasDoubleJumped = false;

	/** If true, this character is moving along the side scrolling axis */
	bool bMovingHorizontally = false;

	// ---------------- Hollowlight hero look (applied at BeginPlay when HeadMesh or BodyMaterial is set)

	/** Uniform scale of the body mesh: the mannequin shrunk to a child */
	UPROPERTY(EditAnywhere, Category="Hollowlight|Look", meta = (ClampMin = 0.2, ClampMax = 2))
	float KidScale = 0.62f;

	/** Collision capsule for the child-sized body */
	UPROPERTY(EditAnywhere, Category="Hollowlight|Look", meta = (Units = "cm"))
	float KidCapsuleRadius = 22.0f;

	UPROPERTY(EditAnywhere, Category="Hollowlight|Look", meta = (Units = "cm"))
	float KidCapsuleHalfHeight = 60.0f;

	/** Material put on every slot of the body (black silhouette) */
	UPROPERTY(EditAnywhere, Category="Hollowlight|Look")
	TObjectPtr<UMaterialInterface> BodyMaterial;

	/** Big low-poly head with the glowing eyes, attached to HeadSocket with HeadOffset (socket space) */
	UPROPERTY(EditAnywhere, Category="Hollowlight|Look")
	TObjectPtr<UStaticMesh> HeadMesh;

	UPROPERTY(EditAnywhere, Category="Hollowlight|Look")
	FName HeadSocket = TEXT("head");

	UPROPERTY(EditAnywhere, Category="Hollowlight|Look")
	FTransform HeadOffset;

	/** The glowing eyes, swapped by mood (same origin as HeadMesh, attached to it): normal; angled when a hunter is
	 *  alert, chasing or searching; low and tired when caught; closed for a quick random blink */
	UPROPERTY(EditAnywhere, Category="Hollowlight|Look")
	TObjectPtr<UStaticMesh> EyesNormal;

	UPROPERTY(EditAnywhere, Category="Hollowlight|Look")
	TObjectPtr<UStaticMesh> EyesAngled;

	UPROPERTY(EditAnywhere, Category="Hollowlight|Look")
	TObjectPtr<UStaticMesh> EyesTired;

	UPROPERTY(EditAnywhere, Category="Hollowlight|Look")
	TObjectPtr<UStaticMesh> EyesClosed;

	/** Material for the eyes (the head's glow) */
	UPROPERTY(EditAnywhere, Category="Hollowlight|Look")
	TObjectPtr<UMaterialInterface> EyesMaterial;

	/** Red scarf, attached to ScarfSocket with ScarfOffset (socket space) */
	UPROPERTY(EditAnywhere, Category="Hollowlight|Look")
	TObjectPtr<UStaticMesh> ScarfMesh;

	UPROPERTY(EditAnywhere, Category="Hollowlight|Look")
	FName ScarfSocket = TEXT("neck_01");

	UPROPERTY(EditAnywhere, Category="Hollowlight|Look")
	FTransform ScarfOffset;

	// ---------------- world material parameters (MPC_Hollow): grass bends away from the child and the nearest
	// hunter (KidPos / EnemyPos), the hair lags behind his movement on a spring (HairOffset)

	UPROPERTY(EditAnywhere, Category="Hollowlight|Look")
	TObjectPtr<class UMaterialParameterCollection> WorldParams;

	/** Hair spring: how far the tips trail (cm per cm/s of speed), stiffness and damping of the bounce */
	UPROPERTY(EditAnywhere, Category="Hollowlight|Look")
	float HairLag = 0.02f;

	UPROPERTY(EditAnywhere, Category="Hollowlight|Look")
	float HairStiffness = 120.0f;

	UPROPERTY(EditAnywhere, Category="Hollowlight|Look")
	float HairDamping = 11.0f;

	UPROPERTY(EditAnywhere, Category="Hollowlight|Look", meta = (Units = "cm"))
	float HairMaxOffset = 9.0f;

	/** Slow sway of the hair tips in the swamp breeze, so it lives while he stands still (cm) */
	UPROPERTY(EditAnywhere, Category="Hollowlight|Look", meta = (Units = "cm"))
	float HairBreeze = 0.8f;

	/** How much the hair keeps going when his head speeds up / stops (0 = none, 1 = a free weight): it swings forward
	 *  when he stops, dips when he jumps, flops when he lands, then settles */
	UPROPERTY(EditAnywhere, Category="Hollowlight|Look")
	float HairInertia = 0.2f;

	FVector HairPos = FVector::ZeroVector;
	FVector HairVel = FVector::ZeroVector;
	FVector HairPos2 = FVector::ZeroVector;
	FVector HairVel2 = FVector::ZeroVector;
	FVector LastHeadPos = FVector::ZeroVector;
	FVector HeadVelSmooth = FVector::ZeroVector;
	FVector LastHeadVelSmooth = FVector::ZeroVector;
	FVector HeadAccelSmooth = FVector::ZeroVector;
	bool bHairInit = false;

	void UpdateWorldParams(float DeltaTime);

	bool bCaught = false;
	bool bCaughtDown = false;
	float CaughtAge = 0.0f;
	bool bCaughtInLight = false;

	/** The boy: a skinned, child-proportioned mesh on the mannequin skeleton (hooded jacket, trousers, boots, hands,
	 *  satchel). When set it replaces the body mesh; the animations take bone lengths from it (UseKidRetargeting). */
	UPROPERTY(EditAnywhere, Category="Hollowlight|Look")
	TObjectPtr<class USkeletalMesh> OutfitMesh;

	// ---------------- scarf with bones: two tails, each a chain of bones moved by a small verlet cloth sim
	// (inertia, gravity, a pull back to the rest shape, a flutter, and it is pushed out of the head)

	/** Rigged scarf (scarf_root + tail_a_0.., tail_b_0..); when set it replaces ScarfMesh */
	UPROPERTY(EditAnywhere, Category="Hollowlight|Scarf")
	TObjectPtr<class USkeletalMesh> ScarfRigMesh;

	UPROPERTY(EditAnywhere, Category="Hollowlight|Scarf", meta = (Units = "cm/s"))
	float ScarfGravity = 980.0f;

	/** How fast the tails return to their rest shape (1/s) */
	UPROPERTY(EditAnywhere, Category="Hollowlight|Scarf")
	float ScarfStiffness = 5.0f;

	/** Velocity kept per 1/60 s */
	UPROPERTY(EditAnywhere, Category="Hollowlight|Scarf", meta = (ClampMin = 0, ClampMax = 1))
	float ScarfDamping = 0.95f;

	/** Sideways / vertical flutter (cm/s^2) - more when moving fast */
	UPROPERTY(EditAnywhere, Category="Hollowlight|Scarf")
	float ScarfFlutter = 160.0f;

	/** Swamp breeze on the tails while he stands or walks slowly: slow gusts lift them back and ripple them (cm/s^2) */
	UPROPERTY(EditAnywhere, Category="Hollowlight|Scarf")
	float ScarfBreeze = 260.0f;

public:
	/** A level's wind (AHollowWindGusts, chapter 3) sets this every frame: 0 = calm .. 1 = full gust; below 0 = no
	 *  level wind (the built-in breeze only). Strong gusts blow the tails along WindDir and make them flutter harder. */
	UPROPERTY(Transient, BlueprintReadWrite, Category="Hollowlight|Scarf")
	float ExternalWind = -1.0f;

	UPROPERTY(Transient, BlueprintReadWrite, Category="Hollowlight|Scarf")
	FVector WindDir = FVector(1.0f, 0.0f, 0.0f);

protected:

	/** Radius of his back/body the scarf rests against (cm, world) */
	UPROPERTY(EditAnywhere, Category="Hollowlight|Scarf", meta = (Units = "cm"))
	float ScarfBodyRadius = 4.0f;

	// ---------------- body lean: forward with speed, more when speeding up (anticipation), back when braking

	UPROPERTY(EditAnywhere, Category="Hollowlight|Look", meta = (Units = "deg"))
	float LeanAtRun = 7.0f;

	UPROPERTY(EditAnywhere, Category="Hollowlight|Look", meta = (Units = "deg"))
	float LeanFromAccel = 9.0f;

	UPROPERTY(EditAnywhere, Category="Hollowlight|Look")
	float LeanSpring = 70.0f;

	UPROPERTY(EditAnywhere, Category="Hollowlight|Look")
	float LeanSpringDamping = 10.0f;

public:

	/** Translation retargeting for meshes with their own proportions on this skeleton: root from the animation,
	 *  pelvis scaled by the mesh's hip height, every other bone's length from the mesh. Meshes with the animations'
	 *  own proportions look the same as before. */
	UFUNCTION(BlueprintCallable, Category="Hollowlight|Look")
	static void UseKidRetargeting(class USkeleton* Skeleton);

	/** Makes him easier to see in big, dark levels: the eyes glow EyeMul times brighter and a soft light (no
	 *  shadows) at his chest lifts the red scarf off the background. Intensity 0 removes the light. */
	UFUNCTION(BlueprintCallable, Category="Hollowlight|Look")
	void SetKidGlow(float EyeMul, float LightIntensity, float LightRadius, FLinearColor LightColor);

protected:

	/** Outfit pieces: backpack, gloves, boots, cargo pockets */
	UPROPERTY(EditAnywhere, Category="Hollowlight|Look")
	TArray<FKidPart> ExtraParts;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UStaticMeshComponent>> ExtraComps;

	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> HeadComp;

	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> EyesComp;

	UPROPERTY(Transient)
	TObjectPtr<class UMaterialInstanceDynamic> EyesMID;

	/** eye glow while hidden, as a fraction of normal: the player sees at a glance that he is safe */
	UPROPERTY(EditAnywhere, Category="Hollowlight|Look", meta = (ClampMin = 0, ClampMax = 1))
	float HiddenEyeGlow = 0.3f;

	float EyeGlowK = 1.0f;
	float EyeBoost = 1.0f;
	UPROPERTY(Transient)
	TObjectPtr<class UPointLightComponent> KidFill;
	float EyeStrength0 = -1.0f;
	float BlinkWait = 3.0f;
	float BlinkLeft = 0.0f;
	float EyeScanWait = 0.0f;
	bool bEyesAlert = false;

	/** picks the eye mesh for the moment (caught > blink > alert > normal) */
	void UpdateEyes(float DeltaTime);

	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> ScarfComp;

	UPROPERTY(Transient)
	TObjectPtr<class UPoseableMeshComponent> ScarfRig;

	struct FScarfChain
	{
		TArray<FName> Bones;          // tail_x_0 .. tail_x_N (the last one is the tip marker)
		TArray<FTransform> Ref;       // reference pose, component space
		TArray<FVector> Pos, Prev;    // sim points (world)
		TArray<float> Len;            // rest length to the previous point (world cm, refreshed each tick)
		TArray<FVector> LastW;        // last frame's rest points (world): the anchor moves smoothly across substeps
	};
	TArray<FScarfChain> ScarfChains;
	bool bScarfInit = false;
	FVector ScarfLastSpineA = FVector::ZeroVector;
	FVector ScarfLastSpineB = FVector::ZeroVector;
	FVector ScarfLastHeadC = FVector::ZeroVector;
	float ScarfTime = 0.0f;
	void UpdateScarf(float DeltaTime);

	FRotator BaseMeshRotation = FRotator::ZeroRotator;
	float Lean = 0.0f;
	float LeanVel = 0.0f;
	float LastForwardSpeed = 0.0f;
	float AccelSmoothed = 0.0f;
	void UpdateLean(float DeltaTime);

	/** Shrinks the body to child size and attaches head + scarf */
	void ApplyKidLook();

	// ---------------- water: ripple rings while wading, splashes on steps and landings

	UPROPERTY(EditAnywhere, Category="Hollowlight|Water")
	bool bWaterEffects = true;

	/** Height of the water surface in this level */
	UPROPERTY(EditAnywhere, Category="Hollowlight|Water", meta = (Units = "cm"))
	float WaterSurfaceZ = 0.0f;

	/** Water actors in the level (tag "HollowWater", flat planes): if there are any, the surface under him is the
	 *  one he stands in (a pool, the filling basin) and outside them there is no water; else WaterSurfaceZ is used */
	TArray<TWeakObjectPtr<AActor>> WaterActors;
	bool bWaterScanned = false;
	float WaterSurfaceZ0 = 0.0f;
	void UpdateWaterSurface();

	/** Flat mesh (1 m plane) the ripple ring material is drawn on */
	UPROPERTY(EditAnywhere, Category="Hollowlight|Water")
	TObjectPtr<UStaticMesh> RippleMesh;

	/** Additive ring material with a "Fade" scalar parameter */
	UPROPERTY(EditAnywhere, Category="Hollowlight|Water")
	TObjectPtr<UMaterialInterface> RippleMaterial;

	/** Small crown-of-drops mesh popped up at each step */
	UPROPERTY(EditAnywhere, Category="Hollowlight|Water")
	TObjectPtr<UStaticMesh> SplashMesh;

	/** Additive splash material with a "Fade" scalar parameter */
	UPROPERTY(EditAnywhere, Category="Hollowlight|Water")
	TObjectPtr<UMaterialInterface> SplashMaterial;

	/** Seconds between ripples while walking / standing in water */
	UPROPERTY(EditAnywhere, Category="Hollowlight|Water")
	float RippleIntervalMoving = 0.26f;

	UPROPERTY(EditAnywhere, Category="Hollowlight|Water")
	float RippleIntervalIdle = 1.2f;

	struct FWaterFx
	{
		UStaticMeshComponent* Comp = nullptr;
		UMaterialInstanceDynamic* Mid = nullptr;
		bool bSplash = false;
		bool bActive = false;
		float Age = 0.0f;
		float Life = 1.0f;
		float Size = 1.0f;
	};
	TArray<FWaterFx> WaterFx;
	float RippleTimer = 0.0f;

	/** True when the feet are under the water surface */
	bool IsInWater() const;

	void SpawnWaterFx(bool bSplash, const FVector& Where, float Size);
	void UpdateWaterFx(float DeltaTime);

	// ---------------- footsteps and landings

	/** Each wading step (played with every moving splash) */
	UPROPERTY(EditAnywhere, Category="Hollowlight|Sound")
	TObjectPtr<USoundBase> WadeStepSound;

	/** Real wading recordings, played in turn (left foot, right foot); used instead of WadeStepSound when set */
	UPROPERTY(EditAnywhere, Category="Hollowlight|Sound")
	TArray<TObjectPtr<USoundBase>> WadeStepSounds;

	/** Pitch for the landing splash when it reuses a step recording (lower = heavier) */
	UPROPERTY(EditAnywhere, Category="Hollowlight|Sound")
	float WaterLandPitch = 0.72f;

	int32 WadeStepIndex = 0;

	/** Landing in the water */
	UPROPERTY(EditAnywhere, Category="Hollowlight|Sound")
	TObjectPtr<USoundBase> WaterLandSound;

	/** Each step on the ground */
	UPROPERTY(EditAnywhere, Category="Hollowlight|Sound")
	TObjectPtr<USoundBase> LandStepSound;

	/** Landing on the ground */
	UPROPERTY(EditAnywhere, Category="Hollowlight|Sound")
	TObjectPtr<USoundBase> LandThudSound;

	/** Seconds between steps on the ground while walking */
	UPROPERTY(EditAnywhere, Category="Hollowlight|Sound", meta = (Units = "s"))
	float LandStepInterval = 0.3f;

	float LandStepTimer = 0.0f;

	/** Plays a sound at the feet with a little random pitch/volume so repeats don't sound identical */
	void PlayStep(USoundBase* Sound, float Volume, float Pitch = 1.0f) const;

	/** Next wading recording (alternating feet), or WadeStepSound */
	USoundBase* NextWadeSound();

public:
	
	/** Constructor */
	ASideScrollingCharacter();

protected:

	/** Gameplay setup: applies the hero look */
	virtual void BeginPlay() override;

	/** Per-frame: water ripples */
	virtual void Tick(float DeltaTime) override;

	/** Gameplay cleanup */
	virtual void EndPlay(EEndPlayReason::Type EndPlayReason) override;

	/** Initialize input action bindings */
	virtual void SetupPlayerInputComponent(class UInputComponent* PlayerInputComponent) override;

	/** Collision handling */
	virtual void NotifyHit(class UPrimitiveComponent* MyComp, AActor* Other, class UPrimitiveComponent* OtherComp, bool bSelfMoved, FVector HitLocation, FVector HitNormal, FVector NormalImpulse, const FHitResult& Hit) override;

	/** Landing handling */
	virtual void Landed(const FHitResult& Hit) override;

	/** Handle movement mode changes to keep track of coyote time jumps */
	virtual void OnMovementModeChanged(EMovementMode PrevMovementMode, uint8 PreviousCustomMode = 0) override;

protected:

	/** Called for movement input */
	void Move(const FInputActionValue& Value);

	/** Called for drop from platform input */
	void Drop(const FInputActionValue& Value);

	/** Called for drop from platform input release */
	void DropReleased(const FInputActionValue& Value);

public:

	/** Handles move inputs from either controls or UI interfaces */
	UFUNCTION(BlueprintCallable, Category="Input")
	virtual void DoMove(float Forward);

	/** Handles drop inputs from either controls or UI interfaces */
	UFUNCTION(BlueprintCallable, Category="Input")
	virtual void DoDrop(float Value);

	/** Handles jump pressed inputs from either controls or UI interfaces */
	UFUNCTION(BlueprintCallable, Category="Input")
	virtual void DoJumpStart();

	/** Handles jump pressed inputs from either controls or UI interfaces */
	UFUNCTION(BlueprintCallable, Category="Input")
	virtual void DoJumpEnd();

	/** Handles interact inputs from either controls or UI interfaces */
	UFUNCTION(BlueprintCallable, Category="Input")
	virtual void DoInteract();

protected:

	/** Handles advanced jump logic */
	void MultiJump();

	/** Checks for soft collision with platforms */
	void CheckForSoftCollision();

	/** Resets wall jump lockout. Called from timer after a wall jump */
	void ResetWallJump();

public:

	/** Sets the soft collision response. True passes, False blocks */
	void SetSoftCollision(bool bEnabled);

public:

	/** Returns true if the character has just double jumped */
	UFUNCTION(BlueprintPure, Category="Side Scrolling")
	bool HasDoubleJumped() const;

	/** Returns true if the character has just wall jumped */
	UFUNCTION(BlueprintPure, Category="Side Scrolling")
	bool HasWallJumped() const;

	// ---------------- crates: hold Interact to grab, then walk to push or pull

	/** True while the Interact button is held */
	bool IsGrabHeld() const { return bGrabHeld; }

	/** Grab button state, for touch / UI controls (the keyboard and pad use the Interact action) */
	UFUNCTION(BlueprintCallable, Category="Hollowlight|Crate")
	void SetGrabHeld(bool bHeld) { bGrabHeld = bHeld; }

	/** Plays a crate animation in place of the normal locomotion (nullptr = back to normal) */
	void SetCrateAnim(UAnimSequence* Anim, float PlayRate);

	UPROPERTY(EditAnywhere, Category="Hollowlight|Crate")
	TObjectPtr<UAnimSequence> PushAnim;

	UPROPERTY(EditAnywhere, Category="Hollowlight|Crate")
	TObjectPtr<UAnimSequence> PullAnim;

	/** Standing still with both hands on the crate */
	UPROPERTY(EditAnywhere, Category="Hollowlight|Crate")
	TObjectPtr<UAnimSequence> HoldAnim;

	/** Speed (cm/s) the push / pull cycles are made for at the child's size (play rate = crate speed / this) */
	UPROPERTY(EditAnywhere, Category="Hollowlight|Crate")
	float PushAnimSpeed = 140.0f;

	UPROPERTY(EditAnywhere, Category="Hollowlight|Crate")
	float PullAnimSpeed = 140.0f;

	// ---------------- idle: after standing still for a while he looks around nervously
	UPROPERTY(EditAnywhere, Category="Hollowlight|Idle")
	TObjectPtr<UAnimSequence> IdleAnim;

	UPROPERTY(EditAnywhere, Category="Hollowlight|Idle", meta = (Units = "s"))
	float IdleAnimDelay = 1.5f;

	// ---------------- hiding: kneels down (and stays down) when still inside a hiding place
	UPROPERTY(EditAnywhere, Category="Hollowlight|Stealth")
	TObjectPtr<UAnimSequence> HideAnim;

	UPROPERTY(EditAnywhere, Category="Hollowlight|Stealth")
	float HideAnimRate = 1.6f;

	/** Caught and lifted: hanging by the hands from the captor's wrist, kicking (none = /Game/Kid/Anims/A_Kid_Hung) */
	UPROPERTY(EditAnywhere, Category="Hollowlight|Stealth")
	TObjectPtr<UAnimSequence> StruggleAnim;

	/** Caught by a dog: on his knees, his right arm in its jaws, pulling back (none = /Game/Kid/Anims/A_Kid_Down) */
	UPROPERTY(EditAnywhere, Category="Hollowlight|Stealth")
	TObjectPtr<UAnimSequence> DraggedAnim;

	// ---------------- climbing: walk into a waist-high ledge and he pulls himself up onto it
	UPROPERTY(EditAnywhere, Category="Hollowlight|Climb")
	TObjectPtr<UAnimSequence> ClimbAnim;

	UPROPERTY(EditAnywhere, Category="Hollowlight|Climb")
	bool bAllowClimb = true;

	/** Ledge heights above the feet that he climbs (lower ones he just steps up) */
	UPROPERTY(EditAnywhere, Category="Hollowlight|Climb", meta = (Units = "cm"))
	float ClimbMinHeight = 40.0f;

	UPROPERTY(EditAnywhere, Category="Hollowlight|Climb", meta = (Units = "cm"))
	float ClimbMaxHeight = 95.0f;

	/** Seconds of walking into the ledge before he climbs (so a quick bump doesn't) */
	UPROPERTY(EditAnywhere, Category="Hollowlight|Climb", meta = (Units = "s"))
	float ClimbPressTime = 0.15f;

	UPROPERTY(EditAnywhere, Category="Hollowlight|Climb")
	float ClimbAnimRate = 1.35f;

	/** Where the clip itself carries the feet by its end (cm at full mannequin size: forward, up) */
	UPROPERTY(EditAnywhere, Category="Hollowlight|Climb")
	FVector2D ClimbAnimTravel = FVector2D(62.0f, 65.0f);

	UFUNCTION(BlueprintPure, Category="Hollowlight|Climb")
	bool IsClimbing() const { return bClimbing; }

	// ---------------- stealth: hold Ctrl / C / Shift / left trigger to sneak - slow, quiet, crouched
	UFUNCTION(BlueprintPure, Category="Hollowlight|Stealth")
	bool IsSneaking() const { return bSneaking; }

	/** Wading in the swamp water (enemies use it: hounds lose the scent) */
	bool IsWading() const { return IsInWater(); }

	/** Sneak button state, for touch / UI controls and tests */
	UFUNCTION(BlueprintCallable, Category="Hollowlight|Stealth")
	void SetSneakHeld(bool bHeld) { bSneakForced = bHeld; }

	/** In a hiding place and keeping low: hunters and searchlights can't see him */
	UFUNCTION(BlueprintPure, Category="Hollowlight|Stealth")
	bool IsHiddenFromEnemies() const;

	UPROPERTY(EditAnywhere, Category="Hollowlight|Stealth")
	TObjectPtr<UAnimSequence> SneakWalkAnim;

	UPROPERTY(EditAnywhere, Category="Hollowlight|Stealth")
	TObjectPtr<UAnimSequence> SneakIdleAnim;

	/** Sneaking speed as a share of the walking speed */
	UPROPERTY(EditAnywhere, Category="Hollowlight|Stealth")
	float SneakSpeedScale = 0.42f;

	/** Speed (cm/s) the sneak walk cycle is made for, at the child's size */
	UPROPERTY(EditAnywhere, Category="Hollowlight|Stealth")
	float SneakAnimSpeed = 100.0f;

protected:
	bool bSneaking = false;
	bool bSneakForced = false;
	bool bCrateOverride = false;
	/** Plays Anim instead of the locomotion blueprint (nullptr = back to it); one-shots hold their last frame */
	void ApplyOverrideAnim(UAnimSequence* Anim, float PlayRate, bool bLoop = true);

public:

	/** A hunter has him: no control, floats in the grip (struggling) or lies pinned (bKnockedDown); false = released */
	UFUNCTION(BlueprintCallable, Category="Hollowlight")
	void SetCaught(bool bNowCaught, bool bKnockedDown);

	/** Caught by a searchlight: he freezes where he stands and cowers (no hunter holds him) */
	void SetCaughtInLight() { SetCaught(true, true); bCaughtInLight = true; }

	/** The water level he wades in (0 = no water here); a caught child is laid on top of it, not under it */
	float GetWaterSurfaceZ() const { return bWaterEffects ? WaterSurfaceZ : -1e9f; }

protected:

	void UpdateSneak();

	float StillTime = 0.0f;
	float ClimbPress = 0.0f;
	bool bClimbing = false;
	float ClimbTime = 0.0f;
	float ClimbDuration = 1.0f;
	FVector ClimbStart = FVector::ZeroVector;
	/** The capsule's own glide during the climb (the clip moves the body the rest of the way) */
	FVector ClimbCarry = FVector::ZeroVector;
	/** The clip's own travel, given to the capsule when the clip ends */
	FVector ClimbClipTravel = FVector::ZeroVector;
	bool TryStartClimb(float DeltaTime);
	void UpdateClimb(float DeltaTime);

protected:

	void GrabPressed() { bGrabHeld = true; }
	void GrabReleased() { bGrabHeld = false; }

	bool bGrabHeld = false;

	UPROPERTY(Transient)
	TObjectPtr<UAnimSequence> CurrentCrateAnim;
};
