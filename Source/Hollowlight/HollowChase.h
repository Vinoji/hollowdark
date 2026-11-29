// Hollowlight - the rooftop chase and the breaking bridge (chapter 2). When the child passes TriggerX the hounds burst
// out behind him and run him down along the rooftops (they leap the gaps on a ground profile traced at BeginPlay).
// They run a little slower than he does while far behind and speed up when he dawdles: keep running and jumping and
// they stay a few metres behind; stop and they catch him (bite, black, back to the checkpoint, the chase resets).
// The bridge at the end (BridgeMinX..BridgeMaxX) is a row of planks: when he runs onto it the planks break and fall
// behind him one after another (CollapseSpeed, a bit slower than his run). The hounds skid to a stop at the edge and
// bark at him from across the gap: the chase is over.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "HollowChase.generated.h"

class USkeletalMeshComponent;
class UStaticMeshComponent;
class UStaticMesh;
class UMaterialInterface;
class UAnimSequence;
class USoundBase;
class ACharacter;

UENUM()
enum class EChaseState : uint8
{
	Waiting,
	Running,
	Catching,
	Done
};

UCLASS()
class AHollowChase : public AActor
{
	GENERATED_BODY()

public:

	AHollowChase();

	virtual void Tick(float DeltaSeconds) override;

	/** For tests: 0 waiting, 1 running, 2 catching, 3 done */
	UFUNCTION(BlueprintPure, Category="Chase")
	int32 GetChaseState() const { return (int32)State; }

	/** For tests: X of the lead hound */
	UFUNCTION(BlueprintPure, Category="Chase")
	float GetHoundX() const { return HoundX; }

	/** For tests: how many bridge planks have broken */
	UFUNCTION(BlueprintPure, Category="Chase")
	int32 GetBrokenPlanks() const;

protected:

	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, Category="Chase")
	TObjectPtr<USceneComponent> Root;

	/** The hounds' bodies (a second one runs a little behind and lower in the frame) */
	UPROPERTY(VisibleAnywhere, Category="Chase")
	TObjectPtr<USkeletalMeshComponent> HoundA;

	UPROPERTY(VisibleAnywhere, Category="Chase")
	TObjectPtr<USkeletalMeshComponent> HoundB;

	UPROPERTY(EditAnywhere, Category="Chase|Hounds")
	TObjectPtr<UAnimSequence> RunAnim;

	/** cm/s the run cycle covers */
	UPROPERTY(EditAnywhere, Category="Chase|Hounds")
	float RunAnimSpeed = 260.0f;

	UPROPERTY(EditAnywhere, Category="Chase|Hounds")
	TObjectPtr<UAnimSequence> BiteAnim;

	UPROPERTY(EditAnywhere, Category="Chase|Hounds")
	TObjectPtr<UAnimSequence> SnarlAnim;

	UPROPERTY(EditAnywhere, Category="Chase|Hounds")
	TArray<TObjectPtr<USoundBase>> BarkSounds;

	UPROPERTY(EditAnywhere, Category="Chase|Hounds")
	TObjectPtr<USoundBase> BiteSound;

	/** The chase starts when he passes this X */
	UPROPERTY(EditAnywhere, Category="Chase", meta = (Units = "cm"))
	float TriggerX = 30500.0f;

	/** The hounds appear this far behind him */
	UPROPERTY(EditAnywhere, Category="Chase", meta = (Units = "cm"))
	float StartGap = 750.0f;

	/** Hound speed while close; it rises by SpeedUpPerCm for every cm the gap is over EaseGap (up to MaxSpeed) */
	UPROPERTY(EditAnywhere, Category="Chase", meta = (Units = "cm/s"))
	float BaseSpeed = 330.0f;

	UPROPERTY(EditAnywhere, Category="Chase", meta = (Units = "cm/s"))
	float MaxSpeed = 560.0f;

	UPROPERTY(EditAnywhere, Category="Chase", meta = (Units = "cm"))
	float EaseGap = 420.0f;

	UPROPERTY(EditAnywhere, Category="Chase")
	float SpeedUpPerCm = 0.6f;

	/** Seconds of easing in at the start (the hounds burst out of the dark) */
	UPROPERTY(EditAnywhere, Category="Chase", meta = (Units = "s"))
	float LaunchTime = 1.2f;

	UPROPERTY(EditAnywhere, Category="Chase", meta = (Units = "cm"))
	float CatchDistance = 90.0f;

	/** The ground profile the hounds run on is traced from here to BridgeMinX */
	UPROPERTY(EditAnywhere, Category="Chase", meta = (Units = "cm"))
	float PathMinX = 29000.0f;

	/** The bridge planks: BridgeMinX..BridgeMaxX, top at BridgeTopZ */
	UPROPERTY(EditAnywhere, Category="Chase|Bridge", meta = (Units = "cm"))
	float BridgeMinX = 36000.0f;

	UPROPERTY(EditAnywhere, Category="Chase|Bridge", meta = (Units = "cm"))
	float BridgeMaxX = 37300.0f;

	UPROPERTY(EditAnywhere, Category="Chase|Bridge", meta = (Units = "cm"))
	float BridgeTopZ = 140.0f;

	UPROPERTY(EditAnywhere, Category="Chase|Bridge")
	int32 PlankCount = 13;

	UPROPERTY(EditAnywhere, Category="Chase|Bridge")
	TObjectPtr<UStaticMesh> PlankMesh;

	UPROPERTY(EditAnywhere, Category="Chase|Bridge")
	TObjectPtr<UMaterialInterface> PlankMaterial;

	/** Plank size: width along the path is the bridge length / PlankCount minus a small gap */
	UPROPERTY(EditAnywhere, Category="Chase|Bridge", meta = (Units = "cm"))
	float PlankDepth = 220.0f;

	UPROPERTY(EditAnywhere, Category="Chase|Bridge", meta = (Units = "cm"))
	float PlankThickness = 25.0f;

	/** The breaking front runs along the bridge this fast once he is on it */
	UPROPERTY(EditAnywhere, Category="Chase|Bridge", meta = (Units = "cm/s"))
	float CollapseSpeed = 320.0f;

	/** Seconds a plank shakes before it falls */
	UPROPERTY(EditAnywhere, Category="Chase|Bridge", meta = (Units = "s"))
	float ShakeTime = 0.35f;

	UPROPERTY(EditAnywhere, Category="Chase|Bridge")
	TObjectPtr<USoundBase> CrackSound;

	UPROPERTY(EditAnywhere, Category="Chase|Bridge")
	TObjectPtr<USoundBase> FallSound;

	/** Where he restarts if no checkpoint is behind him */
	UPROPERTY(EditAnywhere, Category="Chase")
	FVector Fallback = FVector(30200.0f, 0.0f, 240.0f);

private:

	struct FPlank
	{
		float X = 0.0f;
		float Timer = -1.0f;        // < 0 intact, 0..ShakeTime shaking, then falling
		FVector Vel = FVector::ZeroVector;
		FRotator Spin = FRotator::ZeroRotator;
	};

	void BuildProfile();
	float GroundAt(float X) const;
	void ResetChase();
	void PlaceHound(USkeletalMeshComponent* H, float X, float Y, float Speed, float Time);
	void PlayLoop(USkeletalMeshComponent* H, UAnimSequence* A, float Rate);
	void Bark(float X);

	UPROPERTY(Transient)
	TArray<TObjectPtr<UStaticMeshComponent>> PlankComps;

	TArray<FPlank> Planks;
	TArray<float> Profile;          // ground Z every ProfileStep cm from PathMinX
	float ProfileStep = 20.0f;

	EChaseState State = EChaseState::Waiting;
	float HoundX = 0.0f;
	float HoundBX = 0.0f;
	float RunTime = 0.0f;
	float StateTime = 0.0f;
	float BarkTimer = 0.0f;
	float Front = -1.0f;            // the breaking front's X (< 0: the bridge is whole)
	UAnimSequence* PlayingA = nullptr;
	UAnimSequence* PlayingB = nullptr;
};
