#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "HollowSkyChime.generated.h"

class USoundBase;

/** Placed in a level with the toon star sky (Tools/sky_toon.py): plays a soft "wish" chime each time a shooting star
 *  crosses the sky. It runs the same timing as the star material (M_ToonStars, METEOR code): every Period seconds of
 *  world time one cycle, skipped when frac(k * 0.754878 + 0.2) < Skip, so the chime lands with the streak. */
UCLASS()
class AHollowSkyChime : public AActor
{
	GENERATED_BODY()

public:
	AHollowSkyChime();
	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Hollowlight")
	TObjectPtr<USoundBase> Sound;

	/** Must match the star material's Period. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Hollowlight")
	float Period = 9.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Hollowlight")
	float Skip = 0.3f;

	/** Seconds into the cycle (the streak lasts 1.1 s) when the chime starts. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Hollowlight")
	float Delay = 0.12f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Hollowlight")
	float Volume = 0.35f;

private:
	int64 LastCycle = -1;
};
