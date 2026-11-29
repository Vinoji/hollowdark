#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "HollowWindGusts.generated.h"

class UAudioComponent;
class USoundBase;

/** Chapter 3: a looping wind-gust sound whose volume follows the same gusts as the blowing sand material
 *  (M_DS_SandStream, Tools/ch3_sandstream.py): gust = 0.575 + 0.425 * sin(2pi * (GustRate * time + X / GustScaleX))
 *  taken at the player's X, so the wind swells exactly when the sand streams near him get strong. */
UCLASS()
class AHollowWindGusts : public AActor
{
	GENERATED_BODY()

public:
	AHollowWindGusts();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Hollowlight")
	TObjectPtr<USoundBase> Sound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Hollowlight")
	float MinVolume = 0.06f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Hollowlight")
	float MaxVolume = 0.7f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Hollowlight")
	float PitchMin = 0.88f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Hollowlight")
	float PitchMax = 1.12f;

	/** must match the material: gusts per second and the world-X length of one gust wave */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Hollowlight")
	float GustRate = 0.35f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Hollowlight", meta=(Units="cm"))
	float GustScaleX = 2600.0f;

private:
	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> Audio;

	float Smoothed = 0.5f;
};
