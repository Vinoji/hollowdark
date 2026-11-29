#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "HollowKidGlow.generated.h"

/** Placed in a level: makes the kid easier to see there (brighter eyes, a soft fill light on his scarf).
 *  Only levels that have one change; the others keep his normal look. */
UCLASS()
class AHollowKidGlow : public AActor
{
	GENERATED_BODY()

public:
	AHollowKidGlow();
	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Hollowlight")
	float EyeMul = 1.6f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Hollowlight")
	float LightIntensity = 2.5f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Hollowlight")
	float LightRadius = 180.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Hollowlight")
	FLinearColor LightColor = FLinearColor(1.0f, 0.5f, 0.4f, 1.0f);

private:
	TWeakObjectPtr<APawn> Applied;
};
