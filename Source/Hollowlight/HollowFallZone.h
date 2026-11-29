// Hollowlight - a fall zone: when the child drops into it (a rooftop gap, under a breaking bridge) the screen fades to
// black and he restarts at the last checkpoint behind him, the same way as when a hunter catches him.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "HollowFallZone.generated.h"

class UBoxComponent;

UCLASS()
class AHollowFallZone : public AActor
{
	GENERATED_BODY()

public:

	AHollowFallZone();

	virtual void Tick(float DeltaSeconds) override;

	/** The zone: his feet anywhere inside this box count as fallen */
	UPROPERTY(VisibleAnywhere, Category="Fall Zone")
	TObjectPtr<UBoxComponent> Box;

	/** Seconds of black before he is back at the checkpoint */
	UPROPERTY(EditAnywhere, Category="Fall Zone", meta = (Units = "s"))
	float FadeOutTime = 0.35f;

	/** Where he restarts if no checkpoint is behind him */
	UPROPERTY(EditAnywhere, Category="Fall Zone")
	FVector Fallback = FVector(200.0f, 0.0f, 240.0f);

private:

	float FallTime = -1.0f;
};
