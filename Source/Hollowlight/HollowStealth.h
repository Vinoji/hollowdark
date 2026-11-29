// Hollowlight - stealth: hiding places (tall reeds), the hunter (a man with a headlamp who patrols, hears running,
// spots the child and chases him) and on-screen hints.
//
// The child is hidden while he stands in a hiding place and either keeps still or sneaks (hold Ctrl / C / left
// trigger). Hidden, the hunter and the searchlights look straight past him - unless the hunter is right on top of him
// while chasing (he saw him dive in).

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GameFramework/Character.h"
#include "Blueprint/UserWidget.h"
#include "Variant_SideScrolling/SideScrollingCharacter.h"   // FKidPart: a mesh fixed to a bone
#include "HollowStealth.generated.h"

class USpotLightComponent;
class UPointLightComponent;
class USoundBase;
class UAnimSequence;
class UMaterialInterface;
class UMaterialInstanceDynamic;
class UStaticMeshComponent;
class UTextBlock;

/** A hiding place along the path: anything within HalfWidth (X) of the actor counts as inside it */
UCLASS()
class AHollowHideSpot : public AActor
{
	GENERATED_BODY()

public:

	AHollowHideSpot();

	UPROPERTY(EditAnywhere, Category="Hide Spot", meta = (Units = "cm"))
	float HalfWidth = 90.0f;

	/** True if Child is inside any hiding place and keeping low (still or sneaking) */
	static bool IsHidden(const ACharacter* Child);

	/** True if Child is standing inside any hiding place (whatever he is doing) */
	static bool IsInside(const ACharacter* Child);
};

/** Restart point: a caught child restarts at the last checkpoint behind him; every hunter goes back to his post */
UCLASS()
class AHollowCheckpoint : public AActor
{
	GENERATED_BODY()

public:

	AHollowCheckpoint();

	/** Teleports the child to the checkpoint behind him, resets the hunters, gives control back and fades in */
	static void RespawnChild(ACharacter* Child, const FVector& Fallback, float FadeInTime = 0.8f);

	virtual void Tick(float DeltaSeconds) override;

	/** Show a short "Checkpoint" note when the child first passes it */
	UPROPERTY(EditAnywhere, Category="Checkpoint")
	bool bShowNote = true;

private:

	/** 0 = not checked yet, 1 = still ahead of him, 2 = reached (or behind him at the start) */
	uint8 NoteState = 0;
};

UENUM()
enum class EHunterState : uint8
{
	Patrol,
	Pause,
	Alert,
	Chase,
	Search,
	Caught
};

/** The hunter: patrols between PatrolMinX and PatrolMaxX, turns towards noises, chases the child when he sees him */
UCLASS()
class AHollowHunter : public ACharacter
{
	GENERATED_BODY()

public:

	AHollowHunter();

	virtual void Tick(float DeltaSeconds) override;

	UFUNCTION(BlueprintPure, Category="Hunter")
	EHunterState GetHunterState() const { return State; }

	UFUNCTION(BlueprintPure, Category="Hunter")
	float GetSuspicion() const { return Suspicion; }

	/** True while any hunter in the world is chasing the child */
	static bool AnyChasing(const UObject* WorldContext);

	/** His footsteps: full volume within StepHearNear of the child, silent beyond StepHearFar (cm) */
	UPROPERTY(EditAnywhere, Category="Hunter|Sound")
	float StepHearNear = 600.0f;

	UPROPERTY(EditAnywhere, Category="Hunter|Sound")
	float StepHearFar = 2000.0f;

	/** Back to the start of his route, calm (after the child restarts) */
	void ResetHunter();

	/** Powered down (a lab bot): stands still, lamp, glow and eyes off, sees and hears nothing until Wake() */
	UPROPERTY(EditAnywhere, Category="Hunter|Route")
	bool bDormant = false;

	/** Power cut (AHollowPowerLever): boots up after BootTime and starts his route; in the dark he sees only
	    ViewScale as far */
	void Wake(float ViewScale, float BootTime);

	bool IsDormant() const { return bDormant; }

protected:

	virtual void BeginPlay() override;

	/** Headlamp: the beam he looks along */
	UPROPERTY(VisibleAnywhere, Category="Hunter")
	TObjectPtr<USpotLightComponent> Lamp;

	/** Faint glow around the lamp so his head is visible in the dark */
	UPROPERTY(VisibleAnywhere, Category="Hunter")
	TObjectPtr<UPointLightComponent> Glow;

	UPROPERTY(EditAnywhere, Category="Hunter|Look")
	TObjectPtr<UMaterialInterface> BodyMaterial;

	/** Glowing eyes / lights: mesh slots named "Glow..." get this (M_Glow: Color, Strength), tinted like the lamp */
	UPROPERTY(EditAnywhere, Category="Hunter|Look")
	TObjectPtr<UMaterialInterface> EyeMaterial;

	UPROPERTY(EditAnywhere, Category="Hunter|Look")
	float EyeStrength = 60.0f;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UMaterialInstanceDynamic>> EyeMIDs;

	/** Optional head piece on the head bone (human hunters: night-vision goggles); its "Glow*" slots glow like the eyes */
	UPROPERTY(VisibleAnywhere, Category="Hunter|Look")
	TObjectPtr<UStaticMeshComponent> Eyes;

	/** Outfit pieces fixed to bones (human hunters: hat, coat, pack, boots). "Glow*" slots glow like the eyes */
	UPROPERTY(EditAnywhere, Category="Hunter|Look")
	TArray<FKidPart> OutfitParts;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UStaticMeshComponent>> OutfitComps;

	UPROPERTY(EditAnywhere, Category="Hunter|Look")
	TObjectPtr<UAnimSequence> IdleAnim;

	UPROPERTY(EditAnywhere, Category="Hunter|Look")
	TObjectPtr<UAnimSequence> WalkAnim;

	UPROPERTY(EditAnywhere, Category="Hunter|Look")
	TObjectPtr<UAnimSequence> RunAnim;

	/** The catch: played (looping) while he holds the child, until the screen fades */
	UPROPERTY(EditAnywhere, Category="Hunter|Catch")
	TObjectPtr<UAnimSequence> GrabAnim;

	/** >= 0: GrabAnim is frozen at this time (seconds) as a held pose instead of playing */
	UPROPERTY(EditAnywhere, Category="Hunter|Catch")
	float GrabPoseTime = -1.0f;

	/** Where the caught child is held: this far in front of him, feet this high off the ground */
	UPROPERTY(EditAnywhere, Category="Hunter|Catch", meta = (Units = "cm"))
	float GrabReach = 52.0f;

	UPROPERTY(EditAnywhere, Category="Hunter|Catch", meta = (Units = "cm"))
	float GrabLift = 34.0f;

	/** Dogs: the child is knocked down in front of the jaws instead of lifted */
	UPROPERTY(EditAnywhere, Category="Hunter|Catch")
	bool bGrabKnocksDown = false;

	/** How long the catch is shown before the restart */
	UPROPERTY(EditAnywhere, Category="Hunter|Catch", meta = (Units = "s"))
	float CatchTime = 3.2f;

	/** After the grab he carries the child away (looped); none = the ..._Grab anim's ..._Carry twin if there is one */
	UPROPERTY(EditAnywhere, Category="Hunter|Catch")
	TObjectPtr<UAnimSequence> CarryAnim;

	/** Dogs: the leap onto the child, played once before GrabAnim (the bite); none = the ..._Bite anim's ..._Pounce twin */
	UPROPERTY(EditAnywhere, Category="Hunter|Catch")
	TObjectPtr<UAnimSequence> PounceAnim;

	/** Walking speed while he carries the child off, back the way he came (0 = he stands holding him) */
	UPROPERTY(EditAnywhere, Category="Hunter|Catch")
	float CarryAwaySpeed = 115.0f;

	/** The hit: the game runs this slow for a moment when he gets the child */
	UPROPERTY(EditAnywhere, Category="Hunter|Catch")
	float CatchSlowMo = 0.3f;

	/** Speeds (cm/s) the walk / run cycles are made for, at scale 1 */
	UPROPERTY(EditAnywhere, Category="Hunter|Look")
	float WalkAnimSpeed = 170.0f;

	UPROPERTY(EditAnywhere, Category="Hunter|Look")
	float RunAnimSpeed = 380.0f;

	/** Body lean (whole body tips about the feet): forward into the walk / chase, more while speeding up, rocks back
	 *  when he brakes, banks into a turn and sways a little while standing or searching - so he is not a stiff block */
	UPROPERTY(EditAnywhere, Category="Hunter|Look", meta = (Units = "deg"))
	float LeanAtRun = 9.0f;

	UPROPERTY(EditAnywhere, Category="Hunter|Look", meta = (Units = "deg"))
	float LeanFromAccel = 7.0f;

	/** Turn of the upper body toward where he looks while searching (deg) */
	UPROPERTY(EditAnywhere, Category="Hunter|Look", meta = (Units = "deg"))
	float SearchLook = 14.0f;

	UPROPERTY(EditAnywhere, Category="Hunter|Look")
	FLinearColor CalmColor = FLinearColor(1.0f, 0.86f, 0.62f);

	UPROPERTY(EditAnywhere, Category="Hunter|Look")
	FLinearColor AlarmColor = FLinearColor(1.0f, 0.1f, 0.06f);

	/** Patrol route along the path */
	UPROPERTY(EditAnywhere, Category="Hunter|Route", meta = (Units = "cm"))
	float PatrolMinX = 1400.0f;

	UPROPERTY(EditAnywhere, Category="Hunter|Route", meta = (Units = "cm"))
	float PatrolMaxX = 3800.0f;

	/** He never leaves this stretch, even when chasing (getting past ChaseMaxX = escaped) */
	UPROPERTY(EditAnywhere, Category="Hunter|Route", meta = (Units = "cm"))
	float ChaseMinX = 600.0f;

	UPROPERTY(EditAnywhere, Category="Hunter|Route", meta = (Units = "cm"))
	float ChaseMaxX = 4150.0f;

	UPROPERTY(EditAnywhere, Category="Hunter|Route")
	float PatrolSpeed = 120.0f;

	UPROPERTY(EditAnywhere, Category="Hunter|Route")
	float SearchSpeed = 190.0f;

	UPROPERTY(EditAnywhere, Category="Hunter|Route")
	float ChaseSpeed = 410.0f;

	/** > 0: he waits in the dark, lamp off, until the child passes this X - then he charges (a chase to escape) */
	UPROPERTY(EditAnywhere, Category="Hunter|Route", meta = (Units = "cm"))
	float AmbushX = 0.0f;

	/** Ambush: looped while he waits (a dog asleep on the ground); none = he just stands in the dark */
	UPROPERTY(EditAnywhere, Category="Hunter|Route")
	TObjectPtr<UAnimSequence> SleepAnim;

	/** Ambush: played once when the child passes AmbushX, before the charge */
	UPROPERTY(EditAnywhere, Category="Hunter|Route")
	TObjectPtr<UAnimSequence> WakeAnim;

	/** Seconds he needs to get up before he can run (the child's head start) */
	UPROPERTY(EditAnywhere, Category="Hunter|Route", meta = (Units = "s"))
	float WakeTime = 0.8f;

	/** Seconds he stands and looks around at each end of the route (a guard with PatrolMinX == PatrolMaxX turns
	    around every PauseTime) */
	UPROPERTY(EditAnywhere, Category="Hunter|Route", meta = (Units = "s"))
	float PauseTime = 2.5f;

	/** How far the headlamp reaches */
	UPROPERTY(EditAnywhere, Category="Hunter|Senses", meta = (Units = "cm"))
	float ViewDistance = 1150.0f;

	/** He hears the child walking or running (not sneaking) within these distances, and crates scraping */
	UPROPERTY(EditAnywhere, Category="Hunter|Senses", meta = (Units = "cm"))
	float HearWalk = 480.0f;

	UPROPERTY(EditAnywhere, Category="Hunter|Senses", meta = (Units = "cm"))
	float HearRun = 900.0f;

	UPROPERTY(EditAnywhere, Category="Hunter|Senses", meta = (Units = "cm"))
	float HearCrate = 1300.0f;

	/** A hound (chapter 2): he follows his nose. Reeds and hiding places don't fool him, and within ScentRange he
	 *  notices the child even behind his back unless the child sneaks. But water does: wading, the child leaves no
	 *  scent and makes no sound he can follow - a chase turns into a search the moment the child is in the water. */
	UPROPERTY(EditAnywhere, Category="Hunter|Senses")
	bool bHound = false;

	UPROPERTY(EditAnywhere, Category="Hunter|Senses", meta = (Units = "cm"))
	float ScentRange = 280.0f;

	/** Suspicion per second at the far end of his view (1 = spotted); up to 3x that close by */
	UPROPERTY(EditAnywhere, Category="Hunter|Senses")
	float SuspicionRise = 1.4f;

	UPROPERTY(EditAnywhere, Category="Hunter|Senses")
	float SuspicionFall = 0.45f;

	/** Inside this distance he still sees the child in a hiding place while chasing (saw him dive in) */
	UPROPERTY(EditAnywhere, Category="Hunter|Senses", meta = (Units = "cm"))
	float CloseSight = 330.0f;

	/** Seconds out of sight before a chase turns into a search */
	UPROPERTY(EditAnywhere, Category="Hunter|Senses", meta = (Units = "s"))
	float LoseTime = 0.8f;

	UPROPERTY(EditAnywhere, Category="Hunter|Senses", meta = (Units = "cm"))
	float CatchDistance = 85.0f;

	/** Where the child restarts after being caught */
	UPROPERTY(EditAnywhere, Category="Hunter|Senses")
	FVector RespawnLocation = FVector(500.0f, 0.0f, 120.0f);

	/** Played once when he spots the child */
	UPROPERTY(EditAnywhere, Category="Hunter|Sound")
	TObjectPtr<USoundBase> SpotSound;

	/** Played when he catches the child */
	UPROPERTY(EditAnywhere, Category="Hunter|Sound")
	TObjectPtr<USoundBase> CatchSound;

	/** His (heavy) steps; played at a low pitch */
	UPROPERTY(EditAnywhere, Category="Hunter|Sound")
	TArray<TObjectPtr<USoundBase>> StepSounds;

	UPROPERTY(EditAnywhere, Category="Hunter|Sound")
	float StepPitch = 0.6f;

	/** His voice while chasing (dogs: barks), one at random every ChaseSoundInterval */
	UPROPERTY(EditAnywhere, Category="Hunter|Sound")
	TArray<TObjectPtr<USoundBase>> ChaseSounds;

	UPROPERTY(EditAnywhere, Category="Hunter|Sound", meta = (Units = "s"))
	float ChaseSoundInterval = 0.8f;

	/** Now and then while calm (dogs: panting, a low growl) */
	UPROPERTY(EditAnywhere, Category="Hunter|Sound")
	TArray<TObjectPtr<USoundBase>> IdleSounds;

	UPROPERTY(EditAnywhere, Category="Hunter|Sound", meta = (Units = "s"))
	float IdleSoundInterval = 5.0f;

	float VoiceTimer = 1.0f;
	float CaughtTime = 0.0f;

	/** Chase barks / idle panting, faded by distance to the child like the footsteps */
	void UpdateVoice(float DeltaSeconds);

private:

	bool CanSee(const ACharacter* Child) const;
	bool CanHear(const ACharacter* Child, float& OutX) const;
	void SetFacing(float NewFacing) { Facing = NewFacing >= 0.0f ? 1.0f : -1.0f; }
	void MoveToward(float X, float Speed);
	void Spotted();
	void UpdateAnim(float DeltaSeconds);
	void UpdateBody(float DeltaSeconds);
	float BodyLean = 0.0f, BodyLeanVel = 0.0f, BodyAccel = 0.0f, BodyLastFwd = 0.0f, BodyRoll = 0.0f, BodyLook = 0.0f, BodySide = 0.0f;
	/** The lamp (his eyes / head light) and glow ride on the leaning body: their rest place in the capsule */
	bool bBodyInit = false;
	FVector LampRest = FVector::ZeroVector, GlowRest = FVector::ZeroVector, MeshPivot = FVector::ZeroVector;
	/** The mesh's own rest rotation (robots / dogs are set up differently from the people) */
	FQuat MeshRest = FQuat::Identity;
	float LampPitch = -11.0f;
	float SlopePitch = 0.0f;      // hounds lean with the ground (ramps into the pools)
	void Respawn(ACharacter* Child);
	void Fade(const ACharacter* Child, float From, float To, float Time) const;
	/** Where his hands are (between both hands; robots: past the forearms), or a dog's jaws */
	FVector GripPoint() const;
	void UpdateCatch(ACharacter* Child, float DeltaSeconds);

	FVector CatchStart = FVector::ZeroVector;
	float GrabPhase = 0.6f;       // seconds of pounce + grab before the carry
	float CatchFacing = 1.0f;
	double SlowMoEnd = 0.0;

	EHunterState State = EHunterState::Patrol;
	float Facing = -1.0f;
	float PatrolDir = -1.0f;
	float Timer = 0.0f;
	float Suspicion = 0.0f;
	float LostTimer = 0.0f;
	float LastSeenX = 0.0f;
	float StepTimer = 0.0f;
	float SearchTurns = 0.0f;
	bool bFadedOut = false;
	bool bAmbushWaiting = false;
	float WakeTimer = 0.0f;
	int32 StepIndex = 0;
	FVector StartLocation = FVector::ZeroVector;

	UPROPERTY(Transient)
	TObjectPtr<UAnimSequence> CurrentAnim;
};

/** Short line of text at the bottom of the screen, fading in and out */
UCLASS()
class UHollowHintWidget : public UUserWidget
{
	GENERATED_BODY()

public:

	FText Message;
	float ShowTime = 5.0f;
	/** Where on screen (0..1); hints sit low in the middle, the checkpoint note near the top */
	FVector2D Anchor = FVector2D(0.5f, 0.86f);
	int32 FontSize = 24;
	bool bBold = false;
	int32 Spacing = 40;
	FLinearColor Color = FLinearColor(0.93f, 0.94f, 0.98f);
	float FadeIn = 0.8f;

	/** The big red "Caught" when a hunter or a searchlight gets the child */
	static void ShowCaught(UObject* WorldContext);

protected:

	virtual TSharedRef<SWidget> RebuildWidget() override;
	virtual void NativeTick(const FGeometry& MyGeometry, float InDeltaTime) override;

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> Text;

	float Age = 0.0f;
};

/** Shows Message once when the child first walks past TriggerX */
UCLASS()
class AHollowHint : public AActor
{
	GENERATED_BODY()

public:

	AHollowHint();

	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(EditAnywhere, Category="Hint", meta = (Units = "cm"))
	float TriggerX = 0.0f;

	UPROPERTY(EditAnywhere, Category="Hint", meta = (MultiLine = true))
	FText Message;

	UPROPERTY(EditAnywhere, Category="Hint", meta = (Units = "s"))
	float ShowTime = 6.0f;

private:

	bool bShown = false;
};
