// Hollowlight - a crate the child can push along the path (X axis) by walking into it, or grab (hold Interact) to
// push and pull. The crate slides between MinX and MaxX. While pushing, the child slows to PushSpeed.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "HollowPushBox.generated.h"

class UBoxComponent;
class UStaticMeshComponent;
class UAudioComponent;
class ACharacter;

UCLASS()
class AHollowPushBox : public AActor
{
	GENERATED_BODY()

public:

	AHollowPushBox();

	virtual void Tick(float DeltaSeconds) override;

	/** True while the crate is sliding (its scrape is loud enough for a hunter to hear) */
	bool IsScraping() const { return ScrapeVolume > 0.3f; }

protected:

	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

	/** Show the "F  PUSH / PULL" key prompt over the crate when the child is near */
	UPROPERTY(EditAnywhere, Category="Push Box")
	bool bShowPrompt = true;

	/** How near (cm, edge to edge along X) the child must be for the prompt to show */
	UPROPERTY(EditAnywhere, Category="Push Box", meta = (Units = "cm"))
	float PromptRange = 170.0f;

	/** Solid collision; half size = HalfSize */
	UPROPERTY(VisibleAnywhere, Category="Push Box")
	TObjectPtr<UBoxComponent> Box;

	/** The look (origin at the bottom centre) */
	UPROPERTY(VisibleAnywhere, Category="Push Box")
	TObjectPtr<UStaticMeshComponent> Mesh;

	/** Looping scrape while the crate slides */
	UPROPERTY(VisibleAnywhere, Category="Push Box")
	TObjectPtr<UAudioComponent> Scrape;

	UPROPERTY(EditAnywhere, Category="Push Box", meta = (Units = "cm"))
	float HalfSize = 60.0f;

	/** How far the crate can slide along X */
	UPROPERTY(EditAnywhere, Category="Push Box", meta = (Units = "cm"))
	float MinX = 0.0f;

	UPROPERTY(EditAnywhere, Category="Push Box", meta = (Units = "cm"))
	float MaxX = 100000.0f;

	/** Extra room between his capsule and the crate: the push / pull animations lean him forward this far,
	 *  so without it his chest goes into the box */
	UPROPERTY(EditAnywhere, Category="Push Box", meta = (Units = "cm"))
	float LeanGap = 24.0f;

	/** Walking speed while pushing (cm/s) */
	UPROPERTY(EditAnywhere, Category="Push Box")
	float PushSpeed = 95.0f;

private:

	/** True if the child is on the ground right beside the crate (not on top); Dir = direction from him to it */
	bool IsBeside(const ACharacter* Child, float& Dir) const;

	/** Beside it and walking into it */
	bool IsPushing(const ACharacter* Child, float& Dir) const;

	void Grab(ACharacter* Child, float Dir);
	void Release(ACharacter* Child);

	void SetChildSpeed(ACharacter* Child, bool bPushing);

	/** Fade the key prompt in/out and keep it over the crate */
	void UpdatePrompt(ACharacter* Child, float DeltaSeconds);

	UPROPERTY(VisibleAnywhere, Category="Push Box")
	TObjectPtr<class UWidgetComponent> Prompt;
	float PromptAlpha = 0.0f;
	float PromptTime = 0.0f;

	float SavedWalkSpeed = -1.0f;
	float ScrapeVolume = 0.0f;
	float PushGrace = 0.0f;

	bool bGrabbed = false;
	float GrabDir = 1.0f;
	float GrabOffset = 0.0f;
	bool bSavedOrient = true;
	bool bWasAnimating = false;
	/** Walking through its collision while pushing (it is kept in front of him) */
	bool bPushThrough = false;
};
