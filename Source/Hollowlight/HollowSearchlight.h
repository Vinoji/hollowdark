// Hollowlight - a searchlight that sweeps a stretch of the path and catches the child if he stays in its beam
// without cover. Caught: the beam turns red and locks on, the child freezes, then restarts at RespawnLocation.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "HollowSearchlight.generated.h"

class UStaticMeshComponent;
class USpotLightComponent;
class ACharacter;
class USoundBase;
class ULightComponent;
class UMaterialInterface;
class UMaterialInstanceDynamic;

UCLASS()
class AHollowSearchlight : public AActor
{
	GENERATED_BODY()

public:

	/** Where the beam is pointing now (X), for tests / AI */
	UFUNCTION(BlueprintPure, Category="Searchlight")
	float GetBeamX() const { return CurrentAim.X; }


	AHollowSearchlight();

	virtual void Tick(float DeltaSeconds) override;

protected:

	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, Category="Searchlight")
	TObjectPtr<USceneComponent> Root;

	/** The lamp housing; its +X axis is the lens direction */
	UPROPERTY(VisibleAnywhere, Category="Searchlight")
	TObjectPtr<UStaticMeshComponent> Lamp;

	UPROPERTY(VisibleAnywhere, Category="Searchlight")
	TObjectPtr<USpotLightComponent> Beam;

	/** A soft see-through cone along the beam, as wide as the detection cone: what you see is what catches you */
	UPROPERTY(VisibleAnywhere, Category="Searchlight")
	TObjectPtr<UStaticMeshComponent> BeamCone;

	/** Additive material for the cone (parameter "Color" follows the light: white, turning red when it spots you) */
	UPROPERTY(EditAnywhere, Category="Searchlight|Look")
	TObjectPtr<UMaterialInterface> BeamConeMaterial;

	/** How bright the cone is (multiplies the material's Color) */
	UPROPERTY(EditAnywhere, Category="Searchlight|Look")
	float BeamConeStrength = 1.0f;

	/** The beam's aim point slides between these X values along the path (Y = AimY, Z = AimZ) */
	UPROPERTY(EditAnywhere, Category="Searchlight|Sweep", meta = (Units = "cm"))
	float SweepMinX = 5900.0f;

	UPROPERTY(EditAnywhere, Category="Searchlight|Sweep", meta = (Units = "cm"))
	float SweepMaxX = 8100.0f;

	UPROPERTY(EditAnywhere, Category="Searchlight|Sweep", meta = (Units = "cm"))
	float AimY = 0.0f;

	UPROPERTY(EditAnywhere, Category="Searchlight|Sweep", meta = (Units = "cm"))
	float AimZ = 0.0f;

	/** Seconds for one full sweep there and back */
	UPROPERTY(EditAnywhere, Category="Searchlight|Sweep", meta = (Units = "s"))
	float SweepPeriod = 6.0f;

	/** 0..1 offset into the sweep, so two lights don't move together */
	UPROPERTY(EditAnywhere, Category="Searchlight|Sweep")
	float SweepPhase = 0.0f;

	/** Half-angle of the detection cone around the beam axis */
	UPROPERTY(EditAnywhere, Category="Searchlight|Detection", meta = (Units = "deg"))
	float DetectAngle = 4.0f;

	/** Suspicion gained per second while seen (1 = caught) and lost per second while hidden */
	UPROPERTY(EditAnywhere, Category="Searchlight|Detection")
	float SuspicionRise = 3.0f;

	UPROPERTY(EditAnywhere, Category="Searchlight|Detection")
	float SuspicionFall = 1.5f;

	/** How long the beam holds the caught child before the restart */
	UPROPERTY(EditAnywhere, Category="Searchlight|Detection", meta = (Units = "s"))
	float CaughtHoldTime = 1.3f;

	/** Where the child restarts after being caught */
	UPROPERTY(EditAnywhere, Category="Searchlight|Detection")
	FVector RespawnLocation = FVector(5300.0f, 0.0f, 120.0f);

	/** Played once when the child is caught (siren) */
	UPROPERTY(EditAnywhere, Category="Searchlight|Alarm")
	TObjectPtr<USoundBase> AlarmSound;

	/** Point lights in actors with this tag flash while the alarm runs */
	UPROPERTY(EditAnywhere, Category="Searchlight|Alarm")
	FName AlarmLampTag = TEXT("AlarmLamp");

	UPROPERTY(EditAnywhere, Category="Searchlight|Alarm", meta = (Units = "s"))
	float AlarmDuration = 3.5f;

	/** Flashing lamps reach this many times their normal brightness */
	UPROPERTY(EditAnywhere, Category="Searchlight|Alarm")
	float AlarmLampBoost = 12.0f;

	/** Fade to black before the restart and back in after it */
	UPROPERTY(EditAnywhere, Category="Searchlight|Alarm", meta = (Units = "s"))
	float FadeOutTime = 0.35f;

	UPROPERTY(EditAnywhere, Category="Searchlight|Alarm", meta = (Units = "s"))
	float FadeInTime = 0.8f;

	UPROPERTY(EditAnywhere, Category="Searchlight|Look")
	FLinearColor CalmColor = FLinearColor(0.9f, 0.94f, 1.0f);

	UPROPERTY(EditAnywhere, Category="Searchlight|Look")
	FLinearColor AlarmColor = FLinearColor(1.0f, 0.12f, 0.08f);

protected:

	/** True if the child is inside the beam cone and nothing solid is between him and the lamp */
	bool CanSee(const ACharacter* Child, const FVector& BeamDirection) const;

	void Respawn(ACharacter* Child);

	void UpdateAlarmLamps(float DeltaSeconds);

	void Fade(const ACharacter* Child, float From, float To, float Time) const;

	struct FAlarmLamp
	{
		TWeakObjectPtr<ULightComponent> Light;
		float BaseIntensity = 0.0f;
	};
	TArray<FAlarmLamp> AlarmLamps;
	float AlarmTimer = -1.0f;
	bool bFadedOut = false;

	float SweepTime = 0.0f;
	float Suspicion = 0.0f;
	float CaughtTimer = -1.0f;
	double SlowMoEnd = 0.0;

	/** After a respawn no searchlight can see the child for a moment (so a checkpoint near a beam can't loop) */
	double GraceUntil = 0.0;
	FVector CurrentAim = FVector::ZeroVector;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> BeamConeMID;

	void UpdateBeamCone(const FLinearColor& Color);
};
