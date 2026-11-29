#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "HollowFloater.generated.h"

class UStaticMeshComponent;
class UMaterialInstanceDynamic;

/** Background scenery that hovers: bobs up and down, drifts slowly side to side and turns a little
 *  (chapter 3's floating cage robot, Tools/ch3_desert.py). No collision, no gameplay. */
UCLASS()
class AHollowFloater : public AActor
{
	GENERATED_BODY()

public:
	AHollowFloater();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Hollowlight")
	TObjectPtr<UStaticMeshComponent> Mesh;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Hollowlight", meta=(Units="cm"))
	float BobHeight = 120.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Hollowlight", meta=(Units="s"))
	float BobPeriod = 5.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Hollowlight", meta=(Units="cm"))
	float DriftX = 600.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Hollowlight", meta=(Units="s"))
	float DriftPeriod = 23.0f;

	/** yaw swing either way, degrees */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Hollowlight")
	float Sway = 8.0f;

	/** size breathing: scale goes 1 +- Swell (0 = off); used by the drifting dust clouds */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Hollowlight")
	float Swell = 0.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Hollowlight", meta=(Units="s"))
	float SwellPeriod = 9.0f;

	/** the glowing core (material slot 1, scalar "Strength") pulses between Min and Max; 0 Max = no pulse */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Hollowlight")
	float GlowMin = 0.6f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Hollowlight")
	float GlowMax = 2.6f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Hollowlight", meta=(Units="s"))
	float GlowPeriod = 2.2f;

private:
	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> GlowMID;

	FVector Home = FVector::ZeroVector;
	FRotator HomeRot = FRotator::ZeroRotator;
	FVector HomeScale = FVector::OneVector;
	float Time = 0.0f;
};
